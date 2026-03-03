from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.cfg.app_config import DATABASE_URL

# Создаём Engine (одно на всё приложение)
engine = create_engine(
    DATABASE_URL,
    echo=False,          # можно True, если хочешь видеть SQL в логах
    future=True,
)

# Фабрика сессий
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    future=True,
)

# Базовый класс для всех моделей
Base = declarative_base()

def init_db():
    """
    Initialize database schema.
    Creates all tables if they don't exist.
    Safe to call multiple times - will only create missing tables.
    """
    # Import models here to avoid circular imports
    from app.models import User, Chat, VideoSource, Subscription, Event

    Base.metadata.create_all(bind=engine)
    print("[Database] Tables initialized")