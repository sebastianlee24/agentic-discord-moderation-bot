# Research: Automatic Replies Verification

- Reuse existing compiled-graph tests for routes. Unit tests cover Reader decisions and integration tests cover state and node handoffs. This keeps deterministic coverage offline. Separate route-function tests would duplicate existing cases.
- Evaluate the full Reader workflow with live models and simulated Discord delivery. Final synthesis adds a model call, and component errors can compound. Component evals remain useful for diagnosis.
- Score reply counts, paths and silence automatically; review relevance and moderation explanations manually. Severity-based execution remains unsupported.

References: [LangGraph testing](https://docs.langchain.com/oss/python/langgraph/test), [OpenAI evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices).

## Workflow extraction

- **Graph boundaries.** Use the top-level `graphs/` package for the three builders. A package under `utils/` would also work, but orchestration is a primary application component and has clear callers in Reader and evaluation scripts.
- **Composition and checkpointing.** Add each compiled child directly with `add_node` using shared channels. Compile the children with `checkpointer=False` so the parent remains the only checkpoint owner. Default child checkpointing would inherit the parent checkpointer within each invocation and save additional child checkpoints. A wrapper with independent state is an option once the state contracts change. An offline LangGraph 1.1.6 probe confirmed that the shared-channel approach with stateless children forwards invocation config, preserves channel history, and replaces a draft answer by message ID. [LangGraph subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs#subgraph-persistence)
- **Trace compatibility.** The Reader eval uses callbacks, filters to outer nodes, and scores moderation priority against an obsolete synthesis route. Verify the renamed parent branches and, where existing diagnostics need leaf nodes, account for nested namespaces. Keep the scoring discrepancy visible and historical reports intact. A future logging change can use callbacks or subgraph stream events. [LangGraph subgraph streaming](https://docs.langchain.com/oss/python/langgraph/streaming#subgraph-outputs)
