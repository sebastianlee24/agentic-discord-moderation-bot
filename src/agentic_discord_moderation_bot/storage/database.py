from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from importlib.resources import files
from pathlib import Path

import aiosqlite

SCHEMA_VERSION = 1


@asynccontextmanager
async def open_database(path: Path) -> AsyncGenerator[aiosqlite.Connection, None]:
    """Open the Reader database and close it when the caller exits."""
    path.parent.mkdir(parents=True, exist_ok=True)

    # Use explicit SQL transactions so executescript keeps the startup transaction open.
    async with aiosqlite.connect(path, autocommit=True) as database:
        async with database.execute("PRAGMA foreign_keys = ON"):
            pass
        await _initialize_schema(database)
        yield database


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

    if version != SCHEMA_VERSION:
        raise RuntimeError(
            f"Unsupported Reader database schema version {version}; expected {SCHEMA_VERSION}"
        )

    async with database.execute("COMMIT"):
        pass
