"""Camera access.

The camera produces two images from every frame at once:
  * main:  full 5MP (2592x1944) picture, used to cut out sharp bird crops
  * lores: small 640x480 preview, used for motion checks and the live view
Making both in the camera hardware is far cheaper than shrinking the big one
in Python.

FakeCamera lets you run the whole app on a laptop without a Pi, using a
folder of photos instead (set BIRDCAM_FAKE_IMAGES=/path/to/folder).
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

MAIN_SIZE = (2592, 1944)
LORES_SIZE = (640, 480)


@dataclass
class Frame:
    y: np.ndarray            # brightness channel of the preview (480x640)
    u: np.ndarray            # colour channels of the preview (240x320 each)
    v: np.ndarray
    preview_bgr: np.ndarray  # 640x480 colour preview
    main_bgr: np.ndarray | None  # full resolution, only when asked for


def _split(rotation: int) -> tuple[bool, int | None]:
    """Turn a clockwise rotation into a free hardware 180-degree flip plus an
    optional 90-degree software turn (the Pi's camera hardware can only flip)."""
    flip = rotation in (180, 270)
    turn = cv2.ROTATE_90_CLOCKWISE if rotation in (90, 270) else None
    return flip, turn


def _turned(frame: Frame, turn: int | None) -> Frame:
    if turn is None:
        return frame
    r = lambda a: None if a is None else cv2.rotate(a, turn)  # noqa: E731
    return Frame(r(frame.y), r(frame.u), r(frame.v), r(frame.preview_bgr), r(frame.main_bgr))


class PiCamera:
    def __init__(self, rotation: int = 0):
        from picamera2 import Picamera2  # only exists on the Pi
        from libcamera import Transform

        flip, self.turn = _split(rotation)
        self.cam = Picamera2()
        last_err = None
        # Full resolution needs ~50MB of camera memory; fall back if the Pi refuses.
        for size, buffers in ((MAIN_SIZE, 3), (MAIN_SIZE, 2), ((1920, 1440), 3)):
            try:
                cfg = self.cam.create_video_configuration(
                    main={"size": size, "format": "RGB888"},  # numpy order is B,G,R
                    lores={"size": LORES_SIZE, "format": "YUV420"},
                    transform=Transform(hflip=flip, vflip=flip),
                    buffer_count=buffers,
                    controls={"FrameRate": 10},
                )
                self.cam.configure(cfg)
                self.cam.start()
                break
            except Exception as e:  # noqa: BLE001 - libcamera raises plain RuntimeError
                last_err = e
                try:
                    self.cam.stop()
                except Exception:
                    pass
        else:
            raise RuntimeError(f"Could not start the camera: {last_err}")
        time.sleep(1.0)  # let exposure and white balance settle

    def capture(self, want_main: bool) -> Frame:
        req = self.cam.capture_request()
        try:
            lo = req.make_array("lores")
            main = req.make_array("main") if want_main else None
        finally:
            req.release()
        w, h = LORES_SIZE
        y = lo[:h, :w]
        u = lo[h:h + h // 4].reshape(h // 2, w // 2)
        v = lo[h + h // 4:h + h // 2].reshape(h // 2, w // 2)
        preview = cv2.cvtColor(lo[: h * 3 // 2, :w], cv2.COLOR_YUV420p2BGR)
        return _turned(Frame(y, u, v, preview, main), self.turn)

    def close(self) -> None:
        self.cam.stop()
        self.cam.close()


class FakeCamera:
    """Cycles through photos in a folder, switching every few seconds."""

    def __init__(self, folder: str, seconds_per_image: float = 6.0, rotation: int = 0):
        paths = sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
        if not paths:
            raise SystemExit(f"No images found in {folder}")
        self.images = []
        for p in paths:
            img = cv2.resize(cv2.imread(str(p)), MAIN_SIZE)
            # Simulates a camera mounted the other way round, so the setting has to undo it
            undo = {90: cv2.ROTATE_90_COUNTERCLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_CLOCKWISE}.get(rotation)
            self.images.append(img if undo is None else cv2.rotate(img, undo))
        self.rotation = rotation
        self.period = seconds_per_image
        self.t0 = time.time()

    def capture(self, want_main: bool) -> Frame:
        time.sleep(0.1)
        idx = int((time.time() - self.t0) / self.period) % len(self.images)
        main = self.images[idx]
        if self.rotation:  # apply the setting, like PiCamera does
            main = cv2.rotate(main, {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}[self.rotation])
        ph, pw = (LORES_SIZE[1], LORES_SIZE[0]) if main.shape[0] < main.shape[1] else (LORES_SIZE[0], LORES_SIZE[1])
        preview = cv2.resize(main, (pw, ph), interpolation=cv2.INTER_AREA)
        yuv = cv2.cvtColor(preview, cv2.COLOR_BGR2YUV_I420)
        w, h = pw, ph
        y = yuv[:h]
        u = yuv[h:h + h // 4].reshape(h // 2, w // 2)
        v = yuv[h + h // 4:].reshape(h // 2, w // 2)
        return Frame(y, u, v, preview, main.copy() if want_main else None)

    def close(self) -> None:
        pass


def open_camera(rotation: int):
    fake = os.environ.get("BIRDCAM_FAKE_IMAGES")
    if fake:
        return FakeCamera(fake, rotation=rotation)
    return PiCamera(rotation=rotation)
