import asyncio
import logging
import os
import sys
from contextlib import AsyncExitStack
from datetime import UTC, datetime
from pathlib import Path
from time import time_ns

import discord
from discord.ext import tasks

from agentic_discord_moderation_bot.storage.database import ReaderDatabase, open_database
from agentic_discord_moderation_bot.storage.recovery import recover_interrupted_work
from agentic_discord_moderation_bot.storage.retention import expire_old_messages
from agentic_discord_moderation_bot.utils.aiservices import AIService

logger = logging.getLogger(__name__)


class AgentBot(discord.Bot):
    reader_database: ReaderDatabase

    def __init__(
        self,
        cogs: list[str] | None = None,
        ai: AIService | None = None,
        *args,
        reader_db_path: Path,
        **kwargs,
    ):
        self.init_cogs = cogs or []
        self.ai = ai or AIService()
        self._reader_db_path = reader_db_path
        self.warehouse_db_path = Path(
            os.getenv("WAREHOUSE_DB_PATH") or "data/warehouse.duckdb"
        ).resolve()
        self.warehouse_lock = asyncio.Lock()
        self.warehouse_refreshed_at: datetime | None = None
        super().__init__(*args, **kwargs)

        for cog in self.init_cogs:
            try:
                self.load_extension(cog)
                print(f"Loaded cog: {cog}")
            except Exception as e:
                print(f"Failed to load cog {cog}: {e}")

    async def start(self, token: str, *, reconnect: bool = True) -> None:
        async with AsyncExitStack() as stack:
            try:
                path = self._reader_db_path.expanduser().resolve()
                database = await stack.enter_async_context(open_database(path))
                await recover_interrupted_work(database)
                await expire_old_messages(database, now_ms=time_ns() // 1_000_000)
            except Exception:
                logger.exception("Could not initialize Reader database at %s", self._reader_db_path)
                raise

            self.reader_database = database
            try:
                self.load_warehouse.start(path)
                await super().start(token, reconnect=reconnect)
            finally:
                self.load_warehouse.cancel()
                del self.reader_database

    @tasks.loop(hours=6)
    async def load_warehouse(self, reader_db_path: Path) -> None:
        # A subprocess keeps synchronous DuckDB work off Pycord's event loop
        # and isolates DuckDB's SQLite library from the one used by aiosqlite.
        env = {
            **os.environ,
            "READER_DB_PATH": str(reader_db_path),
            "WAREHOUSE_DB_PATH": str(self.warehouse_db_path),
        }
        loader = (sys.executable, "-m", "agentic_discord_moderation_bot.storage.warehouse")
        build = ("uv", "run", "dbt", "build", "--project-dir", "analytics", "--profiles-dir", "analytics")

        # Keep reports unavailable until both the load and dbt checks succeed.
        async with self.warehouse_lock:
            self.warehouse_refreshed_at = None
            for step, command in (("Warehouse load", loader), ("dbt build", build)):
                try:
                    process = await asyncio.create_subprocess_exec(*command, env=env)
                    exit_code = await process.wait()
                except OSError:
                    logger.exception("Could not run %s", step)
                    return
                if exit_code:
                    logger.error("%s exited with code %s", step, exit_code)
                    return

            self.warehouse_refreshed_at = datetime.now(UTC)

    async def on_ready(self):
        print(f"{self.user} has connected to Discord!")
