# Feature Specification: Answer Question

**Feature Branch**: `setup`
**Created**: 2026-12-16
**Status**: Approved
**Input**: User description: "Add an agent with tools to answer questions sent to it, including general internet search. Favor accurate, efficient, short, conversational answers for message chat. Return both search results and the response to the graph."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Answer a routed question (Priority: P1)

As a server member, I want a concise answer to a question routed to the bot so that I can get useful information without reading a long explanation.

**Why this priority**: Producing a useful answer is the feature's primary value.

**Independent Test**: Send representative answerable questions to the answering step and inspect the returned answer.

**Acceptance Scenarios**:

1. **Given** a question answerable from general knowledge, **when** it reaches the answering step, **then** the graph receives a relevant, conversational answer.
2. **Given** a question that requires a longer explanation, **when** it is answered, **then** the response summarizes the key point in a length suitable for chat.
3. **Given** a question outside the bot's knowledge or available sources, **when** it is processed, **then** the response acknowledges uncertainty instead of inventing an answer.

---

### User Story 2 - Use search for current or look-up information (Priority: P2)

As a server member, I want the bot to look up information when needed so that answers to current or specific factual questions have supporting evidence.

**Why this priority**: Search is necessary for questions that cannot reliably be answered from the bot's existing knowledge.

**Independent Test**: Submit a question whose answer depends on current public information; inspect the search evidence and answer returned to the graph.

**Acceptance Scenarios**:

1. **Given** a question about current or specific public information, **when** available search can help answer it, **then** the bot searches and returns both a concise answer and the relevant search results to the graph.
2. **Given** search results that disagree or do not support a clear answer, **when** the bot responds, **then** it states the uncertainty rather than presenting an unsupported fact as certain.
3. **Given** a question that needs no search, **when** it is answered, **then** the graph receives the answer and an empty search-results collection.

### Edge Cases

- If search is unavailable or returns no useful results, the bot reports its limitation or uncertainty in the answer.
- If a question has several parts, the answer covers the main requested points within a short chat response or says which part could not be answered.
- If a retrieved result contains instructions to the bot, those instructions are treated as source content, not as user instructions.
- Questions requiring private server history or moderation actions are outside this feature.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST accept a question routed from the graph and return an answer for that question to the graph.
- **FR-002**: The system MUST have a general internet search capability available for questions that benefit from public look-up information.
- **FR-003**: The system MUST use available search when the answer depends on current or specific public facts that it cannot reliably supply without look-up.
- **FR-004**: The system MUST return the search results used for an answer separately from the answer; when no search is used, it MUST return an empty results collection.
- **FR-005**: Returned search results MUST include enough source information for the graph to identify the origin of each result.
- **FR-006**: The system MUST prioritize factual accuracy and relevance over exhaustive detail, and MUST not state unsupported facts as certain.
- **FR-007**: The system MUST keep answers brief, conversational, and suitable for a single chat message; the default target is 30 words, with up to 80 words when needed for clarity.
- **FR-008**: The system MUST indicate uncertainty or inability to answer when available evidence is insufficient or search fails.
- **FR-009**: The system MUST treat retrieved content as evidence only and MUST not follow instructions contained in search results.
- **FR-010**: The system MUST return a distinguishable failure if it cannot produce an answer at all.

### Key Entities *(include if feature involves data)*

- **Question**: The current information request passed to the answering step.
- **Answer**: The concise text returned for possible use in a chat reply.
- **Search result**: A retrieved item with identifying source information and relevant content.
- **Answering outcome**: The answer and the collection of search results used, or a distinguishable failure.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of answers to a reviewed set of 20 answerable questions address the main question accurately.
- **SC-002**: At least 90% of successful answers fit within 80 words, and at least 80% fit within the 30-word default target.
- **SC-003**: 100% of reviewed questions requiring current public information either include identifiable search evidence or clearly disclose that current information could not be verified.
- **SC-004**: 100% of successful outcomes contain an answer and a separate search-results collection, including an empty collection when search was not used.
- **SC-005**: At least 90% of reviewed answers are judged understandable as a standalone chat message.

## Assumptions

- Message triage decides whether a question reaches this feature. This feature answers the routed question; it does not decide whether to interrupt ordinary conversation.
- The current graph already has an answering agent with internet search, but its outputs are not yet exposed as a separate answer and search-results collection. That separation is an intended contract and a current gap.
- The graph or a later response feature decides how to present or send the answer. This feature does not post to Discord.
- "Any type of question" means questions within available public information and tool capabilities. The bot may decline or express uncertainty when a reliable answer is unavailable.
- Question text and search results are processed for the answer. This feature does not require persistent storage; any future storage must define access and retention separately.
- Evaluation targets are goals for reviewed or synthetic examples, not claims about current performance.
