import json

from agentic_discord_moderation_bot.storage.database import ReaderDatabase
from agentic_discord_moderation_bot.utils.model import ModerationFlag, SeverityAssessment, TriageDecision


async def start_run(
    database: ReaderDatabase,
    message_id: int,
    *,
    stage: str,
    started_at: int,
) -> None:
    """Start a queued run. Timestamps are UTC Unix milliseconds."""
    await _update_run(
        database,
        message_id,
        """
        UPDATE reader_runs
        SET status = 'running', stage = ?, started_at = ?
        WHERE message_id = ? AND status = 'queued'
    """,
        (stage, started_at),
    )


async def update_run_stage(
    database: ReaderDatabase, message_id: int, *, stage: str
) -> None:
    """Record the current stage of a running workflow."""
    await _update_run(
        database,
        message_id,
        """
        UPDATE reader_runs
        SET stage = ?
        WHERE message_id = ? AND status = 'running'
    """,
        (stage,),
    )


async def save_input_snapshot(
    database: ReaderDatabase,
    message_id: int,
    *,
    input_text: str,
    context: dict,
    model_id: str,
) -> None:
    """Save the inputs used for a running workflow."""
    await _update_run(
        database,
        message_id,
        """
        UPDATE reader_runs
        SET input_text = ?, context_json = ?, model_id = ?
        WHERE message_id = ? AND status = 'running'
    """,
        (input_text, json.dumps(context, ensure_ascii=False), model_id),
    )


async def save_moderation_verdict(
    database: ReaderDatabase, message_id: int, verdict: ModerationFlag,
    *, assessment: SeverityAssessment | None = None,
) -> None:
    """Save the preliminary verdict and any assessment for a running workflow."""
    severity_score = None
    graph_outputs_json = None
    if assessment is not None:
        severity_score = assessment.score
        graph_outputs_json = json.dumps(
            {"severity_assessment": assessment.model_dump(mode="json")}, ensure_ascii=False,
        )

    await _update_run(
        database,
        message_id,
        """
        UPDATE reader_runs
        SET verdict = ?, moderation_reason = ?, moderation_confidence = ?, moderation_severity = ?,
            graph_outputs_json = ?
        WHERE message_id = ? AND status = 'running'
    """,
        (verdict.verdict, verdict.reason, verdict.confidence, severity_score, graph_outputs_json),
    )


async def save_triage_decision(
    database: ReaderDatabase, message_id: int, decision: TriageDecision,
) -> None:
    """Save the validated triage decision for a running workflow."""
    await _update_run(
        database,
        message_id,
        """
        UPDATE reader_runs
        SET triage_path = ?, triage_confidence = ?
        WHERE message_id = ? AND status = 'running'
    """,
        (decision.path, decision.confidence),
    )


async def save_moderation_agent_status(database: ReaderDatabase, message_id: int, status: str) -> None:
    """Save the moderation agent's status independently of its Discord actions."""
    await _update_run(
        database,
        message_id,
        """
        UPDATE reader_runs
        SET moderation_agent_status = ?
        WHERE message_id = ? AND status = 'running'
    """,
        (status,),
    )


async def finish_run(
    database: ReaderDatabase,
    message_id: int,
    *,
    stage: str,
    ended_at: int,
    failure_code: str | None = None,
) -> None:
    """Finish a running workflow, using a sanitized failure code if it failed."""
    status = "completed" if failure_code is None else "failed"
    await _update_run(
        database,
        message_id,
        """
        UPDATE reader_runs
        SET status = ?, stage = ?, ended_at = ?, failure_code = ?
        WHERE message_id = ? AND status = 'running'
    """,
        (status, stage, ended_at, failure_code),
    )


async def _update_run(
    database: ReaderDatabase,
    message_id: int,
    sql: str,
    values: tuple[str | int | float | None, ...],
) -> None:
    async with database.write_transaction() as connection:
        async with connection.execute(sql, (*values, str(message_id))) as cursor:
            if cursor.rowcount != 1:
                raise RuntimeError(
                    f"Reader run {message_id} is missing or in an unexpected state"
                )
