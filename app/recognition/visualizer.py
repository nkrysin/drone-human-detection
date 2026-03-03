"""
Модуль для визуализации детекций.
Рисует bounding boxes на кадрах и создаёт ScreenshotWithDetections.
"""

import cv2
import numpy as np
from typing import Optional
from app.cfg.app_classes import (
    FrameChunk,
    ChunkDetections,
    ScreenshotWithDetections,
    Detection,
    FrameDetections
)


def draw_detections(
    chunk: FrameChunk,
    chunk_detections: ChunkDetections
) -> Optional[ScreenshotWithDetections]:
    """
    Выбирает ОДИН лучший кадр из чанка и рисует на нём bbox.

    Критерий выбора: кадр с максимальной confidence среди всех детекций.
    Каждый bbox подписывается своей индивидуальной confidence.

    Args:
        chunk: Исходный FrameChunk с кадрами
        chunk_detections: Результаты детекций от модели

    Returns:
        Один ScreenshotWithDetections или None
    """
    if not chunk_detections.frame_detections:
        return None

    # 1. Выбираем кадр с максимальной confidence
    best_frame_det = _select_best_frame(chunk_detections.frame_detections)

    # 2. Находим соответствующий Frame
    frame_map = {frame.frame_index: frame for frame in chunk.frames}
    best_frame = frame_map.get(best_frame_det.frame_index)
    if best_frame is None:
        return None

    # 3. Копируем изображение и рисуем каждый bbox со своей confidence
    image_with_boxes = best_frame.image.copy()

    for detection in best_frame_det.detections:
        image_with_boxes = _draw_single_detection(image_with_boxes, detection)

    # 4. Создаём скриншот
    screenshot = ScreenshotWithDetections(
        source_id=best_frame.source_id,
        frame_index=best_frame.frame_index,
        captured_at=best_frame.captured_at,
        image_with_boxes=image_with_boxes,
        detections=best_frame_det.detections
    )

    return screenshot


def _select_best_frame(frame_detections: list[FrameDetections]) -> FrameDetections:
    """
    Выбирает кадр с максимальной confidence среди всех детекций.

    Args:
        frame_detections: Список детекций для каждого кадра

    Returns:
        FrameDetections с максимальной confidence
    """
    return max(frame_detections, key=lambda fd: fd.max_confidence)


def _draw_single_detection(
    image: np.ndarray,
    detection: Detection,
    color: tuple = (34, 29, 201),
    thickness: int = 5
) -> np.ndarray:
    """
    Рисует один bounding box на изображении с индивидуальной confidence.

    Args:
        image: Изображение для рисования
        detection: Детекция с bbox и confidence
        color: Цвет bbox в формате BGR
        thickness: Толщина линий

    Returns:
        Изображение с нарисованным bbox
    """
    bbox = detection.bbox

    # cooord to int
    x1, y1 = int(bbox.x_min), int(bbox.y_min)
    x2, y2 = int(bbox.x_max), int(bbox.y_max)

    # bb
    cv2.rectangle(image, (x1, y1), (x2, y2), color, thickness)

    label = f"Person {detection.confidence:.2f}"

    # bg and text size
    (text_width, text_height), baseline = cv2.getTextSize(
        label,
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        1
    )

    # Background
    cv2.rectangle(
        image,
        (x1, y1 + 20),
        (x1 + text_width +5, y1),
        color,
        -1
    )

    # Text
    cv2.putText(
        image,
        label,
        (x1 + 3, y1 + 15),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (0, 0, 0),  # Черный текст
        1
    )

    return image
