# Architecture Research: Moderation Response

## Decision: Verdict plus severity in one call; ReAct punishment execution

Request severity with the existing verdict to avoid a separate scoring call. Validate the verdict and severity separately so a bad score does not suppress deletion. Per the user's decision, a ReAct agent in the graph selects and executes punishment tools, starting with deletion. This adds at least an agent model decision and possibly further turns; benchmark latency, token usage, tool use and accuracy. A bounded agent plus a fallback if no deletion was attempted protects the present requirement to attempt deletion on every valid flagged verdict.

### Alternatives considered

1. **Severity in moderation_check, then a ReAct agent selecting and executing punishment**: selected for extensibility as context, rules and punishment tools grow. It costs extra model time and tokens and needs bounded execution, tool scoping, and reliable outcome handling.
2. **New node scores, selects, and executes**: an additional sequential model call delays actions and adds cost. Combining scoring with side effects also needs explicit isolation so a scoring failure cannot prevent the other operations.
3. **Severity in moderation_check; deterministic router and punishment nodes**: testable and avoids an agent call, but requires explicit policy wiring as context and possible action combinations grow; it does not match the requested agent-based design.
4. **New severity node, followed by execution node**: separates responsibilities, but adds a sequential scoring call. An agent-based execution node is preferred, with severity requested in the existing verdict call.

## Decision: Dedicated moderation outcome; reuse reader

The current `synthesize_response` uses conversation history and appends its result to checkpointed messages, and `reader.py` publicly replies to any response. A separate flagged outcome with a warning built from the verdict reason avoids an additional generation call and public warning. The agent's internal messages do not become public replies. Existing clean replies continue through synthesis and the reader.

## Decision: Direct message

The user selected a DM for ordinary messages. Discord [ephemeral message flags](https://github.com/discord/discord-api-docs/blob/main/developers/resources/message.mdx) apply to interaction responses; deleting the triggering message does not create an interaction. A DM is private but persistent and can fail. No public fallback is assumed.
