# Discord Moderation Contract

- **Input**: a valid flagged verdict for the current human message, its author, a nonblank concern and the severity result.
- **Operations**: a ReAct agent selects and invokes the deletion tool; a separate direct-message warning contains the concern. Execute independently, preferably concurrently. A score failure does not prevent either operation. The deletion tool acts only on the trusted current message after a valid flagged verdict, never on a model-supplied target.
- **Agent failure**: if the bounded agent finishes, fails, or times out before deletion is invoked, invoke the tool once as a fallback. If invocation began but its outcome is unknown, report unknown without blindly retrying.
- **Results**: distinguish deletion success, already absent, failure, and unknown; distinguish DM success and failure. Report agent and operation failures for operational handling and never claim success without confirmation from the operation.
- **Visibility**: do not post a moderation warning in the public channel, including when DMs are blocked. A clean or invalid verdict does not cause deletion or a warning.
- **Scope**: no additional punishment or severity-based threshold. Normal public replies retain their existing behavior for clean messages.
