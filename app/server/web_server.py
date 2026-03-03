"""
Minimal FastAPI server for WebSocket video streaming
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import os
from config import PROJECT_ROOT
from app.streaming.streaming_worker import StreamingWorker


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    # Startup: start streaming worker if queues are set
    if hasattr(app.state, 'streaming_worker') and app.state.streaming_worker:
        await app.state.streaming_worker.start()

    yield

    # Shutdown: stop streaming worker
    if hasattr(app.state, 'streaming_worker') and app.state.streaming_worker:
        await app.state.streaming_worker.stop()


app = FastAPI(lifespan=lifespan)

# Serve static files
static_dir = PROJECT_ROOT / "static"
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


def setup_streaming(live_queue, detection_queue):
    """Setup streaming worker with queues (call before running uvicorn)"""
    app.state.streaming_worker = StreamingWorker(live_queue, detection_queue)


@app.get("/", response_class=HTMLResponse)
async def get_index():
    """Serve index page"""
    html_path = os.path.join(static_dir, "index.html")
    if os.path.exists(html_path):
        with open(html_path, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>index.html not found</h1>"


@app.websocket("/ws/live")
async def websocket_live(websocket: WebSocket):
    """WebSocket endpoint for live video stream (24 fps)"""
    await websocket.accept()

    streaming_worker = app.state.streaming_worker
    streaming_worker.register_live_client(websocket)

    try:
        while True:
            await websocket.receive_text()
    except Exception:
        streaming_worker.live_clients.discard(websocket)


@app.websocket("/ws/detection")
async def websocket_detection(websocket: WebSocket):
    """WebSocket endpoint for detection video stream (~1 fps)"""
    await websocket.accept()

    streaming_worker = app.state.streaming_worker
    streaming_worker.register_detection_client(websocket)

    try:
        while True:
            await websocket.receive_text()
    except Exception:
        streaming_worker.detection_clients.discard(websocket)