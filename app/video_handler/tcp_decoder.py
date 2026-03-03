import datetime as dt

from app.cfg.app_classes import VideoSourceConfig, RawPacket, Frame
import av

class VideoDecoder:
    def __init__(self, config: VideoSourceConfig):
        self.source_id = config.source_id
        self.codec = av.CodecContext.create("h264", "r")
        self.frame_index = 0

    def decode(self, packet: RawPacket) -> Frame | None:
        captured_at = dt.datetime.now()

        try:
            for av_packet in self.codec.parse(packet.payload):
                for av_frame in self.codec.decode(av_packet):
                    self.frame_index += 1

                    return Frame(
                        source_id = self.source_id,
                        frame_index = self.frame_index,
                        timestamp = packet.timestamp_ms / 1000.0,
                        captured_at = captured_at,
                        image = av_frame.to_ndarray(format='bgr24')
                    )
        except av.error.InvalidDataError:
            pass
        return None