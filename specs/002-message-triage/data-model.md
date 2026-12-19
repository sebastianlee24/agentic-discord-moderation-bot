# Data Model: Triage Verification

## Current-message mention context

- **Bot identity**: user ID, username and display name supplied for each invocation. `display_name` uses the global name when set and otherwise the username. Synthetic evaluation may provide unknown identity fields.
- **Mention IDs**: user and role ID lists from the current message's raw mention properties. Empty lists mean no matching mentions occur. A user ID matching the bot ID identifies a direct bot ping.
- **Lifecycle**: per-invocation config is read for each triage call. The original message text remains the model's human input. Do not persist Discord objects or allow a previous message's mention context to affect the current decision.
- **Evaluation**: synthetic cases specify message text, bot ID, username, display name and expected triage path. Construct matching message context for the same triage entry point.

- **Input**: current message text; relevant audience, answer capability, requester authority and bot permissions when available. Unknown authority or permissions cannot authorize moderation.
- **Decision**: `path` is `question`, `moderation_command` or `none`; `confidence` is inclusive 0–1. Actionable paths route only at confidence ≥ 0.75. Invalid results or failures cannot proceed.
- **Eval case**: unique ID, synthetic message, expected path and context/tags identifying conversation, authority and feasibility. Context unsupported by the current node must be reported, not silently assumed to be consumed.
- **Eval result**: case ID, actual path, confidence, effective route and error; report model/prompt identifiers and available usage. Failed calls count against accuracy and remain distinguishable from `none`.
