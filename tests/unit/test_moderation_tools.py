import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord
import pytest

from agentic_discord_moderation_bot.utils.model import ModerationFlag, ModerationOutcome
from agentic_discord_moderation_bot.utils.moderation_tools import delete_current_message, delete_message


@pytest.fixture
def flagged_outcome():
    return ModerationOutcome(verdict=ModerationFlag(
        verdict="flagged", reason="Harassment.", confidence=0.9, severity=0.5,
    ))


@pytest.fixture
def message():
    return SimpleNamespace(id=42, delete=AsyncMock())


def test_deletion_tool_uses_only_bound_message(message, flagged_outcome):
    other_message = SimpleNamespace(id=99, delete=AsyncMock())
    assert delete_message.tool_call_schema.model_json_schema().get("properties", {}) == {}
    asyncio.run(delete_current_message(message, flagged_outcome))

    message.delete.assert_awaited_once_with()
    other_message.delete.assert_not_awaited()
    assert flagged_outcome.deletion_started is True
    assert flagged_outcome.deletion_status == "deleted"


def test_deletion_tool_refuses_clean_verdict(message):
    outcome = ModerationOutcome(verdict=ModerationFlag(verdict="clean", confidence=0.9))
    try:
        asyncio.run(delete_current_message(message, outcome))
    except (ValueError, PermissionError):
        pass

    message.delete.assert_not_awaited()
    assert outcome.deletion_started is False


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (discord.NotFound(SimpleNamespace(status=404, reason="Not Found"), "Unknown Message"), "already_absent"),
        (discord.Forbidden(SimpleNamespace(status=403, reason="Forbidden"), "Missing Permissions"), "failed"),
    ],
)
def test_deletion_tool_records_actual_result(message, flagged_outcome, error, status):
    message.delete.side_effect = error
    asyncio.run(delete_current_message(message, flagged_outcome))

    message.delete.assert_awaited_once_with()
    assert flagged_outcome.deletion_started is True
    assert flagged_outcome.deletion_status == status


def test_cancelled_deletion_stays_unknown_and_is_not_retried(message, flagged_outcome):
    async def run():
        started = asyncio.Event()

        async def delete():
            started.set()
            await asyncio.Event().wait()

        message.delete.side_effect = delete
        task = asyncio.create_task(delete_current_message(message, flagged_outcome))
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert await delete_current_message(message, flagged_outcome) == "unknown"

    asyncio.run(run())
    message.delete.assert_awaited_once()
    assert flagged_outcome.deletion_status == "unknown"
