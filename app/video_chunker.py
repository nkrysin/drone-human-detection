"""
Splits the incoming video stream into manageable chunks.

Receives raw frames from the video handler, divides them into time- or frame-based
segments, optionally performs preprocessing (resizing, format conversion, batching),
and forwards the prepared chunks to the model for inference.
"""
import uuid
import numpy as np
import datetime as dt
from typing import List, Optional
#List[Frame]: говорит, что буфер — это список кадров
#Optional[Queue]: очередь может быть либо Queue, либо None
from queue import Queue # Для потокобезопасной передачи чанков

from app.cfg.app_classes import Frame, FrameChunk

class VideoChunker:
    """
        Разбивает входящий видеопоток на управляемые чанки (FrameChunk).

        Собирает объекты Frame в буфер и, по достижении размера max_chunk_size,
        создает FrameChunk и помещает его в потокобезопасную очередь output_queue.
    """

    def __init__(self,
                 chunk_size: int = 8,
                 source_id: str = "default_source",
                 output_queue: Optional[Queue] = None):
        self._current_frames_buffer: List[Frame] = []

        self._max_chunk_size: int = chunk_size
        self.source_id: str = source_id

        self.output_queue: Optional[Queue] = output_queue


    """
    Основной метод. Добавляет кадр в буфер. Если буфер полон,
    создает и отправляет готовый FrameChunk.
    """
    def add_frame(self, frame: Frame) -> Optional[FrameChunk]:
        # === Проверка типа данных ===
        if not isinstance(frame, Frame) or not isinstance(frame.image, np.ndarray):
            print(
                f"[{dt.datetime.now()}] ERROR: Invalid frame data received for source {self.source_id}. Skipping frame {frame.frame_index}.")
            return None

        # Шаг 1: Добавить кадр в буфер
        self._current_frames_buffer.append(frame)

        # Шаг 2: Проверить, достигнут ли максимальный размер чанка
        if len(self._current_frames_buffer) >= self._max_chunk_size:
            return self._create_chunk_and_reset_buffer()

        return None  # Чанк еще не готов

    """
    Приватный метод для создания FrameChunk из текущего буфера,
    сброса буфера и помещения чанка в очередь.
    """
    def _create_chunk_and_reset_buffer(self) -> FrameChunk:
        # 1. Извлекаем кадры и сбрасываем буфер, чтобы сразу начать собирать новый
        frames_for_chunk = self._current_frames_buffer
        self._current_frames_buffer = []

        # Проверка на пустой список (на случай ошибки, хотя не должно быть)
        if not frames_for_chunk:
            raise ValueError("Cannot create chunk from empty buffer.")

        # 2. Создаем FrameChunk
        new_chunk = FrameChunk(
            chunk_id=str(uuid.uuid4()),
            frames=frames_for_chunk,
            # Время начала - timestamp первого кадра
            start_timestamp=frames_for_chunk[0].timestamp,
            # Время окончания - timestamp последнего кадра
            end_timestamp=frames_for_chunk[-1].timestamp
        )

        # 3. Отправляем в очередь для асинхронной обработки моделью
        if self.output_queue:
            self.output_queue.put(new_chunk)

        return new_chunk
