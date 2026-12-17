# Feature Specification: Automatic Replies

**Feature Branch**: `setup`
**Created**: 2026-12-16
**Status**: Approved
**Input**: User description: "Handle all human messages, check acceptability using the moderation verdict, moderate unacceptable messages according to severity, help when other enabled features apply, and remain silent for most messages."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Respond to a violation (Priority: P1)

As a server moderator, I want an unacceptable message to receive an appropriate moderation response so that the bot helps maintain conduct standards.

**Why this priority**: Handling violations is the bot's core purpose.

**Independent Test**: Submit representative flagged messages with different policy severities and inspect the handler's moderation handoff and any resulting reply or action.

**Acceptance Scenarios**:

1. **Given** a human message with a `flagged` verdict, **when** the handler processes it, **then** it sends the current message and verdict to the moderation response capability for a severity-appropriate outcome.
2. **Given** a flagged message, **when** a user-facing moderation reply is required by that outcome, **then** the reply explains the concern briefly and refers to the current message.
3. **Given** a flagged message, **when** it is handled, **then** it is not routed as an ordinary question or general chat.

---

### User Story 2 - Help when a clean message warrants it (Priority: P2)

As a server member, I want the bot to answer requests that it can help with, without interrupting ordinary chat.

**Why this priority**: Selective replies make the bot useful without dominating conversation.

**Independent Test**: Submit clean actionable and non-actionable messages and inspect whether a reply is sent.

**Acceptance Scenarios**:

1. **Given** a clean message that another enabled feature classifies as actionable and answers, **when** the handler receives that outcome, **then** it sends one concise reply to the originating message.
2. **Given** a clean message that requires no bot action, **when** processing completes, **then** the bot sends no reply.
3. **Given** a clean message with an uncertain or failed actionable classification, **when** processing completes, **then** the bot does not invent a reply or reuse an earlier one.

---

### User Story 3 - Process each human message once (Priority: P3)

As a server member, I want the bot's response to reflect only my current message so that prior messages do not trigger irrelevant replies.

**Why this priority**: Repeated or stale replies are disruptive and can misrepresent moderation decisions.

**Independent Test**: Send a violating or answerable message followed by unrelated ordinary chat in the same channel; inspect each outcome.

**Acceptance Scenarios**:

1. **Given** a human message visible to the bot in the target server, **when** it arrives, **then** the handler submits it for a moderation verdict before any help-oriented routing.
2. **Given** a bot-authored message, **when** it arrives, **then** this handler does not process it as a new human message.
3. **Given** a prior message caused a reply, **when** a later message requires no reply, **then** the later message receives no reply.

### Edge Cases

- A message that asks a useful question but is flagged is handled as a violation first.
- If moderation verdict generation fails, the handler does not treat the message as clean or send a normal answer.
- If an answering feature cannot supply an answer, the handler does not send a fabricated response.
- If sending a reply or executing a moderation outcome fails, the handler must expose the failure for operational handling; it must not report that the outcome succeeded.
- Non-text messages require a separate policy for how attachments and other content are assessed; this specification covers text visible to the handler.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The handler MUST process each human-authored text message visible to the bot in the target server and MUST ignore bot-authored messages.
- **FR-002**: The handler MUST obtain a moderation verdict for the current message before deciding whether to offer help.
- **FR-003**: For a flagged verdict, the handler MUST route the current message and verdict to a moderation response capability that selects an outcome proportionate to the offense's severity.
- **FR-004**: The handler MUST not route a flagged message into ordinary question answering or general chat handling.
- **FR-005**: When the selected moderation outcome calls for a user-facing reply, the handler MUST send a brief explanation tied to the current message.
- **FR-006**: For a clean verdict, the handler MUST use enabled downstream features to determine whether a helpful reply is warranted.
- **FR-007**: The handler MUST send at most one automatic reply for a message that warrants one and MUST send none for a message requiring no intervention.
- **FR-008**: The handler MUST use only the current message's outcome to decide whether to reply; a prior response MUST NOT cause a reply to a later non-actionable message.
- **FR-009**: The handler MUST distinguish failures in verdict, downstream handling, reply delivery, or moderation execution from a successful no-action outcome.
- **FR-010**: The handler MUST not claim that a moderation action succeeded unless the action capability confirms it.

### Key Entities *(include if feature involves data)*

- **Incoming message**: The current human-authored server message and its origin.
- **Moderation verdict**: The clean or flagged outcome for the current message, as defined in spec 001.
- **Downstream outcome**: A request to act, a prepared reply, no action, or a failure from an enabled feature.
- **Handler outcome**: The reply or moderation result actually delivered for the current message, or no action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In reviewed end-to-end cases, 100% of flagged messages reach moderation handling before any help-oriented handling.
- **SC-002**: In at least 20 reviewed ordinary-chat cases, at least 95% receive no automatic reply.
- **SC-003**: In at least 10 reviewed sequences where an actionable message is followed by non-actionable chat, the later message receives no stale reply.
- **SC-004**: In at least 20 reviewed cases that warrant a reply, at least 95% receive no more than one reply that addresses the current message.
- **SC-005**: 100% of reviewed bot-authored messages are ignored by this handler.

## Assumptions

- This spec covers the message handler's end-to-end decision to reply, stay silent, or hand off a violation. The verdict, triage, and question-answering behavior are defined in specs 001, 002, and 003.
- Selecting severity levels, obtaining human approval for harsh penalties, and executing moderation actions require a separate moderation response specification. This handler is responsible for invoking that capability and respecting its confirmed outcome.
- The current implementation checks human messages, obtains a verdict, and can send a generated reply. It does not yet select or execute severity-based moderation actions.
- The current handler also risks reusing a prior response retained in conversation state; the no-stale-reply requirement is an intended correction, not a claim about current behavior.
- The feature targets the private server where the bot is installed. It processes message content in memory to decide an outcome; message storage, retention, and access rules belong to a separate data specification.
- Success targets describe intended behavior for future evaluation, not measured current performance.
