from typing import Literal

from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import BaseTool
from langchain_tavily import TavilySearch
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.graph import StateGraph, START, END
from langgraph.graph.state import CompiledStateGraph

from agentic_discord_moderation_bot.utils.state import BasicBotState
from agentic_discord_moderation_bot.utils.model import ModerationFlag, ModerationOutcome, TriageDecision
from agentic_discord_moderation_bot.utils.moderation import create_moderation_check
from agentic_discord_moderation_bot.utils.moderation_agent import create_moderation_agent, handle_moderation
from agentic_discord_moderation_bot.utils.triage import create_triage


# Functions
# triage - determines which general workflow to follow (e.g. answer question, moderate, etc.)
# analyze_question - determines whether to answer a question directly or use tools
# analyze_moderation - determines which moderation actions to take, if any
# synthesize_response - generates a response to the user based on the current state


def create_questions_agent(llm: BaseChatModel, search_tool: BaseTool | None = None):
    if search_tool is None:
        search_tool = TavilySearch(max_results=3, include_answer=True)
    return create_agent(
        llm,
        tools=[search_tool],
        system_prompt=(
            "You are a helpful assistant tasked with answering general questions. "
            "Provide concise and accurate responses, using tools when necessary. "
            "Use Tavily search to find current or factual information. "
            "Limit answers to generally 30 words, up to 80 if the answer is complex."
        ),
    )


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
    triage_llm = llm.with_structured_output(TriageDecision)
    questions_agent = create_questions_agent(llm)
    moderation_agent = create_moderation_agent(llm)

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


    def route_moderation(state: BasicBotState) -> Literal["triage", "handle_violation"]:
        flag: ModerationFlag = state["moderation_flag"]
        return "handle_violation" if flag.verdict == "flagged" else "triage"


    async def handle_violation(state: BasicBotState, config: RunnableConfig) -> dict:
        message = config["configurable"]["message_ctx"]
        outcome = ModerationOutcome(verdict=state["moderation_flag"])
        await handle_moderation(moderation_agent, message, outcome)
        return {"moderation_outcome": outcome}


    def route_triage(state: BasicBotState) -> Literal["analyze_question", "synthesize_response", "__end__"]:
        result = state["triage_result"]
        if result.path == "none" or result.confidence < 0.75:
            return END
        if result.path == "question":
            return "analyze_question"
        return "synthesize_response"  # moderation_command


    async def synthesize_response(state: BasicBotState) -> BasicBotState:
        state_summary = {
            k: (v.model_dump() if hasattr(v, "model_dump") else v)
            for k, v in state.items()
            if k != "messages"
        }
        system = SystemMessage(
            content=(
                "You are a Discord moderation assistant. "
                "Generate a concise, friendly reply to send to the user based on the conversation and state below. "
                "Respond helpfully to their message. "
                "Do not be eager. Don't ask for followup. Just answer the question.\n\n"
                f"State: {state_summary}"
            )
        )
        result = await llm.ainvoke([system] + list(state["messages"]))
        last_message = state["messages"][-1]
        answer_id = (
            last_message.id
            if state["triage_result"] and state["triage_result"].path == "question"
            and isinstance(last_message, AIMessage)
            else None
        )
        return {
            "response": result.content,
            "messages": AIMessage(content=result.content, id=answer_id),
        }


    builder = StateGraph(BasicBotState)

    builder.add_node("reset_state", reset_state)
    builder.add_node("moderation_check", create_moderation_check(moderation_llm))
    builder.add_node("handle_violation", handle_violation)
    builder.add_node("triage", create_triage(triage_llm))
    builder.add_node("analyze_question", questions_agent)
    builder.add_node("synthesize_response", synthesize_response)

    builder.add_edge(START, "reset_state")
    builder.add_edge("reset_state", "moderation_check")
    builder.add_conditional_edges("moderation_check", route_moderation)
    builder.add_edge("handle_violation", END)
    builder.add_conditional_edges("triage", route_triage)
    builder.add_edge("analyze_question", "synthesize_response")
    builder.add_edge("synthesize_response", END)

    return builder.compile(checkpointer=checkpointer)
