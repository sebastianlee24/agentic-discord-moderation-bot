# Validate reporting after implementation

From the repository root, follow [Spec 011 setup](../011-dbt-analytics/quickstart.md) for uv, the driver and dbt packages.

```powershell
uv run --extra dev python -m pytest -q tests/integration/test_reporting.py tests/integration/test_warehouse.py
```

Use a temporary DuckDB file and simulated interactions. Verify [both stories](spec.md), the period boundary, an empty ranking and an undefined rate. Hold a refresh open and confirm a deferred request waits. Fail the build, expect an unavailable response, then verify recovery after success.

For the live check, use the bot’s configured test server, `DISCORD_TOKEN` and `DEBUG_GUILDS`. Keep the driver and warehouse variables set.

```powershell
uv run python src/agentic_discord_moderation_bot/bot.py
```

After the startup build, invoke the [five commands](contracts/commands.md) as an ordinary member. Compare `7d` and `all`. Check scope, refresh time and that only the requester sees each response.
