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

    update = asyncio.run(node({"current_message": "You are worthless."}, {}))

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
        asyncio.run(node({"current_message": "Hello"}, {}))


def test_moderation_check_rejects_invalid_model_result(fake_structured_model) -> None:
    fake_structured_model.result = {"verdict": "flagged", "reason": None, "confidence": 0.9}
    node = moderation.create_moderation_check(fake_structured_model)

    with pytest.raises(ValidationError):
        asyncio.run(node({"current_message": "Hello"}, {}))


def test_moderation_check_ignores_earlier_messages_and_verdict(fake_structured_model) -> None:
    previous = ModerationFlag(verdict="flagged", reason="Direct harassment.", confidence=0.9)
    current = ModerationFlag(verdict="clean", reason=None, confidence=0.9)
    fake_structured_model.result = current
    node = moderation.create_moderation_check(fake_structured_model)
    state = {
        "current_message": "Good morning, everyone.",
        "recent_history": [
            HumanMessage(content="You are worthless."),
            AIMessage(content="Please be respectful."),
        ],
        "moderation_flag": previous,
    }

    update = asyncio.run(node(state, {}))

    assert update == {"moderation_flag": current}
    sent_messages = fake_structured_model.calls[0]
    assert len(sent_messages) == 2
    assert isinstance(sent_messages[1], HumanMessage)
    assert sent_messages[1].content == "Good morning, everyone."


def test_unparseable_model_output_does_not_produce_a_verdict(fake_structured_model):
    fake_structured_model.result = "not a structured response"
    with pytest.raises((ValidationError, ValueError)):
        asyncio.run(moderation.create_moderation_check(fake_structured_model)(
            {"current_message": "Hello"}, {},
        ))
