# Research: Automatic Replies Verification

- Reuse existing compiled-graph tests for routes. Unit tests cover Reader decisions and integration tests cover state and node handoffs. This keeps deterministic coverage offline. Separate route-function tests would duplicate existing cases.
- Evaluate the full Reader workflow with live models and simulated Discord delivery. Final synthesis adds a model call, and component errors can compound. Component evals remain useful for diagnosis.
- Score reply counts, paths and silence automatically; review relevance and moderation explanations manually. Severity-based execution remains unsupported.

References: [LangGraph testing](https://docs.langchain.com/oss/python/langgraph/test), [OpenAI evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices).
