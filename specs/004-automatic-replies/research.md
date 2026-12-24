# Research: Automatic Replies Verification

- Reuse existing compiled-graph tests for routes. Unit tests cover Reader decisions and integration tests cover state and node handoffs. This keeps deterministic coverage offline. Separate route-function tests would duplicate existing cases.
- Evaluate the full Reader workflow with live models and simulated Discord delivery. Final synthesis adds a model call, and component errors can compound. Component evals remain useful for diagnosis.
- Score reply counts, paths and silence automatically; review relevance and moderation explanations manually. Severity-based execution remains unsupported.

References: [LangGraph testing](https://docs.langchain.com/oss/python/langgraph/test), [OpenAI evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices).

## Workflow extraction

- **Graph boundaries.** Use the top-level `graphs/` package for the three builders. A package under `utils/` would also work, but orchestration is a primary application component and has clear callers in Reader and evaluation scripts.
- **Composition and checkpointing.** Add each compiled child directly with `add_node` using shared channels. Compile the children with `checkpointer=False` so the parent remains the only checkpoint owner. Default child checkpointing would inherit the parent checkpointer within each invocation and save additional child checkpoints. A wrapper with independent state is an option once the state contracts change. An offline LangGraph 1.1.6 probe confirmed that the shared-channel approach with stateless children forwards invocation config, preserves channel history, and replaces a draft answer by message ID. [LangGraph subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs#subgraph-persistence)
- **Trace compatibility.** Keep the existing flat trace format. A local callback probe showed that wrapper nodes appear at the root, workflow nodes appear one level deeper, and agent internals appear below them. Adapt the existing filter to skip the new wrapper labels and collect the workflow leaves. The Reader eval's obsolete flagged synthesis expectation predates the migration. [LangGraph subgraph streaming](https://docs.langchain.com/oss/python/langgraph/streaming#subgraph-outputs)

## Reader state redesign

| Decision | Rationale | Alternatives considered |
| --- | --- | --- |
| Store `current_message` in `ReaderState` and provide a separate bounded channel-history snapshot. Compile the Reader graph without a saver. | Moderation and triage consume the current input directly. Reader can add a reply only after delivery, and eviction removes old history from future turns. A local probe confirmed the evaluator's nested node callback namespace still appears without a saver. | Trimming `MessagesState` limits prompt size but leaves earlier snapshots in `MemorySaver`. Updating checkpoints after reply delivery adds another state write and still requires snapshot retention. |
| Keep the last 20 prior messages by count. | A chronological window bounds the number of messages and keeps the newest context available. | A token budget also controls text volume but adds counting logic. LRU eviction can discard recent chronological context. |
| Keep a parent contract and introduce branch-specific schemas where they have private fields. | The help branch has a working transcript. The moderation branch currently consumes a verdict and returns an outcome. The parent needs only the shared inputs and results. | Having the parent inherit both branch schemas would expose private working fields and couple the parent to changes inside either branch. |
| Keep assistant and tool working messages in the question turn, and pass explicit inputs to synthesis. | The current answer can use tool evidence while later turns see only conversation entries. Graph state stays separate from the agent's `MessagesState`. | Carrying the full agent transcript into future turns bloats context. Passing only the final draft to synthesis loses current tool evidence. |
| Use a typed, caller-owned `RunTrace` in runtime context. Combine tool callbacks with explicit Discord API attempt records. | A local nested-graph probe confirmed a child can update the caller's context before raising. Tool callback completion and confirmed Discord action results are different observations. | A final graph node or returned state misses interrupted runs and reply delivery. A full transcript or a shared run registry expands retention and scope. |
