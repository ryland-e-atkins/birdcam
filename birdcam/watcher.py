"""The main loop: camera -> motion -> bird detector -> species -> visit -> alert."""
from __future__ import annotations

import logging
import threading
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

from . import config as config_mod
from . import notify
from .camera import open_camera
from .models import Classifier, Detector, locate_birds, square_crop
from .pipeline import (HourlyLimiter, MotionDetector, Observation, SightingTracker,
                       in_quiet_hours, looks_like_daylight)
from .store import Store

log = logging.getLogger(__name__)

PACKAGE_DIR = Path(__file__).resolve().parent
MOTION_HOLD_SECONDS = 4.0     # keep looking for birds this long after motion stops
PREVIEW_FPS = 5
ZOOM_MAX_WIDTH = 960


def load_local_species(path: Path = PACKAGE_DIR / "local_species.txt") -> set[str]:
    names = set()
    for line in path.read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            names.add(" ".join(line.split()[:2]))
    return names


def jpeg(img: np.ndarray, quality: int = 80) -> bytes:
    return cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])[1].tobytes()


def box_pixels(box: list[float], w: int, h: int) -> tuple[int, int, int, int]:
    x1, y1, x2, y2 = box
    x1, x2 = sorted((min(max(x1, 0.0), 1.0), min(max(x2, 0.0), 1.0)))
    y1, y2 = sorted((min(max(y1, 0.0), 1.0), min(max(y2, 0.0), 1.0)))
    px1, py1, px2, py2 = int(x1 * w), int(y1 * h), int(x2 * w), int(y2 * h)
    if px2 - px1 < 16 or py2 - py1 < 16:  # degenerate box: fall back to whole frame
        return 0, 0, w, h
    return px1, py1, px2, py2


class Watcher(threading.Thread):
    def __init__(self, store: Store, model_dir: Path):
        super().__init__(daemon=True, name="watcher")
        self.store = store
        self.model_dir = model_dir
        self.cfg = config_mod.load()
        self.settings_changed = threading.Event()
        self.camera_needs_restart = False
        self.zoom_viewers = 0
        self._lock = threading.Lock()
        self.preview_jpeg: bytes | None = None
        self.zoom_jpeg: bytes | None = None
        self.status: dict = {"daylight": None, "motion": False, "last_guess": None,
                             "last_frame": 0.0, "started": time.time()}
        self.local_species = load_local_species()
        self.running = True

    # ---- called from the web server -------------------------------------
    def reload_settings(self, restart_camera: bool = False) -> None:
        self.camera_needs_restart = self.camera_needs_restart or restart_camera
        self.settings_changed.set()

    def viewer(self, delta: int) -> None:
        with self._lock:
            self.zoom_viewers = max(0, self.zoom_viewers + delta)

    # ---- the loop --------------------------------------------------------
    def _apply_settings(self) -> None:
        self.cfg = config_mod.load()
        d, n = self.cfg["detection"], self.cfg["notifications"]
        self.motion.set_sensitivity(d["motion_sensitivity"])
        self.motion.reset()
        self.tracker.confidence = float(d["species_confidence"])
        self.tracker.confirm_frames = int(d["confirm_frames"])
        self.tracker.window = float(d["confirm_window_seconds"])
        self.tracker.cooldown = float(n["cooldown_minutes"]) * 60
        self.limiter.max = int(n["max_per_hour"])

    def run(self) -> None:
        try:
            self._run()
        except Exception:
            log.exception("Watcher crashed")
            # Exit the whole process so systemd restarts it cleanly.
            import os
            os._exit(1)

    def _run(self) -> None:
        detector = Detector(self.model_dir)
        classifier = Classifier(self.model_dir)
        self.motion = MotionDetector()
        self.tracker = SightingTracker(self.local_species)
        self.limiter = HourlyLimiter(12)
        self._apply_settings()
        cam = open_camera(int(self.cfg["camera"]["rotation"]))
        log.info("Camera started")

        active_until = 0.0
        hints: list = []
        last_preview = last_zoom = last_prune = 0.0
        while self.running:
            if self.settings_changed.is_set():
                self.settings_changed.clear()
                self._apply_settings()
                if self.camera_needs_restart:
                    self.camera_needs_restart = False
                    cam.close()
                    cam = open_camera(int(self.cfg["camera"]["rotation"]))

            now = time.time()
            d = self.cfg["detection"]
            want_zoom = self.zoom_viewers > 0 and now - last_zoom >= 1 / PREVIEW_FPS
            looking = now < active_until
            frame = cam.capture(want_main=looking or want_zoom)
            self.status["last_frame"] = now

            # Feeder box in preview coordinates
            ph, pw = frame.y.shape
            bx1, by1, bx2, by2 = box_pixels(d["feeder_box"], pw, ph)

            moved = self.motion.update(frame.y[by1:by2, bx1:bx2])
            daylight = looks_like_daylight(frame.y, frame.u, frame.v)
            self.status["daylight"] = daylight
            self.status["motion"] = moved
            if moved:
                active_until = now + MOTION_HOLD_SECONDS
                hints = self.motion.regions()

            if now - last_preview >= 1 / PREVIEW_FPS:
                last_preview = now
                prev = frame.preview_bgr.copy()
                cv2.rectangle(prev, (bx1, by1), (bx2 - 1, by2 - 1), (0, 200, 255), 2)
                self.preview_jpeg = jpeg(prev, 75)

            if frame.main_bgr is not None:
                mh, mw = frame.main_bgr.shape[:2]
                mx1, my1, mx2, my2 = box_pixels(d["feeder_box"], mw, mh)
                roi = frame.main_bgr[my1:my2, mx1:mx2]
                if want_zoom:
                    last_zoom = now
                    scale = min(1.0, ZOOM_MAX_WIDTH / roi.shape[1])
                    z = cv2.resize(roi, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA) if scale < 1 else roi
                    self.zoom_jpeg = jpeg(z, 80)
                if looking and (daylight or not d["daylight_only"]):
                    self._look_for_birds(roi, hints, detector, classifier)

            if now - last_prune > 6 * 3600:
                last_prune = now
                removed = self.store.prune(int(self.cfg["general"]["keep_days"]))
                if removed:
                    log.info("Pruned %d old sightings", removed)

    def _look_for_birds(self, roi_bgr: np.ndarray, hints: list, detector: Detector, classifier: Classifier) -> None:
        d = self.cfg["detection"]
        boxes = locate_birds(detector, roi_bgr, hints, float(d["detector_confidence"]))
        for box in boxes[:3]:
            crop = square_crop(roi_bgr, box)
            if min(crop.shape[:2]) < 48:  # too small to identify
                continue
            top = classifier.classify(np.ascontiguousarray(crop[..., ::-1]), top_k=1)[0]
            now = time.time()
            self.status["last_guess"] = {"common": top.common, "score": round(top.score, 2), "t": now}
            photo = cv2.resize(crop, (480, 480), interpolation=cv2.INTER_AREA) if crop.shape[0] > 480 else crop
            confirmed = self.tracker.add(Observation(now, top, jpeg(photo, 88)))
            if confirmed:
                self._on_visit(confirmed)

    def _on_visit(self, c) -> None:
        sid = self.store.add(c.species.common, c.species.scientific, c.species.score, c.unusual, c.crop_jpeg)
        log.info("Visit: %s (%.0f%%)%s", c.species.common, c.species.score * 100, " [unusual]" if c.unusual else "")
        n = self.cfg["notifications"]
        if not n["enabled"]:
            return
        if n["quiet_hours_enabled"] and in_quiet_hours(datetime.now(), n["quiet_start"], n["quiet_end"]):
            return
        if not self.limiter.allow():
            log.info("Hourly notification cap reached; logged but not sent")
            return
        threading.Thread(target=self._send, args=(sid, c), daemon=True).start()

    def _send(self, sid: int, c) -> None:
        n, g = self.cfg["notifications"], self.cfg["general"]
        pct = round(c.species.score * 100)
        if c.unusual:
            title = f"Possible {c.species.common}?"
            msg = f"Unusual for this area, so check the photo. ({pct}% sure)"
        else:
            title = f"{c.species.common} at {g['feeder_name']}"
            msg = f"{pct}% sure"
        ok = notify.send(n["ntfy_server"], n["ntfy_topic"], title, msg,
                         image_jpeg=c.crop_jpeg if n["include_photo"] else None,
                         click_url=g["base_url"].rstrip("/") + "/visitors")
        if ok:
            self.store.mark_notified(sid)
