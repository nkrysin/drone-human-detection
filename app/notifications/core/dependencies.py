"""
Shared dependencies for notification system.
Single repository instance used by all bots and manager.
"""
from app.notifications.core.repository import NotificationRepository
from app.database import init_db
from app.cfg.app_config import USE_DB

# Initialize database tables if DB is enabled
if USE_DB:
    try:
        init_db()
    except Exception as e:
        print(f"[Database] Warning: Could not initialize database: {e}")

# Singleton instance shared across Discord, Telegram bots and NotificationManager
repo = NotificationRepository()
