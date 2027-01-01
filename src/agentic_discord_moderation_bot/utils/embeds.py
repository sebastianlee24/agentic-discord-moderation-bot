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


def activity(
    result: tuple[int, int, int | None], period: str, refreshed_at: datetime
) -> discord.Embed:
    messages, authors, peak_hour = result
    embed = _report_embed("Server activity", period, refreshed_at, scope="This server")
    if not messages:
        embed.description = NO_ACTIVITY
        return embed

    embed.add_field(name="Messages", value=str(messages))
    embed.add_field(name="Active authors", value=str(authors))
    embed.add_field(name="Peak hour", value=f"{peak_hour:02d}:00 UTC")
    return embed


def moderation(
    result: tuple[
        tuple[int, int, int, float | None], list[tuple[str, int | None, int]]
    ],
    period: str,
    refreshed_at: datetime,
) -> discord.Embed:
    summary, actions = result
    messages, offenses, moderated, rate = summary
    embed = _report_embed(
        "Server moderation", period, refreshed_at, scope="This server"
    )
    if not messages:
        embed.description = NO_ACTIVITY

    embed.add_field(name="Confirmed offenses", value=str(offenses))
    embed.add_field(name="Moderated messages", value=str(moderated))
    embed.add_field(name="Enforcement rate", value=_format_rate(rate))
    embed.add_field(
        name="Successful actions",
        value=str(sum(count for _, _, count in actions)),
        inline=False,
    )
    labels = {"delete": "Deletions", "warning_dm": "Warning DMs"}
    for kind, minutes, count in actions:
        label = f"Timeouts ({minutes} min)" if kind == "timeout" else labels[kind]
        embed.add_field(name=label, value=str(count))
    return embed


def authors(
    result: list[tuple[str, int, int]], period: str, refreshed_at: datetime
) -> discord.Embed:
    lines = []
    for rank, (author_id, offenses, moderated) in enumerate(result, start=1):
        lines.append(
            f"**{rank}.** <@{author_id}> · "
            f"{offenses} offense{'s' if offenses != 1 else ''} · "
            f"{moderated} moderated message{'s' if moderated != 1 else ''}"
        )
    return _report_embed(
        "Authors by confirmed offenses",
        period,
        refreshed_at,
        scope="This server",
        description="\n".join(lines) or NO_CONFIRMED_OFFENSES,
    )
