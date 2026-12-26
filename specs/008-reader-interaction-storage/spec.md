# Feature Specification: Durable Reader Interaction Storage

**Feature Branch** `008-sqlite-db`

**Created** 2026-12-24

**Status** Draft for review

**Input** Roadmap item 4, scoped to durable SQLite storage of messages observed by Reader and the data its graph consumes or produces.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Preserve observed messages (Priority P1)

As the bot operator, I want a durable receipt for each human server message Reader accepts so I can account for messages that receive no reply or never finish processing.

**Independent Test** Send server messages before shutdown, during downtime, and after startup, then inspect the stored receipts.

1. **Given** Reader accepts a human server message, **when** graph execution starts, **then** its receipt is already saved, even if the bot ultimately stays silent.
2. **Given** the bot restarts, **when** it finishes startup, **then** it retains committed records within the retention window and captures new server messages sent after startup. Messages sent during downtime or startup are missed and are outside recovery.

### User Story 2 - Audit decisions and delivery (Priority P2)

As the bot operator, I want to see what the bot decided and what Discord confirmed so I can distinguish completed work from failed or interrupted work.

**Independent Test** Exercise a failed assessment, a clean verdict followed by a reply failure, and a flagged verdict with mixed action results.

1. **Given** moderation fails before a valid verdict, **when** the run ends, **then** the message is observed and unassessed, with a failed or interrupted run. A valid verdict recorded before a later failure still counts as assessed.
2. **Given** Discord confirms a warning DM and refuses a timeout, **when** the run ends, **then** the stored warning is delivered and the timeout is failed.
3. **Given** Reader generates a reply, **when** Discord accepts or rejects the send, **then** the stored reply records its text and the corresponding delivery result.

### User Story 3 - Track edits and deletions (Priority P3)

As the bot operator, I want the stored message to reflect edits and deletions so I can distinguish current conversation text from the text the bot assessed.

**Independent Test** Edit and delete a tracked message after it is out of the Discord client cache, then inspect its stored row and graph inputs.

1. **Given** a tracked server message, **when** a text edit is observed, **then** its stored current text is updated and its previous assessment remains linked to the text used at the time.
2. **Given** one or more tracked messages, **when** a single or bulk deletion is observed, **then** each affected row is marked deleted and retained until it qualifies for startup cleanup.

### Edge Cases

- Empty message text is recorded as received. An edit event that omits text leaves the current text intact.
- Edits and deletions for untracked messages create no records. Both events update storage only.
- If receipt storage fails, Reader reports the storage error to the operator and skips graph execution for that event.
- If the process stops after a Discord action starts and before its result is recorded, the outcome remains unknown after restart. An interrupted run is visible and is never automatically replayed.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Persist a receipt before graph execution for each human-authored server message Reader accepts that was sent after full bot startup. Include the Discord message, guild, channel, and author IDs, Discord creation time, bot receipt time, and message text. Incoming DMs, bot messages, and webhook messages are outside capture scope.
- **FR-002** Use the Discord message ID as the unique identity of a stored message. Reject a repeated insert for a retained ID without starting another graph run. Committed messages, decisions, and outcomes survive a process restart with the same storage intact. Capture resumes with new messages sent after startup.
- **FR-003** Record run status and the stage of any failure or interruption. Record a validated moderation verdict, reason, confidence, and severity when available, even if a later stage fails. An observed message is any saved receipt, an assessed message has a valid verdict, and a flagged message has a flagged verdict. Silence is visible as a completed run with no reply due.
- **FR-004** Link each moderation outcome to its source message. Record the moderation agent status and actual results of deletion (including already absent), warning DM, and timeout, including the timeout duration when requested. Distinguish actions never attempted, rejected before execution, failed, confirmed, or of unknown outcome as applicable. Save each confirmed warning delivery with its delivery time and originating guild and author IDs so it qualifies for future escalation counts.
- **FR-005** Record the generated reply and whether delivery succeeded, failed, or is unknown. Record the resulting Discord reply ID on confirmed delivery.
- **FR-006** Preserve the graph inputs used for a run, including the current message, ordered conversation context, and bot identity and mentions used in routing. Record the model identifier, structured triage result, and a correlated tool trace with tool name, arguments, result or error, and attempt order when available. Preserve partial evidence from failed runs and explicitly identify unavailable results. Limit traces to workflow-relevant data and exclude credentials, hidden reasoning, and raw provider request envelopes.
- **FR-007** Restrict access to the bot and authorized host operators. Keep guild, channel, author, and message attribution on stored interactions and their related records so downstream consumers can enforce access.
- **FR-008** At bot startup, expire messages received at least 90 days earlier and their related data together. Records that cross the cutoff while the bot is running remain until the next startup.
- **FR-009** Update the current text and edit timestamp of a tracked message on an observed text edit. Preserve the text used by the original graph run. Mark tracked messages as deleted on observed single or bulk deletions and retain their rows and linked outcomes through normal expiration.

### Key Entities

- **Observed message** records a Discord server message's provenance, current text, and edit and deletion state.
- **Reader run** links the inputs, assessment, triage, and tool activity to that message.
- **Action or reply outcome** captures an attempted moderation action or reply and its delivery status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A startup and restart test preserves all committed records inside the retention window, captures every eligible fixture message sent after full startup, and creates zero receipts for incoming DMs or messages sent during downtime. Attempting a second insert for a retained Discord message ID leaves one row and triggers zero repeat actions.
- **SC-002** Every planned failure case preserves the correct observed, assessed, and flagged counts, including failure before assessment, failure after assessment, and interruption during delivery.
- **SC-003** For a fixture with delivered and failed warnings across users and guilds, the confirmed-delivery count matches the expected total for each guild and user. Every retained conversation item has an identifiable guild and channel.
- **SC-004** A retention test verifies that records crossing the cutoff stay available until the next startup, when expired receipts and linked data are removed together. Records inside the window remain available.
- **SC-005** A lifecycle test updates current text for each observed text edit, preserves the assessed text, and retains and marks every tracked message affected by an observed deletion, including messages outside the client cache.

## Assumptions

- The 90-day window and host-operator access are proposed defaults for the private server. Future warning counts will cover retained history.
- Scope covers live server messages accepted by Reader, their graph runs, and observed edits and deletions of tracked messages. Slash commands (including Query), attachment downloads, and backfill or reconciliation for missed events are outside scope. Outbound warning DM outcomes remain part of their originating server interaction.
- Escalation, permission-scoped retrieval, and batch DuckDB/dbt reporting are future consumers. Restart recovery covers interaction records. Rehydrating conversational memory is outside scope.

## Current Reader Evidence

Verified on `008-sqlite-db` at `3ed54ee` by source inspection. Reader currently accepts messages in Discord text channels and filters bot authors. Deployment storage remains to be verified during planning.

| Area | Already available | Additional capture needed |
| --- | --- | --- |
| Receipt and context | [Reader](../../src/agentic_discord_moderation_bot/cogs/reader.py) receives the Discord message before invocation. It keeps up to 20 prior human messages or delivered replies per channel. [ReaderContext and ReaderState](../../src/agentic_discord_moderation_bot/utils/state.py) carry the live message and bot user, current text, and recent history. | Persist the receipt, relevant context values, and ordered history used by the run. |
| Model decisions | The [Reader graph](../../src/agentic_discord_moderation_bot/graphs/reader.py) runs without a checkpointer. Moderation uses current text and a policy prompt. Triage uses current text, bot identity, and raw mentions. Question and reply generation can use channel history. Completed results include the parsed verdict, applicable triage, and generated response. | Capture decision and run progress before a downstream exception can prevent the final graph result. Raw structured model responses and per-call metadata are outside the proposed record. |
| Tools and actions | [Help](../../src/agentic_discord_moderation_bot/graphs/help.py) and [moderation](../../src/agentic_discord_moderation_bot/graphs/moderation.py) can return agent and tool messages as `agent_work`. Moderation exposes deletion, DM, timeout, and agent statuses. The [Reader evaluator](../../scripts/eval_reader.py) collects node names, verdict, and tool names through callbacks during evaluation. | Capture partial tool traces and action results as they occur, including direct warnings and fallback deletion. Persist timeout duration independently of whether the agent returns its trace. |
| Reply delivery | Reader awaits the Discord send and adds the reply to history only after it returns successfully. | Capture the returned message ID, delivery failures, and interruptions around the send. |

For planning, Discord's message ID is the proposed primary key. Pycord's `on_message_edit` and `on_message_delete` depend on its message cache. The raw equivalents, `on_raw_message_edit` and `on_raw_message_delete`, work for uncached messages, and `on_raw_bulk_message_delete` covers bulk removals. Raw edit payloads can omit text. [Pycord message events](https://docs.pycord.dev/en/v2.8.1/api/events.html#messages).
