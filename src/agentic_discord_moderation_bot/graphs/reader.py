from typing import Literal

from langchain_core.language_models import BaseChatModel
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.graph import StateGraph, START, END
from langgraph.graph.state import CompiledStateGraph

from agentic_discord_moderation_bot.graphs.help import create_help_graph
from agentic_discord_moderation_bot.graphs.moderation import create_moderation_graph
from agentic_discord_moderation_bot.utils.state import BasicBotState
from agentic_discord_moderation_bot.utils.model import ModerationFlag
from agentic_discord_moderation_bot.utils.moderation import create_moderation_check


def create_graph(llm: BaseChatModel, checkpointer: MemorySaver | None = None) -> CompiledStateGraph:
    if checkpointer is None:
        checkpointer = MemorySaver(serde=JsonPlusSerializer())
    """Build and compile the moderation graph with the given LLM.

    Parameters
    ----------
    llm : BaseChatModel
        The chat model to use in graph nodes.
    checkpointer : optional
        An optional checkpointer to save and load graph state.

    Returns
    -------
    CompiledStateGraph
        The compiled LangGraph ready for invocation.
    """
    moderation_llm = llm.with_structured_output(ModerationFlag)
    help_graph = create_help_graph(llm)
    moderation_graph = create_moderation_graph(llm)

    def reset_state(state: BasicBotState) -> dict:
        return {
            "moderation_flag": None,
            "moderation_outcome": None,
            "triage_result": None,
            "is_question": None,
            "needs_internet": None,
            "is_command": None,
            "response": None,
        }


    def route_moderation(state: BasicBotState) -> Literal["help", "moderation"]:
        flag: ModerationFlag = state["moderation_flag"]
        return "moderation" if flag.verdict == "flagged" else "help"


    builder = StateGraph(BasicBotState)

    builder.add_node("reset_state", reset_state)
    builder.add_node("moderation_check", create_moderation_check(moderation_llm))
    builder.add_node("moderation", moderation_graph)
    builder.add_node("help", help_graph)

    builder.add_edge(START, "reset_state")
    builder.add_edge("reset_state", "moderation_check")
    builder.add_conditional_edges("moderation_check", route_moderation)
    builder.add_edge("moderation", END)
    builder.add_edge("help", END)

    return builder.compile(checkpointer=checkpointer)
