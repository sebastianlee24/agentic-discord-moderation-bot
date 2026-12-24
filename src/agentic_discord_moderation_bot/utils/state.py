from typing import Optional
from langgraph.graph import MessagesState

from agentic_discord_moderation_bot.utils.model import ModerationFlag, ModerationOutcome, TriageDecision


class ReaderState(MessagesState):
    current_message: str
    moderation_flag: Optional[ModerationFlag]
    moderation_outcome: Optional[ModerationOutcome]
    triage_result: Optional[TriageDecision]
    response: Optional[str]
