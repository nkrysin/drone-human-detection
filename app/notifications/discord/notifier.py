from dotenv import load_dotenv
import os
import requests
import json
from app.cfg.app_classes import SecurityEvent
from app.notifications.core.base import NotifierProtocol
from app.notifications.core.utils import ndarray_to_jpeg_bytes, format_message
from app.models import User

load_dotenv()

DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
DISCORD_CHANNEL_ID = os.getenv("DISCORD_CHANNEL_ID")

def send_discord(text: str):
    url = f"https://discord.com/api/v10/channels/{DISCORD_CHANNEL_ID}/messages"
    headers = {
        "Authorization": f"Bot {DISCORD_BOT_TOKEN}",
        "Content-Type": "application/json",
    }
    data = {"content": text}
    r = requests.post(url, json=data, headers=headers)
    print("Discord:", r.status_code, r.text)


class DiscordNotifier(NotifierProtocol):
    def __init__(self, default_channel_id: str | None = None):
        self.default_channel_id = default_channel_id

    def _get_channel_ids(self, profile: User | None = None, channel_id: str | None = None) -> list[str]:
        """Get list of channel IDs to send to"""
        if channel_id:
            return [channel_id]
        if profile and profile.discord_chats:
            return [chat.chat_id for chat in profile.discord_chats]
        if self.default_channel_id:
            return [self.default_channel_id]
        raise RuntimeError("No channel_id specified for DiscordNotifier")

    def _send_text_only(self, text: str, channel_id: str) -> None:
        url = f"https://discord.com/api/v10/channels/{channel_id}/messages"
        headers = {
            "Authorization": f"Bot {DISCORD_BOT_TOKEN}",
            "Content-Type": "application/json",
        }
        data = {"content": text}
        r = requests.post(url, json=data, headers=headers)
        print("Discord:", r.status_code, r.text)

    def _send_with_file_path(self, file_path: str, caption: str, channel_id: str) -> None:
        url = f"https://discord.com/api/v10/channels/{channel_id}/messages"
        headers = {
            "Authorization": f"Bot {DISCORD_BOT_TOKEN}",
        }
        with open(file_path, "rb") as f:
            files = {"file": ("image.jpg", f)}
            payload = {"content": caption}

            r = requests.post(
                url,
                headers=headers,
                data={"payload_json": json.dumps(payload)},
                files=files
            )

        print("Discord:", r.status_code, r.text)


    def _send_with_bytes(self, image_bytes: bytes, caption: str, channel_id: str) -> None:
        url = f"https://discord.com/api/v10/channels/{channel_id}/messages"
        headers = {
            "Authorization": f"Bot {DISCORD_BOT_TOKEN}",
        }
        files = {
            "file": ("image.jpg", image_bytes)
        }
        payload = {"content": caption}
        r = requests.post(
            url,
            headers=headers,
            data={"payload_json": json.dumps(payload)},
            files=files
        )
        print("Discord:", r.status_code, r.text)

    def send_event(self, event: SecurityEvent, profile: User | None = None, channel_id: str | None = None, date_format: str | None = None) -> None:
        # Use provided date_format
        text = format_message(event, date_format=date_format)
        channel_ids = self._get_channel_ids(profile=profile, channel_id=channel_id)

        # Send to all channels
        for channel_id in channel_ids:
            # Если есть сохранённый файл отправляем его
            # if event.saved_path:
            #     self._send_with_file_path(event.saved_path, text, channel_id)
            #     continue

            # Иначе, если есть картинка в памяти кодируем и отправляем байтами
            if event.image is not None:
                image_bytes = ndarray_to_jpeg_bytes(event.image)
                self._send_with_bytes(image_bytes, text, channel_id)
                continue

            # Иначе просто текст
            self._send_text_only(text, channel_id)



if __name__ == "__main__":
    # TODO remove this

    import datetime as dt

    import cv2

    from app.cfg.app_classes import SecurityEvent
    from config import INPUT_DIR

    IMAGE_PATH = INPUT_DIR / "image.jpg"


    def make_event_with_file() -> SecurityEvent:
        return SecurityEvent(
            source_id="camera-1",
            timestamp=dt.datetime.now().timestamp(),
            captured_at=dt.datetime.now(),
            detections=[],
            model_name="yolov8s",
            image=None,
            saved_path=str(IMAGE_PATH),
        )


    def make_event_with_ndarray() -> SecurityEvent:
        frame = cv2.imread(str(IMAGE_PATH))
        if frame is None:
            raise RuntimeError(f"Can't read {IMAGE_PATH}")

        return SecurityEvent(
            source_id="camera-2",
            timestamp=dt.datetime.now().timestamp(),
            captured_at=dt.datetime.now(),
            detections=[],
            model_name="yolov8s",
            image=frame,
            saved_path=None,
        )


    if __name__ == "__main__":
        notifier = DiscordNotifier(default_channel_id=DISCORD_CHANNEL_ID)

        # Отправка как file_path
        event_file = make_event_with_file()
        notifier.send_event(event_file)

        # Отправка как байты из np.ndarray
        event_nd = make_event_with_ndarray()
        notifier.send_event(event_nd)
