# DuckDB tables

Use the source table names in the `raw` schema. Store Discord IDs as text and `created_at` as UTC Unix milliseconds.

| Table | Primary key | Other columns |
| --- | --- | --- |
| `messages` | `message_id` | `guild_id`, `channel_id`, `author_id`, `created_at` |
| `reader_runs` | `message_id` | `status`, `stage`, `failure_code`, `verdict`, `moderation_agent_status`, `assessment_result`, `assessment_failure_code` |
| `tool_calls` | `message_id, id` | `tool_name`, `stage`, `status`, `error_code` |
| `discord_actions` | `message_id, id` | `tool_call_id`, `kind`, `status`, `timeout_minutes`, `error_code` |

Extract the two assessment fields from `graph_outputs_json.severity_assessment` using `result` and `failure_code`. Missing assessments stay null. A `clean` assessment leaves the original `flagged` verdict intact.

An action can reference a tool call by `(message_id, tool_call_id)`. Some actions have no tool call.
