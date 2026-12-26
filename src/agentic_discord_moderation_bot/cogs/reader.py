import asyncio
import logging
from collections import defaultdict, deque
from dataclasses import dataclass, field

import discord
from discord.ext import commands
from langchain_core.messages import AIMessage, HumanMessage

from agentic_discord_moderation_bot.utils.AgentBot import AgentBot
from agentic_discord_moderation_bot.graphs.reader import create_graph
from agentic_discord_moderation_bot.storage.messages import record_receipt
from agentic_discord_moderation_bot.utils.state import ReaderContext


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

    def _accepts_message(self, message: discord.Message) -> bool:
        return (
            isinstance(message.channel, discord.TextChannel)
            and message.author != self.bot.user
            and not message.author.bot
        )

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        guild = message.guild
        if not self._accepts_message(message) or guild is None:
            return

        conversation = self._conversations[message.channel.id]
        async with conversation.lock:
            try:
                recorded = await record_receipt(
                    self.bot.reader_database,
                    message_id=message.id,
                    guild_id=guild.id,
                    channel_id=message.channel.id,
                    author_id=message.author.id,
                    created_at=round(message.created_at.timestamp() * 1_000),
                    content=message.content,
                )
            except Exception:
                logger.exception("Could not record Reader receipt for message %s", message.id)
                return

            if recorded:
                await self._process_message(message, conversation.history)

    async def test_entrypoint_on_message(self, message: discord.Message) -> None:
        """Run the Reader workflow without SQLite for tests and evaluations."""
        if not self._accepts_message(message):
            return

        conversation = self._conversations[message.channel.id]
        async with conversation.lock:
            await self._process_message(message, conversation.history)

    async def _process_message(
        self,
        message: discord.Message,
        history: deque[HumanMessage | AIMessage],
    ) -> None:
        recent_history = [entry.model_copy(deep=True) for entry in history]
        history.append(HumanMessage(content=message.content))

        result = await self.graph.ainvoke(
            {
                "current_message": message.content,
                "recent_history": recent_history,
            },
            context=ReaderContext(message=message, bot_user=self.bot.user),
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
