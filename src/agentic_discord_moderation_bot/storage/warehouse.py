import os
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

import duckdb
from dotenv import load_dotenv


@contextmanager
def open_warehouse() -> Generator[duckdb.DuckDBPyConnection, None, None]:
    """Open the warehouse with the Reader database available as oltp."""
    load_dotenv()
    reader_path = Path(os.getenv("READER_DB_PATH") or "data/reader.sqlite3")
    warehouse_path = Path(os.getenv("WAREHOUSE_DB_PATH") or "data/warehouse.duckdb")

    with duckdb.connect(warehouse_path) as warehouse:
        warehouse.execute(
            "ATTACH ? AS oltp (TYPE sqlite, READ_ONLY)", [str(reader_path)]
        )
        _create_raw_tables(warehouse)
        yield warehouse


def _create_raw_tables(warehouse: duckdb.DuckDBPyConnection) -> None:
    warehouse.execute("""
        CREATE SCHEMA IF NOT EXISTS raw;

        CREATE TABLE IF NOT EXISTS raw.messages (
            message_id VARCHAR PRIMARY KEY,
            guild_id VARCHAR,
            channel_id VARCHAR,
            author_id VARCHAR,
            created_at BIGINT
        );

        CREATE TABLE IF NOT EXISTS raw.reader_runs (
            message_id VARCHAR PRIMARY KEY,
            status VARCHAR,
            stage VARCHAR,
            failure_code VARCHAR,
            verdict VARCHAR,
            moderation_agent_status VARCHAR,
            assessment_result VARCHAR,
            assessment_failure_code VARCHAR
        );

        CREATE TABLE IF NOT EXISTS raw.tool_calls (
            message_id VARCHAR,
            id BIGINT,
            tool_name VARCHAR,
            stage VARCHAR,
            status VARCHAR,
            error_code VARCHAR,
            PRIMARY KEY (message_id, id)
        );

        CREATE TABLE IF NOT EXISTS raw.discord_actions (
            message_id VARCHAR,
            id BIGINT,
            tool_call_id BIGINT,
            kind VARCHAR,
            status VARCHAR,
            timeout_minutes INTEGER,
            error_code VARCHAR,
            PRIMARY KEY (message_id, id)
        );
    """)


def _upsert_messages(warehouse: duckdb.DuckDBPyConnection) -> None:
    warehouse.execute("""
        INSERT OR REPLACE INTO raw.messages BY NAME
        SELECT message_id, guild_id, channel_id, author_id, created_at
        FROM oltp.messages
    """)


def _upsert_reader_runs(warehouse: duckdb.DuckDBPyConnection) -> None:
    warehouse.execute("""
        INSERT OR REPLACE INTO raw.reader_runs BY NAME
        SELECT
            message_id, status, stage, failure_code, verdict, moderation_agent_status,
            graph_outputs_json ->> '$.severity_assessment.result' AS assessment_result,
            graph_outputs_json ->> '$.severity_assessment.failure_code' AS assessment_failure_code
        FROM oltp.reader_runs
    """)


def _upsert_tool_calls(warehouse: duckdb.DuckDBPyConnection) -> None:
    warehouse.execute("""
        INSERT OR REPLACE INTO raw.tool_calls BY NAME
        SELECT message_id, id, tool_name, stage, status, error_code
        FROM oltp.tool_calls
    """)


def _upsert_discord_actions(warehouse: duckdb.DuckDBPyConnection) -> None:
    warehouse.execute("""
        INSERT OR REPLACE INTO raw.discord_actions BY NAME
        SELECT message_id, id, tool_call_id, kind, status, timeout_minutes, error_code
        FROM oltp.discord_actions
    """)


def main() -> None:
    with open_warehouse() as warehouse:
        warehouse.begin()
        _upsert_messages(warehouse)
        _upsert_reader_runs(warehouse)
        _upsert_tool_calls(warehouse)
        _upsert_discord_actions(warehouse)
        warehouse.commit()


if __name__ == "__main__":
    main()
