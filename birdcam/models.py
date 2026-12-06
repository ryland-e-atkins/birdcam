"""The two AI models.

1. Detector: a general object detector (trained on the COCO dataset, which
   has a "bird" class). It answers "is there a bird, and where?"
2. Classifier: Google's iNaturalist bird model (~965 species). It answers
   "which bird?" but only works well on a tight crop of one bird, which is
   why the detector runs first.

Both are small quantized TFLite models that run on the Pi's CPU via LiteRT.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

try:
    from ai_edge_litert.interpreter import Interpreter
except ImportError:  # older installs
    from tflite_runtime.interpreter import Interpreter  # type: ignore

DETECTOR_FILE = "ssd_mobilenet_v2_coco_quant_postprocess.tflite"
DETECTOR_LABELS = "coco_labels.txt"
CLASSIFIER_FILE = "mobilenet_v2_1.0_224_inat_bird_quant.tflite"
CLASSIFIER_LABELS = "inat_bird_labels.txt"

_LABEL_RE = re.compile(r"^(?P<sci>.+?)\s*\((?P<common>.+)\)\s*$")


@dataclass
class Box:
    x1: float  # pixel coords in the image the detector was given
    y1: float
    x2: float
    y2: float
    score: float

    @property
    def area(self) -> float:
        return max(0.0, self.x2 - self.x1) * max(0.0, self.y2 - self.y1)


@dataclass
class Species:
    common: str      # "Northern Cardinal"
    scientific: str  # "Cardinalis cardinalis"
    score: float     # 0-1

    @property
    def binomial(self) -> str:
        """Genus + species only, so subspecies match the local list."""
        return " ".join(self.scientific.split()[:2])


def parse_bird_label(line: str) -> tuple[str, str]:
    """'Cardinalis cardinalis (Northern Cardinal)' -> (common, scientific)."""
    m = _LABEL_RE.match(line.strip())
    if not m:
        return line.strip(), line.strip()
    return m.group("common"), m.group("sci")


def _input_tensor(interp: Interpreter, rgb: np.ndarray) -> None:
    det = interp.get_input_details()[0]
    _, h, w, _ = det["shape"]
    img = cv2.resize(np.ascontiguousarray(rgb),(int(w), int(h)), interpolation=cv2.INTER_AREA)
    if det["dtype"] == np.uint8:
        data = img.astype(np.uint8)
    else:  # float model: scale to [-1, 1]
        data = (img.astype(np.float32) / 127.5) - 1.0
    interp.set_tensor(det["index"], data[np.newaxis, ...])


class Detector:
    def __init__(self, model_dir: Path, threads: int = 3):
        self.interp = Interpreter(model_path=str(model_dir / DETECTOR_FILE), num_threads=threads)
        self.interp.allocate_tensors()
        labels = (model_dir / DETECTOR_LABELS).read_text().splitlines()
        self.bird_id = labels.index("bird")
        # Output order of TFLite_Detection_PostProcess: boxes, classes, scores, count
        outs = sorted(self.interp.get_output_details(), key=lambda d: d["name"])
        self._out = [d["index"] for d in outs]

    def find_birds(self, rgb: np.ndarray, min_score: float) -> list[Box]:
        h, w = rgb.shape[:2]
        _input_tensor(self.interp, rgb)
        self.interp.invoke()
        boxes, classes, scores, count = (self.interp.get_tensor(i) for i in self._out)
        found: list[Box] = []
        for i in range(int(count[0])):
            if int(classes[0][i]) != self.bird_id or scores[0][i] < min_score:
                continue
            y1, x1, y2, x2 = boxes[0][i]
            found.append(Box(x1 * w, y1 * h, x2 * w, y2 * h, float(scores[0][i])))
        return sorted(found, key=lambda b: b.area, reverse=True)


class Classifier:
    def __init__(self, model_dir: Path, threads: int = 3):
        self.interp = Interpreter(model_path=str(model_dir / CLASSIFIER_FILE), num_threads=threads)
        self.interp.allocate_tensors()
        lines = (model_dir / CLASSIFIER_LABELS).read_text().splitlines()
        self.labels = [parse_bird_label(l) for l in lines]
        self.background = {i for i, l in enumerate(lines) if l.strip().lower() == "background"}
        out = self.interp.get_output_details()[0]
        self._out_index = out["index"]
        self._out_dtype = out["dtype"]
        self._out_quant = out.get("quantization", (0.0, 0))

    def classify(self, rgb_crop: np.ndarray, top_k: int = 3) -> list[Species]:
        _input_tensor(self.interp, rgb_crop)
        self.interp.invoke()
        raw = self.interp.get_tensor(self._out_index)[0]
        if self._out_dtype == np.uint8:
            scale, zero = self._out_quant
            probs = (raw.astype(np.float32) - zero) * (scale or 1 / 255)
        else:
            probs = raw.astype(np.float32)
        for b in self.background:
            probs[b] = 0.0
        order = np.argsort(probs)[::-1][:top_k]
        return [Species(self.labels[i][0], self.labels[i][1], float(probs[i])) for i in order]


def square_crop(img: np.ndarray, box: Box, pad: float = 0.15) -> np.ndarray:
    """Cut a square around the bird with some margin.

    The model expects a square picture. Where the square would run off the
    edge of the frame, the missing part is filled with grey instead of
    shrinking the square, so a bird near the edge is never cut in half.
    """
    h, w = img.shape[:2]
    cx, cy = (box.x1 + box.x2) / 2, (box.y1 + box.y2) / 2
    s = int(max(box.x2 - box.x1, box.y2 - box.y1) * (1 + 2 * pad))
    x1, y1 = int(cx - s / 2), int(cy - s / 2)
    x2, y2 = x1 + s, y1 + s
    sub = img[max(y1, 0):min(y2, h), max(x1, 0):min(x2, w)]
    top, left = max(0, -y1), max(0, -x1)
    bottom, right = max(0, y2 - h), max(0, x2 - w)
    if top or left or bottom or right:
        sub = cv2.copyMakeBorder(sub, top, bottom, left, right, cv2.BORDER_CONSTANT, value=(128, 128, 128))
    return sub


def _iou(a: Box, b: Box) -> float:
    ix = max(0.0, min(a.x2, b.x2) - max(a.x1, b.x1))
    iy = max(0.0, min(a.y2, b.y2) - max(a.y1, b.y1))
    inter = ix * iy
    union = a.area + b.area - inter
    return inter / union if union else 0.0


def locate_birds(detector: Detector, roi_bgr: np.ndarray, hints: list[tuple[float, float, float, float]],
                 min_score: float, min_side: int = 160) -> list[Box]:
    """Find birds in the feeder box, including small ones.

    The detector shrinks whatever it is given to 300x300 pixels, so a small
    bird in a big feeder box can shrink to almost nothing. So besides one
    pass over the whole box, it also looks at a close-up square around each
    area where something moved (`hints`, as 0-1 fractions of the box), where
    the same bird is several times larger.
    """
    h, w = roi_bgr.shape[:2]
    found = detector.find_birds(np.ascontiguousarray(roi_bgr[..., ::-1]), min_score)
    # This detector only spots a bird reliably when it fills a good part of
    # the picture, so each movement area is checked at a tight and a loose zoom.
    for hx1, hy1, hx2, hy2 in hints[:2]:
        cx, cy = (hx1 + hx2) / 2 * w, (hy1 + hy2) / 2 * h
        blob = max((hx2 - hx1) * w, (hy2 - hy1) * h)
        for zoom in (1.3, 2.0):
            side = int(min(max(blob * zoom, min_side), w, h))
            x1 = int(min(max(cx - side / 2, 0), w - side))
            y1 = int(min(max(cy - side / 2, 0), h - side))
            crop = roi_bgr[y1:y1 + side, x1:x1 + side]
            if crop.size == 0:
                continue
            for b in detector.find_birds(np.ascontiguousarray(crop[..., ::-1]), min_score):
                found.append(Box(b.x1 + x1, b.y1 + y1, b.x2 + x1, b.y2 + y1, b.score))
    # Merge duplicates of the same bird seen in more than one pass
    kept: list[Box] = []
    for b in sorted(found, key=lambda b: b.score, reverse=True):
        if all(_iou(b, k) < 0.4 for k in kept):
            kept.append(b)
    return sorted(kept, key=lambda b: b.area, reverse=True)
