import asyncio
import logging
from collections.abc import Callable
from datetime import datetime
from functools import partial
from pathlib import Path

import discord
from discord.ext import commands

from agentic_discord_moderation_bot.analytics import reports
from agentic_discord_moderation_bot.utils import embeds
from agentic_discord_moderation_bot.utils.AgentBot import AgentBot

logger = logging.getLogger(__name__)

period_option = discord.option(
    "period",
    str,
    description="Reporting period",
    choices=list(reports.PERIOD_DAYS),
    default="7d",
)


class Analytics(commands.Cog):
    stats = discord.SlashCommandGroup(
        "stats", "View activity and moderation in this server"
    )
    analytics = discord.SlashCommandGroup(
        "analytics", "View bot performance across all servers"
    )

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
        await ctx.defer(ephemeral=False)
        report = await self._read_report(read, period)
        if report is None:
            await ctx.respond(
                "Reports are temporarily unavailable. Please try again later.",
                ephemeral=False,
            )
            return

        result, refreshed_at = report
        await ctx.respond(embed=render(result, period, refreshed_at), ephemeral=False)

    async def _send_stats[T](
        self,
        ctx: discord.ApplicationContext,
        period: str,
        read: Callable[..., T],
        render: Callable[[T, str, datetime], discord.Embed],
    ) -> None:
        if ctx.guild_id is None:
            await ctx.respond("Run this command in a server.", ephemeral=True)
            return

        await self._send_report(
            ctx, period, partial(read, guild_id=ctx.guild_id), render
        )

    @stats.command(description="Show message volume, active authors and peak hour")
    @period_option
    async def activity(self, ctx: discord.ApplicationContext, period: str):
        await self._send_stats(ctx, period, reports.activity, embeds.activity)

    @stats.command(
        description="Show confirmed offenses and successful moderation actions"
    )
    @period_option
    async def moderation(self, ctx: discord.ApplicationContext, period: str):
        await self._send_stats(ctx, period, reports.moderation, embeds.moderation)

    @stats.command(description="Show the top 10 authors by confirmed offenses")
    @period_option
    async def authors(self, ctx: discord.ApplicationContext, period: str):
        await self._send_stats(ctx, period, reports.authors, embeds.authors)

    @analytics.command(description="Show processing failures and affected messages")
    @period_option
    async def health(self, ctx: discord.ApplicationContext, period: str):
        await self._send_report(ctx, period, reports.health, embeds.health)

    @analytics.command(
        name="moderation",
        description="Show flag outcomes and the moderation override rate",
    )
    @period_option
    async def bot_moderation(self, ctx: discord.ApplicationContext, period: str):
        await self._send_report(
            ctx, period, reports.bot_moderation, embeds.bot_moderation
        )


def setup(bot: AgentBot) -> None:
    bot.add_cog(Analytics(bot))
