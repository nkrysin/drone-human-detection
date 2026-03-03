"""
Main entry point for starting the application.
"""

import threading
from queue import Queue
from app.recognition.detection_worker import DetectionWorker
from app.server.web_server import setup_streaming
from app.video_handler.decoder_worker import DecoderWorker
from app.video_chunker import VideoChunker
from app.video_handler.video_handler import TCPHandler
from app.video_handler.file_video_reader import FileVideoReader
from app.cfg.app_classes import VideoSourceConfig, RawPacket
from app.notifications.manager import NotificationManager
from app.server.tcp_server import TCPReceiver
from app.cfg.app_config import TCP_HOST, TCP_PORT, FRAME_SKIP_RATE
from config import INPUT_DIR
import uvicorn
import app.cfg.app_config as cfg
from app.server.web_server import app


def main_tcp():
    """Pipeline для обработки видео из TCP стрима"""

    # Создаем NotificationManager
    manager = NotificationManager()
    print("✓ NotificationManager initialized")

    # Настройка видео источника
    config = VideoSourceConfig(
        source_id="dji_drone",
        video_path=TCP_HOST,
        video_port=TCP_PORT,
        source_type="dji_tcp"
    )

    # Создаем TCPReceiver и TCPHandler
    receiver = TCPReceiver(config)
    handler = TCPHandler(config)
    print(f"✓ TCP receiver and handler initialized: {TCP_HOST}:{TCP_PORT}")

    # Создаем очередь для raw пакетов и VideoChunker
    raw_packet_queue = Queue()
    chunk_queue = Queue()
    chunker = VideoChunker(
        source_id=config.source_id,
        output_queue=chunk_queue,
        chunk_size=8
    )
    print("✓ Video chunker initialized")

    streaming_queue = Queue()
    detection_frames_queue = Queue()

    # DecoderWorker в отдельном потоке (декодирование H.264)
    decoder_worker = DecoderWorker(
        raw_packet_queue,
        handler,
        chunker,
        frame_skip_rate=FRAME_SKIP_RATE,
        streaming_queue=streaming_queue
    )
    decoder_worker.start()
    print("✓ Decoder worker started")


    # DetectionWorker в отдельном потоке (распознавание)
    detection_worker = DetectionWorker(
        chunk_queue,
        notification_manager=manager,
        detection_frames_queue=detection_frames_queue)
    detection_worker.start()
    print("✓ Detection worker started")

    # Setup streaming (will start automatically with FastAPI lifespan)
    setup_streaming(streaming_queue, detection_frames_queue)
    print("✓ Streaming worker configured")

    # Запуск FastAPI сервера в отдельном потоке
    def run_fastapi():
        uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")

    web_thread = threading.Thread(target=run_fastapi, daemon=True)
    web_thread.start()
    print("✓ Web server started on http://localhost:8000")

    # Главный цикл: принимаем TCP пакеты
    print("\n" + "="*50)
    print("Starting video processing...")
    print("="*50 + "\n")

    def on_packet(packet: RawPacket) -> bool:
        """Колбэк для обработки каждого TCP пакета - просто кладем в очередь"""
        raw_packet_queue.put(packet)
        return True

    try:
        receiver.run(on_packet)
    except KeyboardInterrupt:
        print("\n✓ Interrupted by user")
    finally:
        print("\nShutting down workers...")

        # Stop decoder
        raw_packet_queue.put(None)
        decoder_worker.join()
        print("✓ Decoder worker stopped")

        # Stop detection
        chunk_queue.put(None)
        detection_worker.join()
        print("✓ Detection worker stopped")

        # Signal streaming queues to stop (streaming worker stops with FastAPI)
        streaming_queue.put(None)
        detection_frames_queue.put(None)
        print("✓ Streaming worker signaled to stop")

        print("✓ Pipeline finished successfully")


def main_file():
    """Pipeline для обработки видео из файла"""

    # Создаем NotificationManager
    manager = NotificationManager()
    print("✓ NotificationManager initialized")

    # Настройка видео источника
    video_path = INPUT_DIR / "example.mp4"
    config = VideoSourceConfig(
        source_id="camera-1",
        video_path=str(video_path),
        source_type="file"
    )

    # Создаем FileVideoReader
    video_reader = FileVideoReader(config)
    print(f"✓ Video reader initialized: {video_path}")

    # Создаем очередь и VideoChunker
    chunk_queue = Queue()
    chunker = VideoChunker(
        source_id=config.source_id,
        output_queue=chunk_queue,
        chunk_size=8
    )
    print("✓ Video chunker initialized")

    # DetectionWorker в отдельном потоке
    detection_worker = DetectionWorker(
        chunk_queue,
        notification_manager=manager)
    detection_worker.start()
    print("✓ Detection worker started")

    # Главный цикл: читаем кадры из файла
    print("\n" + "="*50)
    print("Starting video processing...")
    print("="*50 + "\n")

    frame_count = 0
    try:
        while True:
            frame = video_reader.read_frame()

            if frame is None:
                print("\n✓ Video processing completed")
                break

            frame_count += 1

            if frame_count % FRAME_SKIP_RATE == 0:
                chunker.add_frame(frame)

            if frame_count % 100 == 0:
                detected_frames = frame_count // FRAME_SKIP_RATE
                print(f"Processed {frame_count} frames (Detection: {detected_frames} frames)...")

    except KeyboardInterrupt:
        print("\n✓ Interrupted by user")
    finally:
        print("\nShutting down workers...")
        chunk_queue.put(None)
        detection_worker.join()

        print(f"\n✓ Total frames processed: {frame_count}")
        print("✓ Pipeline finished successfully")


if __name__ == "__main__":
    if cfg.MODE == cfg.MODE_TCP:
        main_tcp()
    if cfg.MODE == cfg.MODE_VIDEO:
        main_file()
    #if cfg.MODE == cfg.MODE_RTMP:
