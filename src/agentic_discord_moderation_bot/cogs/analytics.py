import asyncio
import logging
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import discord
from discord.ext import commands

from agentic_discord_moderation_bot.analytics.reports import PERIOD_DAYS
from agentic_discord_moderation_bot.utils.AgentBot import AgentBot

logger = logging.getLogger(__name__)

period_option = discord.option(
    "period", str, description="Reporting period", choices=list(PERIOD_DAYS), default="7d"
)


class Analytics(commands.Cog):
    def __init__(self, bot: AgentBot):
        self.bot = bot

    async def _read_report[T](
        self, read: Callable[[Path, str, datetime], T], period: str
    ) -> tuple[T, datetime] | None:
        async with self.bot.warehouse_lock:
            refreshed_at = self.bot.warehouse_refreshed_at
            if refreshed_at is None:
                return None

            try:
                result = await asyncio.to_thread(
                    read, self.bot.warehouse_db_path, period, refreshed_at
                )
                return result, refreshed_at
            except Exception:
                logger.exception("Could not read warehouse report")
                return None

    async def _send_report[T](
        self,
        ctx: discord.ApplicationContext,
        period: str,
        read: Callable[[Path, str, datetime], T],
        render: Callable[[T, str, datetime], discord.Embed],
    ) -> None:
        await ctx.defer(ephemeral=True)
        report = await self._read_report(read, period)
        if report is None:
            await ctx.respond(
                "Reports are temporarily unavailable. Please try again later.",
                ephemeral=True,
            )
            return

        result, refreshed_at = report
        await ctx.respond(embed=render(result, period, refreshed_at), ephemeral=True)


def setup(bot: AgentBot) -> None:
    bot.add_cog(Analytics(bot))
