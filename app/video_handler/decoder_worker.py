import threading
from queue import Queue
from typing import Optional
from app.video_chunker import VideoChunker


class DecoderWorker(threading.Thread):
    def __init__(
        self,
        packet_queue: Queue,
        handler,
        chunker: VideoChunker,
        frame_skip_rate: int = 1,
        streaming_queue: Optional[Queue] = None
    ):
        """
        Args:
            packet_queue: Queue with RawPacket objects
            handler: TCPHandler for decoding
            chunker: VideoChunker for detection pipeline
            streaming_queue: Optional queue for GUI streaming (all frames)
            frame_skip_rate: Send every Nth frame to detection (1 = all frames, 3 = every 3rd)
        """
        super().__init__(daemon=True)
        self.packet_queue = packet_queue
        self.handler = handler
        self.chunker = chunker
        self.frame_skip_rate = frame_skip_rate
        self.streaming_queue = streaming_queue

        self.frames_decoded = 0

        if self.streaming_queue:
            print(f"[DECODER] Mode: Streaming + Detection (skip rate: {self.frame_skip_rate})")
        else:
            print(f"[DECODER] Mode: Detection only (skip rate: {self.frame_skip_rate})")

    def run(self):
        while True:
            packet = self.packet_queue.get()

            # None - сигнал остановки
            if packet is None:
                self.packet_queue.task_done()
                break

            try:
                frame = self.handler.process_packet(packet)

                if frame is not None:
                    self.frames_decoded += 1

                    # GUI - 24 fps
                    if self.streaming_queue is not None:
                        try:
                            self.streaming_queue.put_nowait(frame)
                        except:
                            pass

                    # detection: every 3rd = 8 fps
                    if self.frames_decoded % self.frame_skip_rate == 0:
                        self.chunker.add_frame(frame)

                    # Logging every 100 frames
                    if self.frames_decoded % 100 == 0:
                        detection_frames = self.frames_decoded // self.frame_skip_rate
                        if self.streaming_queue:
                            print(f"[DECODER] Decoded {self.frames_decoded} frames "
                                  f"(Detection: {detection_frames}, Streaming: {self.frames_decoded})")
                        else:
                            print(f"[DECODER] Decoded {self.frames_decoded} frames "
                                  f"(Detection: {detection_frames})")

            except Exception as e:
                print(f"[DECODER] Error decoding packet: {e}")

            finally:
                self.packet_queue.task_done()

        print(f"✓ DecoderWorker stopped. Total frames decoded: {self.frames_decoded}")