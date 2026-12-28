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
        if self.verdict == 'flagged' and self.severity is None:
            raise ValueError('flagged verdict requires severity')
        return self


class SeverityAssessment(BaseModel):
    result: Literal['clean', 'confirmed', 'failed']
    score: float | None = Field(
        default=None, ge=0.0, le=1.0, strict=True,
        description='Offense severity from 0 to 1 for a confirmed offense',
    )
    rationale: str | None = Field(
        default=None,
        description='Brief evidence summary for a clean or confirmed result, without quotes or identifiers',
    )
    failure_code: Literal['model_error', 'timeout', 'invalid_output'] | None = Field(
        default=None,
        description='Sanitized failure code assigned by the assessment node',
    )

    @model_validator(mode='after')
    def validate_result(self) -> Self:
        if self.result == 'failed':
            if self.failure_code is None:
                raise ValueError('failed assessment requires a failure code')
            if self.score is not None or self.rationale is not None:
                raise ValueError('failed assessment cannot include a score or rationale')
            return self

        if self.failure_code is not None:
            raise ValueError('failure code requires a failed assessment')
        if self.rationale is None or not self.rationale.strip():
            raise ValueError('clean and confirmed assessments require a nonblank rationale')
        if self.result == 'confirmed' and self.score is None:
            raise ValueError('confirmed assessment requires a score')
        if self.result == 'clean' and self.score is not None:
            raise ValueError('clean assessment cannot include a score')
        return self


class ModerationOutcome(BaseModel):
    verdict: ModerationFlag
    agent_status: Literal['completed', 'failed', 'timed_out'] | None = None
    deletion_started: bool = False
    deletion_status: Literal['deleted', 'already_absent', 'failed', 'unknown'] | None = None
    dm_status: Literal['delivered', 'failed'] | None = None
    timeout_started: bool = False
    timeout_status: Literal['timed_out', 'failed', 'rejected', 'unknown'] | None = None

class TriageDecision(BaseModel):
    path: Literal['question', 'moderation_command', 'none'] = Field(
        description=(
            "'question' if the message is asking something that warrants a helpful reply, "
            "'moderation_command' if it is instructing the bot to take a moderation action, "
            "'none' if the message requires no bot action."
        )
    )
    confidence: float = Field(ge=0.0, le=1.0, description='Certainty score, 0 to 1')
