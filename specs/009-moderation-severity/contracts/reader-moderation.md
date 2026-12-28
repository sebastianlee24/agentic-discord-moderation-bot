# Reader moderation behavior

| Initial check | Contextual assessment | Discord behavior |
| --- | --- | --- |
| Clean | Skipped | Existing helper triage and response behavior |
| Flagged | Confirmed with valid score | Existing deletion and private warning attempts, with a timeout selected under the existing policy |
| Flagged | Clean | Existing helper triage and response behavior, without enforcement or a second assessment |
| Flagged | Unsuccessful | End processing without enforcement or helper delivery |

A clean override can produce a public reply through normal helper triage. The stored run retains both the initial flag and the assessment. See the [data model](../data-model.md).
