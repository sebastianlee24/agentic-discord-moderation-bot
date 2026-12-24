from typing import Literal

from langchain_core.language_models import BaseChatModel
from langgraph.graph import StateGraph, START, END
from langgraph.graph.state import CompiledStateGraph

from agentic_discord_moderation_bot.graphs.help import create_help_graph
from agentic_discord_moderation_bot.graphs.moderation import create_moderation_graph
from agentic_discord_moderation_bot.utils.state import ReaderState
from agentic_discord_moderation_bot.utils.model import ModerationFlag
from agentic_discord_moderation_bot.utils.moderation import create_moderation_check
from agentic_discord_moderation_bot.utils.run_trace import RunTrace


def create_graph(llm: BaseChatModel) -> CompiledStateGraph:
    """Build the Reader graph for independent message invocations."""
    moderation_llm = llm.with_structured_output(ModerationFlag)
    help_graph = create_help_graph(llm)
    moderation_graph = create_moderation_graph(llm)

    def route_moderation(state: ReaderState) -> Literal["help", "moderation"]:
        flag: ModerationFlag = state["moderation_flag"]
        return "moderation" if flag.verdict == "flagged" else "help"


    builder = StateGraph(ReaderState, context_schema=RunTrace)

    builder.add_node("moderation_check", create_moderation_check(moderation_llm))
    builder.add_node("moderation", moderation_graph)
    builder.add_node("help", help_graph)

    builder.add_edge(START, "moderation_check")
    builder.add_conditional_edges("moderation_check", route_moderation)
    builder.add_edge("moderation", END)
    builder.add_edge("help", END)

    return builder.compile(checkpointer=False)
