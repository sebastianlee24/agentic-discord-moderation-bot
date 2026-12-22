# Data Model: Moderation Response

- **Verdict**: current message's clean/flagged label, confidence in [0, 1], and nonblank reason when flagged. Validate independently of severity.
- **Severity result**: for flagged verdicts, either a finite number in [0, 1] or an explicit unavailable/invalid result. A clean verdict has no offense severity. It measures seriousness, not verdict confidence.
- **Moderation outcome**: current flagged verdict, severity result, agent status and actual tool/DM results returned to the reader; no public reply. Reset it between messages.
- **Execution results**: deletion is deleted, already absent, failed, or unknown if an in-flight attempt cannot be confirmed; DM is delivered or failed. Both are independently attempted and reported, and neither claims success on an exception. Record whether the deletion tool started so an agent failure before invocation can trigger a single fallback attempt.

Model output is untrusted: missing, malformed or out-of-range severity must not invalidate an otherwise usable verdict. A wholly unparseable or missing model response is an assessment failure. No new durable retention or punishment history is introduced.
