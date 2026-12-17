# Research: Moderation Verdict Verification

## Conditional reason validation

- **Decision**: Use a nullable Pydantic field with an explicit `None` default and a model-level validator for the verdict/reason relationship. Treat whitespace-only text as blank.
- **Rationale**: The validity of `reason` depends on `verdict`. Pydantic's field type alone cannot express that relationship, and an optional annotation alone does not make a field omittable in Pydantic v2. See [Pydantic fields](https://docs.pydantic.dev/latest/concepts/fields/) and [validators](https://docs.pydantic.dev/latest/concepts/validators/).
- **Alternatives considered**: Keeping a required string conflicts with the cost preference; coercing flagged/null to clean conceals a failed assessment; separate verdict models add complexity to this small contract.

## Unit test seam

- **Decision**: Extract `moderation_check` from `create_graph` into a small callable that accepts the structured model, while leaving its graph wiring and route unchanged.
- **Rationale**: Building the graph also builds an unrelated question agent and search tool. Isolating the node keeps unit tests focused. Test observable messages and state updates with a fake model rather than matching prompt text. Small LangGraph nodes support focused testing; see [LangGraph design guidance](https://docs.langchain.com/oss/python/langgraph/thinking-in-langgraph).
- **Alternatives considered**: Testing only through the complete graph would mix moderation with triage and replies; patching nested functions is brittle.

## Model-dependent evaluation

- **Decision**: Keep live Luna evaluation opt-in and separate from pytest. Use reviewed synthetic cases, exact label scoring, and human review of flagged reasons. Track clean/null rate as an optimization metric, with no threshold before baseline measurement.
- **Rationale**: Fast unit tests establish code behavior; offline evaluations measure model behavior. A code grader handles exact verdict labels, while nuanced reason quality can start with human review. [LangSmith's evaluation types](https://docs.langchain.com/langsmith/evaluation-types) and [Anthropic's agent evaluation guide](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) distinguish these roles.
- **Alternatives considered**: An LLM judge adds cost and needs calibration against human ratings; another provider would add setup and does not address the current learning goal. A single pass/fail score would hide false positives, false negatives, and the clean-reason cost signal.

## Prompt iteration

- **Decision**: Establish a baseline, change only the moderation prompt, compare per-case outcomes, and keep a small untouched holdout.
- **Rationale**: The development loop needs both improvement and regression signals. A fixed public set can be overfit through repeated prompt changes. See [OpenAI's eval iteration guide](https://developers.openai.com/cookbook/examples/realtime_eval_guide).
- **Alternatives considered**: Changing prompt, schema, and model together would make attribution difficult. The schema change is therefore reviewed before prompt iteration.

## Verification status before live eval

The fast suite currently passes 32 tests without model API calls. Ten synthetic sequences each use a distinct checkpoint thread and a fake model. Their expected labels were checked for clear flagged-then-clean contrast; the project owner can review the fixture before treating it as a final evaluation set.

| Criterion | Current evidence | Remaining work |
| --- | --- | --- |
| SC-001 | Unit tests cover allowed labels, reason rules, and confidence bounds; invalid results raise. | Confirm the live model produces valid results on reviewed cases. |
| SC-002 | The 20-case fixture and deterministic scorer exist. | Run Luna and measure label accuracy after label review (T010). |
| SC-003 | All 10 compiled-graph flagged-then-clean sequences pass with a fake model. | Review the sequence labels; live-model behavior is not measured here. |
| SC-004 | Flagged cases name expected conduct concerns in the fixture. | Human-review Luna's flagged reasons after T010. |
| SC-005 | The scorer reports the share of actual clean verdicts with null reasons. | Measure the baseline and prompt-refined rates in T010–T011. |

The compiled-graph tests establish state and routing behavior, not Luna's classification quality. T010–T011 are deferred until the full fast suite is reviewed; this status table should be updated after those runs.
