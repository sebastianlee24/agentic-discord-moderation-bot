# Research: Message Triage

## Mention recognition (2026-12-19)

- **Decision**: Supply `self.bot.user.id`, `name`, and `display_name` in per-message config and read `message_ctx` inside triage. **Rationale**: The reader already holds the client and passes the current message in config. `display_name` is the global name when set and otherwise the username. `Client.user` can be `None`, so represent unavailable identity explicitly. **Alternatives considered**: pass the client object or checkpoint Discord objects; both expose more state than needed. [Py-cord ClientUser](https://docs.pycord.dev/en/v2.8.1/api/models.html#discord.ClientUser)
- **Decision**: Use `Message.raw_mentions` and `Message.raw_role_mentions` as IDs extracted from content, and retain original text for contextual judgment. **Rationale**: Raw properties do not require resolving names and distinguish user and role syntax. **Alternatives considered**: resolved `mentions` and `role_mentions` objects, or a model-callable lookup tool. Those add resolution or tool integration that the current requirement does not need. [Py-cord message](https://docs.pycord.dev/en/v2.8.1/api/models.html#discord.Message.raw_mentions)
- **Decision**: Evaluate model routing separately from deterministic context plumbing. **Rationale**: Correct IDs do not guarantee the model infers audience correctly. **Alternative considered**: deterministic routing on any ping, which fails when a mention is a subject or moderation target.

- **Decision**: Reuse pytest, the fake structured model and the spec001 node-test pattern. **Why**: fast, deterministic and already installed. **Alternative**: full graph tests add unrelated dependencies for this small suite.
- **Decision**: Isolate the existing node and routing logic only as needed. **Why**: both are nested in `graph.py`. **Alternative**: test only through the compiled graph, which also invokes unrelated agents.
- **Decision**: Use a separate opt-in live runner and reviewed synthetic data. **Why**: classification quality requires model observations while routine tests remain free. **Alternative**: live calls in pytest introduce cost and nondeterminism.
- **Decision**: Treat authority/permission handling as an explicit existing gap. **Why**: neither is supplied to the present node. **Alternative**: pretending fixture context reaches the node would produce misleading results.
