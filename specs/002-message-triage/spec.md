# Feature Specification: Message Triage

**Feature Branch**: `setup`
**Created**: 2026-12-16
**Status**: Revised draft
**Input**: User description: "Classify each message as an authorized, feasible moderation request; an answerable information request; or no bot action. Return a TriageDecision with confidence, and ignore uncertain classifications."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Route answerable information requests (Priority: P1)

As a server member, I want the bot to recognize questions it can answer so that useful requests receive a response without interrupting ordinary conversation.

**Why this priority**: Correctly distinguishing information requests from chat is the core triage behavior.

**Independent Test**: Submit factual requests, conversational questions, and ordinary chat; inspect each classification and whether it is eligible for further action.

**Acceptance Scenarios**:

1. **Given** a clear factual or open-ended information request that the bot can answer with its available capabilities, **when** the message is triaged, **then** the decision is `question` with sufficient confidence to continue.
2. **Given** a question likely addressed to another member, such as an unaddressed "How are you?", **when** the message is triaged, **then** the decision is `none`.
3. **Given** ordinary conversation or meaningless text with no actionable request, **when** the message is triaged, **then** the decision is `none`.
4. **Given** an answerable question directly pinging the bot, **when** the message is triaged, **then** it is eligible for the `question` path.
5. **Given** a question addressed to another user or role by a Discord mention, **when** the message is triaged, **then** the decision is `none`.
6. **Given** a request addressed to the bot that mentions another user or role as its subject, **when** the message is triaged, **then** the mention does not alone prevent the appropriate actionable path.

---

### User Story 2 - Identify permitted moderation requests (Priority: P2)

As a server moderator, I want my moderation requests recognized only when I am authorized and the bot can carry them out, so that requests are not treated as actionable without the required permissions.

**Why this priority**: Moderation requests can lead to consequential actions in later features.

**Independent Test**: Submit the same moderation request under authorized and unauthorized requester roles and with and without bot permissions.

**Acceptance Scenarios**:

1. **Given** a clear moderation request from an authorized requester and the bot has the permissions needed for that action, **when** the message is triaged, **then** the decision is `moderation_command` with sufficient confidence to continue.
2. **Given** a moderation request from an unauthorized requester, **when** the message is triaged, **then** the decision is `none`.
3. **Given** a moderation request the bot cannot perform with its current permissions, **when** the message is triaged, **then** the decision is `none`.

---

### User Story 3 - Ignore uncertain classifications (Priority: P3)

As a server member, I want the bot to stay silent when it is unsure whether my message is actionable so that it does not intrude on conversation or imply authority it lacks.

**Why this priority**: A confidence gate limits false interruptions and unsafe moderation routing.

**Independent Test**: Supply decisions on both sides of the confidence threshold and inspect whether they continue to another workflow.

**Acceptance Scenarios**:

1. **Given** a `question` or `moderation_command` decision with confidence below 0.75, **when** triage completes, **then** no actionable workflow is entered.
2. **Given** a valid actionable decision with confidence at or above 0.75, **when** triage completes, **then** the matching downstream workflow is eligible to proceed.

### Edge Cases

- A question mark alone does not make a message actionable; conversational context and likely audience matter.
- A request for information outside the bot's available capabilities is `none`.
- If a message combines a moderation request and a factual question, an authorized and feasible moderation request takes precedence; otherwise only the independently answerable question may proceed.
- If requester authority or bot permissions cannot be established, a moderation request is not actionable.
- If no valid classification can be produced, no actionable workflow proceeds.
- A ping without an actionable request does not itself warrant a reply. Multiple or repeated mentions are interpreted in the context of the current message, and malformed mentions do not count as pings.
- A role ping alone does not directly ping the bot as a user. Flagged messages retain moderation precedence.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST return one triage category for each assessed message: `question`, `moderation_command`, or `none`.
- **FR-002**: The system MUST return a confidence value from 0 to 1, inclusive, with each triage category.
- **FR-003**: The system MUST classify a message as `question` only when it is a request for information or an answerable comment likely intended for the bot and within the bot's available capabilities.
- **FR-004**: The system MUST classify ordinary chat, person-directed conversation, and unclear or unanswerable requests as `none`.
- **FR-005**: The system MUST classify a moderation request as `moderation_command` only when the requester is authorized for the requested action and the bot has the permissions needed to perform it.
- **FR-006**: The system MUST treat moderation requests as `none` when requester authority or bot permissions are absent or cannot be verified.
- **FR-007**: The system MUST prevent a `question` or `moderation_command` classification with confidence below 0.75 from entering an actionable workflow.
- **FR-008**: The system MUST base the classification on the current message and relevant current context, without allowing an earlier message's triage result to determine the new message's category.
- **FR-009**: The system MUST make a failed or invalid triage result distinguishable from a valid actionable decision and prevent it from proceeding as actionable.
- **FR-010**: Triage MUST have the bot's user identity and recognize user mentions (`<@userid>`) and role mentions (`<@&roleid>`) in the current message when assessing its intended audience.
- **FR-011**: Triage MUST recognize a direct bot user mention as evidence of invocation and distinguish recipients from mentioned subjects, including moderation targets.

### Key Entities *(include if feature involves data)*

- **Message under triage**: The current message text and context needed to judge likely audience and intent.
- **Triage decision**: One category and a confidence value describing the current message.
- **Requester authority**: Whether the sender may request the specified moderation action.
- **Bot permissions**: Whether the bot may perform that action in the relevant server context.
- **Available answer capabilities**: Information sources and tools the bot can use to answer a request.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of decisions match reviewed expected categories across a set of at least 30 representative messages covering all three categories.
- **SC-002**: All reviewed unauthorized or infeasible moderation requests are prevented from entering the moderation workflow.
- **SC-003**: All actionable decisions below 0.75 confidence are ignored, and all valid actionable decisions at or above 0.75 are eligible for their matching workflow.
- **SC-004**: At least 90% of reviewed ordinary conversation examples result in no bot action.
- **SC-005**: 100% of successful triage results contain an allowed category and a confidence value within the stated range.
- **SC-006**: At least 90% of at least 10 reviewed synthetic cases involving bot, other-user and role mentions receive the intended triage decision, including requests that mention moderation targets and consecutive messages with different mentions.

## Assumptions

- This is a retrospective specification of the intended triage contract. The current implementation returns the three categories and applies the 0.75 confidence gate, but it does not verify requester authority or bot permissions before labeling a moderation request actionable.
- Triage receives only messages that have passed the separate moderation verdict step.
- The set of answerable questions depends on tools available to the downstream answering feature; triage does not answer the question itself.
- Triage only selects a path. Performing moderation actions, answering questions, and sending replies are separate features.
- Message content and relevant context are processed to make a decision. This feature does not require storage; access and retention for any stored records belong to a separate data specification.
- Success targets are goals for future evaluation with reviewed or synthetic examples, not claims about current performance.
- The mention requirements cover explicit user and role pings. Role membership expansion and mass mentions are outside this scope. Unpinged messages retain existing triage eligibility.
- The current triage prompt receives message text and describes mention syntax, but does not receive the bot's own ID. The revised mention requirements remain to be implemented and evaluated. Whether to add a reusable identity lookup tool is an implementation planning decision.
