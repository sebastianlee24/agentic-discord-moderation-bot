import asyncio
from importlib import import_module
from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord
import pytest

from agentic_discord_moderation_bot.utils.model import ModerationFlag, ModerationOutcome


@pytest.fixture
def flagged_outcome():
    return ModerationOutcome(verdict=ModerationFlag(
        verdict="flagged", reason="Harassment.", confidence=0.9,
    ))


@pytest.fixture
def message():
    return SimpleNamespace(id=42, delete=AsyncMock())


def deletion_tool(message, outcome):
    module = import_module("agentic_discord_moderation_bot.utils.moderation_tools")
    return module.create_deletion_tool(message, outcome)


def test_deletion_tool_uses_only_bound_message(message, flagged_outcome):
    other_message = SimpleNamespace(id=99, delete=AsyncMock())
    tool = deletion_tool(message, flagged_outcome)

    assert "message_id" not in tool.args
    assert "target" not in tool.args
    asyncio.run(tool.ainvoke({}))

    message.delete.assert_awaited_once_with()
    other_message.delete.assert_not_awaited()
    assert flagged_outcome.deletion_started is True
    assert flagged_outcome.deletion_status == "deleted"


def test_deletion_tool_refuses_clean_verdict(message):
    outcome = ModerationOutcome(verdict=ModerationFlag(verdict="clean", confidence=0.9))
    tool = deletion_tool(message, outcome)

    try:
        asyncio.run(tool.ainvoke({}))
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
    tool = deletion_tool(message, flagged_outcome)

    asyncio.run(tool.ainvoke({}))

    message.delete.assert_awaited_once_with()
    assert flagged_outcome.deletion_started is True
    assert flagged_outcome.deletion_status == status
