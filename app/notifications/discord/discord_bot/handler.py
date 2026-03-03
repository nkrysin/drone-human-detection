import discord
import datetime as dt

from discord import app_commands

from app.notifications.core.constants import DATE_FORMAT_DEFAULT
from .dependencies import repo
from .views import SettingsView, AuthView


async def setup_commands(bot: discord.Client, tree: app_commands.CommandTree):
    @tree.command(name="start", description="Start bot and register for notifications")
    async def start(interaction: discord.Interaction):
        # личка
        user = interaction.user
        # канал
        channel = interaction.channel
        guild = interaction.guild

        channel_id = str(channel.id)
        profile = repo.get_profile_by_discord_channel(channel_id)

        if profile:
            chat_info = repo.get_discord_chat(channel_id)
            if chat_info and chat_info.added_by == str(user.id):
                message = (
                    f"✅ This channel is already registered!\n\n"
                    f"**Your Profile ID:** `{profile.user_id}`\n\n"
                    f"Use /settings to configure notifications."
                )
            else:
                # Someone else registered this channel
                message = (
                    f"⚠️ This channel is already registered to Profile ID `{profile.user_id}`.\n\n"
                    f"Only one profile can be linked to a channel.\n\n"
                    f"If you need your own notifications, please:\n"
                    f"• Use a different channel, or\n"
                    f"• Send me a DM and use /start there for personal notifications"
                )
            await interaction.response.send_message(message, ephemeral=True)
            return

        view = AuthView(channel_id, guild, user)

        message = (
            "👋 Welcome to Notification Bot!\n\n"
            "**Register:** Create a new profile and get a unique ID\n"
            "**Login:** Link this channel to an existing profile\n\n"
            "Choose an option:"
        )
        await interaction.response.send_message(message, view=view, ephemeral=True)

    @tree.command(name="help", description="Show help information")
    async def help(interaction: discord.Interaction):
        message = (
            "ℹ️ **Help**\n\n"
            "Available commands:\n"
            f"• ⚙️ `/settings`: configure notifications\n"
            f"• ℹ️ `/help`: show this message\n"
        )
        await interaction.response.send_message(message)

    @tree.command(name="info", description="Show chat information")
    async def get_chat_id(interaction: discord.Interaction):
        channel = interaction.channel
        guild = interaction.guild
        if guild is None:
            message = (
                f"📋 *Chat Information*\n\n"
                f"**Type:** Direct Message\n"
                f"**Channel ID:** `{channel.id}`"
            )
        else:
            message = (
                f"📋 *Chat Information*\n\n"
                f"**Type:** Guild Channel\n"
                f"**Channel ID:** `{channel.id}`\n"
                f"**Channel Name:** {channel.name}\n"
                f"**Server:** {guild.name}\n"
                f"**Server ID:** `{guild.id}`"
            )
        await interaction.response.send_message(message)

    @tree.command(name="settings", description="Configure notification settings")
    async def settings(interaction: discord.Interaction):
        channel_id = str(interaction.channel.id)
        user = interaction.user
        profile = repo.get_profile_by_discord_channel(channel_id)

        if profile is None:
            await interaction.response.send_message(
                "❌ No notification profile found. Use /start first.",
                ephemeral=True,
            )
            return

        # Save date_format before session closes
        date_format = profile.date_format

        # Check access rights
        current_chat = repo.get_discord_chat(channel_id)
        if current_chat and current_chat.added_by != str(user.id):
            await interaction.response.send_message(
                f"❌ Access denied. This channel was registered by another user.\n\n"
                f"Only the user who registered the channel can change settings.\n\n"
                f"If you need your own notifications, send me a DM and use /start there.",
                ephemeral=True,
            )
            return

        # Save enabled status before session closes
        is_enabled = current_chat.is_enabled

        now = dt.datetime.now()
        if date_format:
            date_example = now.strftime(date_format)
        else:
            date_example = now.strftime(DATE_FORMAT_DEFAULT)

        text = (
            "⚙️ *Notification Settings*\n\n"
            f"*Date Format:* `{date_example}`\n"
            f"*Status:* {'✅ Enabled' if is_enabled else '❌ Disabled'}\n"
        )

        view = SettingsView(channel_id, str(user.id))

        # Update toggle button label based on current state
        for item in view.children:
            if isinstance(item, discord.ui.Button) and item.custom_id == "toggle":
                item.label = "🔕 Turn off" if is_enabled else "🔔 Turn on"

        await interaction.response.send_message(text, view=view)