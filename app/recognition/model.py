"""
Object detection module using a pre-trained YOLO model.

Loads the YOLOv8s model, provides a clean, e.g. run_inference(...), interface, and filters
detections to focus on specific classes (such as 'person') for downstream handling.
"""

from ultralytics import YOLO
from typing import List
import time
from app.cfg import app_config
from app.cfg.app_classes import FrameChunk, Detection, BoundingBox, FrameDetections, ChunkDetections

model = YOLO(app_config.MODEL_PATH)

def process_chunk(chunk: FrameChunk) -> ChunkDetections | None:
    """
    Принимает FrameChunk, достаёт из него кадры и запускает YOLO на списке картинок.
    Возвращает ChunkDetections со всеми кадрами, где найдены детекции.
    """
    start_time = time.time()

    images = [frame.image for frame in chunk.frames]
    results = model.predict(
        images,
        conf=app_config.CONFIDENCE_THRESHOLD,
        imgsz=app_config.MODEL_IMAGE_SIZE,
        half=app_config.MODEL_HALF,
        device=app_config.MODEL_DEVICE,
        max_det=app_config.MODEL_MAX_DETECTIONS,
        classes=app_config.MODEL_CLASSES,
        verbose=False
    )

    frame_detections_list: List[FrameDetections] = []

    # results[i] соответствует chunk.frames[i]
    for i, result in enumerate(results):
        frame = chunk.frames[i]

        # Если вообще нет боксов — пропускаем этот кадр
        if result.boxes is None or len(result.boxes) == 0:
            continue

        detections: List[Detection] = []

        for box in result.boxes:
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            conf = float(box.conf[0].item())

            bbox = BoundingBox(x_min=x1, y_min=y1, x_max=x2, y_max=y2)
            det = Detection(confidence=conf, bbox=bbox)
            detections.append(det)

        # Если для этого кадра есть детекции — добавляем
        if detections:
            frame_det = FrameDetections(
                frame_index=frame.frame_index,
                detections=detections
            )
            frame_detections_list.append(frame_det)

    # Если в чанке нет ни одного кадра с людьми
    if not frame_detections_list:
        return None

    processing_time_ms = (time.time() - start_time) * 1000

    return ChunkDetections(
        chunk_id=chunk.chunk_id,
        frame_detections=frame_detections_list,
        model_name=str(app_config.MODEL),
        model_version=model.model.yaml.get('version', 'unknown'),
        processing_time_ms=processing_time_ms
    )

