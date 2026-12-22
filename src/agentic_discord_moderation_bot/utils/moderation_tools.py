import logging
from dataclasses import dataclass

import discord
from langchain.tools import ToolRuntime
from langchain_core.tools import tool

from agentic_discord_moderation_bot.utils.model import ModerationFlag, ModerationOutcome


logger = logging.getLogger(__name__)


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


@tool
async def delete_message(runtime: ToolRuntime[ModerationContext]) -> str:
    """Delete the current flagged message and report the result."""
    return await delete_current_message(runtime.context.message, runtime.context.outcome)
