# Data Model: Automatic Replies Verification

- **Eval case** - unique ID, ordered synthetic messages, expected outcome per message (`silence`, `answer`, `moderation_reply`), and review guidance. Each case starts a fresh channel; sequences share that channel.
- **Graph state** - message history, current moderation verdict, triage decision and response. Current-message fields reset before each invocation.
- **Eval result** - case/message ID, observed route, verdict, replies captured by the simulated message, execution error and model identifier. Semantic review is pass, fail or pending; execution failures count against applicable measures.

## State during workflow extraction

| State or context | Current role and extraction contract |
| --- | --- |
| `messages` | Channel-scoped `MessagesState` history includes incoming text, question-agent tool calls and results, and final replies. Preserve the `add_messages` reducer and message IDs. Synthesis replaces the draft answer using its ID. |
| `moderation_flag`, `moderation_outcome` | The parent resets both each turn. The gate writes the verdict and severity. The flagged child consumes the verdict and writes the outcome. The moderation agent keeps its working messages private. |
| `triage_result`, `response` | The parent resets both each turn. The help child writes triage and any reply. Reader handles delivery. Preserve the top-level keys and their no-result behavior. |
| `is_question`, `needs_internet`, `is_command` | Reset each turn. They have no direct routing consumer but appear in the synthesis prompt's state dump, so keep the keys and preserve the serialized prompt during extraction. |
| Invocation config | Reader provides the channel thread ID, bot identity, and Discord message object. Preserve their availability inside the children. |

### Preliminary redesign

Review state immediately after the split and before adding contextual offense review. The parent could hold explicit current-message input and typed per-turn outcomes. The help workflow could use bounded conversation context and keep its tool transcript local, with evidence returned explicitly where the answer needs it. Explicit input and output schemas can then replace the current broad state dump. Keep the message reducer and prompt changes reviewable as separate steps.

Treat operational traces as structured events from callbacks or streams, correlated by Discord message ID and graph run ID. Route, tool name, status, and duration are useful defaults. Decide access, redaction, and retention before recording message content or tool payloads. A future offense-history store has a separate role from traces and graph checkpoints.

## Reader state redesign

| Entity | Fields and lifetime |
| --- | --- |
| `ReaderState` | `current_message` is required full text. `recent_history` is a required detached snapshot for this run and can be an empty list. `moderation_flag`, `triage_result`, `moderation_outcome`, and `response` are populated only by their owning steps and absent or `None` until then. Remove `is_question`, `needs_internet`, and `is_command`. The current message is stored independently of the history capacity. |
| Channel window | Chronological `HumanMessage` and `AIMessage` entries store conversation text, keyed by Discord channel ID in Reader. Snapshot prior entries, then append the current human entry even if its processing later fails. Append a bot entry only after successful public delivery. Evict the oldest entry whenever an append would exceed 20. |
| Help working material | The question adapter combines the prior message snapshot with the current text wrapped as a `HumanMessage`. A help-only state field carries only the new draft and this run's tool exchanges into synthesis. The help subgraph's output schema exposes the shared `ReaderState` fields, leaving the working transcript inside the child. |
| Runtime context | Preserve access to the live Discord message and bot identity for the consumers that need them. The caller passes the trace by reference. Live objects and trace details are outside prompt construction. |
| `RunTrace` | A unique run ID and originating message ID, author ID, message timestamp, channel ID, and optional guild ID. Include observed verdict and triage values, correlated tool attempts, Discord action attempts, reply preparation and delivery, and terminal run status. Its lifetime is the invocation and caller's success or failure handling. |

Capture validated decisions at their producing nodes. Pair tool starts with results or errors by callback run ID. Record tool name and the observed result status, excluding raw search payloads and prompts. Record Discord action attempts at the actual API boundary, including fallback deletion, timeout, private warning, and public reply. Distinguish rejection or duplicate suppression from an API attempt. Preserve started attempts if cancellation or interruption leaves their outcome unknown. Capture the returned Discord message ID for successful public delivery. Keep existing verdict and outcome models and action guards.

`ReaderState` defines the parent workflow contract. Use a help-specific schema for its working transcript. Moderation currently uses the shared verdict and outcome fields, which suffice for its single node. A dedicated moderation schema can be introduced when it has private working fields. The parent consumes shared inputs and branch results through the graph boundary.
