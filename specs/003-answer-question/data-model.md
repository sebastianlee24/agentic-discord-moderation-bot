# Data Model: Answer Question Verification

- **Input**: a synthetic question supplied to the answering agent as a message.
- **Intended outcome**: an answer and a separate collection of search results with identifiable sources, or a distinguishable failure; no search means an empty collection. This is not currently exposed as a separate graph outcome.
- **Eval case**: unique ID, question, tags, expected facts or review guidance, and whether current evidence is needed. Cases for unavailable search or hostile source instructions identify the controlled tool scenario.
- **Eval result**: case ID, answer, observed tool calls and results, error, word count, usage and model/prompt identifiers. Human review records accuracy, clarity, evidence and uncertainty as applicable, with an explicit unreviewed state. Errors remain distinct from answers and count against applicable success measures.

