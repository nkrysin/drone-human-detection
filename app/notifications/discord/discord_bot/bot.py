import os
from dotenv import load_dotenv
import discord
from discord import app_commands
from app.notifications.discord.discord_bot.handler import setup_commands
from .dependencies import repo

load_dotenv()

DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
if not DISCORD_BOT_TOKEN:
    raise RuntimeError("DISCORD_BOT_TOKEN is not set")


class DiscordBot(discord.Client):
    def __init__(self, *, intents: discord.Intents):
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        """Called when the bot is ready to start syncing commands"""
        await setup_commands(self, self.tree)
        # Sync commands globally (can take up to 1 hour to propagate)
        await self.tree.sync()
        print("[Discord Bot] Commands synced")

    async def on_ready(self):
        """Called when bot is ready"""
        print(f"[Discord Bot] Logged in as {self.user} (ID: {self.user.id})")
        print(f"[Discord Bot] Connected to {len(self.guilds)} guild(s)")

    async def on_guild_channel_delete(self, channel: discord.abc.GuildChannel):
        """Called when a guild channel is deleted"""
        channel_id = str(channel.id)
        profile = repo.get_profile_by_discord_channel(channel_id)
        if profile:
            profile_id = profile.id  # Save ID before session closes
            # Remove this channel from the profile
            success, msg = repo.remove_chat_from_profile(profile, channel_id, 'discord')
            if success:
                if not repo.profile_has_chats(profile_id):
                    repo.delete_profile(profile_id)
                    print(f"[Discord Bot] Profile {profile_id} deleted (no chats remaining)")
                else:
                    print(f"[Discord Bot] Channel unlinked: {channel.name} (ID: {channel.id})")
            else:
                print(f"[Discord Bot] Failed to remove channel: {msg}")

    async def on_guild_remove(self, guild: discord.Guild):
        """Called when bot is removed from a guild"""
        # Clean up all channels from this guild in all profiles
        all_profiles = repo.all_profiles()
        removed_count = 0

        for profile in all_profiles:
            profile_id = profile.id
            all_chats = list(profile.chats) if profile.chats else []
            discord_chats = [chat for chat in all_chats if chat.platform == 'discord']

            chats_to_remove = [
                chat for chat in discord_chats
                if chat.chat_type == "guild" and chat.chat_title and guild.name in chat.chat_title
            ]

            for chat in chats_to_remove:
                success, msg = repo.remove_chat_from_profile(profile, chat.chat_id, 'discord')
                if success:
                    removed_count += 1

            if chats_to_remove:
                if not repo.profile_has_chats(profile_id):
                    repo.delete_profile(profile_id)
                    print(f"[Discord Bot] Profile {profile_id} deleted (no chats remaining)")

        print(f"[Discord Bot] Bot removed from guild {guild.name} (ID: {guild.id}), removed {removed_count} channel(s)")


def run_bot():
    """Run the Discord bot"""
    intents = discord.Intents.default()
    intents.message_content = True  # Required for reading message content
    intents.guilds = True  # Required for guild events
    intents.members = False  # Not needed for basic functionality

    bot = DiscordBot(intents=intents)
    bot.run(DISCORD_BOT_TOKEN)


if __name__ == "__main__":
    run_bot()