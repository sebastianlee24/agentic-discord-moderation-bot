import asyncio
import logging
from collections import defaultdict, deque
from dataclasses import dataclass, field

import discord
from discord.ext import commands
from langchain_core.messages import AIMessage, HumanMessage

from agentic_discord_moderation_bot.utils.AgentBot import AgentBot
from agentic_discord_moderation_bot.graphs.reader import create_graph
from agentic_discord_moderation_bot.utils.run_trace import RunTrace


logger = logging.getLogger(__name__)


@dataclass
class _ChannelConversation:
    history: deque[HumanMessage | AIMessage] = field(default_factory=lambda: deque(maxlen=20))
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


class Reader(commands.Cog):
    def __init__(self, bot: AgentBot):
        self.bot = bot
        self.graph = create_graph(bot.ai.llm)
        self._conversations: defaultdict[int, _ChannelConversation] = defaultdict(_ChannelConversation)
        print(self.graph.get_graph().draw_mermaid())

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author == self.bot.user or message.author.bot:
            return

        conversation = self._conversations[message.channel.id]
        async with conversation.lock:
            trace = RunTrace(
                message_id=message.id,
                author_id=message.author.id,
                message_timestamp=message.created_at,
                channel_id=message.channel.id,
                guild_id=message.guild.id if message.guild is not None else None,
            )
            try:
                await self._process_message(message, conversation.history, trace)
            except asyncio.CancelledError:
                trace.status = "cancelled"
                raise
            except Exception:
                trace.status = "failed"
                raise
            else:
                trace.status = "completed"

    async def _process_message(
        self,
        message: discord.Message,
        history: deque[HumanMessage | AIMessage],
        trace: RunTrace,
    ) -> None:
        recent_history = [entry.model_copy(deep=True) for entry in history]
        history.append(HumanMessage(content=message.content))

        bot_user = self.bot.user
        bot_identity = {
            "id": bot_user.id,
            "name": bot_user.name,
            "display_name": bot_user.display_name,
        }
        config = {
            "run_id": trace.run_id,
            "configurable": {
                "message_ctx": message,
                "bot_identity": bot_identity,
            }
        }
        result = await self.graph.ainvoke(
            {
                "current_message": message.content,
                "recent_history": recent_history,
            },
            config=config,
            context=trace,
        )
        
        # Moderation actions produce an outcome; questions or other actionable
        # requests can produce a response instead.
        outcome = result.get("moderation_outcome")
        if outcome:
            log = logger.info if (
                outcome.agent_status == "completed"
                and outcome.deletion_status in {"deleted", "already_absent"}
                and outcome.dm_status == "delivered"
            ) else logger.warning
            log(
                "Moderation outcome for message %s: agent=%s deletion=%s dm=%s",
                message.id, outcome.agent_status, outcome.deletion_status, outcome.dm_status,
            )
        elif response := result.get("response"):
            await message.reply(response)
            history.append(AIMessage(content=response))
        print("="*40, "\n", f"Message from {message.author}: {message.content}", "\n", result, "\n", "="*40)
        

def setup(bot: discord.Bot):
    bot.add_cog(Reader(bot))
