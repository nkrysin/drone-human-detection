from typing import Optional
from sqlalchemy.orm import Session
from datetime import datetime, UTC

from app.database import SessionLocal
from app.models import User, Chat, VideoSource, Subscription

#методы для бд

class NotificationRepository:
    def __init__(self, session: Optional[Session] = None):
        """
        Initialize repository with optional session.
        If no session provided, creates new session for each operation.
        """
        self._external_session = session

    def _get_session(self) -> Session:
        """Get session - either external or create new one."""
        return self._external_session or SessionLocal()

    def _should_commit(self) -> bool:
        """Check if we should commit (only if using internal session)."""
        return self._external_session is None

    def create_profile(self) -> User:
        """Create a new profile with auto-incremented ID"""
        session = self._get_session()
        try:
            user = User()
            session.add(user)
            if self._should_commit():
                session.commit()
                session.refresh(user)
            return user
        finally:
            if self._should_commit():
                session.close()

    def get_profile(self, user_id: int) -> User | None:
        """Get user profile by ID"""
        session = self._get_session()
        try:
            return session.query(User).filter(User.id == user_id).first()
        finally:
            if self._should_commit():
                session.close()

    def get_profile_by_telegram_chat(self, chat_id: str) -> User | None:
        """Find user profile by telegram chat_id"""
        session = self._get_session()
        try:
            chat = session.query(Chat).filter(
                Chat.platform == 'telegram',
                Chat.chat_id == chat_id
            ).first()
            return chat.user if chat else None
        finally:
            if self._should_commit():
                session.close()

    def get_profile_by_discord_channel(self, channel_id: str) -> User | None:
        """Find user profile by discord channel_id"""
        session = self._get_session()
        try:
            chat = session.query(Chat).filter(
                Chat.platform == 'discord',
                Chat.chat_id == channel_id
            ).first()
            return chat.user if chat else None
        finally:
            if self._should_commit():
                session.close()

    def save_profile(self, profile: User) -> None:
        """Save (update) existing user profile"""
        session = self._get_session()
        try:
            profile.updated_at = datetime.now(UTC)
            session.add(profile)
            if self._should_commit():
                session.commit()
        finally:
            if self._should_commit():
                session.close()

    def delete_profile(self, user_id: int) -> None:
        """Delete user profile and all associated data (cascade)"""
        session = self._get_session()
        try:
            user = session.query(User).filter(User.id == user_id).first()
            if user:
                session.delete(user)
                if self._should_commit():
                    session.commit()
        finally:
            if self._should_commit():
                session.close()

    def all_profiles(self) -> list[User]:
        """Get all user profiles with eager loading of relationships"""
        from sqlalchemy.orm import joinedload
        session = self._get_session()
        try:
            # Use joinedload to eagerly load the chats relationship
            # This prevents DetachedInstanceError when accessing relationships after session closes
            return session.query(User).options(
                joinedload(User.chats)
            ).all()
        finally:
            if self._should_commit():
                session.close()

    def get_profiles_subscribed_to(self, source_id: str) -> list[User]:
        """Get all users subscribed to a specific video source"""
        session = self._get_session()
        try:
            return session.query(User).join(Subscription).join(VideoSource).filter(
                VideoSource.source_id == source_id
            ).all()
        finally:
            if self._should_commit():
                session.close()

    def get_telegram_chat(self, chat_id: str) -> Chat | None:
        """Get telegram chat by chat_id"""
        session = self._get_session()
        try:
            return session.query(Chat).filter(
                Chat.platform == 'telegram',
                Chat.chat_id == chat_id
            ).first()
        finally:
            if self._should_commit():
                session.close()

    def get_discord_chat(self, chat_id: str) -> Chat | None:
        """Get discord chat by chat_id"""
        session = self._get_session()
        try:
            return session.query(Chat).filter(
                Chat.platform == 'discord',
                Chat.chat_id == chat_id
            ).first()
        finally:
            if self._should_commit():
                session.close()

    def link_telegram_chat_to_profile(self, profile: User, chat_info) -> tuple[bool, str]:
        """
        Link telegram chat to user profile.
        chat_info can be ChatInfo dataclass (backward compat) or dict with chat data.
        """
        session = self._get_session()
        try:
            # Extract chat data (support both ChatInfo and dict)
            if hasattr(chat_info, 'chat_id'):
                chat_id = chat_info.chat_id
                chat_type = chat_info.chat_type
                chat_title = getattr(chat_info, 'chat_title', None)
                added_by = getattr(chat_info, 'added_by', None)
            else:
                chat_id = chat_info['chat_id']
                chat_type = chat_info['chat_type']
                chat_title = chat_info.get('chat_title')
                added_by = chat_info.get('added_by')

            # Check if chat already exists
            existing_chat = session.query(Chat).filter(
                Chat.platform == 'telegram',
                Chat.chat_id == chat_id
            ).first()

            if existing_chat:
                if existing_chat.user_id == profile.id:
                    return False, f"This chat is already linked to profile {profile.id}"
                else:
                    return False, f"This chat is already linked to profile {existing_chat.user_id}"

            # Create new chat
            chat = Chat(
                user_id=profile.id,
                platform='telegram',
                chat_id=chat_id,
                chat_type=chat_type,
                chat_title=chat_title,
                added_by=added_by,
                is_enabled=True
            )
            session.add(chat)
            if self._should_commit():
                session.commit()

            return True, "Chat linked successfully"
        finally:
            if self._should_commit():
                session.close()

    def link_discord_chat_to_profile(self, profile: User, chat_info) -> tuple[bool, str]:
        """
        Link discord channel to user profile.
        chat_info can be ChatInfo dataclass (backward compat) or dict with chat data.
        """
        session = self._get_session()
        try:
            # Extract chat data (support both ChatInfo and dict)
            if hasattr(chat_info, 'chat_id'):
                chat_id = chat_info.chat_id
                chat_type = chat_info.chat_type
                chat_title = getattr(chat_info, 'chat_title', None)
                added_by = getattr(chat_info, 'added_by', None)
            else:
                chat_id = chat_info['chat_id']
                chat_type = chat_info['chat_type']
                chat_title = chat_info.get('chat_title')
                added_by = chat_info.get('added_by')

            # Check if channel already exists
            existing_chat = session.query(Chat).filter(
                Chat.platform == 'discord',
                Chat.chat_id == chat_id
            ).first()

            if existing_chat:
                if existing_chat.user_id == profile.id:
                    return False, f"This channel is already linked to profile {profile.id}"
                else:
                    return False, f"This channel is already linked to profile {existing_chat.user_id}"

            # Create new chat
            chat = Chat(
                user_id=profile.id,
                platform='discord',
                chat_id=chat_id,
                chat_type=chat_type,
                chat_title=chat_title,
                added_by=added_by,
                is_enabled=True
            )
            session.add(chat)
            if self._should_commit():
                session.commit()

            return True, "Channel linked successfully"
        finally:
            if self._should_commit():
                session.close()

    def remove_chat_from_profile(self, profile: User, chat_id: str, platform: str) -> tuple[bool, str]:
        """
        Remove a specific chat from user profile.

        Args:
            profile: User instance
            chat_id: Chat ID to remove
            platform: 'telegram' or 'discord'

        Returns:
            Tuple of (success, message)
        """
        session = self._get_session()
        try:
            chat = session.query(Chat).filter(
                Chat.user_id == profile.id,
                Chat.platform == platform,
                Chat.chat_id == chat_id
            ).first()

            if not chat:
                return False, f"Chat {chat_id} not found in profile {profile.id}"

            session.delete(chat)
            if self._should_commit():
                session.commit()

            return True, "Chat removed successfully"
        finally:
            if self._should_commit():
                session.close()

    def update_chat_enabled_status(self, chat_id: str, platform: str, enabled: bool) -> tuple[bool, str]:
        """
        Toggle enabled status for a specific chat.

        Args:
            chat_id: Chat ID
            platform: 'telegram' or 'discord'
            enabled: New enabled status

        Returns:
            Tuple of (success, message)
        """
        session = self._get_session()
        try:
            chat = session.query(Chat).filter(
                Chat.platform == platform,
                Chat.chat_id == chat_id
            ).first()

            if not chat:
                return False, f"Chat {chat_id} not found"

            chat.is_enabled = enabled
            if self._should_commit():
                session.commit()

            return True, f"Chat notifications {'enabled' if enabled else 'disabled'}"
        finally:
            if self._should_commit():
                session.close()

    def profile_has_chats(self, user_id: int) -> bool:
        """
        Check if user profile has any chats.

        Args:
            user_id: User ID

        Returns:
            True if profile has at least one chat, False otherwise
        """
        session = self._get_session()
        try:
            count = session.query(Chat).filter(Chat.user_id == user_id).count()
            return count > 0
        finally:
            if self._should_commit():
                session.close()
