import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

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
        ctx.defer.assert_awaited_once_with(ephemeral=True)
        read.assert_not_called()
        ctx.respond.assert_awaited_once_with(
            "Reports are temporarily unavailable. Please try again later.",
            ephemeral=True,
        )

        refresh = asyncio.create_task(bot.load_warehouse(source))
        await asyncio.wait_for(build_started.wait(), timeout=2)
        ctx = SimpleNamespace(defer=AsyncMock(), respond=AsyncMock())
        request = asyncio.create_task(cog._send_report(ctx, "7d", read, render))
        await asyncio.sleep(0)
        ctx.defer.assert_awaited_once_with(ephemeral=True)
        ctx.respond.assert_not_awaited()
        read.assert_not_called()

        finish_build.set()
        await asyncio.gather(refresh, request)
        refreshed_at = bot.warehouse_refreshed_at
        assert refreshed_at is not None
        read.assert_called_once_with(warehouse, "7d", refreshed_at)
        render.assert_called_once_with(read.return_value, "7d", refreshed_at)
        ctx.respond.assert_awaited_once_with(embed=render.return_value, ephemeral=True)

    asyncio.run(run())
