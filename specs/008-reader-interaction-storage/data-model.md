# Data Model — Reader SQLite v2

Store Discord IDs as decimal `TEXT` throughout and timestamps as UTC Unix milliseconds. Use SQL constraints for keys, allowed statuses, and scores. Scope stored payloads to the feature fields below.

| Table | Row and key | Fields |
| --- | --- | --- |
| `messages` | One observed server message accepted by Reader. Discord `message_id` is the primary key. | `guild_id`, `channel_id`, `author_id`, `created_at`, `current_text`, nullable `edited_at` and `deleted_at`. |
| `reader_runs` | At most one run per message. `message_id` is both primary and foreign key. | Run status, stage, start/end times, sanitized failure code, assessed input text, ordered context JSON, model ID, verdict, moderation reason/confidence/severity, moderation agent status, and triage path/confidence. Stage-specific values are nullable until available. |
| `tool_calls` | One agent tool invocation. Generated integer `id` and a unique start ordinal within the run. | Run `message_id`, provider call ID when present, ordinal, stage, tool name, arguments JSON, start/end times, status, sanitized result JSON or error code. |
| `discord_actions` | One requested or attempted Discord action. Generated integer `id`. | Run `message_id`, optional `tool_call_id` from the same run, kind (delete, timeout, warning DM, public reply), status, start/end times, sanitized error code, timeout minutes/reason when applicable, generated reply text and delivered reply ID when applicable. |

## Relationships and Indexes

- Join actions and tools to the run, and the run to its message for guild, channel, and author attribution. Enforce that a linked tool call belongs to the same run. Use foreign keys for cascading retention deletes. A Discord deletion sets `deleted_at` and keeps linked data available until expiry.
- Index messages by `(guild_id, channel_id, created_at)` for channel history, `(guild_id, author_id)` for escalation lookups, and `created_at` for retention. Index action rows by their run key. The tool ordinal constraint also provides a run-key index.
- Future reports can count observed messages from receipts, assessed and flagged messages from verdicts, and confirmed warnings by joining delivered warning actions to their originating guild and author. Jump links can be formed from the guild, channel, and message IDs.

## State and Retention

- Runs move from `queued` to `running` to `completed`, `failed`, or `interrupted`. Recovery can also mark queued runs interrupted. A null verdict indicates an unassessed message. A valid verdict survives subsequent run failures. A completed run with no reply action indicates silence.
- A generated reply starts as `prepared`. A Discord action in flight is `started`. Final statuses include `succeeded`, `failed`, `already_absent`, `rejected`, `not_attempted`, and `unknown` where relevant. An absent action row means no request was recorded. Only `succeeded` warnings count as confirmed deliveries. Recovery maps prepared replies to `not_attempted` and started actions or tools to `unknown`.
- The ordered context snapshot holds the text actually passed to the graph, with role and source message ID for prior entries, plus bot identity and routing mentions. Keep provenance on Reader's in-memory history entries so snapshots can carry source IDs and creation times. A reply entry carries its delivered ID and points to its originating interaction for expiry.
- At process startup, expire each message and its linked run, tool, and action rows if the message was created at least 90 days earlier. In the same cleanup, redact expired prior-message text from surviving context snapshots by source creation time, preserving entry order and an expiry marker. Records that cross the cutoff during operation remain until the next startup.
- Store only allowlisted tool arguments and workflow-relevant result data. Allocate a tool's ordinal when it starts. Keep requests, outcomes, and failure codes distinct, including tools that complete with an explicit error result. Leave credentials, hidden reasoning, and raw provider envelopes out of stored payloads.
