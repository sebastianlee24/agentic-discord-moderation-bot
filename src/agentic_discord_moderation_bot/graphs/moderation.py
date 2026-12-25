from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AnyMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from agentic_discord_moderation_bot.utils.model import ModerationOutcome
from agentic_discord_moderation_bot.utils.moderation_agent import create_moderation_agent, handle_moderation
from agentic_discord_moderation_bot.utils.state import ReaderContext, ReaderState


def create_moderation_graph(llm: BaseChatModel) -> CompiledStateGraph:
    moderation_agent = create_moderation_agent(llm)

    async def handle_violation(state: ReaderState, runtime: Runtime[ReaderContext]) -> dict:
        message = runtime.context.message
        outcome = ModerationOutcome(verdict=state["moderation_flag"])
        agent_work: list[AnyMessage] = []
        await handle_moderation(moderation_agent, message, outcome, agent_work=agent_work)
        update: dict[str, ModerationOutcome | list[AnyMessage]] = {"moderation_outcome": outcome}
        if agent_work:
            update["agent_work"] = agent_work
        return update

    builder = StateGraph(ReaderState, context_schema=ReaderContext)
    builder.add_node("handle_violation", handle_violation)
    builder.add_edge(START, "handle_violation")
    builder.add_edge("handle_violation", END)
    return builder.compile(checkpointer=False)
