import pytest
from pydantic import ValidationError

from agentic_discord_moderation_bot.utils.model import ModerationFlag


@pytest.mark.parametrize(
    ("verdict", "reason"),
    [
        ("clean", None),
        ("clean", "Ordinary conversation."),
        ("flagged", "Direct harassment of another member."),
    ],
)
def test_valid_reason_for_verdict(verdict: str, reason: str | None) -> None:
    flag = ModerationFlag(verdict=verdict, reason=reason, confidence=0.8, severity=0.5 if verdict == "flagged" else None)

    assert flag.verdict == verdict
    assert flag.reason == reason


def test_clean_reason_may_be_omitted() -> None:
    flag = ModerationFlag(verdict="clean", confidence=0.8)

    assert flag.reason is None


@pytest.mark.parametrize(
    ("verdict", "reason"),
    [
        ("clean", ""),
        ("clean", " \t "),
        ("flagged", None),
        ("flagged", ""),
        ("flagged", " \n "),
    ],
)
def test_blank_reason_is_invalid(verdict: str, reason: str | None) -> None:
    with pytest.raises(ValidationError):
        ModerationFlag(verdict=verdict, reason=reason, confidence=0.8, severity=0.5)


def test_flagged_reason_cannot_be_omitted() -> None:
    with pytest.raises(ValidationError):
        ModerationFlag(verdict="flagged", confidence=0.8, severity=0.5)


@pytest.mark.parametrize("confidence", [0.0, 1.0])
def test_confidence_includes_boundaries(confidence: float) -> None:
    assert ModerationFlag(verdict="clean", reason=None, confidence=confidence).confidence == confidence


@pytest.mark.parametrize("confidence", [-0.01, 1.01])
def test_confidence_outside_boundaries_is_invalid(confidence: float) -> None:
    with pytest.raises(ValidationError):
        ModerationFlag(verdict="clean", reason=None, confidence=confidence)


def test_unknown_verdict_is_invalid() -> None:
    with pytest.raises(ValidationError):
        ModerationFlag(verdict="uncertain", reason=None, confidence=0.8)


@pytest.mark.parametrize("severity", [0.0, 1.0, 0.6])
def test_verdict_keeps_severity_distinct_from_confidence(severity):
    verdict = ModerationFlag(verdict="flagged", reason="Harassment.", confidence=0.8, severity=severity)
    assert verdict.severity == severity
    assert verdict.confidence == 0.8


@pytest.mark.parametrize("severity", [None, -0.1, 1.1, float("nan"), float("inf")])
def test_flagged_verdict_rejects_missing_or_invalid_severity(severity):
    with pytest.raises(ValidationError):
        ModerationFlag(verdict="flagged", reason="Harassment.", confidence=0.8, severity=severity)


def test_flagged_verdict_requires_severity_when_omitted():
    with pytest.raises(ValidationError):
        ModerationFlag(verdict="flagged", reason="Harassment.", confidence=0.8)
