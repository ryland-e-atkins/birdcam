from pathlib import Path

import cv2
import numpy as np

from birdcam.models import Box, Classifier, Detector, locate_birds, parse_bird_label, square_crop
from birdcam.watcher import load_local_species

DATA = Path(__file__).parent / "data"


def test_local_species_all_known_to_model(model_dir):
    labels = {" ".join(parse_bird_label(l)[1].split()[:2])
              for l in (model_dir / "inat_bird_labels.txt").read_text().splitlines()}
    missing = load_local_species() - labels
    assert not missing, f"not in model labels: {missing}"


def test_detect_and_identify_parrot(model_dir):
    img = cv2.imread(str(DATA / "parrot.jpg"))
    boxes = Detector(model_dir).find_birds(np.ascontiguousarray(img[..., ::-1]), 0.4)
    assert boxes, "no bird found"
    top = Classifier(model_dir).classify(np.ascontiguousarray(square_crop(img, boxes[0])[..., ::-1]))[0]
    assert top.scientific == "Ara macao" and top.score > 0.5


def test_small_bird_in_feeder_box_still_found(model_dir):
    """Simulates the 12mm lens at ~15 ft: bird ~230px tall in a 2592x1944 frame,
    feeder box ~40% of the frame wide."""
    rng = np.random.default_rng(1)
    frame = rng.integers(60, 120, (1944, 2592, 3), dtype=np.uint8)
    frame[..., 1] += 40  # greenish yard
    bird = cv2.imread(str(DATA / "parrot.jpg"))
    bird = cv2.resize(bird, (int(230 * bird.shape[1] / bird.shape[0]), 230))
    frame[900:1130, 1250:1250 + bird.shape[1]] = bird
    ry1, rx1 = 1944 * 3 // 10, 2592 * 3 // 10
    roi = frame[ry1:1944 * 7 // 10, rx1:2592 * 7 // 10]
    rh, rw = roi.shape[:2]
    # The motion hint: where the bird moved, as fractions of the feeder box
    hint = ((1250 - rx1) / rw, (900 - ry1) / rh, (1250 + bird.shape[1] - rx1) / rw, (1130 - ry1) / rh)
    boxes = locate_birds(Detector(model_dir), roi, [hint], 0.4)
    assert boxes, "bird too small for the detector inside the feeder box"
    b = boxes[0]
    assert abs((b.x1 + b.x2) / 2 - (1250 + bird.shape[1] / 2 - rx1)) < 60  # found in the right place


def test_square_crop_pads_at_edges():
    img = np.zeros((100, 200, 3), np.uint8)
    crop = square_crop(img, Box(150, 0, 200, 100, 1.0), pad=0.1)
    assert crop.shape[0] == crop.shape[1] == 120
