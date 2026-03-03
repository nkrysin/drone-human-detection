import discord
import datetime as dt
from app.notifications.core.constants import (
    DATE_FORMAT_EU,
    DATE_FORMAT_US,
    DATE_FORMAT_LABEL_EU,
    DATE_FORMAT_LABEL_US,
)
from .dependencies import repo


def _set_date(channel_id: str, date_format: str) -> str:
    profile = repo.get_profile_by_discord_channel(channel_id)
    if profile is None:
        return "❌ Function Error No profile found. Use /start first."

    profile.date_format = date_format
    repo.save_profile(profile)

    now = dt.datetime.now()
    selected_example = now.strftime(date_format)

    message = f"✅ Date format selected:\n📅 `{selected_example}`"
    return message

class AuthView(discord.ui.View):
    def __init__(self, channel_id: str, guild: discord.Guild | None, user: discord.User):
        super().__init__(timeout=180)
        self.channel_id = channel_id
        self.guild = guild
        self.user = user

    @discord.ui.button(label="🆕 Register (Create New Profile)", style=discord.ButtonStyle.primary, row=0)
    async def register_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        profile = repo.create_profile()
        profile_id = profile.id

        chat_info = {
            'chat_id': self.channel_id,
            'chat_type': "guild" if self.guild else "dm",
            'chat_title': f"{self.guild.name}/{interaction.channel.name}" if self.guild else None,
            'added_by': str(self.user.id)
        }

        success, message = repo.link_discord_chat_to_profile(profile, chat_info)
        if not success:
            await interaction.response.edit_message(
                content=f"❌ Failed to register: {message}",
                view=None,
            )
            return

        message = (
            f"✅ **Registration Successful!**\n\n"
            f"Your Profile ID: `{profile_id}`\n\n"
            f"**Save this ID** to link other chats/bots to this profile.\n\n"
            f"Use /settings to configure notifications."
        )
        await interaction.response.edit_message(
            content=message,
            view=None,
        )

    @discord.ui.button(label="🔑 Login (Enter Profile ID)", style=discord.ButtonStyle.primary, row=0)
    async def login_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = ProfileIDModal(self.channel_id, self.guild, self.user)
        await interaction.response.send_modal(modal)

class ProfileIDModal(discord.ui.Modal, title="🔑 Login with Profile ID"):

    profile_id_input = discord.ui.TextInput(
        label="Profile ID",
        placeholder="Enter your Profile ID",
        required=True,
        max_length=5,
    )

    def __init__(self, channel_id: str, guild: discord.Guild | None, user: discord.User):
        super().__init__()
        self.channel_id = channel_id
        self.guild = guild
        self.user = user

    async def on_submit(self, interaction: discord.Interaction):
        try:
            profile_id = int(self.profile_id_input.value.strip())
        except ValueError:
            await interaction.response.send_message(
                "❌ Invalid Profile ID. Please enter a number.",
                ephemeral=True
            )
            return

        profile = repo.get_profile(profile_id)

        if not profile:
            await interaction.response.send_message(
                f"❌ Profile ID `{profile_id}` not found.\n\n"
                "Please check the ID and try again, or use /start to register.",
                ephemeral=True
            )
            return

        chat_info = {
            'chat_id': self.channel_id,
            'chat_type': "guild" if self.guild else "dm",
            'chat_title': f"{self.guild.name}/{interaction.channel.name}" if self.guild else None,
            'added_by': str(self.user.id)
        }

        success, message = repo.link_discord_chat_to_profile(profile, chat_info)
        if not success:
            await interaction.response.send_message(
                f"❌ Failed to link channel: {message}",
                ephemeral=True
            )
            return

        message = (
            f"✅ **Login Successful!**\n\n"
            f"This channel has been linked to Profile ID: `{profile_id}`\n\n"
            f"Use /settings to configure notifications."
        )

        await interaction.response.send_message(message, ephemeral=True)

class DateFormatView(discord.ui.View):
    def __init__(self, channel_id: str, user_id: str):
        super().__init__(timeout=180)
        self.channel_id = channel_id
        self.user_id = user_id

    def _check_access(self, interaction: discord.Interaction) -> bool:
        return str(interaction.user.id) == self.user_id

    @discord.ui.button(label=DATE_FORMAT_LABEL_EU, style=discord.ButtonStyle.primary, row=0)
    async def eu_format_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self._check_access(interaction):
            await interaction.response.send_message(
                "❌ Access denied. Only the user who registered this channel can change settings.",
                ephemeral=True
            )
            return

        message = _set_date(self.channel_id, DATE_FORMAT_EU)
        await interaction.response.edit_message(
            content=message,
            view=None,
        )

    @discord.ui.button(label=DATE_FORMAT_LABEL_US, style=discord.ButtonStyle.primary, row=1)
    async def us_format_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self._check_access(interaction):
            await interaction.response.send_message(
                "❌ Access denied. Only the user who registered this channel can change settings.",
                ephemeral=True
            )
            return

        message = _set_date(self.channel_id, DATE_FORMAT_US)
        await interaction.response.edit_message(
            content=message,
            view=None,
        )

    @discord.ui.button(label="🔙 Go back", style=discord.ButtonStyle.secondary, row=2)
    async def back_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            content="Cancelled.",
            view=None,
        )


class SettingsView(discord.ui.View):
    def __init__(self, channel_id: str, user_id: str):
        super().__init__(timeout=180)
        self.channel_id = channel_id
        self.user_id = user_id

        current_chat = repo.get_discord_chat(channel_id)
        enabled = current_chat.is_enabled if current_chat is not None else False

        for item in self.children:
            if isinstance(item, discord.ui.Button) and item.custom_id == "toggle":
                item.label = "🔕 Turn off" if enabled else "🔔 Turn on"

    def _check_access(self, interaction: discord.Interaction) -> bool:
        return str(interaction.user.id) == self.user_id

    @discord.ui.button(label="🕓 Date Format", style=discord.ButtonStyle.primary, row=0)
    async def date_format_style(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self._check_access(interaction):
            await interaction.response.send_message(
                "❌ Access denied. Only the user who registered this channel can change settings.",
                ephemeral=True
            )
            return

        view = DateFormatView(self.channel_id, self.user_id)
        await interaction.response.edit_message(
            content="Choose date format:",
            view=view,
        )

    @discord.ui.button(style=discord.ButtonStyle.secondary, row=1, custom_id="toggle")
    async def toggle_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self._check_access(interaction):
            await interaction.response.send_message(
                "❌ Access denied. Only the user who registered this channel can change settings.",
                ephemeral=True
            )
            return

        current_chat = repo.get_discord_chat(self.channel_id)
        if not current_chat:
            await interaction.response.send_message("❌ Chat not found", ephemeral=True)
            return

        new_enabled = not current_chat.is_enabled
        success, msg = repo.update_chat_enabled_status(self.channel_id, 'discord', new_enabled)

        if not success:
            await interaction.response.send_message(f"❌ {msg}", ephemeral=True)
            return

        button.label = "🔕 Turn off" if new_enabled else "🔔 Turn on"

        await interaction.response.edit_message(
            content=f"🔄 Notifications are now: **{'✅ ON' if new_enabled else '❌ OFF'}**",
            view=self,
        )

    @discord.ui.button(label="🗑 Delete profile", style=discord.ButtonStyle.danger, row=2)
    async def delete_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self._check_access(interaction):
            await interaction.response.send_message(
                "❌ Access denied. Only the user who registered this channel can delete the profile.",
                ephemeral=True
            )
            return

        profile = repo.get_profile_by_discord_channel(self.channel_id)
        if not profile:
            return

        profile_id = profile.id

        success, msg = repo.remove_chat_from_profile(profile, self.channel_id, 'discord')
        if not success:
            await interaction.response.send_message(f"❌ {msg}", ephemeral=True)
            return

        if not repo.profile_has_chats(profile_id):
            repo.delete_profile(profile_id)
            message = (
                "🗑️ **Profile Deleted**\n\n"
                "Your profile and all settings have been removed.\n"
                "Use /start to create a new profile."
            )
        else:
            message = (
                "🗑️ **Chat Unlinked**\n\n"
                "This chat has been removed from your profile.\n"
                f"Profile ID `{profile_id}` still exists with other linked chats.\n\n"
                "Use /start to reconnect."
            )

        await interaction.response.edit_message(
            content=message,
            view=None,
        )

    @discord.ui.button(label="❌ Close", style=discord.ButtonStyle.secondary, row=3)
    async def close_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            content="Settings closed.", view=None
        )

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True