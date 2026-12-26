import logging
from dataclasses import dataclass
from datetime import timedelta

import discord
from langchain.tools import ToolRuntime
from langchain_core.runnables import RunnableLambda
from langchain_core.tools import tool
from pydantic import StrictInt, StrictStr

from agentic_discord_moderation_bot.utils.model import ModerationFlag, ModerationOutcome


logger = logging.getLogger(__name__)
DISCORD_DELETE_EVENT = "discord_delete"
DISCORD_TIMEOUT_EVENT = "discord_timeout"


@dataclass
class ModerationContext:
    message: discord.Message
    outcome: ModerationOutcome


async def delete_current_message(message: discord.Message, outcome: ModerationOutcome) -> str:
    """Delete the trusted current message and record the actual outcome."""
    verdict = ModerationFlag.model_validate(outcome.verdict.model_dump())
    if verdict.verdict != 'flagged':
        raise PermissionError('Deletion requires a flagged verdict')

    if outcome.deletion_started:
        return outcome.deletion_status or 'unknown'

    outcome.deletion_started = True
    outcome.deletion_status = 'unknown'

    async def attempt(_):
        try:
            await message.delete()
        except discord.NotFound:
            outcome.deletion_status = 'already_absent'
        except Exception as exc:
            logger.warning('Message deletion failed: %s', type(exc).__name__)
            outcome.deletion_status = 'failed'
        else:
            outcome.deletion_status = 'deleted'
        return outcome.deletion_status

    return await RunnableLambda(attempt, name=DISCORD_DELETE_EVENT).ainvoke(None)


@tool
async def delete_message(runtime: ToolRuntime[ModerationContext]) -> str:
    """Delete the current flagged message and report the result."""
    return await delete_current_message(runtime.context.message, runtime.context.outcome)


async def timeout_current_author(
    message: discord.Message, outcome: ModerationOutcome, minutes: int, reason: str,
) -> str:
    """Timeout the current message's author and record the actual outcome."""
    if outcome.timeout_started:
        return outcome.timeout_status or 'unknown'

    arguments = {"minutes": minutes, "reason": reason}
    try:
        verdict = ModerationFlag.model_validate(outcome.verdict.model_dump())
        if verdict.verdict != 'flagged':
            raise PermissionError('Timeout requires a flagged verdict')
        if type(minutes) is not int or minutes not in (1, 5, 10):
            raise ValueError('Timeout must be 1, 5, or 10 minutes')
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError('Timeout requires a nonblank reason')
    except (ValueError, PermissionError):
        outcome.timeout_status = 'rejected'
        await RunnableLambda(lambda _: 'rejected', name=DISCORD_TIMEOUT_EVENT).ainvoke(arguments)
        raise

    outcome.timeout_started = True
    outcome.timeout_status = 'unknown'

    async def attempt(_):
        try:
            await message.author.timeout_for(timedelta(minutes=minutes), reason=reason)
        except Exception as exc:
            logger.warning('Member timeout failed: %s', type(exc).__name__)
            outcome.timeout_status = 'failed'
        else:
            outcome.timeout_status = 'timed_out'
        return outcome.timeout_status

    return await RunnableLambda(attempt, name=DISCORD_TIMEOUT_EVENT).ainvoke(arguments)


@tool
async def timeout_member(minutes: StrictInt, reason: StrictStr, runtime: ToolRuntime[ModerationContext]) -> str:
    """Timeout the current flagged message's author for 1, 5, or 10 minutes with a reason."""
    return await timeout_current_author(runtime.context.message, runtime.context.outcome, minutes, reason)
