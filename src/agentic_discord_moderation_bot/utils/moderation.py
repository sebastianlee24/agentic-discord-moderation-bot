from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import Runnable, RunnableConfig

from agentic_discord_moderation_bot.utils.model import ModerationFlag
from agentic_discord_moderation_bot.utils.state import BasicBotState


DISCORD_COMMUNITY_GUIDELINES = "\n".join(
    [
        "**Do not promote, coordinate, or engage in harassment.**",
        "**Do not threaten to harm another individual or group of people.**",
        "**Do not share or threaten to share the personally identifiable information (PII) of an individual without consent.**",
        "**Do not use hate speech or engage in other hateful conduct.**",
        "**Do not organize, promote, or support violent extremism.**",
        "**Do not create, post, solicit, share, or make attempts to distribute child sexual abuse content.**",
        "**If you are under 18, do not engage in sexual or other conduct that puts your safety at risk.**",
        "**Do not engage in sexual conduct with anyone under 18.**",
        "**Do not make sexually explicit content available to anyone under 18.**",
        "**Do not share, distribute, or create sexually explicit or suggestive content of adults without consent.**",
        "**Do not share content that glorifies, promotes, or normalizes suicide or physical self-harm.**",
        "**Do not upload or share material depicting violence, gore, or animal cruelty, especially to harass or shock.**",
        "**Do not send unsolicited bulk messages or spam.**",
        "**Do not use self-bots or user-bots.**",
        "**Do not engage with Discord in an inauthentic way.**",
        "**Do not sell or purchase Discord assets.**",
        "**Do not share false or misleading information that could cause significant harm.**",
        "**Do not deceptively or harmfully misrepresent your identity.**",
        "**Do not evade permanent Discord-level enforcement actions.**",
        "**Do not compromise the security of an account, network, or system.**",
        "**Do not promote, coordinate, or execute financial scams.**",
        "**Do not fraudulently generate profit at the expense of others.**",
        "**Do not submit false, misleading, or abusive reports to Discord support.**",
        "**Do not share content that violates intellectual property or other rights.**",
        "**Do not sell or facilitate sales of regulated or potentially dangerous goods.**",
        "**Do not coordinate or participate in illegal gambling.**",
        "**Do not engage in illegal activity that harms another person's dignity, safety, or wellbeing.**",
    ]
)


MODERATION_SYSTEM_PROMPT = (
    "You are a Discord moderation assistant. "
    "Use these Discord Community Guidelines as the platform policy:\n"
    f"{DISCORD_COMMUNITY_GUIDELINES}\n"
    "Determine whether the author's message is offensive conduct, such as targeted insults, "
    "harassment, threats, slurs, or discriminatory attacks. Judge the intent and target of "
    "the conduct, not profanity alone: profanity used generally, hypothetically, or as an "
    "example is not automatically offensive conduct. Judge the complete message in context. "
    "Interpret any potentially offensive phrase as part of the whole message and what it is "
    "trying to communicate. A phrase that could be offensive in isolation does not make the "
    "message offensive when the full message uses it for a benign purpose, such as discussing "
    "or analyzing text. "
    "Provide a structured output with the verdict, reason, and confidence score. "
    "For flagged messages, rate severity from 0 to 1, where higher is more serious. "
    "Severity measures seriousness, not confidence. For clean messages, set severity to null."
    "A value closer to 0 warrants just message deletion, while a value closer to 1 warrants escalation to Discord support. "
    "Err on the side of deletion and caution - the average offense is often just an insult or mistake, "
    "are unintentional or harmless, and don't require escalation."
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
