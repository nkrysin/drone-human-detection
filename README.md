# DJI Drone Human Detection Backend Pipeline



## Project Overview

This is a comprehensive real-time video processing and human detection system designed for DJI drones. The system processes live video streams via TCP, detects people using YOLO models, and sends notifications through multiple channels (Telegram, Discord). It features a modern web interface for live monitoring, detection visualization, and event history tracking.

## Main Features

### Core Functionality
* **Multi-Source Video Processing**: Support for DJI drone TCP streams and local video files
* **Real-Time Object Detection**: YOLO12-based human detection with configurable confidence thresholds
* **Live Streaming**: WebSocket-based live video and detection stream viewing
* **Screenshot Capture**: Automatic screenshot saving with bounding box visualization
* **Multi-Channel Notifications**:
  - Telegram bot with interactive subscription management
  - Discord bot with similar functionality
  - PostgreSQL database logging for event history

### User Interface
* **Streamlit Web Dashboard** (`gui/dashboard.py`):
  - Live video stream viewer
  - Real-time detection stream with bounding boxes
  - Detection event history with screenshot gallery
  - Dynamic notification settings (Database, Telegram, Discord)
  - Responsive design for desktop and mobile

### Bot Features
* Interactive subscription management via Telegram/Discord
* Start/stop notifications per video source
* User chat/channel registration
* Command-based interface (`/start`, `/help`, `/settings`, `/chatid`)

## Technology Stack

### Core Technologies
* **Python 3.11** with Conda environment
* **YOLO12** (Ultralytics) - `yolo12m.pt` model for GPU acceleration
* **FastAPI** - Web server with WebSocket support for real-time streaming
* **Streamlit** - Interactive web dashboard
* **PostgreSQL** - Event and user data persistence
* **Docker & Docker Compose** - Containerized deployment

### Key Libraries
* `ultralytics` - YOLO model inference
* `opencv-python` - Video frame processing
* `ffmpeg-python` - Video decoding and stream handling
* `sqlalchemy` - Database ORM
* `python-telegram-bot` - Telegram bot API
* `discord.py` - Discord bot API
* `fastapi` & `uvicorn` - Web server and WebSocket
* `streamlit` - Dashboard UI

## Architecture

### Pipeline Overview

![DJI Human Detection](readme.png)

### Components

1. **Video Handling** (`app/video_handler/`)
   - `tcp_decoder.py` - H.264 stream decoder
   - `decoder_worker.py` - Threaded video decoding worker
   - `file_video_reader.py` - File-based video reader
   - `rtmp_video_reader.py` - RTMP stream handler (planned)
   - Handles reconnection logic and frame skipping

2. **Video Processing** (`app/video_chunker.py`)
   - Frame batching into chunks (default: 8 frames)
   - Frame skipping for performance optimization (configurable via `FRAME_SKIP_RATE`)
   - Queue-based architecture for thread-safe processing

3. **Object Detection** (`app/recognition/`)
   - `model.py` - YOLO model wrapper with GPU support
   - `detection_worker.py` - Threaded detection worker
   - `visualizer.py` - Bounding box drawing and visualization
   - Configurable confidence threshold and minimum person area

4. **Notification System** (`app/notifications/`)
   - `manager.py` - Unified notification manager
   - `telegram/` - Telegram bot and notifier
   - `discord/` - Discord bot and notifier
   - Smart cooldown system to prevent spam
   - Configurable notification intervals

5. **Database** (`app/database/`)
   - PostgreSQL with SQLAlchemy ORM
   - Models: Users, Chats, VideoSources, Subscriptions, Events
   - Automatic schema initialization

6. **Web Server** (`app/server/`)
   - `web_server.py` - FastAPI application
   - `tcp_server.py` - TCP stream receiver
   - WebSocket endpoints for live and detection streams

7. **Web Interface** (`gui/`)
   - Streamlit dashboard with live video streaming
   - Real-time settings management
   - Event history browser with screenshot viewer

### Docker Architecture

The system runs as microservices via Docker Compose:

* **PostgreSQL Database** (`db`) - Data persistence
* **Telegram Bot** (`telegram-bot`) - User interaction and notifications
* **Discord Bot** (`discord-bot`) - User interaction and notifications
* **Streamlit GUI** (`streamlit-gui`) - Web dashboard on port 8501
* **Main Application** (host) - Video processing and detection pipeline

## Configuration

### Environment Variables (`.env`)

```bash
# Operation Mode
MODE=TCP  # TCP, VIDEO, or RTMP

# TCP Settings
TCP_HOST=192.168.137.1
TCP_PORT=5000

# Database
POSTGRES_DB=app_db
POSTGRES_USER=app_user
POSTGRES_PASSWORD=dji_app_password
DATABASE_URL=postgresql+psycopg2://app_user:dji_app_password@localhost:5432/app_db

# Notification Channels
USE_TELEGRAM=true
USE_DISCORD=true
USE_DB=true

# Bot Tokens
TELEGRAM_BOT_TOKEN=your_telegram_token
DISCORD_BOT_TOKEN=your_discord_token
```

### Application Settings (`app/cfg/app_config.py`)

* **Model**: YOLO12m (`yolo12m.pt`)
* **Device**: CUDA (GPU acceleration)
* **Confidence Threshold**: 0.5
* **Min Person Area**: 2500 pixels
* **Frame Skip Rate**: 3 (processes every 3rd frame)
* **Screenshot Settings**: Full resolution with bounding boxes
* **Notification Cooldown**: 10 seconds default, 7 seconds on detection count change

## Installation & Usage

### Prerequisites

* NVIDIA GPU with CUDA support (recommended: RTX 3060 or better)
* Docker and Docker Compose
* Conda (for local development)
* YOLO12 model file — place `yolo12m.pt` into the `models/` directory at the project root:
  ```
  models/
  └── yolo12m.pt
  ```
  Download it from the [Ultralytics releases](https://github.com/ultralytics/assets/releases).

### Docker Deployment

1. Clone the repository:
2. Create `.env` file with your configuration (see Configuration section)

3. Start the services:
```bash
docker-compose up -d
```

4. Run the main detection application on the host:
```bash
conda env create -f environment.yml
conda activate dji-human-detection
python main.py
```

5. Access the web dashboard:
```
http://localhost:8501
```

## Usage Modes

### TCP Mode (DJI Drone)
```bash
MODE=TCP python main.py
```
Connects to DJI drone via TCP on configured host:port, processes H.264 stream in real-time.

### Video File Mode
```bash
MODE=VIDEO python main.py
```
Processes local video file from `INPUT_DIR/example.mp4`.

### RTMP Mode
```bash
MODE=RTMP python main.py
```
Will support RTMP/RTSP streams.

## Bot Commands

### Telegram Bot
* `/start` - Initialize bot and register user
* `/help` - Show available commands
* `/settings` - Manage notification subscriptions
* `/chatid` - Get current chat ID for configuration

### Discord Bot
Similar command structure adapted for Discord interface.
