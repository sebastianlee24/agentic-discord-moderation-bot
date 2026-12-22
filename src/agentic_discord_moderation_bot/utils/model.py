from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator


class ModerationFlag(BaseModel):
    verdict: Literal['clean', 'flagged']
    reason: str | None = Field(
        default=None,
        description='Non-blank conduct concern when flagged; null preferred when clean',
    )
    confidence: float = Field(ge=0.0, le=1.0, description='Certainty score, 0 to 1')
    severity: float | None = Field(
        default=None, ge=0.0, le=1.0,
        description='Offense severity from 0 to 1 for flagged messages; null when clean',
    )

    @model_validator(mode='after')
    def validate_reason(self) -> Self:
        if self.reason is not None and not self.reason.strip():
            raise ValueError('reason must not be blank')
        if self.verdict == 'flagged' and self.reason is None:
            raise ValueError('flagged verdict requires a reason')
        return self


class ModerationOutcome(BaseModel):
    verdict: ModerationFlag
    severity: float | None = Field(default=None, ge=0.0, le=1.0, allow_inf_nan=False)
    severity_status: Literal['available', 'unavailable', 'invalid'] = 'unavailable'
    agent_status: Literal['completed', 'failed', 'timed_out'] | None = None
    deletion_started: bool = False
    deletion_status: Literal['deleted', 'already_absent', 'failed', 'unknown'] | None = None
    dm_status: Literal['delivered', 'failed'] | None = None

    @model_validator(mode='after')
    def validate_severity(self) -> Self:
        if (self.severity_status == 'available') != (self.severity is not None):
            raise ValueError('severity is required only when available')
        if self.verdict.verdict == 'clean' and self.severity is not None:
            raise ValueError('clean verdict cannot have offense severity')
        return self


class TriageDecision(BaseModel):
    path: Literal['question', 'moderation_command', 'none'] = Field(
        description=(
            "'question' if the message is asking something that warrants a helpful reply, "
            "'moderation_command' if it is instructing the bot to take a moderation action, "
            "'none' if the message requires no bot action."
        )
    )
    confidence: float = Field(ge=0.0, le=1.0, description='Certainty score, 0 to 1')
