from datetime import UTC, datetime, timedelta
from pathlib import Path

import duckdb

PERIOD_DAYS = {"7d": 7, "30d": 30, "90d": 90, "all": None}

_WINDOW = """
    ($start_at IS NULL OR message_created_at >= $start_at)
    AND message_created_at < $end_at
"""


def _window_params(period: str, refreshed_at: datetime) -> dict[str, object]:
    # dbt's epoch_ms() stores UTC as a timestamp without a time zone.
    end = refreshed_at.astimezone(UTC).replace(tzinfo=None)
    days = PERIOD_DAYS[period]
    start = end - timedelta(days=days) if days is not None else None
    return {"start_at": start, "end_at": end}


def _query(warehouse_path: Path, sql: str, params: dict[str, object]) -> list[tuple]:
    with duckdb.connect(warehouse_path, read_only=True) as warehouse:
        return warehouse.execute(sql, params).fetchall()
