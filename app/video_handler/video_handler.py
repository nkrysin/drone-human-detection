"""
Handles video ingestion for the application.

Responsible for connecting to the video source (e.g., RTMP stream from a DJI drone),
normalizing incoming frames, and providing a consistent frame or stream iterator
for downstream processing.

Requirements: pip install av opencv-python numpy

"""
import cv2
from .tcp_decoder import VideoDecoder
from .file_video_reader import FileVideoReader
from .rtmp_video_reader import RTMPVideoReader
from app.cfg.app_classes import VideoSourceConfig, RawPacket
from app.server.tcp_server import TCPReceiver
from app.cfg.app_config import TCP_HOST, TCP_PORT, RTMP_URL_SOURCE
from config import INPUT_DIR

# TODO move this to cfg
WINDOW_WIDTH = 1270
WINDOW_HEIGHT = 720

class TCPHandler:
    def __init__(self, config: VideoSourceConfig):
        self.config = config
        self.decoder = VideoDecoder(config)

    def process_packet(self, packet: RawPacket):
        return self.decoder.decode(packet)

class FileHandler:
    def __init__(self, config: VideoSourceConfig):
        self.config = config
        self.reader = FileVideoReader(config)

    def process_video(self):
        return self.reader.read_frame()

class RTMPHandler(FileHandler):
    def __init__(self, config: VideoSourceConfig):
        self.config = config
        self.reader = RTMPVideoReader(config)

    def process_stream(self):
        return self.reader.read_frame()

# ========================================================
# TEST
# TODO: remove this later
# =======================================================


def test_TCP():
    config = VideoSourceConfig(
        source_id="dji_drone",
        video_path=TCP_HOST,
        video_port=TCP_PORT,
        source_type="dji_tcp"
    )

    receiver = TCPReceiver(config)
    handler = TCPHandler(config)

    cv2.namedWindow("DJI", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("DJI", WINDOW_WIDTH, WINDOW_HEIGHT)

    def on_packet(packet: RawPacket) -> bool:
        frame = handler.process_packet(packet)

        if frame:  # None если пропущен или ошибка

            # принт в консоль для лога
            if frame.frame_index % 30 == 0:
                h, w = frame.image.shape[:2]
                print(f"[{frame.source_id}] #{frame.frame_index} | {w}x{h}")

            cv2.imshow("DJI", frame.image)

        return cv2.waitKey(1) & 0xFF not in (27, ord('q'))

    try:
        receiver.run(on_packet)
    finally:
        cv2.destroyAllWindows()


def test_file():
    config = VideoSourceConfig(
        source_id="local_file",
        video_path= INPUT_DIR / "example.mp4",
        source_type="file"
    )

    handler = FileHandler(config)

    cv2.namedWindow("VIDEO", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("VIDEO", WINDOW_WIDTH, WINDOW_HEIGHT)

    while True:
        frame = handler.process_video()
        if frame is None:
            break

        cv2.imshow("VIDEO", frame.image)

        if cv2.waitKey(1) & 0xFF in (27, ord('q')):
            break

    cv2.destroyAllWindows()

def test_rtmp():
    config = VideoSourceConfig(
        source_id="rtmp_stream",
        video_path=RTMP_URL_SOURCE,
        source_type="rtmp",
    )

    handler = RTMPHandler(config)

    cv2.namedWindow("RTMP", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("RTMP", WINDOW_WIDTH, WINDOW_HEIGHT)

    while True:
        frame = handler.process_video()
        if frame is None:
            break

        cv2.imshow("RTMP", frame.image)

        if cv2.waitKey(1) & 0xFF in (27, ord('q')):
            break

    cv2.destroyAllWindows()


if __name__ == "__main__":
    test_TCP()
    #test_file()
    #test_rtmp()