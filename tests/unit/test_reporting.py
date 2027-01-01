import asyncio
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from agentic_discord_moderation_bot.analytics import reports
from agentic_discord_moderation_bot.cogs.analytics import Analytics
from agentic_discord_moderation_bot.utils.AgentBot import AgentBot


def test_report_waits_for_successful_refresh(tmp_path, monkeypatch):
    source = tmp_path / "reader.sqlite3"
    warehouse = tmp_path / "custom.duckdb"
    monkeypatch.setenv("WAREHOUSE_DB_PATH", str(warehouse))
    read, render = Mock(), Mock()

    async def run():
        bot = AgentBot(ai=Mock(), reader_db_path=source)
        cog = Analytics(bot)
        build_started = asyncio.Event()
        finish_build = asyncio.Event()

        async def wait_for_build():
            build_started.set()
            await finish_build.wait()
            return 0

        loader = SimpleNamespace(wait=AsyncMock(return_value=0))
        failed_build = SimpleNamespace(wait=AsyncMock(return_value=1))
        retry = SimpleNamespace(wait=wait_for_build)
        launch = AsyncMock(side_effect=[loader, failed_build, loader, retry])
        monkeypatch.setattr(asyncio, "create_subprocess_exec", launch)

        await bot.load_warehouse(source)
        ctx = SimpleNamespace(defer=AsyncMock(), respond=AsyncMock())
        await cog._send_report(ctx, "7d", read, render)
        ctx.defer.assert_awaited_once_with(ephemeral=False)
        read.assert_not_called()
        ctx.respond.assert_awaited_once_with(
            "Reports are temporarily unavailable. Please try again later.",
            ephemeral=False,
        )

        refresh = asyncio.create_task(bot.load_warehouse(source))
        await asyncio.wait_for(build_started.wait(), timeout=2)
        ctx = SimpleNamespace(defer=AsyncMock(), respond=AsyncMock())
        request = asyncio.create_task(cog._send_report(ctx, "7d", read, render))
        await asyncio.sleep(0)
        ctx.defer.assert_awaited_once_with(ephemeral=False)
        ctx.respond.assert_not_awaited()
        read.assert_not_called()

        finish_build.set()
        await asyncio.gather(refresh, request)
        refreshed_at = bot.warehouse_refreshed_at
        assert refreshed_at is not None
        read.assert_called_once_with(warehouse, "7d", refreshed_at)
        render.assert_called_once_with(read.return_value, "7d", refreshed_at)
        ctx.respond.assert_awaited_once_with(embed=render.return_value, ephemeral=False)

    asyncio.run(run())


def _invoke_report(monkeypatch, group, name, guild_id, results, period):
    bot = SimpleNamespace(
        warehouse_lock=asyncio.Lock(),
        warehouse_db_path=Path("mock.duckdb"),
        warehouse_refreshed_at=datetime(2027, 1, 8, 12, tzinfo=UTC),
    )
    cog = Analytics(bot)
    commands = getattr(cog, group).subcommands
    command = next(cmd for cmd in commands if cmd.name == name)
    ctx = SimpleNamespace(
        guild_id=guild_id,
        author=SimpleNamespace(id=987654321098765432),
        defer=AsyncMock(),
        respond=AsyncMock(),
    )
    query = Mock(side_effect=results)
    monkeypatch.setattr(reports, "_query", query)

    asyncio.run(command.callback(cog, ctx, period=period))
    ctx.respond.assert_awaited_once()
    reply = ctx.respond.await_args
    if group == "stats" and guild_id is None:
        assert reply.kwargs["ephemeral"] is True
        query.assert_not_called()
        return reply.args[0]

    ctx.defer.assert_awaited_once_with(ephemeral=False)
    assert reply.kwargs["ephemeral"] is False
    assert query.call_count == len(results)
    params = {
        "start_at": None if period == "all" else datetime(2027, 1, 1, 12),
        "end_at": datetime(2027, 1, 8, 12),
    }
    if group == "stats":
        params["guild_id"] = str(guild_id)
    for call in query.call_args_list:
        assert call.args[2] == params

    embed = reply.kwargs["embed"]
    scope = "This server" if group == "stats" else "All servers"
    window = "All time" if period == "all" else "Last 7d"
    footer = f"{scope} · {window} · Refreshed 2027-01-08 12:00 UTC"
    assert embed.footer.text == footer
    if group == "analytics":
        content = str(embed.to_dict())
        assert str(guild_id) not in content
        assert str(ctx.author.id) not in content
    return embed


def _invoke_stats(monkeypatch, name, guild_id, *results, period="7d"):
    return _invoke_report(monkeypatch, "stats", name, guild_id, results, period)


@pytest.mark.parametrize("guild_id,messages,authors", [(10, 1, 1), (20, 8, 3)])
def test_stats_activity(monkeypatch, guild_id, messages, authors):
    embed = _invoke_stats(monkeypatch, "activity", guild_id, [(messages, authors, 9)])
    fields = {field.name: field.value for field in embed.fields}
    assert fields["Messages"] == str(messages)
    assert fields["Active authors"] == str(authors)
    assert fields["Peak hour"] == "09:00 UTC"


def test_stats_moderation(monkeypatch):
    # One message, one confirmed offense, one moderated message, 100% enforcement.
    actions = [("delete", None, 1), ("warning_dm", None, 1), ("timeout", 5, 1)]
    embed = _invoke_stats(monkeypatch, "moderation", 10, [(1, 1, 1, 1.0)], actions)
    fields = {field.name: field.value for field in embed.fields}
    assert fields["Confirmed offenses"] == fields["Moderated messages"] == "1"
    assert fields["Enforcement rate"] == "100%"
    for action in ("Deletions", "Warning DMs", "Timeouts (5 min)"):
        assert fields[action] == "1"


def test_stats_authors(monkeypatch):
    embed = _invoke_stats(monkeypatch, "authors", 10, [("123", 1, 1)], period="all")
    assert embed.description.count("<@123>") == 1
    assert "1 offense" in embed.description
    assert "1 moderated message" in embed.description


def test_stats_empty_ranking(monkeypatch):
    embed = _invoke_stats(monkeypatch, "authors", 20, [])
    assert embed.description == "No confirmed offenses"


@pytest.mark.parametrize("name", ["activity", "moderation", "authors"])
def test_stats_outside_guild(monkeypatch, name):
    prompt = _invoke_stats(monkeypatch, name, None)
    assert "server" in prompt.lower()


def _invoke_analytics(monkeypatch, name, *results, period="7d"):
    embed = _invoke_report(
        monkeypatch, "analytics", name, 123456789012345678, results, period
    )
    return {field.name: field.value for field in embed.fields}


def test_analytics_health(monkeypatch):
    # One of two observed messages has both a failed tool and a failed action.
    totals = [(2, 2, 1)]
    layers = [("action", 1), ("tool", 1)]
    codes = [("Forbidden", 1), ("failed", 1)]
    fields = _invoke_analytics(monkeypatch, "health", totals, layers, codes)
    assert fields["Observed messages"] == "2"
    assert fields["Failure events"] == "2"
    assert fields["Affected messages"] == "1"
    assert "Action" in fields["Failures by layer"]
    assert "Tool" in fields["Failures by layer"]
    assert "Forbidden" in fields["Top error codes"]
    assert "failed" in fields["Top error codes"]


@pytest.mark.parametrize(
    "flags,cleared,confirmed,rate,expected",
    [(2, 1, 1, 0.5, "50%"), (1, 0, 0, None, "N/A")],
)
def test_analytics_moderation(monkeypatch, flags, cleared, confirmed, rate, expected):
    summary = [(2, flags, cleared, confirmed, rate)]
    fields = _invoke_analytics(monkeypatch, "moderation", summary, period="all")
    assert fields["Preliminary flags"] == str(flags)
    assert fields["Cleared"] == str(cleared)
    assert fields["Confirmed"] == str(confirmed)
    assert fields["Override rate"] == expected
