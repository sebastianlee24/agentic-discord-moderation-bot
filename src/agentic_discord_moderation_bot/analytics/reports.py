from datetime import UTC, datetime, timedelta
from pathlib import Path

import duckdb

PERIOD_DAYS = {"7d": 7, "30d": 30, "90d": 90, "all": None}

_WINDOW = """
    ($start_at IS NULL OR message_created_at >= $start_at)
    AND message_created_at < $end_at
"""
_GUILD_WINDOW = f"guild_id = $guild_id AND {_WINDOW}"


def _window_params(period: str, refreshed_at: datetime) -> dict[str, object]:
    # dbt's epoch_ms() stores UTC as a timestamp without a time zone.
    end = refreshed_at.astimezone(UTC).replace(tzinfo=None)
    days = PERIOD_DAYS[period]
    start = end - timedelta(days=days) if days is not None else None
    return {"start_at": start, "end_at": end}


def _guild_params(
    period: str, refreshed_at: datetime, guild_id: int
) -> dict[str, object]:
    return {**_window_params(period, refreshed_at), "guild_id": str(guild_id)}


def _query(warehouse_path: Path, sql: str, params: dict[str, object]) -> list[tuple]:
    with duckdb.connect(warehouse_path, read_only=True) as warehouse:
        return warehouse.execute(sql, params).fetchall()


def activity(
    warehouse_path: Path, period: str, refreshed_at: datetime, *, guild_id: int
) -> tuple[int, int, int | None]:
    """Return message count, distinct authors and the busiest UTC hour of day."""
    sql = f"""
        WITH messages AS (
            SELECT author_id, hour(message_created_at) AS message_hour
            FROM analytics.fct_messages
            WHERE {_GUILD_WINDOW}
        )
        SELECT
            count(*) AS message_count,
            count(DISTINCT author_id) AS active_authors,
            (
                SELECT message_hour
                FROM messages
                GROUP BY message_hour
                ORDER BY count(*) DESC, message_hour ASC
                LIMIT 1
            ) AS peak_hour
        FROM messages
    """
    params = _guild_params(period, refreshed_at, guild_id)
    return _query(warehouse_path, sql, params)[0]


def moderation(
    warehouse_path: Path, period: str, refreshed_at: datetime, *, guild_id: int
) -> tuple[tuple[int, int, int, float | None], list[tuple[str, int | None, int]]]:
    """Count each message once, even when it prompted several actions."""
    summary_sql = f"""
        SELECT
            count(*) AS message_count,
            count(*) FILTER (WHERE assessment_result = 'confirmed') AS offenses,
            count(*) FILTER (WHERE successful_moderation_actions > 0) AS moderated_messages,
            moderated_messages / nullif(message_count, 0) AS enforcement_rate
        FROM analytics.fct_messages
        WHERE {_GUILD_WINDOW}
    """
    actions_sql = f"""
        SELECT kind, timeout_minutes, count(*) AS action_count
        FROM analytics.fct_actions
        WHERE {_GUILD_WINDOW}
            AND status = 'succeeded'
            AND kind IN ('delete', 'warning_dm', 'timeout')
        GROUP BY kind, timeout_minutes
        ORDER BY kind, timeout_minutes
    """
    params = _guild_params(period, refreshed_at, guild_id)
    summary = _query(warehouse_path, summary_sql, params)[0]
    actions = _query(warehouse_path, actions_sql, params)
    return summary, actions


def authors(
    warehouse_path: Path, period: str, refreshed_at: datetime, *, guild_id: int
) -> list[tuple[str, int, int]]:
    """Rank authors by confirmed offenses and count all their moderated messages."""
    sql = f"""
        SELECT
            author_id,
            count(*) FILTER (WHERE assessment_result = 'confirmed') AS offenses,
            count(*) FILTER (WHERE successful_moderation_actions > 0) AS moderated_messages
        FROM analytics.fct_messages
        WHERE {_GUILD_WINDOW}
        GROUP BY author_id
        HAVING offenses > 0
        ORDER BY offenses DESC, author_id ASC
        LIMIT 10
    """
    params = _guild_params(period, refreshed_at, guild_id)
    return _query(warehouse_path, sql, params)


def health(
    warehouse_path: Path, period: str, refreshed_at: datetime
) -> tuple[tuple[int, int, int], list[tuple[str, int]], list[tuple[str, int]]]:
    """Count failures across all servers, including multiple events per message."""
    totals_sql = f"""
        SELECT
            (
                SELECT count(*) FROM analytics.fct_messages
                WHERE {_WINDOW}
            ) AS observed_messages,
            count(*) AS failure_events,
            count(DISTINCT message_id) AS affected_messages
        FROM analytics.fct_failures
        WHERE {_WINDOW}
    """
    layers_sql = f"""
        SELECT layer, count(*) AS failure_events
        FROM analytics.fct_failures
        WHERE {_WINDOW}
        GROUP BY layer
        ORDER BY failure_events DESC, layer
    """
    codes_sql = f"""
        SELECT
            coalesce(nullif(error_code, ''), status) AS code,
            count(*) AS failure_events
        FROM analytics.fct_failures
        WHERE {_WINDOW}
        GROUP BY code
        ORDER BY failure_events DESC, code
        LIMIT 5
    """
    params = _window_params(period, refreshed_at)
    totals = _query(warehouse_path, totals_sql, params)[0]
    layers = _query(warehouse_path, layers_sql, params)
    codes = _query(warehouse_path, codes_sql, params)
    return totals, layers, codes


def bot_moderation(
    warehouse_path: Path, period: str, refreshed_at: datetime
) -> tuple[int, int, int, int, float | None]:
    """Calculate the override rate across all servers using only resolved flags."""
    sql = f"""
        SELECT
            count(*) AS message_count,
            count(*) FILTER (WHERE verdict = 'flagged') AS preliminary_flags,
            count(*) FILTER (
                WHERE verdict = 'flagged' AND assessment_result = 'clean'
            ) AS cleared,
            count(*) FILTER (
                WHERE verdict = 'flagged' AND assessment_result = 'confirmed'
            ) AS confirmed,
            cleared / nullif(cleared + confirmed, 0) AS override_rate
        FROM analytics.fct_messages
        WHERE {_WINDOW}
    """
    return _query(warehouse_path, sql, _window_params(period, refreshed_at))[0]
