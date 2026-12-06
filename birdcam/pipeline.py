"""Decision logic: when to look harder, and when a bird counts as a visit.

Kept free of camera and network code so it can be tested on any computer.
"""
from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, time as dtime

import cv2
import numpy as np

from .models import Species

SENSITIVITY = {  # (pixel change threshold, fraction of box that must change)
    "low": (35, 0.010),
    "medium": (25, 0.004),
    "high": (15, 0.0015),
}


class MotionDetector:
    """Cheap check on the small preview image: did anything move in the feeder box?

    Keeps a slowly-updating average of the scene, so swaying shadows and
    changing light fade into the background instead of triggering forever.
    """

    def __init__(self, sensitivity: str = "medium"):
        self.avg: np.ndarray | None = None
        self.mask: np.ndarray | None = None
        self.set_sensitivity(sensitivity)

    def set_sensitivity(self, sensitivity: str) -> None:
        self.pixel_thresh, self.area_thresh = SENSITIVITY.get(sensitivity, SENSITIVITY["medium"])

    def reset(self) -> None:
        self.avg = None

    def update(self, gray: np.ndarray) -> bool:
        small = cv2.GaussianBlur(cv2.resize(gray, (160, 120)), (5, 5), 0).astype(np.float32)
        if self.avg is None or self.avg.shape != small.shape:
            self.avg = small.copy()
            return False
        diff = cv2.absdiff(small, self.avg)
        cv2.accumulateWeighted(small, self.avg, 0.05)
        self.mask = (diff > self.pixel_thresh).astype(np.uint8)
        changed = float(np.count_nonzero(self.mask)) / diff.size
        return changed >= self.area_thresh

    def regions(self, max_regions: int = 3) -> list[tuple[float, float, float, float]]:
        """Where the last movement was, as (x1, y1, x2, y2) fractions, biggest first."""
        if self.mask is None:
            return []
        m = cv2.dilate(self.mask, np.ones((5, 5), np.uint8), iterations=2)
        n, _, stats, _ = cv2.connectedComponentsWithStats(m)
        mh, mw = m.shape
        boxes = []
        for i in range(1, n):
            x, y, bw, bh, area = stats[i]
            if area >= 6:
                boxes.append((area, (x / mw, y / mh, (x + bw) / mw, (y + bh) / mh)))
        return [b for _, b in sorted(boxes, reverse=True)[:max_regions]]


def looks_like_daylight(y: np.ndarray, u: np.ndarray, v: np.ndarray) -> bool:
    """Night-vision frames are dark or colourless (black and white IR).

    The bird model was trained on colour photos, so it is unreliable on those.
    """
    brightness = float(y.mean())
    colourfulness = float(np.abs(u.astype(np.int16) - 128).mean() + np.abs(v.astype(np.int16) - 128).mean())
    return brightness > 35 and colourfulness > 2.5


def in_quiet_hours(now: datetime, start: str, end: str) -> bool:
    s = dtime.fromisoformat(start)
    e = dtime.fromisoformat(end)
    t = now.time()
    if s <= e:
        return s <= t < e
    return t >= s or t < e  # wraps past midnight, e.g. 21:00-07:00


@dataclass
class Observation:
    t: float
    species: Species
    crop_jpeg: bytes


@dataclass
class Confirmed:
    species: Species          # best-scoring observation of this species
    crop_jpeg: bytes
    seen_count: int
    unusual: bool


@dataclass
class SightingTracker:
    """Turns noisy per-frame guesses into confirmed visits.

    A species is confirmed when it is the top guess with enough confidence
    in `confirm_frames` frames within `window` seconds. After a confirmation
    the species goes quiet for `cooldown` seconds so one long visit sends one
    alert. Off-local-list species are not hidden, only flagged as unusual.
    """

    local_species: set[str]
    confidence: float = 0.70
    confirm_frames: int = 2
    window: float = 8.0
    cooldown: float = 15 * 60
    recent: deque = field(default_factory=deque)
    last_confirmed: dict = field(default_factory=dict)

    def add(self, obs: Observation, now: float | None = None) -> Confirmed | None:
        now = obs.t if now is None else now
        while self.recent and now - self.recent[0].t > self.window:
            self.recent.popleft()
        if obs.species.score < self.confidence:
            return None
        self.recent.append(obs)
        key = obs.species.binomial
        same = [o for o in self.recent if o.species.binomial == key]
        if len(same) < self.confirm_frames:
            return None
        if now - self.last_confirmed.get(key, -1e18) < self.cooldown:
            return None
        self.last_confirmed[key] = now
        best = max(same, key=lambda o: o.species.score)
        self.recent = deque(o for o in self.recent if o.species.binomial != key)
        return Confirmed(best.species, best.crop_jpeg, len(same), key not in self.local_species)


class HourlyLimiter:
    def __init__(self, max_per_hour: int):
        self.max = max_per_hour
        self.sent: deque = deque()

    def allow(self, now: float | None = None) -> bool:
        now = time.time() if now is None else now
        while self.sent and now - self.sent[0] > 3600:
            self.sent.popleft()
        if len(self.sent) >= self.max:
            return False
        self.sent.append(now)
        return True
