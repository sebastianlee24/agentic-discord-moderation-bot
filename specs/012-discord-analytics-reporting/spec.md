# Feature Specification: Discord Analytics Reporting

`012-discord-analytics-reporting` · 2027-01-01 · Draft

## User Scenarios & Testing

### User Story 1 - Review my server (P1)

As a member, I want to see when my server is busiest, which authors have confirmed offenses and what actions the bot took.

**Independent test** — Give two servers activity in the same hour. In mine, one confirmed message triggers a successful deletion, warning and five-minute timeout.

1. My activity report counts one message and one author. The other server contributes nothing.
2. Moderation shows one offense, one moderated message and three actions. The author appears once with one offense.

### User Story 2 - Review bot performance (P1)

As a user, I want to see how often the bot clears flags and where processing fails across servers.

**Independent test** — One server has a cleared flag. Another has a confirmed flag and a completed run with a failed tool and failed action.

1. The combined override rate is 50%.
2. Health shows two failures affecting one message, without identifying either server or author.

## Requirements

- **FR-001** Anyone can use all five [commands](contracts/commands.md) without role or owner checks. Everyone who can read the channel can see the report, including author rankings.
- **FR-002** Scope `/stats` to the invoking guild. Return only combined, anonymous totals for `/analytics`.
- **FR-003** Show the selected period, scope and last successful refresh on each report. Follow [Spec 011 counting rules](../011-dbt-analytics/data-model.md).
- **FR-004** Wait for an active refresh. If no validated build is available, explain that reports are temporarily unavailable.

## Success Criteria

- **SC-001** An ordinary member gets both stories’ exact results. Changing the period excludes out-of-window messages and their related events.
- **SC-002** A failed refresh exposes no partial results. Reports resume after the next successful refresh.

## Assumptions

Read-only reporting uses existing retained history. Interactive dashboards, automatic posts and AI summaries are out of scope.
