from __future__ import annotations
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from telegram.ext import ContextTypes
from .dependencies import repo
import datetime as dt
from app.notifications.core.constants import (
    DATE_FORMAT_EU,
    DATE_FORMAT_US,
    DATE_FORMAT_LABEL_EU,
    DATE_FORMAT_LABEL_US,
)

MAIN_KEYBOARD = ReplyKeyboardMarkup(
    [
        [KeyboardButton("⚙️ Settings"), KeyboardButton("ℹ️ Help")],
    ],
    resize_keyboard=True,
    is_persistent=True,
)




async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):

    query = update.callback_query
    await query.answer()

    chat = update.effective_chat
    tg_user = update.effective_user
    data = query.data

    if data == "auth_register":
        # new profile
        profile = repo.create_profile()
        profile_id = profile.id

        chat_info = {
            'chat_id': str(chat.id),
            'chat_type': chat.type,
            'chat_title': chat.title,
            'added_by': str(tg_user.id) if tg_user else None
        }

        success, message = repo.link_telegram_chat_to_profile(profile, chat_info)
        if not success:
            await query.edit_message_text(
                f"❌ Failed to register: {message}",
                parse_mode="Markdown"
            )
            return

        # Update language code
        profile = repo.get_profile(profile_id)
        profile.language_code = tg_user.language_code if tg_user else None
        repo.save_profile(profile)

        message = (
            f"✅ **Registration Successful!**\n\n"
            f"Your Profile ID: `{profile_id}`\n\n"
            f"**Save this ID** to link other chats/bots to this profile.\n\n"
            f"Use /settings to configure notifications."
        )
        await query.edit_message_text(
            message,
            parse_mode="Markdown"
        )
        if chat.type == "private":
            await query.message.reply_text(
                "Use the buttons below to navigate:",
                reply_markup=MAIN_KEYBOARD,
            )
        return

    if data == "auth_login":
        # ask for profile id
        context.user_data['awaiting_profile_id'] = True
        await query.edit_message_text(
            "🔑 **Login**\n\n"
            "Please enter your Profile ID:",
            parse_mode="Markdown"
        )
        return




    chat_id = str(chat.id)
    profile = repo.get_profile_by_telegram_chat(chat_id)
    if profile is None:
        await query.edit_message_text(
            "❌ No profile found. Please send /start first."
        )
        return

    # delete
    if data == "settings_delete":
        current_chat = repo.get_telegram_chat(chat_id)
        if current_chat and current_chat.added_by and tg_user and current_chat.added_by != str(tg_user.id):
            await query.answer(
                "❌ Access denied. Only the user who registered this chat can delete the profile.",
                show_alert=True
            )
            return

        success, msg = repo.remove_chat_from_profile(profile, chat_id, 'telegram')
        if not success:
            await query.answer(f"❌ {msg}", show_alert=True)
            return

        if not repo.profile_has_chats(profile.id):
            repo.delete_profile(profile.id)
            message = (
                "🗑️ **Profile Deleted**\n\n"
                "Your profile and all settings have been removed.\n"
                "Use /start to create a new profile."
            )
        else:
            message = (
                "🗑️ **Chat Unlinked**\n\n"
                "This chat has been removed from your profile.\n"
                f"Profile ID `{profile.id}` still exists with other linked chats.\n\n"
                "Use /start to reconnect."
            )

        await query.edit_message_text(
            message,
            parse_mode="Markdown",
        )
        if chat.type == "private":
            await query.message.reply_text(
                "👋 Goodbye!",
                reply_markup=ReplyKeyboardRemove()
            )
        return


    # on/off
    if data == "settings_toggle":
        current_chat = repo.get_telegram_chat(chat_id)

        if current_chat is None:
            await query.edit_message_text(
                "❌ Chat not found in your profile. Please use /start again.",
                parse_mode="Markdown",
            )
            return

        if current_chat.added_by and tg_user and current_chat.added_by != str(tg_user.id):
            await query.answer(
                "❌ Access denied. Only the user who registered this chat can change settings.",
                show_alert=True
            )
            return

        new_enabled = not current_chat.is_enabled
        success, msg = repo.update_chat_enabled_status(chat_id, 'telegram', new_enabled)

        if not success:
            await query.edit_message_text(f"❌ {msg}", parse_mode="Markdown")
            return

        await query.edit_message_text(
            f"🔄 Notifications for this chat are now: *{'✅ ON' if new_enabled else '❌ OFF'}*",
            parse_mode="Markdown",
        )
        return

    # go back (close settings)
    if data == "go_back":
        await query.delete_message()
        return

    # date format
    if data == "settings_date":
        current_chat = repo.get_telegram_chat(chat_id)
        if current_chat and current_chat.added_by and tg_user and current_chat.added_by != str(tg_user.id):
            await query.answer(
                "❌ Access denied. Only the user who registered this chat can change settings.",
                show_alert=True
            )
            return

        now = dt.datetime.now()
        eu_example = now.strftime(DATE_FORMAT_EU)
        us_example = now.strftime(DATE_FORMAT_US)

        keyboard = [
            [InlineKeyboardButton(f"{DATE_FORMAT_LABEL_EU}: {eu_example}", callback_data="date_eu")],
            [InlineKeyboardButton(f"{DATE_FORMAT_LABEL_US}: {us_example}", callback_data="date_us")],
            [InlineKeyboardButton("🔙 Go back", callback_data="go_back")],
        ]
        await query.edit_message_text(
            "Choose date format:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return

    if data in ("date_eu", "date_us"):
        current_chat = repo.get_telegram_chat(chat_id)
        if current_chat and current_chat.added_by and tg_user and current_chat.added_by != str(tg_user.id):
            await query.answer(
                "❌ Access denied. Only the user who registered this chat can change settings.",
                show_alert=True
            )
            return

    if data == "date_eu":
        profile.date_format = DATE_FORMAT_EU
        selected_format = DATE_FORMAT_EU
    elif data == "date_us":
        profile.date_format = DATE_FORMAT_US
        selected_format = DATE_FORMAT_US
    else:
        return

    profile.updated_at = dt.datetime.now(dt.UTC)
    repo.save_profile(profile)

    now = dt.datetime.now()
    selected_example = now.strftime(selected_format)

    await query.edit_message_text(
        f"✅ Date format selected:\n📅 `{selected_example}`",
        parse_mode="Markdown"
    )
    return

