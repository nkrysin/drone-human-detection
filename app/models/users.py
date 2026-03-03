from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime, UTC

from app.database.database import Base

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(UTC))
    updated_at = Column(DateTime, nullable=False, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))

    # User preferences
    language_code = Column(String(10), nullable=True)
    date_format = Column(String(50), nullable=True)

    # All chats
    chats = relationship('Chat', back_populates='user', cascade='all, delete-orphan')

    # Platform-specific chats (filtered relationships)
    telegram_chats = relationship(
        'Chat',
        primaryjoin="and_(User.id==Chat.user_id, Chat.platform=='telegram')",
        viewonly=True
    )
    discord_chats = relationship(
        'Chat',
        primaryjoin="and_(User.id==Chat.user_id, Chat.platform=='discord')",
        viewonly=True
    )

    subscriptions = relationship('Subscription', back_populates='user', cascade='all, delete-orphan')

class Chat(Base):
    __tablename__= 'chats'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    platform = Column(String(20), nullable=False)  # 'telegram' | 'discord'
    chat_id = Column(String(255), nullable=False)
    chat_type = Column(String(50))
    chat_title = Column(String(255))
    added_by = Column(String(255), nullable=True)
    is_enabled = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(UTC))
    updated_at = Column(DateTime, nullable=False, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))

    user = relationship('User', back_populates='chats')

    __table_args__ = (
        UniqueConstraint('platform', 'chat_id', name='uq_platform_chat_id'),
    )

# for future needs
class VideoSource(Base):
    __tablename__ = 'video_sources'
    id = Column(Integer, primary_key=True)
    source_id = Column(String(100), nullable=False, unique=True)
    name = Column(String(255), nullable=False)
    description = Column(String)
    source_type = Column(String(50))
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(UTC))

    subscriptions = relationship('Subscription', back_populates='video_source', cascade='all, delete-orphan')


# for future needs
class Subscription(Base):
    __tablename__ = 'subscriptions'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    video_source_id = Column(Integer, ForeignKey('video_sources.id', ondelete='CASCADE'), nullable=False)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(UTC))

    user = relationship('User', back_populates='subscriptions')
    video_source = relationship('VideoSource', back_populates='subscriptions')

    __table_args__ = (
        UniqueConstraint('user_id', 'video_source_id', name='uq_user_video_source'),
    )
