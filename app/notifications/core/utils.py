import cv2
import numpy as np
from app.cfg.app_classes import SecurityEvent
from .constants import DATE_FORMAT_DEFAULT


def ndarray_to_jpeg_bytes(image: np.ndarray) -> bytes:
    ok, buf = cv2.imencode(".jpg", image)
    if not ok:
        raise RuntimeError("Failed to encode image")
    return buf.tobytes()

def format_message(event: SecurityEvent, date_format: str | None = None) -> str:
    fmt = date_format or DATE_FORMAT_DEFAULT
    return(
        "🚨 Security event\n"
        f"🎥 Source: {event.source_id}\n"
        f"⏱️ Time: {event.captured_at.strftime(fmt)}\n"
        f"#️⃣ Detections: {event.count}\n"
        f"🤖 Model: {event.model_name}\n"
    )