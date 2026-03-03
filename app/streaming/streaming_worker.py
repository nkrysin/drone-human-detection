import asyncio
from queue import Queue, Empty
from typing import Set
from fastapi import WebSocket
import cv2
import numpy as np


class StreamingWorker:
    """
    Async streaming worker - runs in FastAPI's event loop.

    Two channels:
    1. live_frames_queue -> raw frames ~24fps
    2. detection_frames_queue -> frames with bounding boxes ~1fps
    """

    def __init__(self, live_frames_queue: Queue, detection_frames_queue: Queue):
        self.live_frames_queue = live_frames_queue
        self.detection_frames_queue = detection_frames_queue

        self.live_clients: Set[WebSocket] = set()
        self.detection_clients: Set[WebSocket] = set()

        self._running = False
        self._tasks: list[asyncio.Task] = []

    def register_live_client(self, ws: WebSocket):
        self.live_clients.add(ws)

    def register_detection_client(self, ws: WebSocket):
        self.detection_clients.add(ws)

    async def _broadcast_live_frame(self, frame):
        """Send live frame to all connected clients"""
        if not self.live_clients:
            return

        _, buffer = cv2.imencode('.jpg', frame.image, [cv2.IMWRITE_JPEG_QUALITY, 80])
        jpeg_bytes = buffer.tobytes()

        dead_clients = []
        for ws in list(self.live_clients):
            try:
                await ws.send_bytes(jpeg_bytes)
            except Exception:
                dead_clients.append(ws)

        for ws in dead_clients:
            self.live_clients.discard(ws)

    async def _broadcast_detection_frame(self, frame_with_boxes):
        """Send detection frame (with bounding boxes) to all connected clients"""
        if not self.detection_clients:
            return

        _, buffer = cv2.imencode('.jpg', frame_with_boxes, [cv2.IMWRITE_JPEG_QUALITY, 90])
        jpeg_bytes = buffer.tobytes()

        dead_clients = []
        for ws in list(self.detection_clients):
            try:
                await ws.send_bytes(jpeg_bytes)
            except Exception:
                dead_clients.append(ws)

        for ws in dead_clients:
            self.detection_clients.discard(ws)

    async def _get_from_queue(self, queue: Queue):
        """Non-blocking queue get using executor"""
        loop = asyncio.get_event_loop()
        try:
            return await asyncio.wait_for(
                loop.run_in_executor(None, queue.get, True, 0.05),
                timeout=0.1
            )
        except (Empty, asyncio.TimeoutError):
            return None

    async def _live_stream_loop(self):
        """Background task for live streaming"""
        print("[STREAMING WORKER] Live stream loop started")

        while self._running:
            try:
                frame = await self._get_from_queue(self.live_frames_queue)

                if frame is None:
                    await asyncio.sleep(0.01)
                    continue

                # Check for stop signal
                if not hasattr(frame, 'image'):
                    print("[STREAMING WORKER] Received stop signal (live)")
                    break

                if self.live_clients:
                    await self._broadcast_live_frame(frame)

            except Exception as e:
                print(f"[STREAMING WORKER] Live stream error: {e}")
                await asyncio.sleep(0.01)

        print("[STREAMING WORKER] Live stream loop stopped")

    async def _detection_stream_loop(self):
        """Background task for detection streaming"""
        print("[STREAMING WORKER] Detection stream loop started")
        frames_sent = 0

        while self._running:
            try:
                frame_with_boxes = await self._get_from_queue(self.detection_frames_queue)

                # None from timeout - no data yet
                if frame_with_boxes is None:
                    await asyncio.sleep(0.05)
                    continue

                # Check if it's a numpy array (valid frame) or stop signal
                if not isinstance(frame_with_boxes, np.ndarray):
                    print("[STREAMING WORKER] Received stop signal (detection)")
                    break

                if self.detection_clients:
                    await self._broadcast_detection_frame(frame_with_boxes)
                    frames_sent += 1
                    if frames_sent % 10 == 0:
                        print(f"[STREAMING WORKER] Detection frames sent: {frames_sent}")

            except Exception as e:
                print(f"[STREAMING WORKER] Detection stream error: {e}")
                await asyncio.sleep(0.05)

        print(f"[STREAMING WORKER] Detection stream loop stopped. Total frames: {frames_sent}")

    async def start(self):
        """Start background streaming tasks"""
        if self._running:
            return

        self._running = True
        self._tasks = [
            asyncio.create_task(self._live_stream_loop()),
            asyncio.create_task(self._detection_stream_loop())
        ]
        print("[STREAMING WORKER] Started")

    async def stop(self):
        """Stop background streaming tasks"""
        self._running = False

        for task in self._tasks:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

        self._tasks = []
        print("[STREAMING WORKER] Stopped")