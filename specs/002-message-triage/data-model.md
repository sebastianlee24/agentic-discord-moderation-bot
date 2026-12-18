# Data Model: Triage Verification

- **Input**: current message text; relevant audience, answer capability, requester authority and bot permissions when available. Unknown authority or permissions cannot authorize moderation.
- **Decision**: `path` is `question`, `moderation_command` or `none`; `confidence` is inclusive 0–1. Actionable paths route only at confidence ≥ 0.75. Invalid results or failures cannot proceed.
- **Eval case**: unique ID, synthetic message, expected path and context/tags identifying conversation, authority and feasibility. Context unsupported by the current node must be reported, not silently assumed to be consumed.
- **Eval result**: case ID, actual path, confidence, effective route and error; report model/prompt identifiers and available usage. Failed calls count against accuracy and remain distinguishable from `none`.
