from dotenv import load_dotenv
import os
import requests
from app.cfg.app_classes import SecurityEvent
from app.notifications.core.base import NotifierProtocol
from app.notifications.core.utils import ndarray_to_jpeg_bytes, format_message
from app.models import User

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")


class TelegramNotifier(NotifierProtocol):
    def __init__(self, default_chat_id: str | None = None):
        self.default_chat_id = default_chat_id

    def _get_chat_ids(self, profile: User | None = None, chat_id: str | None = None) -> list[str]:
        """Get list of chat IDs to send to"""
        if chat_id:
            return [chat_id]
        if profile and profile.telegram_chats:
            return [chat.chat_id for chat in profile.telegram_chats]
        if self.default_chat_id:
            return [self.default_chat_id]
        raise RuntimeError("No chat_id specified for TelegramNotifier")

    def _send_text_only(self, text: str, chat_id: str) -> None:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {"chat_id": chat_id, "text": text}
        r = requests.post(url, json=payload, timeout=10)
        r.raise_for_status()

    def _send_with_file_path(self, file_path: str, caption: str, chat_id: str) -> None:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendPhoto"
        with open(file_path, "rb") as f:
            files = {"photo": f}
            data = {"chat_id": chat_id, "caption": caption}
            r = requests.post(url, data=data, files=files, timeout=10)
            r.raise_for_status()

    def _send_with_bytes(self, image_bytes: bytes, caption: str, chat_id: str) -> None:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendPhoto"
        files = {"photo": ("image.jpg", image_bytes)}
        data = {"chat_id": chat_id, "caption": caption}
        r = requests.post(url, data=data, files=files, timeout=10)
        r.raise_for_status()

    def send_event(self, event: SecurityEvent, profile: User | None = None, chat_id: str | None = None, date_format: str | None = None) -> None:
        # Use provided date_format
        text = format_message(event, date_format=date_format)
        chat_ids = self._get_chat_ids(profile=profile, chat_id=chat_id)

        # Send to all chats
        for chat_id in chat_ids:
            # Если есть сохранённый файл отправляем его
            # if event.saved_path:
            #     self._send_with_file_path(event.saved_path, text, chat_id)
            #     continue

            # Иначе, если есть картинка в памяти кодируем и отправляем байтами
            if event.image is not None:
                image_bytes = ndarray_to_jpeg_bytes(event.image)
                self._send_with_bytes(image_bytes, text, chat_id)
                continue

            # Иначе просто текст
            self._send_text_only(text, chat_id)

if __name__ == "__main__":
    import datetime as dt
    from app.cfg.app_classes import SecurityEvent
    from app.notifications.core.dependencies import repo
    from config import INPUT_DIR

    IMAGE_PATH = INPUT_DIR / "image.jpg"
    profiles = repo.all_profiles()

    if not profiles:
        print("No profiles in repository. Use the bot to register first (/start)")
        exit(1)

    test_profile = profiles[0]
    print(f"Testing with profile: {test_profile.user_id}, telegram chats: {len(test_profile.telegram_chats)}")

    event = SecurityEvent(
        source_id="camera-1",
        timestamp=dt.datetime.now().timestamp(),
        captured_at=dt.datetime.now(),
        detections=[],
        model_name="yolov8s",
        image=None,
        saved_path=str(IMAGE_PATH),
    )

    notifier = TelegramNotifier()
    notifier.send_event(event, profile=test_profile)

