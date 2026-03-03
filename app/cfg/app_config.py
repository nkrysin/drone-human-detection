import os
from dotenv import load_dotenv
from config import PROJECT_ROOT

load_dotenv()

# Mode change
MODE_RTMP = "RTMP"
MODE_TCP = "TCP"
MODE_VIDEO = "VIDEO"
MODE = os.getenv("MODE", MODE_TCP)

# Example of source video
RTMP_URL_SOURCE = "https://demo.unified-streaming.com/k8s/features/stable/video/tears-of-steel/tears-of-steel.ism/.m3u8"

# Stream settings
STREAM_RECONNECT_INTERVAL_SEC = 3
STREAM_MAX_RETRIES = 5

# Detection thresholds
CHUNK_DURATION_SEC = 30
CONFIDENCE_THRESHOLD = 0.5
MIN_PERSON_AREA = 2500 # minimal bbox area

# Model settings
MODEL_S = "yolo12s.pt"
MODEL_M = "yolo12m.pt"
MODEL = MODEL_M
MODEL_PATH = PROJECT_ROOT / "models" / MODEL
MODEL_DEVICE = "cuda"  # "cuda" or "cpu"
MODEL_IMAGE_SIZE = 640
MODEL_HALF = True
MODEL_MAX_DETECTIONS = 50
MODEL_CLASSES = [0]  # only "person"

# Screenshot settings
SAVE_SCREENSHOTS = True
SCREENSHOT_FULL_RESOLUTION = True  # save original frame
SCREENSHOT_DRAW_BOXES = True
SCREENSHOT_MIN_INTERVAL_SEC = 2

# TCP Server settings
TCP_HOST = os.getenv("TCP_HOST", "192.168.137.1")
TCP_PORT = int(os.getenv("TCP_PORT", "5000"))
FRAME_SKIP_RATE = 3 # 24 FPS from Camera / 8 Frames in chunk = 3

# Notification
USE_TELEGRAM = os.getenv("USE_TELEGRAM", "false").lower() == "true"
USE_DISCORD  = os.getenv("USE_DISCORD", "false").lower() == "true"
USE_DB = os.getenv("USE_DB", "false").lower() == "true"
COOLDOWN = 10  # минимальный интервал между уведомлениями (секунды)
MIN_CHANGE_INTERVAL = 7  # минимальный интервал при изменении количества детекций (секунды)

# DB
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg2://app_user:dji_app_password@localhost:5432/app_db")