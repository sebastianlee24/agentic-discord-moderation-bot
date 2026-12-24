# Feature Specification: Automatic Replies

**Feature Branch**: `setup`
**Created**: 2026-12-16
**Status**: Approved baseline. State redesign amendment drafted 2026-12-24 on `subgraph-refactor`.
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
4. **Given** consecutive messages with different outcomes, **when** the handler chooses an action or prepares a reply, **then** each step receives the current message and the decisions it needs from that message's run.

### User Story 4 - Keep useful recent context (Priority P2)

As a server member, I want the bot to understand a follow-up in my channel while using only a small amount of earlier conversation.

**Why this priority**: Recent context helps resolve follow-ups and a fixed capacity keeps long conversations from growing the prompt indefinitely.

**Independent Test**: Interleave two channels, exceed the history limits in one, and ask a follow-up that refers to a recent reply.

**Acceptance Scenarios**:

1. **Given** a recent human message and delivered bot reply in the same channel, **when** the bot answers a follow-up, **then** both are available as context in chronological order.
2. **Given** that adding to history exceeds either limit, **when** the next answer is prepared, **then** the oldest prior entries are discarded until both limits are met. The current message remains available in full, and the other channel's history stays independent.
3. **Given** a failed public reply or an internal tool result, **when** the next message is handled, **then** neither appears in its conversation history.

### User Story 5 - Inspect what happened on one message (Priority P3)

As a developer, I want to inspect the decisions, tool activity, and action outcomes for a message so they can later be analyzed.

**Why this priority**: A future logging system needs to correlate events and tell a failure apart from an intentional no-action outcome.

**Independent Test**: Inspect one successful reply, one silent message, one flagged message with an action failure, and one run interrupted after a tool starts.

**Acceptance Scenarios**:

1. **Given** a completed run, **when** its details are inspected, **then** the message and run identifiers connect the applicable verdict, triage decision, tools, actions, and reply outcome.
2. **Given** a run interrupted after a tool or action starts, **when** its details are inspected, **then** the steps observed before interruption remain available and the unfinished attempt has no confirmed success.

### Edge Cases

- A message that asks a useful question but is flagged is handled as a violation first.
- If moderation verdict generation fails, the handler does not treat the message as clean or send a normal answer.
- If an answering feature cannot supply an answer, the handler does not send a fabricated response.
- If sending a reply or executing a moderation outcome fails, the handler must expose the failure for operational handling; it must not report that the outcome succeeded.
- Non-text messages require a separate policy for how attachments and other content are assessed; this specification covers text visible to the handler.
- A channel with no prior messages is handled from the current message alone. A prior entry larger than the history budget may leave the window empty.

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
- **FR-011**: The handler MUST make the current message available throughout processing and pass the relevant verdict, triage decision, and prepared answer to the steps that use them. Per-message decisions MUST expire at the next run. Moderation and triage MUST continue to assess the current message.
- **FR-012**: Question answering and reply preparation MUST use a bounded per-channel window of prior human messages and confirmed public replies from this handler. The window MUST retain the newest entries in chronological order, up to 20 entries and 2,000 tokens of prior conversation. The current message and the current answer's working material are outside this history budget.
- **FR-013**: The handler MUST make run details available in memory for later instrumentation, keyed by run ID and originating message ID, with author, message timestamp, server, and channel IDs. Details MUST include the decisions reached and their reported scores or reasons where applicable, plus observed tool and Discord action attempts with their results or failure status. Reply preparation and confirmed delivery MUST be distinguishable. Steps observed before a failure MUST still be inspectable while handling that failure.

### Key Entities *(include if feature involves data)*

- **Incoming message**: The current human-authored server message and its origin.
- **Moderation verdict**: The clean or flagged outcome for the current message, as defined in spec 001.
- **Downstream outcome**: A request to act, a prepared reply, no action, or a failure from an enabled feature.
- **Handler outcome**: The reply or moderation result actually delivered for the current message, or no action.
- **Recent conversation**: Prior human messages and successfully sent public replies from the same channel, used for follow-up answers.
- **Run details**: Message identity and origin, decisions reached, and observed tool, action, and reply outcomes for one processing attempt.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In reviewed end-to-end cases, 100% of flagged messages reach moderation handling before any help-oriented handling.
- **SC-002**: In at least 20 reviewed ordinary-chat cases, at least 95% receive no automatic reply.
- **SC-003**: In at least 10 reviewed sequences where an actionable message is followed by non-actionable chat, the later message receives no stale reply.
- **SC-004**: In at least 20 reviewed cases that warrant a reply, at least 95% receive no more than one reply that addresses the current message.
- **SC-005**: 100% of reviewed bot-authored messages are ignored by this handler.
- **SC-006**: In a test with at least 40 eligible prior entries and a separate long-message test, every inspected answer stays within both history limits, preserves the current message, and uses zero entries from another channel. A reviewed same-channel follow-up correctly uses a recent reply.
- **SC-007**: In reviewed reply, silence, violation, and interrupted cases, 100% of the observed decisions and attempts can be traced to the initiating message and run. No failed or unfinished attempt is represented as successful.

## Assumptions

- This spec covers the message handler's end-to-end decision to reply, stay silent, or hand off a violation. The verdict, triage, and question-answering behavior are defined in specs 001, 002, and 003.
- Selecting severity levels, obtaining human approval for harsh penalties, and executing moderation actions require a separate moderation response specification. This handler is responsible for invoking that capability and respecting its confirmed outcome.
- The handler delegates flagged messages to the moderation response and timeout capabilities defined in Specs 006 and 007.
- The proposed history defaults are 20 prior entries and 2,000 tokens per channel. Conversation history is held in memory for recent follow-ups and expires as entries are evicted or the process restarts. The automatic handler uses it only within the originating channel.
- The amendment covers the private server's automatic message handler. Moderation policy, decision schemas, available actions, and the direct query command keep their existing scope.
- Run details are available to the handler while processing the message and its success or failure. Tool details cover observable calls and outcomes. Persistent logging, database work, retention of audit records, and broader message ingestion belong to a separate data specification.
- Success targets describe intended behavior for future evaluation, not measured current performance.
