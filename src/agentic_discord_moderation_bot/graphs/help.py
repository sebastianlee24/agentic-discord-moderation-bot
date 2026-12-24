from typing import Literal

from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, SystemMessage
from langchain_core.tools import BaseTool
from langchain_tavily import TavilySearch
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from agentic_discord_moderation_bot.utils.model import TriageDecision
from agentic_discord_moderation_bot.utils.state import BasicBotState
from agentic_discord_moderation_bot.utils.triage import create_triage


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


def create_help_graph(llm: BaseChatModel) -> CompiledStateGraph:
    triage_llm = llm.with_structured_output(TriageDecision)
    questions_agent = create_questions_agent(llm)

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
    builder.add_node("triage", create_triage(triage_llm))
    builder.add_node("analyze_question", questions_agent)
    builder.add_node("synthesize_response", synthesize_response)

    builder.add_edge(START, "triage")
    builder.add_conditional_edges("triage", route_triage)
    builder.add_edge("analyze_question", "synthesize_response")
    builder.add_edge("synthesize_response", END)

    return builder.compile(checkpointer=False)
