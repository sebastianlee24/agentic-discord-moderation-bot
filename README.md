# Agentic Discord Moderation and Analytics Bot

This Discord bot uses LangGraph to review messages in context, act on violations of Discord's Community Guidelines, and answer questions. A Python ELT pipeline loads events from SQLite into DuckDB, where **9 dbt models** power **5 Discord reports** on server activity, moderation, and AI failures.

**One message can trigger three actions.** When the bot deletes a message, warns the author, and issues a timeout, the report still counts just one moderated message.

![Simulated warning DM and server moderation report showing one moderated message, one deletion, one warning, and one five-minute timeout](docs/moderation-preview.png)

*Simulated example using [evaluation case `h20`](evals/results/moderation_006_baseline.json) and the [reporting test fixture](tests/unit/test_reporting.py).*

## Analytics pipeline

Every six hours, a [Python loader](src/agentic_discord_moderation_bot/storage/warehouse.py) reads four SQLite tables and upserts them into DuckDB in one transaction. The [scheduler](src/agentic_discord_moderation_bot/utils/AgentBot.py) runs the loader and dbt in separate processes to keep the bot responsive. Reports become available only after both steps succeed.

```mermaid
flowchart LR
    bot[Discord bot] --> sqlite[(SQLite)]
    sqlite -->|Every 6 hours| raw[(DuckDB raw)]
    raw -->|dbt build| facts[3 fact tables]
    facts --> reports[5 Discord reports]
```

### dbt lineage

The [SQL models](analytics/models) include four staging views, two intermediate views, and three fact tables. The build runs **42 dbt tests**, including a [reconciliation check](analytics/tests/reconcile_moderation.sql) that verifies every raw message and action appears exactly once in its fact table.

```mermaid
flowchart LR
    M[raw.messages] --> SM[stg_messages]
    R[raw.reader_runs] --> SR[stg_reader_runs]
    T[raw.tool_calls] --> ST[stg_tool_calls]
    A[raw.discord_actions] --> SA[stg_discord_actions]
    SA --> AM[int_actions_by_message]
    SR --> FE[int_failure_events]
    ST --> FE
    SA --> FE
    SM --> FM[fct_messages]
    SR --> FM
    ST --> FM
    AM --> FM
    SM --> FA[fct_actions]
    SA --> FA
    SM --> FF[fct_failures]
    FE --> FF
```

[`fct_messages`](analytics/models/marts/fct_messages.sql) aggregates tool calls and actions separately before joining them to messages. This prevents double counting while [`fct_actions`](analytics/models/marts/fct_actions.sql) and [`fct_failures`](analytics/models/marts/fct_failures.sql) preserve individual outcomes.

### Discord reports

| Command | Scope | What it shows |
| --- | --- | --- |
| `/stats activity` | Current server | Message volume, active authors, and peak hour |
| `/stats moderation` | Current server | Confirmed offenses, moderated messages, and successful actions |
| `/stats authors` | Current server | Top 10 authors by confirmed offenses |
| `/analytics moderation` | All servers | Preliminary flags, confirmed offenses, and how often context clears a flag |
| `/analytics health` | All servers | Failure events, affected messages, and error codes |

All five [reports](src/agentic_discord_moderation_bot/analytics/reports.py) are public. Choose `7d` (default), `30d`, `90d`, or `all`. Each window ends at the last successful refresh.

## How the bot decides when to act

The [LangGraph workflow](src/agentic_discord_moderation_bot/graphs/reader.py) separates initial detection from enforcement. A [severity agent](src/agentic_discord_moderation_bot/utils/severity_agent.py) reviews flagged messages against recent conversation history, so it can distinguish a direct insult from someone quoting it to report harassment.

```mermaid
flowchart TD
    check[Moderation check] -->|Flagged| review[Assess severity in context]
    check -->|Clean| help[Help triage]
    review -->|Cleared| help
    review -->|Confirmed| enforce[Enforcement]
    review -->|Failed| stop[Stop]
    help -->|Question| search[Question agent] --> reply[Reply]
    help -->|Moderation request| reply
    help -->|No response needed| stop
```

Only confirmed offenses reach [enforcement](src/agentic_discord_moderation_bot/utils/moderation_agent.py). A LangChain agent uses [custom tools](src/agentic_discord_moderation_bot/utils/moderation_tools.py) to delete the message and optionally time out the author for 1, 5, or 10 minutes. The bot sends the warning DM independently, so a failed deletion doesn't prevent a warning.

## LLM evaluation

The [evaluation harness](scripts/eval_moderation_006.py) runs [synthetic cases](evals/moderation_006.json) against the model and simulates Discord actions. It injects deletion, warning, and timeout failures to check whether the bot still attempts the other actions.

In one [saved baseline run](evals/results/moderation_006_baseline.json), the model classified **35 of 36** synthetic messages correctly and ranked **20 of 21** severity pairs correctly. Timeout decisions were less consistent, matching expectations in **28 of 36** cases. All **3** simulated failure checks passed.

## Setup

Use Python 3.12 and [uv](https://github.com/astral-sh/uv). From the repository root, install the dependencies and the matching DuckDB driver for dbt.

```powershell
uv sync --locked
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
$env:ADBC_DRIVER_PATH = Join-Path (Resolve-Path .venv) 'etc/adbc/drivers'
$env:WAREHOUSE_DB_PATH = Join-Path $PWD 'data/warehouse.duckdb'
uvx dbc install "duckdb=2.0.1"
uv run dbt deps --project-dir analytics --profiles-dir analytics
```

In `.env`, fill in `DISCORD_TOKEN`, `OPENAI_API_KEY`, `TAVILY_API_KEY`, and the absolute `ADBC_DRIVER_PATH` from above. See the [example configuration](.env.example) for database paths. Enable the bot's privileged gateway intents and grant it permission to view channels, send messages, embed links, manage messages, and moderate members.

```powershell
uv run python src/agentic_discord_moderation_bot/bot.py
```
