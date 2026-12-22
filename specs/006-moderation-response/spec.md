# Feature Specification: Moderation Response

**Feature Branch**: `006-moderation-response`
**Created**: 2026-12-19
**Status**: Draft
**Input**: Privately warn users, rate offense severity from 0 to 1, and delete offensive messages.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Remove violations and warn privately (Priority: P1)

As a server member, I want offensive messages removed and warnings delivered privately so that public chat is less disruptive.

**Why this priority**: It directly reduces exposure to violations and public moderation messages.

**Independent Test**: Process a flagged message and observe its removal and the warning's audience.

**Acceptance Scenarios**:

1. **Given** a flagged message and permission to delete it, **when** moderation completes successfully, **then** the message is removed and its author receives a brief private warning explaining the concern.
2. **Given** a clean message, **when** it is handled, **then** this feature neither deletes it nor sends a moderation warning.
3. **Given** a flagged message, **when** its warning is delivered, **then** no public moderation warning is posted.

### User Story 2 - Rate severity (Priority: P2)

As a moderator, I want each offense rated for severity so that future punishments can be proportional.

**Why this priority**: Severity supports future decisions, but does not change the immediate response in this feature.

**Independent Test**: Assess representative flagged messages and review their severity scores against examples of differing seriousness.

**Acceptance Scenarios**:

1. **Given** a flagged message, **when** severity is assessed, **then** it receives a numeric score from 0 to 1 inclusive, where higher means more severe.
2. **Given** representative offenses of clearly different seriousness, **when** their scores are reviewed, **then** the more serious offense receives a higher score.

### Edge Cases

- If deletion fails or the message is already gone, distinguish the actual outcome; do not claim the bot deleted it. Attempt the private warning independently.
- If the warning cannot be delivered, expose the failure without posting a public replacement; deletion still proceeds independently.
- If severity assessment fails or yields an invalid score, expose that failure without inventing a score; deletion and warning still proceed for a valid flagged verdict.
- If the verdict fails or is invalid, do not infer a violation or delete the message.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: For each valid flagged verdict, the system MUST attempt to delete the associated message and send its author one brief private warning identifying the conduct concern.
- **FR-002**: The warning MUST be visible only to the author; the bot MUST NOT post a public moderation warning.
- **FR-003**: Private warning delivery MUST use a direct message to the author.
- **FR-004**: For each flagged message, the system MUST assess severity as a numeric value between 0 and 1 inclusive, with higher values indicating greater seriousness. Severity MUST be distinct from verdict confidence.
- **FR-005**: The severity score MUST be associated with the current flagged message and available to the calling workflow; it MUST NOT select additional punishments in this feature.
- **FR-006**: Clean messages MUST NOT be deleted, warned, or assigned an offense severity by this feature.
- **FR-007**: The system MUST distinguish successful deletion, an already absent message, and deletion failure; it MUST distinguish warning delivery and severity assessment failures from success.
- **FR-008**: A failure in any one of deletion, warning delivery, or severity assessment MUST NOT prevent attempts at the other two for a valid flagged verdict.

### Key Entities *(include if feature involves data)*

- **Flagged message**: The current message, author, and conduct concern from the existing verdict.
- **Severity score**: A rating of the offense's seriousness, separate from confidence in the verdict.
- **Moderation outcome**: The results of deletion, warning delivery, and severity assessment for the message.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In reviewed successful cases, 100% of flagged messages are removed and receive one private warning, with no public moderation warning.
- **SC-002**: In reviewed clean-message cases, 100% remain undeleted and receive no moderation warning or severity score.
- **SC-003**: In at least 20 reviewed flagged examples, 100% of successful severity assessments produce scores in the stated range; at least 80% of reviewed pairs with clearly different severity are ordered as expected.
- **SC-004**: In reviewed failure cases for each operation, 100% expose the relevant failure and still attempt the other operations.
- **SC-005**: Reviewers find the warning identifies the conduct concern in at least 90% of successfully delivered warnings in the reviewed examples.

## Assumptions

- Spec 001 defines the verdict; spec 004 hands flagged messages to this separate response capability. The existing confidence score is not a severity score.
- This feature applies to human-authored text messages in the target server. The bot needs permission to delete messages and a functioning private delivery channel.
- The score is used for future proportional punishments; choosing or applying those punishments is outside this feature.
- Prioritize response speed, then model cost, while retaining the verdict and severity evaluation targets below. A direct message can persist and may be blocked; do not substitute a public warning on delivery failure.
- Message content and scores are processed for moderation; no new persistent storage is required. Any later retention and access policy belongs to a separate data specification.
- Success targets are goals for evaluation, not claims about current behavior.
