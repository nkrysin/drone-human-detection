import datetime as dt
from app.cfg.app_classes import VideoSourceConfig, Frame
import av

class RTMPVideoReader:
    def __init__(self, config: VideoSourceConfig):
        self.source_id = config.source_id
        self.video_path = config.video_path

        self.container = av.open(self.video_path)
        self.frame_index = 0

        self.stream = self.container.streams.video[0]
        self._frames = self.container.decode(self.stream)

    def read_frame(self) -> Frame | None:
        captured_at = dt.datetime.now()

        try:
            av_frame = next(self._frames)
        except StopIteration:
            return None

        self.frame_index += 1

        if av_frame.time is not None:
            timestamp = float(av_frame.time)
        elif av_frame.pts is not None and av_frame.time_base is not None:
            timestamp = av_frame.pts * av_frame.time_base
        else:
            timestamp = 0.0

        return Frame(
            source_id=self.source_id,
            frame_index=self.frame_index,
            timestamp=timestamp,
            captured_at=captured_at + dt.timedelta(seconds=timestamp),
            image=av_frame.to_ndarray(format='bgr24')
        )

