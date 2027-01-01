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
