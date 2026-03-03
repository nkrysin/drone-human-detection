import av
import datetime as dt
import os
from dateutil import parser
from app.cfg.app_classes import VideoSourceConfig, Frame


class FileVideoReader:
    def __init__(self, config: VideoSourceConfig):
        self.source_id = config.source_id
        self.file_path = config.video_path

        self.container = av.open(self.file_path)
        self.frame_index = 0

        self.stream = self.container.streams.video[0]

        self._frames = self.container.decode(self.stream)


        self._possible_time_keys = [
            "creation_time",
            "com.apple.quicktime.creationdate",
            "com.dji.creationTime",
            "date",
            "xmp:CreateDate",
            "QuickTime:CreateDate"
        ]
        self.video_created_at = self._get_timestamp()

    def read_frame(self) -> Frame | None:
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
            captured_at=self.video_created_at + dt.timedelta(seconds=timestamp),
            image=av_frame.to_ndarray(format='bgr24')
        )


    def _get_timestamp(self):
        parsed_time = None
        meta = self._collect_metadata()
        if meta:
            for key in self._possible_time_keys:
                if key in meta:
                    parsed_time = parser.parse(meta[key])
                    break

        if parsed_time is None:
            stat = os.stat(self.file_path)
            return dt.datetime.fromtimestamp(stat.st_ctime)

        return parsed_time


    def _collect_metadata(self) -> dict | None:
        meta = {}
        meta.update(self.container.metadata or {})
        meta.update(self.stream.metadata or {})
        if len(meta.keys()) == 0:
            return None
        else:
            return meta
