# Feature Specification: Contextual Moderation Severity

**Feature Branch**: `009-moderation-severity`

**Created**: 2026-12-27

**Status**: Draft

**Input**: Review initial flags in context, clear false positives, and assess the seriousness of confirmed offenses before responding.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Receive a proportionate moderation response (Priority: P1)

As a server member, I want the moderator to consider the circumstances of a flagged message so that its response reflects the seriousness of the offense.

**Why this priority**: Similar wording can warrant different responses when the circumstances differ.

**Independent Test**: Compare representative flagged messages with different circumstances and inspect the assessments and simulated actions.

**Acceptance Scenarios**

1. **Given** a flagged message that is a genuine minor offense, **when** the moderator reviews it in context, **then** it confirms the offense with a low severity score and an evidence-based rationale before choosing a response.
2. **Given** two flagged messages with similar wording and circumstances that clearly differ in seriousness, **when** the moderator assesses them, **then** the more serious offense receives a higher score.
3. **Given** an allowed message, **when** processing continues, **then** it follows the existing non-moderation path without a severity assessment.
4. **Given** a flagged message whose recent context shows it was a harmless quote or sarcasm, **when** the moderator clears it, **then** no enforcement occurs and the message follows the same routing as a message initially allowed. A question can reach the helper, while an ordinary remark can end silently. The run record shows both the original flag and the clean assessment.
5. **Given** a flagged message whose assessment fails or produces an invalid result, **when** processing ends, **then** the flag remains recorded, the assessment is distinguishable as unsuccessful, and no enforcement action is attempted.

### Edge Cases

- When recent history is empty, use the current message and flag rationale and acknowledge material gaps. If no valid assessment can be produced, end processing as in scenario 5.
- A valid score of zero represents the lowest severity and still reaches the existing response policy.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** The initial check MUST make a preliminary flag or allow decision using the current message alone, with its existing confidence and reason behavior. Eligible flags continue to assessment under the existing routing rules.
- **FR-002** A dedicated assessment step MUST consider the flagged message, the conduct concern, and existing recent conversation history. It MUST return either clean or confirmed offense, with a brief evidence-based rationale.
- **FR-003** A confirmed offense MUST include a single severity score from 0 to 1 inclusive, with higher values indicating a more serious offense independently of detection confidence. A clean assessment MUST have no score.
- **FR-004** The existing response policy MUST receive the validated severity score before selecting and attempting actions. If assessment fails or its output is invalid, the moderation path MUST end before enforcement and record an unsuccessful assessment alongside the flag.
- **FR-005** A clean assessment MUST take precedence for routing, end the moderation subgraph before enforcement, and return control to the Reader's routing decision. That decision MUST use the same non-moderation choices as for initially allowed messages and MUST exclude moderation for the rest of the run.
- **FR-006** The run record MUST retain the original verdict, reason, and confidence alongside the assessment result and severity score when present. Existing data access and retention rules apply.

### Key Entities

- **Detection verdict** records whether a message was flagged, the conduct concern when flagged, and confidence in the decision.
- **Severity assessment** records the contextual decision and rationale, with a seriousness score for a confirmed offense. An unsuccessful assessment is a distinct run outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In routing checks, 100% of allowed messages bypass assessment and 100% of eligible flags reach it before any response is attempted.
- **SC-002** In at least 10 reviewer-labeled pairs with clear differences in seriousness, at least 80% are ordered as expected by score. Reviewers can identify evidence supporting the rationale in at least 90% of successful assessments.
- **SC-003** In simulated assessment failures and invalid-output cases, 100% produce an unsuccessful assessment record and zero enforcement attempts. In confirmed-offense cases, 100% of scores supplied to enforcement are within the allowed range.
- **SC-004** In routing checks for clean overrides, 100% retain both decisions, skip enforcement, and follow the expected non-moderation path without a second assessment. Cover both a question and an ordinary remark.

## Assumptions

- Ending enforcement when assessment fails is the proposed early-exit rule. This revises Spec 007's fallback for deletion and private warnings in that case.
- Existing response options and timeout policy apply after a confirmed offense.
- Scope covers the assessment agent and step, its assessment result, routing, and run reporting. The assessment uses existing recent history. Additional state, tools, evidence sources, and context collection are outside scope.
- Evaluation targets apply to representative synthetic cases and simulated moderation actions.
