import discord
import logging
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from agentic_discord_moderation_bot.utils.AgentBot import AgentBot

# Load environment variables
load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')
DEBUG_GUILDS_RAW = os.getenv('DEBUG_GUILDS', '')
DEBUG_GUILDS = [int(guild_id) for guild_id in DEBUG_GUILDS_RAW.split(',') if guild_id.strip()] or None
READER_DB_PATH = Path(os.getenv("READER_DB_PATH") or "data/reader.sqlite3")

init_cogs = ["cogs.query", "cogs.reader", "cogs.analytics"]
bot = AgentBot(
    cogs=init_cogs,
    intents=discord.Intents.all(),
    debug_guilds=DEBUG_GUILDS,
    reader_db_path=READER_DB_PATH,
)

@bot.slash_command(description="Ping the bot to check if it's online")
async def ping(ctx):
    await ctx.respond("Pong!")

# Run the bot
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout, force=True)
    bot.run(TOKEN)
