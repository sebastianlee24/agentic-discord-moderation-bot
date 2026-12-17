# Project roadmap

Working budget for this phase is about 24 hours, in sessions of 2–3 hours. The
SQLite → DuckDB → dbt analytical pipeline is a required outcome. RAG is a stretch
goal. This roadmap sets priorities; each feature gets a reviewed Spec Kit spec,
plan, and tasks on its own branch before implementation.

1. Document existing graph, Reader cog, and Query cog behavior in bounded
   retrospective specs. Include current tools within their owning feature specs.
2. Reproduce and fix message carryover in the passive graph. Moderation and triage
   currently inspect the latest message, while later nodes receive accumulated
   channel history and checkpointed state retains prior result fields. Confirm
   the exact failure with consecutive-message regression cases.
3. Establish a small test and evaluation baseline for existing routes using
   synthetic examples. Add focused verification to each subsequent feature.
4. Specify and implement SQLite ingestion for Discord messages, moderation
   decisions, and command usage. Decide event IDs, edits and deletions, access,
   and retention in the feature spec. Keep operational diagnostics where useful.
5. Build a daily SQLite-to-DuckDB load, dbt models, and one moderation or
   server-usage report. Verify incremental or repeat loads do not duplicate data.
6. Expand moderation policy, tools, punishment execution, and admin approval for
   harsh actions. Add bot behavior configuration and richer Q&A as time allows.
7. Expand Moderation Verdict edge case: model failure. Add assesseed/unassessed 
   flag and log them.
8. Expand Moderation Verdict to take the conversation "in-context," judging the
   most recent message as it does now, but also including the message history
   in the context.
9. Explore RAG over conversation history after the required pipeline is complete.

Keep the project purpose and technology principles in the Spec Kit constitution.
Revise this roadmap as feature specs reveal new constraints or priorities.
