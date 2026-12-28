import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from importlib.resources import files
from pathlib import Path

import aiosqlite

SCHEMA_VERSION = 3


class ReaderDatabase:
    """Serialize writes on the shared Reader connection."""

    def __init__(self, connection: aiosqlite.Connection) -> None:
        self._connection = connection
        self._write_lock = asyncio.Lock()

    @asynccontextmanager
    async def write_transaction(self) -> AsyncGenerator[aiosqlite.Connection, None]:
        """Yield the connection for SQL work under one write transaction."""
        async with self._write_lock:
            try:
                await _execute_transaction_statement(self._connection, "BEGIN IMMEDIATE")
                yield self._connection
                await _execute_transaction_statement(self._connection, "COMMIT")
            except BaseException:
                if self._connection.in_transaction:
                    await _execute_transaction_statement(self._connection, "ROLLBACK")
                raise


async def _execute_transaction_statement(connection: aiosqlite.Connection, sql: str) -> None:
    # Keep the worker operation in flight until SQLite finishes, even after repeated cancellation.
    operation = asyncio.create_task(connection.execute_fetchall(sql))
    cancelled = False
    while not operation.done():
        try:
            await asyncio.wait({operation})
        except asyncio.CancelledError:
            cancelled = True
    operation.result()
    if cancelled:
        raise asyncio.CancelledError


@asynccontextmanager
async def open_database(path: Path) -> AsyncGenerator[ReaderDatabase, None]:
    """Open the Reader database and close it when the caller exits."""
    path.parent.mkdir(parents=True, exist_ok=True)

    # Use explicit SQL transactions so executescript keeps the startup transaction open.
    async with aiosqlite.connect(path, autocommit=True) as database:
        async with database.execute("PRAGMA foreign_keys = ON"):
            pass
        await _initialize_schema(database)
        yield ReaderDatabase(database)


async def _initialize_schema(database: aiosqlite.Connection) -> None:
    # Hold the write lock from the version check through schema creation.
    async with database.execute("BEGIN IMMEDIATE"):
        pass
    [(version,)] = await database.execute_fetchall("PRAGMA user_version")

    if version == 0:
        if await database.execute_fetchall("SELECT 1 FROM main.sqlite_schema LIMIT 1"):
            raise RuntimeError("Cannot initialize a nonempty unversioned Reader database")

        schema = files("agentic_discord_moderation_bot").joinpath("storage", "schema.sql")
        async with database.executescript(schema.read_text(encoding="utf-8")):
            pass
        [(version,)] = await database.execute_fetchall("PRAGMA user_version")
    elif version == 1:
        async with database.executescript("""
            DROP INDEX messages_received_at_idx;
            ALTER TABLE messages DROP COLUMN received_at;
            CREATE INDEX messages_created_at_idx ON messages (created_at);
            PRAGMA user_version = 2;
        """):
            pass
        [(version,)] = await database.execute_fetchall("PRAGMA user_version")

    if version == 2:
        async with database.executescript("""
            ALTER TABLE reader_runs ADD COLUMN graph_outputs_json TEXT;
            PRAGMA user_version = 3;
        """):
            pass
        [(version,)] = await database.execute_fetchall("PRAGMA user_version")

    if version != SCHEMA_VERSION:
        raise RuntimeError(
            f"Unsupported Reader database schema version {version}; expected {SCHEMA_VERSION}"
        )

    async with database.execute("COMMIT"):
        pass
