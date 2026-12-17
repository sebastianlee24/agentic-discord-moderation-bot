# Feature Specification: Message Moderation Verdicts

**Feature Branch**: `001-message-moderation-verdicts`
**Created**: 2026-12-16
**Status**: Approved (revised 2026-12-17)
**Input**: User description: "Retroactively specify the central graph's message moderation verdict: decide whether a message breaks server or Discord conduct rules; return clean or flagged with a reason and confidence. Ordinary information requests should remain eligible for later handling."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Identify rule-breaking messages (Priority: P1)

As a server moderator, I want each incoming message assessed for conduct violations so that the rest of the bot can react to a clear verdict.

**Why this priority**: A verdict is the prerequisite for any later moderation response.

**Independent Test**: Submit representative violating and non-violating messages and inspect each returned verdict, conditional reason, and confidence.

**Acceptance Scenarios**:

1. **Given** a message that clearly violates an applicable conduct rule, **when** it is assessed, **then** the result is `flagged` and gives a reason tied to that message.
2. **Given** an ordinary message that violates no applicable conduct rule, **when** it is assessed, **then** the result is `clean`; its reason may be null.
3. **Given** a message asking for general information without violating a conduct rule, **when** it is assessed, **then** the result is `clean` so it remains eligible for later question routing.

---

### User Story 2 - Keep verdicts specific to each message (Priority: P2)

As a server member, I want my message judged on its own content so that an earlier violation does not cause an innocent message to be flagged.

**Why this priority**: Incorrect carryover directly harms trust in moderation.

**Independent Test**: Assess a violating message followed by an unrelated clean message in the same conversation; inspect both results.

**Acceptance Scenarios**:

1. **Given** an earlier message was flagged, **when** a later unrelated clean message is assessed, **then** the later verdict is based on the later message and is `clean`.
2. **Given** a new message is assessed, **when** the verdict is returned, **then** it contains one of the two allowed labels and a confidence value from 0 to 1; a flagged verdict also contains a non-blank reason.

### Edge Cases

- Ambiguous or quoted offensive language is assessed in context; quoting alone is not automatically a violation.
- A message that is both a question and a conduct violation is flagged for the violation.
- If a verdict cannot be produced, no `clean` verdict is inferred; the failure is available to the calling workflow for separate handling.
- A flagged verdict with a null, empty, or whitespace-only reason is invalid; it is not converted into a clean verdict.
- A clean verdict with a reason is valid, but null is preferred to avoid unnecessary output tokens.
- Empty or non-text messages require a defined input policy before they can be assessed; this feature covers message text supplied to the moderation step.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST assess each supplied message text against applicable Discord conduct rules and any server rules available to the bot.
- **FR-002**: The system MUST return exactly one verdict for the message: `clean` or `flagged`.
- **FR-003**: A `flagged` verdict MUST provide a brief, non-blank reason that identifies the conduct concern in the assessed message. A `clean` verdict MAY have a null reason; if a reason is provided, it MUST be non-blank.
- **FR-004**: The system MUST provide a confidence value between 0 and 1, inclusive, for each verdict.
- **FR-005**: The system MUST assess the current message independently of verdicts and message contents from earlier assessments; earlier violations MUST NOT change the current verdict by themselves.
- **FR-006**: The system MUST classify a non-violating question or information request as `clean`; deciding whether to answer it belongs to a separate feature.
- **FR-007**: If assessment fails or yields an invalid result, the system MUST make that failure distinguishable from a valid `clean` or `flagged` verdict.
- **FR-008**: The moderation prompt SHOULD request a null reason for clean verdicts to limit unnecessary output, while retaining the validity of clean verdicts with a reason.

### Key Entities *(include if feature involves data)*

- **Message under assessment**: The current message text being evaluated.
- **Moderation verdict**: The label, reason, and confidence returned for that message.
- **Applicable conduct rules**: Discord conduct requirements and server rules made available to the bot.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of successful assessments return an allowed label and confidence value in the stated range; flagged verdicts have a non-blank reason, and clean verdicts have either a null or non-blank reason.
- **SC-002**: On a reviewed set of at least 20 representative messages, at least 90% of verdicts match the expected labels, including both clean and rule-breaking examples.
- **SC-003**: In at least 10 reviewed sequences containing a violation followed by an unrelated clean message, the later clean message is never flagged solely because of the earlier violation.
- **SC-004**: Moderators can identify the conduct concern from the reason in at least 90% of flagged examples in the reviewed set.
- **SC-005**: Report the share of clean verdicts with a null reason on the reviewed set, and compare it before and after prompt refinement. No acceptance threshold is set until a baseline is measured.

## Assumptions

- This is a retrospective specification of the moderation verdict capability and its intended contract. The existing implementation uses a general community-guidelines instruction; it does not currently supply server-specific rules to the assessment step.
- Server-specific rules apply only after they have been defined and made available to the bot. Supplying those rules is a separate feature.
- This feature produces a verdict for downstream use. Routing, replies, punishments, message storage, and appeals are specified separately.
- This feature processes message text for assessment. Retention and access controls for any stored messages or verdicts belong to the future data-storage specification; this feature does not require storage.
- Expected labels and reason quality are evaluated using reviewed examples; the success targets are goals, not claims about current performance.
