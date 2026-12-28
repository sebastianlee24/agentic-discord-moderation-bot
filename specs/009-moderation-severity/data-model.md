# Data Model: Contextual Moderation Severity

## Preliminary verdict

`ModerationFlag` retains `verdict` (`clean` or `flagged`), `confidence` in [0, 1], and `reason`, required and nonblank for a flag. The assessor leaves this verdict intact.

## SeverityAssessment

The optional `ReaderState.severity_assessment` describes one contextual assessment for the current flagged message. Its absence indicates that no assessment result was produced, as with an initially clean message.

| Result | Score | Rationale | Failure code |
| --- | --- | --- | --- |
| `clean` | None | Required, nonblank | None |
| `confirmed` | Finite number in [0, 1], including zero | Required, nonblank | None |
| `failed` | None | None | Required, assigned by node |

Only the node creates a failure result. Use a sanitized reason code for model failure, timeout, or invalid output. The rationale summarizes evidence without reproducing conversation text or identifiers.

## Stored run

`reader_runs.graph_outputs_json` is NULL if there is no assessment. Otherwise it contains a JSON object keyed by `severity_assessment` with the full JSON-mode model dump. The existing verdict columns retain the initial decision, and `moderation_severity` reflects only a confirmed assessment for new runs. Historical rows retain their existing values and have NULL output JSON. Output follows the run's existing access policy and cascades with message expiry.
