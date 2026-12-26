import logging
from contextlib import AsyncExitStack
from pathlib import Path

import discord

from agentic_discord_moderation_bot.storage.database import ReaderDatabase, open_database
from agentic_discord_moderation_bot.utils.aiservices import AIService

logger = logging.getLogger(__name__)


class AgentBot(discord.Bot):
    def __init__(
        self,
        cogs: list[str] | None = None,
        ai: AIService | None = None,
        *args,
        reader_db_path: Path | None = None,
        **kwargs,
    ):
        self.init_cogs = cogs or []
        self.ai = ai or AIService()
        self._reader_db_path = reader_db_path
        self.reader_database: ReaderDatabase | None = None
        super().__init__(*args, **kwargs)

        for cog in self.init_cogs:
            try:
                self.load_extension(cog)
                print(f"Loaded cog: {cog}")
            except Exception as e:
                print(f"Failed to load cog {cog}: {e}")

    async def start(self, token: str, *, reconnect: bool = True) -> None:
        async with AsyncExitStack() as stack:
            if self._reader_db_path is not None:
                try:
                    path = self._reader_db_path.expanduser().resolve()
                    self.reader_database = await stack.enter_async_context(open_database(path))
                except Exception:
                    logger.exception("Could not initialize Reader database at %s", self._reader_db_path)
                    raise

            try:
                await super().start(token, reconnect=reconnect)
            finally:
                self.reader_database = None

    async def on_ready(self):
        print(f"{self.user} has connected to Discord!")
