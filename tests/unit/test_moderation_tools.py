import asyncio
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord
import pytest

from agentic_discord_moderation_bot.utils.model import ModerationFlag, ModerationOutcome
from agentic_discord_moderation_bot.utils import moderation_tools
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


@pytest.fixture
def timeout_message():
    return SimpleNamespace(author=SimpleNamespace(timeout_for=AsyncMock()))


@pytest.mark.parametrize("minutes", [1, 5, 10])
def test_timeout_targets_current_author(timeout_message, flagged_outcome, minutes):
    other_author = SimpleNamespace(timeout_for=AsyncMock())
    properties = moderation_tools.timeout_member.tool_call_schema.model_json_schema()["properties"]
    assert set(properties) == {"minutes", "reason"}

    asyncio.run(moderation_tools.timeout_current_author(
        timeout_message, flagged_outcome, minutes, "Harassment."
    ))

    timeout_message.author.timeout_for.assert_awaited_once_with(
        timedelta(minutes=minutes), reason="Harassment."
    )
    other_author.timeout_for.assert_not_awaited()
    assert flagged_outcome.timeout_status == "timed_out"


@pytest.mark.parametrize("minutes, reason", [
    (0, "Harassment."), (2, "Harassment."), (11, "Harassment."),
    (True, "Harassment."), (1.5, "Harassment."), (1, ""), (1, "   "),
])
def test_timeout_rejects_invalid_request(timeout_message, flagged_outcome, minutes, reason):
    with pytest.raises((ValueError, TypeError)):
        asyncio.run(moderation_tools.timeout_current_author(
            timeout_message, flagged_outcome, minutes, reason
        ))
    timeout_message.author.timeout_for.assert_not_awaited()


@pytest.mark.parametrize("verdict", ["clean", "missing_severity", "invalid_severity"])
def test_timeout_requires_valid_flagged_verdict(timeout_message, flagged_outcome, verdict):
    if verdict == "clean":
        flagged_outcome.verdict = ModerationFlag(verdict="clean", confidence=0.9)
    else:
        flagged_outcome.verdict.severity = None if verdict == "missing_severity" else 2.0

    with pytest.raises((ValueError, PermissionError)):
        asyncio.run(moderation_tools.timeout_current_author(
            timeout_message, flagged_outcome, 1, "Harassment."
        ))
    timeout_message.author.timeout_for.assert_not_awaited()


def test_timeout_records_discord_failure(timeout_message, flagged_outcome):
    timeout_message.author.timeout_for.side_effect = discord.Forbidden(
        SimpleNamespace(status=403, reason="Forbidden"), "Missing Permissions"
    )
    asyncio.run(moderation_tools.timeout_current_author(
        timeout_message, flagged_outcome, 5, "Harassment."
    ))
    timeout_message.author.timeout_for.assert_awaited_once()
    assert flagged_outcome.timeout_status == "failed"


def test_cancelled_timeout_stays_unknown_and_is_not_retried(timeout_message, flagged_outcome):
    async def run():
        started = asyncio.Event()

        async def timeout_for(*args, **kwargs):
            started.set()
            await asyncio.Event().wait()

        timeout_message.author.timeout_for.side_effect = timeout_for
        task = asyncio.create_task(moderation_tools.timeout_current_author(
            timeout_message, flagged_outcome, 1, "Harassment."
        ))
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        await moderation_tools.timeout_current_author(timeout_message, flagged_outcome, 1, "Harassment.")

    asyncio.run(run())
    timeout_message.author.timeout_for.assert_awaited_once()
    assert flagged_outcome.timeout_status == "unknown"
