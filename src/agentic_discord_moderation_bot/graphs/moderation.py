from langchain.agents.structured_output import StructuredOutputError
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AnyMessage
from langchain_core.runnables import Runnable
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from openai import OpenAIError
from pydantic import ValidationError

from agentic_discord_moderation_bot.utils.model import ModerationOutcome, SeverityAssessment
from agentic_discord_moderation_bot.utils.moderation_agent import create_moderation_agent, handle_moderation
from agentic_discord_moderation_bot.utils.severity_agent import severity_evidence_message
from agentic_discord_moderation_bot.utils.state import ReaderContext, ReaderState


def create_assess_severity(severity_agent: Runnable):
    async def assess_severity(state: ReaderState) -> dict[str, SeverityAssessment]:
        flag = state["moderation_flag"]
        if flag.verdict != "flagged":
            raise ValueError("Severity assessment requires a flagged verdict")
        evidence = severity_evidence_message(state["current_message"], flag.reason, state["recent_history"])

        try:
            result = await severity_agent.ainvoke({"messages": [evidence]})
            assessment = SeverityAssessment.model_validate(result.get("structured_response"), from_attributes=True)
        except (OpenAIError, StructuredOutputError, ValidationError):
            assessment = None

        if assessment is None or assessment.result == "failed":
            assessment = SeverityAssessment(result="failed", failure_code="assessment_error")
        return {"severity_assessment": assessment}

    return assess_severity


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
    return builder.compile()
