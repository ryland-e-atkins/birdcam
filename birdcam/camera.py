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


class PiCamera:
    def __init__(self, rotate_180: bool = False):
        from picamera2 import Picamera2  # only exists on the Pi
        from libcamera import Transform

        self.cam = Picamera2()
        last_err = None
        # Full resolution needs ~50MB of camera memory; fall back if the Pi refuses.
        for size, buffers in ((MAIN_SIZE, 3), (MAIN_SIZE, 2), ((1920, 1440), 3)):
            try:
                cfg = self.cam.create_video_configuration(
                    main={"size": size, "format": "RGB888"},  # numpy order is B,G,R
                    lores={"size": LORES_SIZE, "format": "YUV420"},
                    transform=Transform(hflip=rotate_180, vflip=rotate_180),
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
        return Frame(y, u, v, preview, main)

    def close(self) -> None:
        self.cam.stop()
        self.cam.close()


class FakeCamera:
    """Cycles through photos in a folder, switching every few seconds."""

    def __init__(self, folder: str, seconds_per_image: float = 6.0, rotate_180: bool = False):
        paths = sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
        if not paths:
            raise SystemExit(f"No images found in {folder}")
        self.images = []
        for p in paths:
            img = cv2.resize(cv2.imread(str(p)), MAIN_SIZE)
            self.images.append(cv2.rotate(img, cv2.ROTATE_180) if rotate_180 else img)
        self.period = seconds_per_image
        self.t0 = time.time()

    def capture(self, want_main: bool) -> Frame:
        time.sleep(0.1)
        idx = int((time.time() - self.t0) / self.period) % len(self.images)
        main = self.images[idx]
        preview = cv2.resize(main, LORES_SIZE, interpolation=cv2.INTER_AREA)
        yuv = cv2.cvtColor(preview, cv2.COLOR_BGR2YUV_I420)
        w, h = LORES_SIZE
        y = yuv[:h]
        u = yuv[h:h + h // 4].reshape(h // 2, w // 2)
        v = yuv[h + h // 4:].reshape(h // 2, w // 2)
        return Frame(y, u, v, preview, main.copy() if want_main else None)

    def close(self) -> None:
        pass


def open_camera(rotate_180: bool):
    fake = os.environ.get("BIRDCAM_FAKE_IMAGES")
    if fake:
        return FakeCamera(fake, rotate_180=rotate_180)
    return PiCamera(rotate_180=rotate_180)
