import asyncio
from types import SimpleNamespace

import pytest
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.runtime import Runtime
from pydantic import ValidationError

from agentic_discord_moderation_bot.utils.model import TriageDecision
from agentic_discord_moderation_bot.utils.state import ReaderContext
from agentic_discord_moderation_bot.utils.triage import create_triage


@pytest.fixture
def triage_runtime():
    return Runtime(context=ReaderContext(
        message=SimpleNamespace(raw_mentions=[], raw_role_mentions=[]),
        bot_user=SimpleNamespace(id=1, name="bot", display_name="Bot"),
    ))


@pytest.mark.parametrize("path", ["question", "moderation_command", "none"])
@pytest.mark.parametrize("confidence", [0.0, 1.0])
def test_triage_decision_accepts_paths_and_confidence_boundaries(path, confidence) -> None:
    decision = TriageDecision(path=path, confidence=confidence)
    assert decision.path == path
    assert decision.confidence == confidence


@pytest.mark.parametrize(
    "values",
    [
        {"path": "other", "confidence": 0.5},
        {"path": "question", "confidence": -0.01},
        {"path": "question", "confidence": 1.01},
        {"path": "question"},
        {"confidence": 0.5},
    ],
)
def test_triage_decision_rejects_invalid_or_missing_fields(values) -> None:
    with pytest.raises(ValidationError):
        TriageDecision.model_validate(values)


def test_triage_uses_current_message_and_ignores_previous_result(fake_structured_model, triage_runtime) -> None:
    expected = TriageDecision(path="question", confidence=0.9)
    fake_structured_model.result = expected
    state = {
        "current_message": "What is Python?",
        "messages": [
            HumanMessage(content="Ban that user."),
            AIMessage(content="Previous response."),
        ],
        "triage_result": TriageDecision(path="moderation_command", confidence=1.0),
    }

    update = asyncio.run(create_triage(fake_structured_model)(state, triage_runtime))

    assert update == {"triage_result": expected}
    assert len(fake_structured_model.calls) == 1
    sent = fake_structured_model.calls[0]
    assert len(sent) == 2
    assert isinstance(sent[0], SystemMessage)
    assert isinstance(sent[1], HumanMessage)
    assert sent[1].content == "What is Python?"


def test_triage_injects_bot_identity_into_system_prompt(fake_structured_model, triage_runtime) -> None:
    fake_structured_model.result = TriageDecision(path="none", confidence=0.9)
    bot_user = triage_runtime.context.bot_user
    bot_user.id = 430763435916001291
    bot_user.name = "example_bot"
    bot_user.display_name = "Example Bot"

    asyncio.run(create_triage(fake_structured_model)(
        {"current_message": "Hello"}, triage_runtime
    ))

    prompt = fake_structured_model.calls[0][0]
    assert isinstance(prompt, SystemMessage)
    assert '"bot_id": 430763435916001291' in prompt.content
    assert '"bot_name": "example_bot"' in prompt.content
    assert '"bot_display_name": "Example Bot"' in prompt.content


def test_triage_propagates_model_error(fake_structured_model, triage_runtime) -> None:
    fake_structured_model.error = RuntimeError("model unavailable")
    with pytest.raises(RuntimeError, match="model unavailable"):
        asyncio.run(create_triage(fake_structured_model)({"current_message": "Hi"}, triage_runtime))


def test_triage_rejects_invalid_model_result(fake_structured_model, triage_runtime) -> None:
    fake_structured_model.result = {"path": "question", "confidence": 1.5}
    with pytest.raises(ValidationError):
        asyncio.run(create_triage(fake_structured_model)({"current_message": "Hi"}, triage_runtime))
