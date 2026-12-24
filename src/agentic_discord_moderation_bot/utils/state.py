from dataclasses import dataclass
from typing import NotRequired, TypedDict

from discord import ClientUser, Message
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage

from agentic_discord_moderation_bot.utils.model import ModerationFlag, ModerationOutcome, TriageDecision
from agentic_discord_moderation_bot.utils.run_trace import RunTrace


class ReaderState(TypedDict):
    current_message: str
    recent_history: list[HumanMessage | AIMessage]
    moderation_flag: NotRequired[ModerationFlag]
    moderation_outcome: NotRequired[ModerationOutcome]
    triage_result: NotRequired[TriageDecision]
    question_work: NotRequired[list[AnyMessage]]
    response: NotRequired[str]


@dataclass(frozen=True)
class ReaderContext:
    message: Message
    bot_user: ClientUser
    trace: RunTrace | None = None
