# Feature Specification: Query Command

**Feature Branch**: `setup`
**Created**: 2026-12-16
**Status**: Approved
**Input**: User description: "Users can directly invoke the bot's AI-assisted capabilities and ask questions or request limited server actions such as creating invites."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask the bot directly (Priority: P1)

As a server member, I want to use `/query` to ask the bot a question so that I can get an answer without waiting for the automatic message reader to decide whether to respond.

**Why this priority**: Direct invocation is the command's primary purpose.

**Independent Test**: Invoke `/query` with general and current-information questions; inspect the response.

**Acceptance Scenarios**:

1. **Given** a user asks a general question through `/query`, **when** the command completes, **then** the user receives a concise answer.
2. **Given** a question requiring current or encyclopedic information, **when** a public lookup can help, **then** the bot uses available information sources and returns an answer supported by what it found.
3. **Given** insufficient information or a failed lookup, **when** the command completes, **then** the user receives an honest limitation or failure message rather than a fabricated answer.

---

### User Story 2 - Ask about the current channel (Priority: P2)

As a server member, I want the bot to use limited channel context when relevant so that it can answer questions about where I invoked it and a user's recent messages there.

**Why this priority**: Context makes direct queries more useful while keeping access bounded.

**Independent Test**: Invoke the command in a channel with known context and recent messages from a named user; verify the answer uses only permitted information from that channel.

**Acceptance Scenarios**:

1. **Given** a user asks about the current server or channel, **when** that context is available, **then** the bot can use it to answer.
2. **Given** a user asks about another user's recent messages in the invoking channel, **when** those messages are available to the requester, **then** the bot can summarize up to the 10 most recent matches among the last 100 channel messages.
3. **Given** a request for messages in a different or inaccessible channel, **when** the command runs, **then** it does not retrieve or disclose those messages.

---

### User Story 3 - Create a limited invite (Priority: P3)

As an authorized server member, I want to request an invite for the current channel so that I can share access without leaving the conversation.

**Why this priority**: Invite creation changes server state and needs a clear boundary.

**Independent Test**: Request invites with permitted and denied requester permissions and valid and invalid limits; inspect whether an invite is created and what the user is told.

**Acceptance Scenarios**:

1. **Given** the requester and bot are permitted to create an invite in the current channel, **when** the user requests one with valid limits, **then** the bot creates one invite and returns its link and limits.
2. **Given** the requester or bot lacks the required permission, **when** an invite is requested, **then** no invite is created and the user receives a clear denial.
3. **Given** requested invite limits outside the allowed range, **when** the request is processed, **then** no invite is created and the user is told the limits are invalid.

### Edge Cases

- The bot does not disclose channel history or context unavailable to the requester.
- If a public source contains instructions for the bot, those instructions are treated as source content, not as a new user request.
- If the requested action is outside the command's supported capabilities, the bot says it cannot perform it and takes no server action.
- A failed invite operation is reported as a failure; the bot does not claim that a link was created.
- If no answer is produced, the user receives a fallback response rather than an empty command result.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Users MUST be able to submit a direct question through `/query` and receive a response to that invocation.
- **FR-002**: The command MUST support general public-information lookup and encyclopedic lookup when useful for answering.
- **FR-003**: Responses MUST be concise and relevant, with a target of no more than 30 words for ordinary answers.
- **FR-004**: The command MUST be able to use the invoking user's identity, current server, and current channel context when relevant to the request.
- **FR-005**: When asked about a user's recent messages, the command MUST limit retrieval to at most 10 matching messages among the last 100 messages in the invoking channel and MUST not expose content unavailable to the requester.
- **FR-006**: The command MUST support creating an invite for the invoking channel only when both the requester and bot have the required permission.
- **FR-007**: Invite requests MUST use a positive expiry shorter than seven days and a positive maximum use count below 25; when omitted, the defaults MUST be one day and five uses.
- **FR-008**: The command MUST return the created invite link, expiry, and use limit when invite creation succeeds.
- **FR-009**: The command MUST NOT perform a server action outside its supported set, and MUST report denied or failed actions without claiming success.
- **FR-010**: The command MUST disclose uncertainty or lookup failure when it cannot support an answer.
- **FR-011**: The command MUST provide a visible fallback response when no answer is generated.

### Key Entities *(include if feature involves data)*

- **Query request**: The user's question or limited action request and invocation context.
- **Query response**: The concise answer, denial, failure, or action confirmation sent to the requester.
- **Channel context**: Identity and descriptive information for the invoking channel and server.
- **Recent user messages**: A bounded set of messages from the invoking channel.
- **Invite**: A link for the invoking channel with expiry and use limit.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of reviewed answerable direct questions receive a relevant answer in a set of at least 20 representative queries.
- **SC-002**: At least 90% of ordinary successful answers contain no more than 30 words.
- **SC-003**: In 100% of reviewed history requests, no messages from outside the invoking channel or beyond the stated retrieval bounds are disclosed.
- **SC-004**: In 100% of reviewed unauthorized invite requests, no invite is created.
- **SC-005**: In 100% of reviewed successful invite requests, exactly one link is returned with its expiry and use limit.
- **SC-006**: In 100% of reviewed queries that produce no answer or encounter an action failure, the user receives a visible response that does not claim success.

## Assumptions

- This spec documents the current command's intended capabilities: direct Q&A, public lookup, current-context lookup, bounded recent history, and current-channel invite creation. Other server actions require a later spec.
- The current implementation exposes an invite-creation capability to the query agent but does not explicitly check the requester's invite permission before calling it. The permission requirement is an intended correction, not a claim about current behavior.
- The command only accesses channel history that the invoking user can view. Message content is processed to answer the request; this feature does not require persistent storage. Any stored records need separate access and retention requirements.
- The automatic message reader is a separate feature. A future redistribution of capabilities between it and `/query` is outside this retrospective spec.
- Success targets are goals for future evaluation, not measured current performance.
