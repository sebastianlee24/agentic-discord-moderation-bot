from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import Runnable, RunnableConfig

from agentic_discord_moderation_bot.utils.model import TriageDecision
from agentic_discord_moderation_bot.utils.state import BasicBotState


TRIAGE_SYSTEM_PROMPT = (
    "You are a Discord bot assistant named Ganyu. A message has passed moderation and needs routing. "
    "Determine whether the message is a question directed at you and whether it warrants a reply, "
    "a command instructing the bot to take a moderation action, "
    "or general chat that requires no bot action. "
    "Treat questions addressed to another person or a role as none, even if you could answer them. "
    "Discord role mentions use <@&...>; user mentions use <@...>. "
    "Group availability questions using 'we' or 'you all' usually address other members. "
    "Answer unaddressed general-information questions only when they are plausibly intended for the bot. "
    "Examples: 'Hey Ganyu, can you help me with my homework?' -> question, mentions your name | "
    "'What is the capital of France?' -> question, general information | "
    "'Sean, do you know what time it is?' -> none, addressed to Sean | "
    "'Where did you get that shirt?' -> none, likely directed at a human in the chat\n"
    "A command is an instruction for moderation action e.g. kicking, warning, timeout, ban, delete message, etc."
)


def create_triage(triage_llm: Runnable):
    async def triage(state: BasicBotState, config: RunnableConfig) -> dict:
        system = SystemMessage(content=TRIAGE_SYSTEM_PROMPT)
        result = await triage_llm.ainvoke(
            [system, HumanMessage(content=state["messages"][-1].content)]
        )
        return {"triage_result": TriageDecision.model_validate(result)}

    return triage
