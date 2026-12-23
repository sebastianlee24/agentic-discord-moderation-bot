# Feature Specification: Proportional User Timeouts

**Feature Branch**: `main` (current branch)
**Created**: 2026-12-23
**Status**: Draft
**Input**: Add severity-scaled timeouts alongside message deletion and private warnings.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Respond to higher-severity offenses (Priority: P1)

As a server member, I want serious violations to result in message removal, a private warning, and a temporary timeout, so that disruption is limited and the author understands the concern.

**Why this priority**: Proportional responses address serious offenses beyond removing a message.

**Independent Test**: Process representative higher-severity flagged messages and inspect all three outcomes, timeout durations, and reasons.

**Acceptance Scenarios**:

1. **Given** a higher-severity flagged message, **when** all actions succeed, **then** the message is deleted, its author receives a private warning, and that author is timed out for 1, 5, or 10 minutes with a conduct-related reason.
2. **Given** higher-severity offenses of clearly different seriousness, **when** responses are reviewed, **then** the more serious offense receives a timeout at least as long as the less serious offense.
3. **Given** any one action fails, **when** the response is processed, **then** the other actions are attempted and the failure is distinguishable from success.

### User Story 2 - Preserve lower-severity handling (Priority: P2)

As a server member, I want a less serious violation handled with a private warning and message deletion without a timeout, so that the response remains proportionate.

**Why this priority**: Existing behavior must remain appropriate for lower-severity offenses.

**Independent Test**: Process a lower-severity flagged message and a clean message and inspect their outcomes.

**Acceptance Scenarios**:

1. **Given** a lower-severity flagged message, **when** moderation succeeds, **then** the message is deleted and its author receives a private warning, without a timeout.
2. **Given** a clean or invalid verdict, **when** the message is handled, **then** no deletion, warning, or timeout is performed for that verdict.

### Edge Cases

- If the message is already absent, distinguish that outcome from deletion success and failure; still attempt the warning and any selected timeout.
- If private delivery is blocked, expose the failure without posting a public warning; still attempt deletion and any selected timeout.
- If timeout fails, including due to permissions or member eligibility, expose the failure; still attempt deletion and warning.
- If severity assessment fails or is invalid, do not apply a timeout based on an unvalidated assessment; preserve Spec 006's handling of the verdict and other actions.
- If a proposed duration or reason is invalid, do not apply the timeout; expose the failure and still attempt the other actions.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: For each valid flagged verdict, the system MUST retain Spec 006's message deletion and single private warning behavior for the author.
- **FR-002**: The moderation agent MUST use offense severity to select a lower- or higher-severity response; verdict confidence MUST NOT be treated as severity.
- **FR-003**: A lower-severity response MUST NOT timeout the author. A higher-severity response MUST attempt to timeout the author in the server where the message was sent.
- **FR-004**: For a higher-severity response, the agent MUST generate a timeout duration of exactly 1, 5, or 10 minutes and a nonblank reason describing the conduct concern.
- **FR-005**: Timeout duration MUST scale with offense severity: for offenses assessed as clearly more severe, the selected duration MUST be no shorter than for less severe offenses.
- **FR-006**: The system MUST reject a duration outside the allowed set or a blank reason, and expose the rejection without applying the timeout.
- **FR-007**: For a higher-severity response, deletion, warning, and timeout MUST each be attempted independently; failure of one MUST NOT prevent attempts at the others.
- **FR-008**: The outcome MUST distinguish timeout success, timeout failure, and no timeout selected; it MUST retain Spec 006's distinctions for deletion, warning, and severity assessment.
- **FR-009**: A clean or invalid verdict MUST NOT cause deletion, a warning, or a timeout. An invalid or missing severity assessment MUST NOT cause a timeout.
- **FR-010**: Warnings MUST remain private and use the existing warning logic; a failed direct message MUST NOT be replaced with a public warning.

### Key Entities *(include if feature involves data)*

- **Flagged message**: The message, its author, and conduct concern from the verdict.
- **Severity assessment**: The offense's seriousness, distinct from verdict confidence, used to select a response.
- **Timeout decision**: The author's selected duration and conduct-related reason when a timeout is warranted.
- **Moderation outcome**: Separately reported results of severity assessment, deletion, warning, and timeout.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In reviewed successful higher-severity cases, 100% of messages are removed, their authors receive one private warning, and those authors receive a timeout of 1, 5, or 10 minutes with a conduct-related reason.
- **SC-002**: In reviewed successful lower-severity cases, 100% of messages are removed and their authors warned privately, with no timeout.
- **SC-003**: In at least 20 reviewed higher-severity examples, 100% of selected durations are permitted; at least 80% of reviewed pairs with clearly different seriousness receive durations ordered as expected.
- **SC-004**: In reviewed cases where any one action fails, 100% expose the failure and still attempt the other applicable actions.
- **SC-005**: Reviewers find the timeout reason identifies the conduct concern in at least 90% of successfully applied timeouts in reviewed examples.

## Assumptions

- Spec 006 supplies the flagged verdict, severity assessment, deletion, and warning behavior. This feature extends its response policy and supersedes its restriction on using severity for additional punishments.
- The agent judges the severity threshold and duration based on the offense; fixed score boundaries and a detailed offense rubric are not prescribed here.
- The bot needs the server permissions and member eligibility required to apply timeouts. No new persistent storage, escalation history, or punishment types are introduced.
- Existing timeouts and repeat-offense escalation policies are outside this feature's scope.
- Success targets are evaluation goals, not claims about current behavior.
