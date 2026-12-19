# Data Model: Automatic Replies Verification

- **Eval case** - unique ID, ordered synthetic messages, expected outcome per message (`silence`, `answer`, `moderation_reply`), and review guidance. Each case starts a fresh channel; sequences share that channel.
- **Graph state** - message history, current moderation verdict, triage decision and response. Current-message fields reset before each invocation.
- **Eval result** - case/message ID, observed route, verdict, replies captured by the simulated message, execution error and model identifier. Semantic review is pass, fail or pending; execution failures count against applicable measures.
