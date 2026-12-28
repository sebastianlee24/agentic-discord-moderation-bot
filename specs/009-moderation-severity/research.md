# Research: Contextual Moderation Severity

## Assessment without tools

Use explicit `ProviderStrategy` and an empty tool list. It gives the agent a native structured response and avoids automatic selection of a schema tool. The installed agent factory supports this configuration. Verify output compatibility with the configured model in the existing eval. [LangChain structured output](https://docs.langchain.com/oss/python/langchain/structured-output)

## Clean override routing

On subgraph exit, delegate clean overrides to the same `route_moderation` function used after the first check. It treats a clean assessment as an allow, and the helper already triages questions and ordinary messages. The exit callback sends confirmed and unsuccessful assessments to `END`, and its edge map excludes moderation. This reuses the routing decision without rerunning the first check.

## Persisted output

The existing SQLite schema stores a scalar severity and an input context snapshot. A clean override, its rationale, or a failure cannot fit in the scalar. Putting them in the snapshot or tool-call result would mix graph output with input or tool audit data. Add a nullable JSON output column. Save only named, validated outputs and retain the scalar severity for compatibility. JSON model fields can evolve without further table changes.

## Verification coverage

`evals/moderation_006.json` already contains 36 cases and 21 severity comparisons. Reuse it for score ordering and simulated actions. Extend existing offline Reader scenarios for overrides with and without a valid question, failures, and persistence. This avoids relying on the legacy Reader model eval's obsolete route expectations.
