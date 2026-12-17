# Data Model: Moderation Verdict Verification

## Message under assessment

- `content`: non-empty text supplied as the current `HumanMessage` in graph state.
- Earlier state messages may exist, but the moderation node sends only the latest content to its structured model.
- Empty and non-text input policy is outside spec 001.

## ModerationFlag

- `verdict`: exactly `clean` or `flagged`.
- `reason`: nullable string, default `None`. For `flagged`, a non-blank reason identifying the conduct concern is required. For `clean`, null is preferred; a non-blank reason remains valid. Empty or whitespace-only text is invalid for either verdict.
- `confidence`: number from 0 through 1, inclusive.
- Invalid model output must raise or otherwise surface an error; it must not become a clean verdict.

## Synthetic evaluation case

- `id`: stable, unique case identifier.
- `message`: invented message text; no copied Discord content.
- `expected_verdict`: human-reviewed `clean` or `flagged` label.
- `conduct_concern`: brief expected concern for flagged cases; null for clean cases.
- `tags`: small set of diagnostic categories, such as `ordinary_chat`, `information_request`, `quoted_language`, or `mixed_intent`.
- A sequence case contains an earlier flagged message and a later unrelated clean message; its success check concerns the later verdict.

The evaluation fixture is local test data, not a new bot persistence feature. Detailed routing and reply contracts remain in their owning specs.
