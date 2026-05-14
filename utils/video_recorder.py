import os
import cv2
from datetime import datetime


class VideoRecorder:
    def __init__(self, log_dir: str = "logs/peoples", fps: float = 30.0):
        self.log_dir = log_dir
        self.fps = fps
        self._writer: cv2.VideoWriter | None = None
        self._active: bool = False
        self._start_time: str | None = None

    def start(self) -> None:
        self._active = True
        self._start_time = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self._writer = None

    def write(self, frame) -> None:
        if not self._active:
            return
        if self._writer is None:
            h, w = frame.shape[:2]
            path = os.path.join(self.log_dir, f"{self._start_time}.mp4")
            os.makedirs(self.log_dir, exist_ok=True)
            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            self._writer = cv2.VideoWriter(path, fourcc, self.fps, (w, h))
        self._writer.write(frame)

    def stop(self) -> None:
        self._active = False
        if self._writer is not None:
            self._writer.release()
            self._writer = None
