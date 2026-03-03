from __future__ import annotations
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ContextTypes
from app.notifications.core.constants import DATE_FORMAT_DEFAULT
from .dependencies import repo
import datetime as dt

MAIN_KEYBOARD = ReplyKeyboardMarkup(
    [
        [KeyboardButton("⚙️ Settings"), KeyboardButton("ℹ️ Help")],
    ],
    resize_keyboard=True,
    is_persistent=True,
)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    chat_id = str(chat.id)
    tg_user = update.effective_user

    profile = repo.get_profile_by_telegram_chat(chat_id)
    if profile:
        profile_id = profile.id
        chat_info = repo.get_telegram_chat(chat_id)
        if chat_info and tg_user and chat_info.added_by == str(tg_user.id):
            message = (
                f"✅ This chat is already registered!\n\n"
                f"**Your Profile ID:** `{profile_id}`\n\n"
                f"Use /settings to configure notifications."
            )
        else:
            message = (
                f"⚠️ This chat is already registered to Profile ID `{profile_id}`.\n\n"
                f"Only one profile can be linked to a chat.\n\n"
                f"If you need your own notifications, please:\n"
                f"• Use a different chat, or\n"
                f"• Send me a private message and use /start there for personal notifications"
            )
        await update.message.reply_text(
            message,
            reply_markup=MAIN_KEYBOARD if chat.type == "private" else None,
            parse_mode="Markdown"
        )
        return

    # registration
    keyboard = [
        [InlineKeyboardButton("🆕 Register (Create New Profile)", callback_data="auth_register")],
        [InlineKeyboardButton("🔑 Login (Enter Profile ID)", callback_data="auth_login")],
    ]

    message = (
        "👋 Welcome to Veles!\n\n"
        "**Registration:** Create a new profile and get a unique ID\n"
        "**Login:** Link this chat to an existing profile\n\n"
        "Choose an option:"
    )
    await update.message.reply_text(
        message,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "ℹ️ *Help*\n\n"
        "Use the buttons below to navigate:\n"
        "• ⚙️ *Settings*: configure notifications\n"
        "• ℹ️ *Help*: show this message",
        reply_markup=MAIN_KEYBOARD,
        parse_mode="Markdown"
    )

async def get_chat_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    info = (
        f"📋 *Chat Information*\n\n"
        f"*Type:* {chat.type}\n"
        f"*ID:* `{chat.id}`\n"
        f"*Title:* {chat.title or 'N/A'}\n"
    )
    await update.message.reply_text(info, parse_mode="Markdown")

async def settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    chat_id = str(chat.id)
    tg_user = update.effective_user

    profile = repo.get_profile_by_telegram_chat(chat_id)

    if profile is None:
        await update.message.reply_text(
            "❌ No notification profile found. Use /start first."
        )
        return

    date_format = profile.date_format

    current_chat = repo.get_telegram_chat(chat_id)
    if current_chat and tg_user and current_chat.added_by != str(tg_user.id):
        await update.message.reply_text(
            "❌ Access denied. This chat was registered by another user.\n\n"
            "Only the user who registered the chat can change settings.\n\n"
            "If you need your own notifications, send me a private message and use /start there.",
            parse_mode="Markdown"
        )
        return

    is_enabled = current_chat.is_enabled

    now = dt.datetime.now()
    if date_format:
        date_example = now.strftime(date_format)
    else:
        date_example = now.strftime(DATE_FORMAT_DEFAULT)

    message = (
        "⚙️ *Notification Settings*\n\n"
        f"*Date Format:* `{date_example}`\n"
        f"*Status:* {'✅ Enabled' if is_enabled else '❌ Disabled'}\n"
    )

    keyboard = [
        [
            InlineKeyboardButton("🕓 Date Format", callback_data="settings_date"),
        ],
        [
            InlineKeyboardButton(
                "🔕 Turn off" if current_chat.is_enabled else "🔔 Turn on",
                callback_data="settings_toggle",
            )
        ],
        [
            InlineKeyboardButton("🗑️ Delete & Stop Bot", callback_data="settings_delete"),
        ],
        [
            InlineKeyboardButton("❌ Close", callback_data="go_back"),
        ],
    ]

    await update.message.reply_text(
        message,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown",
    )

async def text_message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    chat = update.effective_chat
    tg_user = update.effective_user

    if context.user_data.get("awaiting_profile_id"):
        try:
            profile_id = int(text.strip())
        except ValueError:
            await update.message.reply_text(
                "❌ Invalid Profile ID. Please enter a number."
            )
            return

        profile = repo.get_profile(profile_id)

        if profile is None:
            await update.message.reply_text(
                f"❌ Profile ID `{profile_id}` not found.\n\n"
                "Please check the ID and try again, or use /start to register.",
                parse_mode="Markdown"
            )
            return

        chat_info = {
            'chat_id': str(chat.id),
            'chat_type': chat.type,
            'chat_title': chat.title,
            'added_by': str(tg_user.id) if tg_user else None
        }

        success, message = repo.link_telegram_chat_to_profile(profile, chat_info)
        if not success:
            context.user_data["awaiting_profile_id"] = False
            await update.message.reply_text(
                f"❌ Failed to link chat: {message}",
                parse_mode="Markdown"
            )
            return

        context.user_data["awaiting_profile_id"] = False

        message = (
            f"✅ **Login Successful!**\n\n"
            f"This chat has been linked to Profile ID: `{profile_id}`\n\n"
            f"Use /settings to configure notifications."
        )

        await update.message.reply_text(
            message,
            reply_markup=MAIN_KEYBOARD if chat.type == "private" else None,
            parse_mode="Markdown"
        )
        return

    if text == "⚙️ Settings":
        await settings(update, context)
    elif text == "ℹ️ Help":
        await help_command(update, context)
    else:
        await update.message.reply_text(
            "👇 Please use the buttons below",
            reply_markup=MAIN_KEYBOARD
        )

async def chat_member_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    result = update.my_chat_member
    chat = result.chat
    new_status = result.new_chat_member.status
    old_status = result.old_chat_member.status

    if old_status in ["left", "kicked"] and new_status in ["member", "administrator"]:

        print(f"[Bot] Added to {chat.type}: {chat.title} (ID: {chat.id})")

        try:
            await context.bot.send_message(
                chat_id=chat.id,
                text=f"✅ Bot added to {chat.type}: *{chat.title}*\n\n"
                     f"Use /start to configure notifications.",
                parse_mode="Markdown"
            )
        except Exception as e:
            print(f"[Bot] Could not send message: {e}")

    elif old_status in ["member", "administrator"] and new_status in ["left", "kicked"]:
        chat_id = str(chat.id)
        profile = repo.get_profile_by_telegram_chat(chat_id)
        if profile:
            profile_id = profile.id
            success, msg = repo.remove_chat_from_profile(profile, chat_id, 'telegram')
            if success:
                if not repo.profile_has_chats(profile_id):
                    repo.delete_profile(profile_id)
                    print(f"[Bot] Profile {profile_id} deleted (no chats remaining)")
                else:
                    print(f"[Bot] Chat removed from profile {profile_id}")
            else:
                print(f"[Bot] Failed to remove chat: {msg}")

        print(f"[Bot] Removed from {chat.type}: {chat.title} (ID: {chat.id})")