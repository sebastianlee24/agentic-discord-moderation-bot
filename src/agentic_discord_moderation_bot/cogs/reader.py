import asyncio
import logging
from collections import defaultdict, deque
from dataclasses import dataclass, field, replace
from time import time_ns

import discord
from discord.ext import commands
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import AIMessage, HumanMessage

from agentic_discord_moderation_bot.utils.AgentBot import AgentBot
from agentic_discord_moderation_bot.graphs.reader import create_graph
from agentic_discord_moderation_bot.storage.messages import record_receipt
from agentic_discord_moderation_bot.storage.runs import (
    finish_run,
    save_input_snapshot,
    save_moderation_agent_status,
    save_moderation_verdict,
    save_triage_decision,
    start_run,
)
from agentic_discord_moderation_bot.utils.model import ModerationFlag, TriageDecision
from agentic_discord_moderation_bot.utils.state import ReaderContext


logger = logging.getLogger(__name__)


class _InvocationEvents(BaseCallbackHandler):
    """Collect workflow node outputs for one Reader invocation."""

    run_inline = True
    _stages = {
        "moderation_check", "triage", "analyze_question", "synthesize_response", "handle_violation",
    }
    _output_fields = {
        "moderation_flag", "triage_result", "moderation_outcome", "moderation_agent_status", "response",
    }

    def __init__(self) -> None:
        self.stage = "graph"
        self.outputs: dict = {}

    def on_chain_start(self, serialized, inputs, *, name=None, metadata=None, **kwargs):
        if name in self._stages and name == (metadata or {}).get("langgraph_node"):
            self.stage = name

    def on_chain_end(self, outputs, **kwargs):
        if isinstance(outputs, dict):
            self.outputs.update({key: outputs[key] for key in self._output_fields if key in outputs})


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
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


class Reader(commands.Cog):
    def __init__(self, bot: AgentBot):
        self.bot = bot
        self.graph = create_graph(bot.ai.llm)
        self._conversations: defaultdict[int, _ChannelConversation] = defaultdict(_ChannelConversation)
        print(self.graph.get_graph().draw_mermaid())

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

    async def _process_stored_message(self, message: discord.Message, entry: _HistoryEntry) -> None:
        database = self.bot.reader_database
        conversation = self._conversations[message.channel.id]
        events = _InvocationEvents()
        stage = "graph"
        await start_run(database, message.id, stage=stage, started_at=time_ns() // 1_000_000)

        failure = None
        failure_code = None
        async with conversation.lock:
            input_text = message.content
            context = self._snapshot_context(message, conversation.history)
            try:
                result = await self._invoke_graph(
                    message,
                    conversation.history,
                    entry,
                    config={"callbacks": [events]},
                )
                if result.get("response") and not result.get("moderation_outcome"):
                    stage = "reply"
                await self._handle_result(message, conversation.history, entry, result)
            except Exception as exc:
                failure = exc
                failure_code = f"{stage}_error"
                if stage == "graph":
                    stage = events.stage

        ended_at = time_ns() // 1_000_000
        try:
            await save_input_snapshot(
                database,
                message.id,
                input_text=input_text,
                context=context,
                model_id=self.bot.ai.llm.model_name,
            )
            verdict = events.outputs.get("moderation_flag")
            if isinstance(verdict, ModerationFlag):
                await save_moderation_verdict(database, message.id, verdict)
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
        async with conversation.lock:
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
    ) -> None:
        # Moderation actions produce an outcome; questions or other actionable
        # requests can produce a response instead.
        outcome = result.get("moderation_outcome")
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
            history.append(
                replace(
                    entry,
                    message=AIMessage(content=response),
                    delivered_reply_id=reply.id if entry.source_message_id is not None else None,
                )
            )
        print("="*40, "\n", f"Message from {message.author}: {message.content}", "\n", result, "\n", "="*40)
        

def setup(bot: discord.Bot):
    bot.add_cog(Reader(bot))
