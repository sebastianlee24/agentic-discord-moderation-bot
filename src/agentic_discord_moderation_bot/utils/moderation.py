from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import Runnable, RunnableConfig

from agentic_discord_moderation_bot.utils.model import ModerationFlag
from agentic_discord_moderation_bot.utils.state import BasicBotState


MODERATION_SYSTEM_PROMPT = (
    "You are a Discord moderation assistant. "
    "Determine whether the following message violates community guidelines. "
    "Provide a structured output with the verdict, reason, and confidence score."
)


def create_moderation_check(moderation_llm: Runnable):
    async def moderation_check(
        state: BasicBotState, config: RunnableConfig
    ) -> dict[str, ModerationFlag]:
        message_content = state["messages"][-1].content
        system = SystemMessage(content=MODERATION_SYSTEM_PROMPT)
        result = await moderation_llm.ainvoke([system, HumanMessage(content=message_content)])
        return {"moderation_flag": ModerationFlag.model_validate(result)}

    return moderation_check
