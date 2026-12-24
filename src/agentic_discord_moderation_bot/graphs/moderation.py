from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from agentic_discord_moderation_bot.utils.model import ModerationOutcome
from agentic_discord_moderation_bot.utils.moderation_agent import create_moderation_agent, handle_moderation
from agentic_discord_moderation_bot.utils.state import BasicBotState


def create_moderation_graph(llm: BaseChatModel) -> CompiledStateGraph:
    moderation_agent = create_moderation_agent(llm)

    async def handle_violation(state: BasicBotState, config: RunnableConfig) -> dict:
        message = config["configurable"]["message_ctx"]
        outcome = ModerationOutcome(verdict=state["moderation_flag"])
        await handle_moderation(moderation_agent, message, outcome)
        return {"moderation_outcome": outcome}

    builder = StateGraph(BasicBotState)
    builder.add_node("handle_violation", handle_violation)
    builder.add_edge(START, "handle_violation")
    builder.add_edge("handle_violation", END)
    return builder.compile(checkpointer=False)
