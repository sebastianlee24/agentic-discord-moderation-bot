import asyncio
import logging
from collections import defaultdict, deque
from collections.abc import AsyncGenerator, Iterable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field, replace
from datetime import datetime
from time import time_ns
from typing import Literal
from uuid import UUID

import discord
from discord.ext import commands
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import AIMessage, HumanMessage
from pydantic import ValidationError

from agentic_discord_moderation_bot.cogs.tool_events import TOOL_ARGUMENTS, ToolCallEvent
from agentic_discord_moderation_bot.utils.AgentBot import AgentBot
from agentic_discord_moderation_bot.graphs.reader import create_graph
from agentic_discord_moderation_bot.storage.actions import finish_action, prepare_action, start_action
from agentic_discord_moderation_bot.storage.messages import (
    mark_messages_deleted,
    record_receipt,
    update_message_text,
)
from agentic_discord_moderation_bot.storage.runs import (
    finish_run,
    save_input_snapshot,
    save_moderation_agent_status,
    save_moderation_verdict,
    save_triage_decision,
    start_run,
)
from agentic_discord_moderation_bot.storage.tool_calls import finish_tool_call, start_tool_call
from agentic_discord_moderation_bot.utils.model import ModerationFlag, TriageDecision
from agentic_discord_moderation_bot.utils.moderation_agent import DISCORD_WARNING_EVENT
from agentic_discord_moderation_bot.utils.moderation_tools import DISCORD_DELETE_EVENT, DISCORD_TIMEOUT_EVENT
from agentic_discord_moderation_bot.utils.state import ReaderContext


logger = logging.getLogger(__name__)


@dataclass
class _ModerationActionEvent:
    kind: Literal["delete", "timeout", "warning_dm"]
    requested_at: int
    parent_run_id: UUID | None
    timeout_minutes: int | None = None
    timeout_reason: str | None = None
    status: Literal["succeeded", "already_absent", "failed", "rejected", "unknown"] = "unknown"
    ended_at: int | None = None


class _InvocationEvents(BaseCallbackHandler):
    """Collect workflow node outputs for one Reader invocation."""

    run_inline = True
    _stages = {
        "moderation_check", "assess_severity", "triage", "analyze_question", "synthesize_response",
        "handle_violation",
    }
    _output_fields = {
        "moderation_flag", "severity_assessment", "triage_result", "moderation_outcome",
        "moderation_agent_status", "response",
    }

    def __init__(self) -> None:
        self.stage = "graph"
        self.outputs: dict = {}
        self.tool_calls: dict[UUID, ToolCallEvent] = {}
        self.actions: dict[UUID, _ModerationActionEvent] = {}

    def on_chain_start(
        self, serialized, inputs, *, run_id, parent_run_id=None, name=None, metadata=None, **kwargs,
    ):
        if name == DISCORD_DELETE_EVENT:
            self.actions[run_id] = _ModerationActionEvent("delete", time_ns() // 1_000_000, parent_run_id)
        elif name == DISCORD_TIMEOUT_EVENT:
            self.actions[run_id] = self._timeout_event(inputs, parent_run_id)
        elif name == DISCORD_WARNING_EVENT:
            self.actions[run_id] = _ModerationActionEvent("warning_dm", time_ns() // 1_000_000, parent_run_id)
        if name in self._stages and name == (metadata or {}).get("langgraph_node"):
            self.stage = name

    def on_chain_end(self, outputs, *, run_id, **kwargs):
        action = self.actions.get(run_id)
        if action is not None:
            action.ended_at = time_ns() // 1_000_000
            if outputs in ("deleted", "timed_out", "delivered"):
                action.status = "succeeded"
            elif outputs in ("already_absent", "failed", "rejected"):
                action.status = outputs
        if isinstance(outputs, dict):
            self.outputs.update({key: outputs[key] for key in self._output_fields if key in outputs})

    def on_tool_start(self, serialized, input_str, *, run_id, inputs=None, tool_call_id=None, **kwargs):
        name = (serialized or {}).get("name")
        if not isinstance(name, str):
            return

        inputs = inputs or {}
        arguments = {
            key: inputs[key] for key, kind in TOOL_ARGUMENTS.get(name, {}).items()
            if type(inputs.get(key)) is kind
        }
        self.tool_calls[run_id] = ToolCallEvent(
            self.stage, name, arguments, time_ns() // 1_000_000, tool_call_id,
        )

    def on_tool_end(self, output, *, run_id, **kwargs):
        call = self.tool_calls.get(run_id)
        if call is not None:
            call.finish(output)

    def on_tool_error(self, error, *, run_id, **kwargs):
        call = self.tool_calls.get(run_id)
        if call is not None and not isinstance(error, asyncio.CancelledError):
            call.fail("tool_exception")
            if call.name == "timeout_member" and isinstance(error, ValidationError) and not any(
                action.parent_run_id == run_id for action in self.actions.values()
            ):
                action = self._timeout_event(call.arguments, run_id)
                action.status = "rejected"
                action.ended_at = call.ended_at
                self.actions[run_id] = action

    @staticmethod
    def _timeout_event(arguments: dict, parent_run_id: UUID | None) -> _ModerationActionEvent:
        minutes = arguments.get("minutes")
        reason = arguments.get("reason")
        return _ModerationActionEvent(
            "timeout",
            time_ns() // 1_000_000,
            parent_run_id,
            timeout_minutes=minutes if type(minutes) is int else None,
            timeout_reason=reason if isinstance(reason, str) else None,
        )


@dataclass(frozen=True)
class _HistoryEntry:
    """Keep reply provenance tied to the human message that prompted it."""

    message: HumanMessage | AIMessage
    source_message_id: int | None = None
    source_created_at: int | None = None
    delivered_reply_id: int | None = None


@dataclass
class _ChannelConversation:
    history: deque[_HistoryEntry] = field(default_factory=lambda: deque(maxlen=20))
    _last_turn: asyncio.Future[None] | None = None

    @asynccontextmanager
    async def turn(self) -> AsyncGenerator[None, None]:
        """Wait for the preceding turn without holding a lock during I/O."""
        previous = self._last_turn
        complete = self._last_turn = asyncio.get_running_loop().create_future()
        try:
            if previous is not None:
                await asyncio.shield(previous)
            yield
        finally:
            if previous is not None and not previous.done():
                # A cancelled waiter must still keep its successors behind the active turn.
                previous.add_done_callback(lambda _: complete.set_result(None))
            else:
                complete.set_result(None)


class Reader(commands.Cog):
    def __init__(self, bot: AgentBot):
        self.bot = bot
        self.graph = create_graph(bot.ai.llm)
        self._conversations: defaultdict[int, _ChannelConversation] = defaultdict(_ChannelConversation)
        print(self.graph.get_graph(xray=1).draw_mermaid())

    def _accepts_message(self, message: discord.Message) -> bool:
        return (
            isinstance(message.channel, discord.TextChannel)
            and message.author != self.bot.user
            and not message.author.bot
        )

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        guild = message.guild
        if not self._accepts_message(message) or guild is None:
            return

        try:
            created_at = round(message.created_at.timestamp() * 1_000)
            recorded = await record_receipt(
                self.bot.reader_database,
                message_id=message.id,
                guild_id=guild.id,
                channel_id=message.channel.id,
                author_id=message.author.id,
                created_at=created_at,
                content=message.content,
            )
        except Exception:
            logger.exception("Could not record Reader receipt for message %s", message.id)
            return

        if recorded:
            entry = _HistoryEntry(
                HumanMessage(content=message.content),
                source_message_id=message.id,
                source_created_at=created_at,
            )
            await self._process_stored_message(message, entry)

    @commands.Cog.listener()
    async def on_raw_message_edit(self, payload: discord.RawMessageUpdateEvent) -> None:
        guild_id = payload.guild_id
        content = payload.data.get("content")
        timestamp = payload.data.get("edited_timestamp")
        if guild_id is None or not isinstance(content, str) or not isinstance(timestamp, str):
            return

        try:
            edited_at = datetime.fromisoformat(timestamp)
        except ValueError:
            return
        if edited_at.tzinfo is None:
            return

        await update_message_text(
            self.bot.reader_database,
            message_id=payload.message_id,
            guild_id=guild_id,
            edited_at=round(edited_at.timestamp() * 1_000),
            content=content,
        )

    @commands.Cog.listener()
    async def on_raw_message_delete(self, payload: discord.RawMessageDeleteEvent) -> None:
        await self._record_deletions(payload.guild_id, (payload.message_id,))

    @commands.Cog.listener()
    async def on_raw_bulk_message_delete(self, payload: discord.RawBulkMessageDeleteEvent) -> None:
        await self._record_deletions(payload.guild_id, payload.message_ids)

    async def _record_deletions(self, guild_id: int | None, message_ids: Iterable[int]) -> None:
        if guild_id is None:
            return

        await mark_messages_deleted(
            self.bot.reader_database,
            message_ids=message_ids,
            guild_id=guild_id,
            deleted_at=time_ns() // 1_000_000,
        )

    async def _process_stored_message(self, message: discord.Message, entry: _HistoryEntry) -> None:
        database = self.bot.reader_database
        conversation = self._conversations[message.channel.id]
        events = _InvocationEvents()
        stage = "graph"
        await start_run(database, message.id, stage=stage, started_at=time_ns() // 1_000_000)

        failure = None
        failure_code = None
        reply_action_id = None
        delivered_reply_id = None
        async with conversation.turn():
            input_text = message.content
            context = self._snapshot_context(message, conversation.history)
            try:
                result = await self._invoke_graph(
                    message,
                    conversation.history,
                    entry,
                    config={"callbacks": [events]},
                )
                response = result.get("response")
                if response and not result.get("moderation_outcome"):
                    stage = "storage"
                    reply_action_id = await prepare_action(
                        database, message.id, kind="public_reply", reply_text=response,
                    )
                    await start_action(database, reply_action_id, started_at=time_ns() // 1_000_000)
                    stage = "reply"
                delivered_reply_id = await self._handle_result(message, conversation.history, entry, result)
            except (Exception, asyncio.CancelledError) as exc:
                failure = exc
                failure_code = f"{stage}_error"
                if stage == "graph":
                    stage = events.stage

        ended_at = time_ns() // 1_000_000
        try:
            if reply_action_id is not None and stage == "reply":
                if isinstance(failure, asyncio.CancelledError):
                    reply_status = "unknown"
                elif failure is not None:
                    reply_status = "failed"
                else:
                    reply_status = "succeeded"
                await finish_action(
                    database,
                    reply_action_id,
                    status=reply_status,
                    ended_at=ended_at,
                    error_code="reply_error" if reply_status == "failed" else None,
                    delivered_reply_id=delivered_reply_id,
                )
            tool_call_ids = {}
            for run_id, call in events.tool_calls.items():
                tool_call_id = await start_tool_call(
                    database,
                    message.id,
                    stage=call.stage,
                    tool_name=call.name,
                    arguments=call.arguments,
                    started_at=call.started_at,
                    provider_call_id=call.provider_call_id,
                )
                tool_call_ids[run_id] = tool_call_id
                await finish_tool_call(
                    database,
                    tool_call_id,
                    status=call.status,
                    ended_at=call.ended_at if call.ended_at is not None else ended_at,
                    result=call.result,
                    error_code=call.error_code,
                )
            for action in events.actions.values():
                action_id = await prepare_action(
                    database,
                    message.id,
                    kind=action.kind,
                    tool_call_id=tool_call_ids.get(action.parent_run_id),
                    timeout_minutes=action.timeout_minutes,
                    timeout_reason=action.timeout_reason,
                )
                error_code = None
                if action.status == "rejected":
                    error_code = "timeout_rejected"
                else:
                    await start_action(database, action_id, started_at=action.requested_at)
                    if action.status == "failed":
                        error_code = f"{action.kind}_failed"
                await finish_action(
                    database,
                    action_id,
                    status=action.status,
                    ended_at=action.ended_at if action.ended_at is not None else ended_at,
                    error_code=error_code,
                )
            if isinstance(failure, asyncio.CancelledError):
                raise failure
            await save_input_snapshot(
                database,
                message.id,
                input_text=input_text,
                context=context,
                model_id=self.bot.ai.llm.model_name,
            )
            verdict = events.outputs.get("moderation_flag")
            if isinstance(verdict, ModerationFlag):
                await save_moderation_verdict(
                    database, message.id, verdict, assessment=events.outputs.get("severity_assessment"),
                )
            triage = events.outputs.get("triage_result")
            if isinstance(triage, TriageDecision):
                await save_triage_decision(database, message.id, triage)
            agent_status = events.outputs.get("moderation_agent_status")
            if agent_status is not None:
                await save_moderation_agent_status(database, message.id, agent_status)
            await finish_run(
                database,
                message.id,
                stage=stage,
                ended_at=ended_at,
                failure_code=failure_code,
            )
        except Exception:
            logger.exception("Could not save Reader run for message %s", message.id)
            if failure is None:
                raise

        if failure is not None:
            raise failure

    def _snapshot_context(self, message: discord.Message, history: deque[_HistoryEntry]) -> dict:
        bot_user = self.bot.user
        return {
            "bot_id": str(bot_user.id),
            "bot_name": bot_user.name,
            "bot_display_name": bot_user.display_name,
            "mentioned_user_ids": [str(user_id) for user_id in message.raw_mentions],
            "mentioned_role_ids": [str(role_id) for role_id in message.raw_role_mentions],
            "history": [
                {
                    "role": prior.message.type,
                    "text": prior.message.content,
                    "source_message_id": (
                        str(prior.source_message_id) if prior.source_message_id is not None else None
                    ),
                    "source_created_at": prior.source_created_at,
                    "delivered_reply_id": (
                        str(prior.delivered_reply_id) if prior.delivered_reply_id is not None else None
                    ),
                }
                for prior in history
            ],
        }

    async def test_entrypoint_on_message(self, message: discord.Message) -> None:
        """Run the Reader workflow without SQLite for tests and evaluations."""
        if not self._accepts_message(message):
            return

        conversation = self._conversations[message.channel.id]
        async with conversation.turn():
            entry = _HistoryEntry(HumanMessage(content=message.content))
            result = await self._invoke_graph(message, conversation.history, entry)
            await self._handle_result(message, conversation.history, entry, result)

    async def _invoke_graph(
        self,
        message: discord.Message,
        history: deque[_HistoryEntry],
        entry: _HistoryEntry,
        **kwargs,
    ) -> dict:
        recent_history = [prior.message.model_copy(deep=True) for prior in history]
        history.append(entry)

        return await self.graph.ainvoke(
            {
                "current_message": message.content,
                "recent_history": recent_history,
            },
            context=ReaderContext(message=message, bot_user=self.bot.user),
            **kwargs,
        )

    async def _handle_result(
        self,
        message: discord.Message,
        history: deque[_HistoryEntry],
        entry: _HistoryEntry,
        result: dict,
    ) -> int | None:
        # Moderation actions produce an outcome; questions or other actionable
        # requests can produce a response instead.
        outcome = result.get("moderation_outcome")
        delivered_reply_id = None
        if outcome:
            log = logger.info if (
                outcome.agent_status == "completed"
                and outcome.deletion_status in {"deleted", "already_absent"}
                and outcome.dm_status == "delivered"
            ) else logger.warning
            log(
                "Moderation outcome for message %s: agent=%s deletion=%s dm=%s",
                message.id, outcome.agent_status, outcome.deletion_status, outcome.dm_status,
            )
        elif response := result.get("response"):
            reply = await message.reply(response)
            delivered_reply_id = reply.id if entry.source_message_id is not None else None
            history.append(
                replace(
                    entry,
                    message=AIMessage(content=response),
                    delivered_reply_id=delivered_reply_id,
                )
            )
        print("="*40, "\n", f"Message from {message.author}: {message.content}", "\n", result, "\n", "="*40)
        return delivered_reply_id
        

def setup(bot: discord.Bot):
    bot.add_cog(Reader(bot))
