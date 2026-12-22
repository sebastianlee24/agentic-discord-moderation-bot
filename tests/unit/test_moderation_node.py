import asyncio

import pytest
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from pydantic import ValidationError

from agentic_discord_moderation_bot.utils import moderation
from agentic_discord_moderation_bot.utils.model import ModerationFlag


def test_moderation_check_sends_current_message_and_returns_verdict(fake_structured_model) -> None:
    expected = ModerationFlag(verdict="flagged", reason="Direct harassment.", confidence=0.9)
    fake_structured_model.result = expected
    node = moderation.create_moderation_check(fake_structured_model)

    update = asyncio.run(node({"messages": [HumanMessage(content="You are worthless.")]}, {}))

    assert update == {"moderation_flag": expected}
    assert len(fake_structured_model.calls) == 1
    sent_messages = fake_structured_model.calls[0]
    assert len(sent_messages) == 2
    assert isinstance(sent_messages[0], SystemMessage)
    assert isinstance(sent_messages[1], HumanMessage)
    assert sent_messages[1].content == "You are worthless."


def test_moderation_check_propagates_model_error(fake_structured_model) -> None:
    fake_structured_model.error = RuntimeError("model unavailable")
    node = moderation.create_moderation_check(fake_structured_model)

    with pytest.raises(RuntimeError, match="model unavailable"):
        asyncio.run(node({"messages": [HumanMessage(content="Hello")]}, {}))


def test_moderation_check_rejects_invalid_model_result(fake_structured_model) -> None:
    fake_structured_model.result = {"verdict": "flagged", "reason": None, "confidence": 0.9}
    node = moderation.create_moderation_check(fake_structured_model)

    with pytest.raises(ValidationError):
        asyncio.run(node({"messages": [HumanMessage(content="Hello")]}, {}))


def test_moderation_check_ignores_earlier_messages_and_verdict(fake_structured_model) -> None:
    previous = ModerationFlag(verdict="flagged", reason="Direct harassment.", confidence=0.9)
    current = ModerationFlag(verdict="clean", reason=None, confidence=0.9)
    fake_structured_model.result = current
    node = moderation.create_moderation_check(fake_structured_model)
    state = {
        "messages": [
            HumanMessage(content="You are worthless."),
            AIMessage(content="Please be respectful."),
            HumanMessage(content="Good morning, everyone."),
        ],
        "moderation_flag": previous,
    }

    update = asyncio.run(node(state, {}))

    assert update == {"moderation_flag": current}
    sent_messages = fake_structured_model.calls[0]
    assert len(sent_messages) == 2
    assert isinstance(sent_messages[1], HumanMessage)
    assert sent_messages[1].content == "Good morning, everyone."


@pytest.mark.parametrize(
    ("severity", "expected_status", "expected_score"),
    [(0.0, "available", 0.0), (1.0, "available", 1.0),
     (None, "unavailable", None), ("missing", "unavailable", None), ("invalid", "invalid", None),
     (float("nan"), "invalid", None), (1.1, "invalid", None)],
)
def test_moderation_check_validates_severity_independently(
    fake_structured_model, severity, expected_status, expected_score,
):
    fake_structured_model.result = {
        "verdict": "flagged", "reason": "Harassment.", "confidence": 0.9,
    }
    if severity != "missing":
        fake_structured_model.result["severity"] = severity
    update = asyncio.run(moderation.create_moderation_check(fake_structured_model)(
        {"messages": [HumanMessage(content="Flagged message")]}, {},
    ))
    assert update["moderation_flag"].verdict == "flagged"
    assert update["severity"] == expected_score
    assert update["severity_status"] == expected_status


def test_clean_verdict_has_no_severity(fake_structured_model):
    fake_structured_model.result = {"verdict": "clean", "confidence": 0.9, "severity": 0.6}
    update = asyncio.run(moderation.create_moderation_check(fake_structured_model)(
        {"messages": [HumanMessage(content="Hello")]}, {},
    ))
    assert update["moderation_flag"].verdict == "clean"
    assert update["severity"] is None


def test_unparseable_model_output_does_not_produce_a_verdict(fake_structured_model):
    fake_structured_model.result = "not a structured response"
    with pytest.raises((ValidationError, ValueError)):
        asyncio.run(moderation.create_moderation_check(fake_structured_model)(
            {"messages": [HumanMessage(content="Hello")]}, {},
        ))
