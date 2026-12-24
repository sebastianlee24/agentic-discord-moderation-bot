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
| `ReaderState` | Reader supplies the full `current_message` and a required detached `recent_history` snapshot, which can be empty. `moderation_flag`, `triage_result`, `moderation_outcome`, `question_work`, and `response` are absent until their owning steps write them. The current message is stored independently of the history capacity. |
| Channel window | Chronological `HumanMessage` and `AIMessage` entries store conversation text, keyed by Discord channel ID in Reader. Snapshot prior entries, then append the current human entry even if its processing later fails. Append a bot entry only after successful public delivery. Evict the oldest entry whenever an append would exceed 20. |
| Help working material | The question adapter combines the prior message snapshot with the current text wrapped as a `HumanMessage`. `ReaderState.question_work` contains this run's draft and tool exchanges for synthesis and inspection in the final graph result. The channel window keeps conversation entries only. |
| Runtime context | `ReaderContext` carries the live Discord message, bot user, and a reference to the run trace. Triage selects identity and mention fields from these objects. Moderation uses the live message for Discord actions. The LangGraph config carries the run ID and any execution callbacks. |
| `RunTrace` | A unique run ID and originating message ID, author ID, message timestamp, channel ID, and optional guild ID. Include observed verdict and triage values, correlated tool attempts, Discord action attempts, reply preparation and delivery, and terminal run status. Its lifetime is the invocation and caller's success or failure handling. |

Capture validated decisions at their producing nodes. Pair tool starts with results or errors by callback run ID. Record tool name and the observed result status, excluding raw search payloads and prompts. Record Discord action attempts at the actual API boundary, including fallback deletion, timeout, private warning, and public reply. Distinguish rejection or duplicate suppression from an API attempt. Preserve started attempts if cancellation or interruption leaves their outcome unknown. Capture the returned Discord message ID for successful public delivery. Keep existing verdict and outcome models and action guards.
