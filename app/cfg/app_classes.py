import uuid
from dataclasses import dataclass, field
import datetime as dt
from typing import List, Optional, Dict, Any
import numpy as np


# ======================================================
# Video Classes
# ======================================================
@dataclass
class VideoSourceConfig:
    source_id: str
    video_path: str
    source_type: str
    video_port: Optional[int] = None

@dataclass
class RawPacket:
    payload: bytes # H.264 NAL data
    timestamp_ms: int
    is_keyframe: bool

@dataclass
class Frame:
    source_id: str
    frame_index: int
    timestamp: float
    captured_at: dt.datetime
    image: np.ndarray

# ======================================================
# Chunks Classes
# ======================================================
@dataclass
class FrameChunk:
    chunk_id: str
    frames: List[Frame]
    start_timestamp: float
    end_timestamp: float

    def size(self) -> int:
        return len(self.frames)

    @property
    def captured_at(self) -> Optional[dt.datetime]:
        """
        Возвращает реальное время захвата первого кадра в чанке.
        Вычисляется на лету.
        """
        if self.frames:
            return self.frames[0].captured_at
        return None


# ======================================================
# Model Classes
# ======================================================
@dataclass
class BoundingBox:
    """Прямоугольник в координатах оригинального изображения."""
    x_min: float
    y_min: float
    x_max: float
    y_max: float


@dataclass
class Detection:
    """Детекция человека (Person)."""
    confidence: float  # 0.0–1.0
    bbox: BoundingBox

@dataclass
class FrameDetections:
    """Список детекций для одного кадра."""
    frame_index: int
    detections: List[Detection]
    @property
    def count(self) -> int:
        """Быстрый доступ к количеству людей на кадре."""
        return len(self.detections)
    @property
    def max_confidence(self) -> float:
        return max((d.confidence for d in self.detections), default=0.0)


@dataclass
class ChunkDetections:
    """Результат работы модели для всего чанка."""
    chunk_id: str
    frame_detections: List[FrameDetections]
    model_name: str                # "yolov8s"
    model_version: str             # "8.2.0" и т.п.
    processing_time_ms: float = 0.0
    @property
    def max_confidence(self) -> float:
        return max((fd.max_confidence for fd in self.frame_detections), default=0.0)


@dataclass
class ScreenshotWithDetections:
    """Скриншот оригинального кадра с нарисованными bbox."""
    # Метаданные (вместо объекта Frame)
    source_id: str
    frame_index: int
    captured_at: dt.datetime

    image_with_boxes: np.ndarray # Изображение для сохранения/отправки
    detections: List[Detection]

    def clear_memory(self):
        """Вызываем после сохранения на диск, чтобы освободить RAM."""
        self.image_with_boxes = None


# ======================================================
# Notification Classes
# ======================================================
@dataclass
class SecurityEvent:
    """
    Единый класс события.
    Содержит всё: от ID камеры до самой картинки и списка нарушителей.
    """

    source_id: str
    timestamp: float
    captured_at: dt.datetime

    detections: List[Detection]
    model_name: str

    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    image: Optional[np.ndarray] = None
    saved_path: Optional[str] = None

    extra: Dict[str, Any] = field(default_factory=dict)

    def clear_memory(self):
        self.image = None

    @property
    def count(self) -> int:
        return len(self.detections)

    def to_log_dict(self) -> Dict[str, Any]:
        """
        Возвращает чистый словарь для записи в JSON/БД/Логи.
        Автоматически выкидывает картинку, чтобы ничего не сломалось.
        """
        return {
            "source_id": self.source_id,
            "timestamp": self.timestamp,
            "captured_at": self.captured_at.isoformat(),
            "detections_count": self.count,
            "saved_path": self.saved_path,
            "model": self.model_name,
            "extra": self.extra
        }

#когда последний раз отправили уведомление от этого источника (last_sent_at);
@dataclass
class RateLimitState:
    last_sent_at: dt.datetime
    last_detection_count: int