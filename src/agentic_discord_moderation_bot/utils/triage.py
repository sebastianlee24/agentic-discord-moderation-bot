from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import Runnable, RunnableConfig

from agentic_discord_moderation_bot.utils.model import TriageDecision
from agentic_discord_moderation_bot.utils.state import BasicBotState


def create_triage(triage_llm: Runnable):
    async def triage(state: BasicBotState, config: RunnableConfig) -> dict:
        system = SystemMessage(
            content=(
                "You are a Discord bot assistant named Ganyu. A message has passed moderation and needs routing. "
                "Determine whether the message is a question directed at the bot that warrants a reply, "
                "a command instructing the bot to take a moderation action, "
                "or general chat that requires no bot action. "
                "A question is directed at the bot if it explicitly mentions the bot or is asking for general information. "
                "Examples: 'Hey Ganyu, can you help me with my homework?' -> question, mentions your name | "
                "'What is the capital of France?' -> question, general information | "
                "'Sean, do you know what time it is?' -> question, easily answerable by the bot despite naming someone else | "
                "'Where did you get that shirt?' -> none, likely directed at a human in the chat\n"
                "A command is an instruction for moderation action e.g. kicking, warning, timeout, ban, delete message, etc."
            )
        )
        result = await triage_llm.ainvoke(
            [system, HumanMessage(content=state["messages"][-1].content)]
        )
        return {"triage_result": TriageDecision.model_validate(result)}

    return triage
