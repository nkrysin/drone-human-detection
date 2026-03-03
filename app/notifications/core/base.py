from typing import Protocol, TYPE_CHECKING
from app.cfg.app_classes import SecurityEvent

if TYPE_CHECKING:
    from app.models import User

class NotifierProtocol(Protocol):
    def send_event(self, event: SecurityEvent, profile: 'User | None' = None, chat_id: str | None = None, date_format: str | None = None) -> None:
        """Отправить уведомление по событию"""