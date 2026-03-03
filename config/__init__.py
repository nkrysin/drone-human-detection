from pathlib import Path

# Path Settings
PROJECT_ROOT = Path(__file__).resolve().parent.parent
# Notification Paths
NOTIFICATIONS_DIR = PROJECT_ROOT / "notifications"
SCREENSHOTS_DIR = NOTIFICATIONS_DIR / "screenshots"
LOGS_DIR = NOTIFICATIONS_DIR / "logs"

# For local video recognition
INPUT_DIR = PROJECT_ROOT / "input"
