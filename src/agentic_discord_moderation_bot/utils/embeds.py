from datetime import UTC, datetime
from typing import Literal

import discord

NO_ACTIVITY = "No activity"
NO_CONFIRMED_OFFENSES = "No confirmed offenses"


def _report_embed(
    title: str,
    period: str,
    refreshed_at: datetime,
    *,
    scope: Literal["This server", "All servers"],
    description: str | None = None,
) -> discord.Embed:
    window = "All time" if period == "all" else f"Last {period}"
    refreshed = refreshed_at.astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")
    embed = discord.Embed(title=title, description=description)
    embed.set_footer(text=f"{scope} · {window} · Refreshed {refreshed}")
    return embed


def _format_rate(rate: float | None) -> str:
    if rate is None:
        return "N/A"
    return f"{rate * 100:.1f}".removesuffix(".0") + "%"
