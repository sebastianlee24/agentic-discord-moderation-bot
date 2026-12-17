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

- **Decision**: Establish a baseline before deciding whether a moderation prompt change is useful. If tuning is needed, change only the prompt, compare per-case outcomes, and keep a small untouched holdout.
- **Rationale**: The development loop needs both improvement and regression signals. A fixed public set can be overfit through repeated prompt changes. See [OpenAI's eval iteration guide](https://developers.openai.com/cookbook/examples/realtime_eval_guide).
- **Alternatives considered**: Changing prompt, schema, and model together would make attribution difficult. The schema change is therefore reviewed before prompt iteration.

## Verification status after initial live eval

The fast suite passes 32 tests without model API calls. Ten synthetic sequences each use a distinct checkpoint thread and a fake model. The initial Luna baseline used the unchanged prompt and 20 synthetic single-message cases; its full per-case output is in `evals/results/moderation_001_baseline.json`.

| Criterion | Current evidence | Remaining work |
| --- | --- | --- |
| SC-001 | All 20 live assessments returned valid labels, conditional reasons, and confidence values; schema tests cover the boundaries. | Recheck after future model or prompt changes. |
| SC-002 | Luna matched all 20 expected labels: 100% accuracy, 0 false positives, 0 false negatives, 0 errors. | This small synthetic set does not establish general accuracy; add fresh or held-out cases before tuning. |
| SC-003 | All 10 compiled-graph flagged-then-clean sequences pass with a fake model. | The sequence fixture still merits owner review; this is structural evidence, not a live-model sequence eval. |
| SC-004 | All 10 flagged reasons are non-blank and appear to identify the expected concern on inspection. | Moderator review is still needed to claim the 90% reason-quality criterion. |
| SC-005 | All 10 clean results had null reasons: 100% clean/null rate. | No prompt change was warranted by this baseline. |

Usage metadata was present for all 20 calls: 3,100 input tokens and 616 output tokens (240 clean, 376 flagged). The prompt SHA-256 and `gpt-6-luna` model identifier are in the baseline report. The baseline already achieved the clean/null target and had no label errors, so T011 closed with no prompt change or second run. A longer instruction would add input tokens without an observed problem to solve. The dataset has no untouched holdout yet; future prompt tuning should start by adding fresh reviewed cases.
