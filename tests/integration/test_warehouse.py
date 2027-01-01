import asyncio
import logging
import sqlite3
import subprocess
import sys
from contextlib import closing
from datetime import UTC, datetime
from importlib.resources import files
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import duckdb
import pytest

from agentic_discord_moderation_bot.utils.AgentBot import AgentBot


def test_loader_updates_runs_and_retains_history(tmp_path, monkeypatch):
    source = tmp_path / "reader.sqlite3"
    target = tmp_path / "warehouse.duckdb"
    monkeypatch.setenv("READER_DB_PATH", str(source))
    monkeypatch.setenv("WAREHOUSE_DB_PATH", str(target))

    def load():
        subprocess.run(
            [sys.executable, "-m", "agentic_discord_moderation_bot.storage.warehouse"],
            check=True,
        )
        assert target.is_file(), "The loader did not create the warehouse"
        with duckdb.connect(target, read_only=True) as db:
            return {
                table: db.execute(f"SELECT * FROM raw.{table} ORDER BY ALL").fetchall()
                for table in (
                    "messages",
                    "reader_runs",
                    "tool_calls",
                    "discord_actions",
                )
            }

    schema = files("agentic_discord_moderation_bot").joinpath("storage", "schema.sql")
    with closing(sqlite3.connect(source, autocommit=True)) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(schema.read_text(encoding="utf-8"))
        db.executescript("""
            INSERT INTO messages (message_id, guild_id, channel_id, author_id, created_at, current_text)
            VALUES ('1', '10', '20', '30', 1700000000000, 'first');
            INSERT INTO reader_runs (message_id, status, stage, verdict, graph_outputs_json)
            VALUES ('1', 'running', 'graph', 'flagged', '{"severity_assessment":{"result":"confirmed"}}');
            INSERT INTO tool_calls (id, message_id, ordinal, stage, tool_name, arguments_json, started_at, status)
            VALUES (11, '1', 1, 'moderation', 'delete_message', '{}', 1700000000001, 'succeeded'),
                   (12, '1', 2, 'moderation', 'timeout_member', '{}', 1700000000002, 'succeeded');
            INSERT INTO discord_actions (id, message_id, tool_call_id, kind, status, timeout_minutes)
            VALUES (21, '1', 11, 'delete', 'succeeded', NULL),
                   (22, '1', 12, 'timeout', 'succeeded', 5),
                   (23, '1', NULL, 'warning_dm', 'succeeded', NULL);
        """)
        first = load()
        assert first["messages"] == [("1", "10", "20", "30", 1700000000000)]
        assert first["reader_runs"] == [
            ("1", "running", "graph", None, "flagged", None, "confirmed", None)
        ]
        assert first["tool_calls"] == [
            ("1", 11, "delete_message", "moderation", "succeeded", None),
            ("1", 12, "timeout_member", "moderation", "succeeded", None),
        ]
        assert first["discord_actions"] == [
            ("1", 21, 11, "delete", "succeeded", None, None),
            ("1", 22, 12, "timeout", "succeeded", 5, None),
            ("1", 23, None, "warning_dm", "succeeded", None, None),
        ]
        assert load() == first

        db.executescript("""
            UPDATE reader_runs SET status = 'completed' WHERE message_id = '1';
            INSERT INTO messages (message_id, guild_id, channel_id, author_id, created_at, current_text)
            VALUES ('2', '10', '20', '31', 1700000001000, 'second');
            INSERT INTO reader_runs (message_id, status, stage, verdict, graph_outputs_json)
            VALUES ('2', 'completed', 'graph', 'flagged', '{"severity_assessment":{"result":"clean"}}');
        """)
        updated = load()
        assert updated["messages"] == first["messages"] + [
            ("2", "10", "20", "31", 1700000001000)
        ]
        assert updated["reader_runs"] == [
            ("1", "completed", "graph", None, "flagged", None, "confirmed", None),
            ("2", "completed", "graph", None, "flagged", None, "clean", None),
        ]
        assert updated["tool_calls"] == first["tool_calls"]
        assert updated["discord_actions"] == first["discord_actions"]

        # SQLite cascades the deletion to the run, both calls and all three actions.
        db.execute("DELETE FROM messages WHERE message_id = '1'")
        assert load() == updated


@pytest.mark.parametrize(
    ("load_code", "build_code"),
    [(0, 0), (1, None), (0, 2)],
    ids=["success", "load-failed", "build-failed"],
)
def test_warehouse_runs_every_six_hours(
    tmp_path, monkeypatch, caplog, load_code, build_code
):
    caplog.set_level(logging.ERROR)
    source = tmp_path / "reader.sqlite3"
    warehouse = Path("data/custom.duckdb")
    drivers = tmp_path / "drivers"
    monkeypatch.setenv("WAREHOUSE_DB_PATH", str(warehouse))
    monkeypatch.setenv("ADBC_DRIVER_PATH", str(drivers))
    loader = SimpleNamespace(wait=AsyncMock(return_value=load_code))
    build = SimpleNamespace(wait=AsyncMock(return_value=build_code))
    commands = []
    paths = []

    async def launch(*command, env):
        commands.append(command)
        paths.append(Path(env["WAREHOUSE_DB_PATH"]))
        if len(commands) == 1:
            assert env["READER_DB_PATH"] == str(source)
            return loader

        loader.wait.assert_awaited_once_with()
        assert env["ADBC_DRIVER_PATH"] == str(drivers)
        return build

    monkeypatch.setattr(asyncio, "create_subprocess_exec", launch)

    async def run_once():
        bot = AgentBot(ai=SimpleNamespace(), reader_db_path=source)
        monkeypatch.delenv("WAREHOUSE_DB_PATH")
        task = bot.load_warehouse
        assert (task.hours, task.minutes, task.seconds) == (6, 0, 0)
        assert bot.warehouse_refreshed_at is None
        bot.warehouse_refreshed_at = datetime(2026, 1, 1, tzinfo=UTC)
        started = datetime.now(UTC)
        await task(source)
        assert not bot.warehouse_lock.locked()
        if load_code or build_code:
            assert bot.warehouse_refreshed_at is None
        else:
            assert bot.warehouse_refreshed_at.tzinfo is UTC
            assert started <= bot.warehouse_refreshed_at <= datetime.now(UTC)

    asyncio.run(run_once())
    loader.wait.assert_awaited_once_with()
    assert commands[0] == (
        sys.executable,
        "-m",
        "agentic_discord_moderation_bot.storage.warehouse",
    )
    if load_code:
        assert len(commands) == 1
        assert "Warehouse load exited with code 1" in caplog.text
        return

    assert len(commands) == 2
    assert commands[1][:4] == ("uv", "run", "dbt", "build")
    assert commands[1][4:] == (
        "--project-dir",
        "analytics",
        "--profiles-dir",
        "analytics",
    )
    assert paths == [warehouse.resolve(), warehouse.resolve()]
    build.wait.assert_awaited_once_with()
    if build_code:
        assert any(
            "dbt" in message.lower() and str(build_code) in message
            for message in caplog.messages
        )
    else:
        assert not caplog.messages
