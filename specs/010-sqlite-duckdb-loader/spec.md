# Feature Specification: SQLite to DuckDB Loader

**Feature Branch**: `010-sqlite-duckdb-loader`

**Created**: 2026-12-28

**Status**: Draft

**Input**: Preserve Reader history for server analytics.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Analyze bot activity (Priority: P1)

As a bot operator, I want to study traffic, moderation and failures beyond SQLite’s 90-day window.

**Independent Test**: Load one message with a run, two tool calls and three actions.

**Acceptance Scenarios**

1. A manual load copies all seven records once.
2. The run finishes and another message arrives. The next scheduled load updates the run and adds the message.
3. When assessment clears a flag, the loaded run retains both the `flagged` verdict and the `clean` assessment.

### Edge Cases

After source cleanup, previously loaded records remain available.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Load the fields below from SQLite into DuckDB on demand and every six hours via Pycord while the bot runs.
- **FR-002** Add new records and update existing ones without duplicates.
- **FR-003** Keep loaded records indefinitely.

### Key Entities

Keep record IDs and links across all four tables. Use `message_id` to trace each record to its guild, channel and message time.

| Analytics purpose | Audience | Fields needed |
| --- | --- | --- |
| Message volume and peak hours | Guild admin | Message `guild_id`, `channel_id`, `created_at` |
| Confirmed offense volume and peak hours | Guild admin | Same message fields plus `severity_assessment.result` of `confirmed` |
| Moderation by author | Guild admin | Message `author_id`, assessment result, action kind and status |
| Punishment distribution | Guild admin | Action kind, status and timeout minutes |
| Initial flag and override rates | Developer | `reader_runs.verdict` of `flagged` identifies a flag. A subsequent `clean` assessment identifies an override. |
| Processing failures | Developer | Run status, stage and failure code, moderation agent status, assessment result and failure code, action kind, status and error code |
| Tool failures | Developer | Tool name, stage, status and error code |
| Aggregate guild metrics across servers | Developer | Reuse the guild admin fields above |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** After cleanup, the operator can trace one message to all six related records.
- **SC-002** An unchanged reload adds zero rows.

## Assumptions

Only the bot and authorized host operators have warehouse access. Later specs cover metric calculations and reports.
