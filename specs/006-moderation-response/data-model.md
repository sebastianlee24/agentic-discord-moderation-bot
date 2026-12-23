# Data Model: Moderation Response

- **Verdict**: current message's clean/flagged label, confidence in [0, 1], and nonblank reason and valid severity when flagged.
- **Severity**: a finite number in [0, 1] required on flagged verdicts. It measures seriousness, not verdict confidence.
- **Moderation outcome**: current flagged verdict, agent status and actual tool/DM results returned to the reader; no public reply. Reset it between messages.
- **Execution results**: deletion is deleted, already absent, failed, or unknown if an in-flight attempt cannot be confirmed; DM is delivered or failed. Both are independently attempted and reported, and neither claims success on an exception. Record whether the deletion tool started so an agent failure before invocation can trigger a single fallback attempt.

Model output is untrusted: a flagged verdict with missing, malformed or out-of-range severity is an assessment failure. A wholly unparseable or missing model response is also an assessment failure. No new durable retention or punishment history is introduced.
