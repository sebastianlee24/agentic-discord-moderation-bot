# Feature Specification: Moderation Analytics

**Feature Branch**: `011-dbt-analytics`

**Created**: 2026-12-30

**Status**: Draft

**Input**: Turn retained Reader history into reusable facts for server moderators and bot developers.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Review server moderation (Priority: P1)

As a server moderator, I want to see when my server is busiest, which authors have confirmed offenses and how often each punishment succeeds.

**Independent Test**: Use two servers. In the first, one confirmed message triggers a deletion, a warning and a five-minute timeout. All three succeed.

**Acceptance Scenarios**

1. Filtering by server and hour counts that message once and excludes the other server.
2. The author has one confirmed offense and one moderated message. The punishment breakdown shows three successful actions and the timeout duration.

### User Story 2 - Evaluate bot behavior (Priority: P1)

As a bot developer, I want to compare flag overrides and processing outcomes across servers and trace failures to the step that failed.

**Independent Test**: Across two servers, one flag is cleared and one confirmed. The confirmed message’s run completes despite a failed timeout tool and its failed Discord action.

**Acceptance Scenarios**

1. The combined override rate is 50%. Only the confirmed flag counts as an offense.
2. The completed run, failed tool and failed action remain distinguishable. Two failure records trace to one affected message.

### Edge Cases

Missing and failed assessments count as neither overrides nor confirmations. A successful public reply does not count as moderation.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Keep one record per observed message, Discord action and recorded failure in separate datasets. Link each to its server, author and message time.
- **FR-002** Preserve initial verdicts, assessment results, run and tool outcomes, action details and available failure codes.
- **FR-003** Refresh after each successful scheduled load and on demand. Reflect late changes and flag failed checks.

### Key Entities

A message can have several actions and failures. A confirmed offense and a successful moderation action are independent outcomes.

## Success Criteria *(mandatory)*

- **SC-001** Both stories produce the stated counts before and after an unchanged rebuild.
- **SC-002** When a pending run completes, the next refresh updates its outcome without adding a message.

## Assumptions

[Spec 010](../010-sqlite-duckdb-loader/spec.md) supplies the history. Only the bot and authorized host operators access it directly. Discord commands and precomputed reports are out of scope.
