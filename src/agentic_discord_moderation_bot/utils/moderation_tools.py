import logging

import discord
from langchain_core.tools import BaseTool, tool

from agentic_discord_moderation_bot.utils.model import ModerationFlag, ModerationOutcome


logger = logging.getLogger(__name__)


def create_deletion_tool(message: discord.Message, outcome: ModerationOutcome) -> BaseTool:
    """Bind deletion to the message and outcome supplied by the moderation workflow."""

    @tool
    async def delete_message() -> str:
        """Delete the current flagged message and report the result."""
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

    return delete_message
