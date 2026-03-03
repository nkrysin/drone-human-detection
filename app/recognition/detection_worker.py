"""
Detection worker module.
This module defines the DetectionWorker class, which runs in a separate thread and continuously
reads FrameChunk objects from a shared Queue. Each chunk is passed to the model-side processing
function (located in the same Python package), allowing asynchronous, non-blocking execution of
object detection on incoming video chunks. The worker isolates queue-handling and threading logic
from the model code, keeping the main application loop clean.
"""

import threading
from queue import Queue
from typing import Optional
from app.recognition.model import process_chunk
from app.recognition.visualizer import draw_detections
from app.notifications.manager import NotificationManager
from app.cfg.app_classes import SecurityEvent


class DetectionWorker(threading.Thread):
    """
        The threading module provides a way to run multiple threads (smaller units of a process)
        concurrently within a single process. It allows for the creation and management of threads,
        making it possible to execute tasks in parallel, sharing memory space.

        daemon - Its initial value is inherited from the creating thread; the main thread is not a daemon
        thread and therefore all threads created in the main thread default to daemon = False.
        daemon=True: As soon as the main thread finishes, Python does not block due to daemon threads,
        but terminates the process.
    """
    def __init__(self, chunk_queue: Queue, notification_manager: Optional[NotificationManager] = None, detection_frames_queue: Optional[Queue] = None):
        super().__init__(daemon=True)
        self.chunk_queue = chunk_queue
        self.notification_manager = notification_manager
        self.detection_frames_queue = detection_frames_queue

    def run(self):
        while True:
            chunk = self.chunk_queue.get()
            if chunk is None:
                self.chunk_queue.task_done()
                break

            try:
                # 1. Получаем детекции от модели
                chunk_detections = process_chunk(chunk)

                if chunk_detections is None:
                    continue

                # 2. Создаём скриншот с лучшим кадром
                screenshot = draw_detections(chunk, chunk_detections)

                if screenshot is None:
                    continue

                # 3. Отправляем скриншот в стрим
                if self.detection_frames_queue is not None:
                    try:
                        self.detection_frames_queue.put_nowait(screenshot.image_with_boxes)
                    except:
                        pass

                # 4. Находим соответствующий Frame для timestamp
                frame_map = {frame.frame_index: frame for frame in chunk.frames}
                frame = frame_map.get(screenshot.frame_index)
                if frame is None:
                    continue



                # 5. Создаём SecurityEvent
                event = SecurityEvent(
                    source_id=screenshot.source_id,
                    timestamp=frame.timestamp,
                    captured_at=screenshot.captured_at,
                    detections=screenshot.detections,
                    model_name=chunk_detections.model_name,
                    image=screenshot.image_with_boxes,
                    extra={
                        "chunk_id": chunk.chunk_id,
                        "frame_index": screenshot.frame_index,
                        "processing_time_ms": chunk_detections.processing_time_ms,
                        "chunk_max_confidence": chunk_detections.max_confidence,
                        "chunk_frames_with_detections": len(chunk_detections.frame_detections),
                        "chunk_total_frames": len(chunk.frames),

                    }
                )

                # 6. Отправляем событие в NotificationManager
                if self.notification_manager:
                    self.notification_manager.process_event(event)

            finally:
                self.chunk_queue.task_done()