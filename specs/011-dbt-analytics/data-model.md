# Analytics facts

All three tables in `analytics` carry `message_id`, `guild_id`, `channel_id`, `author_id` and `message_created_at` (UTC). Use message time for activity. The [raw tables](../010-sqlite-duckdb-loader/data-model.md) have no failure timestamps.

| Table | One row per | Other fields |
| --- | --- | --- |
| `fct_messages` | Message | Run status and stage, verdict, assessment result, moderation agent status, counts of total and successful tool calls, successful moderation actions and public replies |
| `fct_actions` | `(message_id, id)` | Optional tool call ID, kind, status, timeout minutes, error code |
| `fct_failures` | `(message_id, layer, source_id)` | Status, available stage, tool name or action kind, error code |

## Counting rules

- Keep every message. Left join its run and per-message counts. Missing counts mean zero. Missing verdicts stay unknown.
- Count `confirmed` assessments as offenses. Divide cleared flags by flags assessed `clean` or `confirmed` for the override rate. An empty denominator gives no rate.
- A moderated message has at least one `succeeded` delete, warning DM or timeout. Keep all action outcomes. Match tools on both message and tool call ID.
- Record failed or interrupted runs, failed assessments, failed or timed-out moderation agents, failed tools and failed or rejected actions. Use the call or action ID as `source_id`. Leave it null for layers with one outcome per message.
- Count failure rows by layer and distinct messages for overall impact. One failed tool and its failed action affect one message.
