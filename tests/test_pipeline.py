from datetime import datetime

import numpy as np

from birdcam.models import Species, parse_bird_label
from birdcam.pipeline import (HourlyLimiter, MotionDetector, Observation, SightingTracker,
                              in_quiet_hours, looks_like_daylight)

CARDINAL = Species("Northern Cardinal", "Cardinalis cardinalis", 0.9)
MACAW = Species("Scarlet Macaw", "Ara macao", 0.9)


def obs(t, sp=CARDINAL, score=None):
    s = Species(sp.common, sp.scientific, score if score is not None else sp.score)
    return Observation(t, s, b"jpg")


def tracker(**kw):
    return SightingTracker({"Cardinalis cardinalis"}, **kw)


def test_needs_two_frames_to_confirm():
    tr = tracker()
    assert tr.add(obs(0)) is None
    c = tr.add(obs(1))
    assert c is not None and c.species.common == "Northern Cardinal" and not c.unusual


def test_low_confidence_ignored():
    tr = tracker(confidence=0.7)
    assert tr.add(obs(0, score=0.5)) is None
    assert tr.add(obs(1, score=0.5)) is None


def test_frames_outside_window_do_not_combine():
    tr = tracker(window=8)
    assert tr.add(obs(0)) is None
    assert tr.add(obs(20)) is None


def test_cooldown_blocks_repeat_then_allows():
    tr = tracker(cooldown=600)
    tr.add(obs(0)); assert tr.add(obs(1))
    tr.add(obs(100)); assert tr.add(obs(101)) is None
    tr.add(obs(700)); assert tr.add(obs(701)) is not None


def test_off_list_species_flagged_not_hidden():
    tr = tracker()
    tr.add(obs(0, MACAW))
    c = tr.add(obs(1, MACAW))
    assert c is not None and c.unusual


def test_subspecies_match_local_list():
    sp = Species("Slate-colored Junco", "Junco hyemalis hyemalis", 0.9)
    assert sp.binomial == "Junco hyemalis"


def test_best_scoring_frame_kept():
    tr = tracker()
    tr.add(obs(0, score=0.75))
    c = tr.add(obs(1, score=0.95))
    assert c.species.score == 0.95


def test_parse_label():
    assert parse_bird_label("Cardinalis cardinalis (Northern Cardinal)") == ("Northern Cardinal", "Cardinalis cardinalis")
    assert parse_bird_label("background") == ("background", "background")


def test_quiet_hours_wraps_midnight():
    assert in_quiet_hours(datetime(2026, 1, 1, 23, 0), "21:00", "07:00")
    assert in_quiet_hours(datetime(2026, 1, 1, 6, 59), "21:00", "07:00")
    assert not in_quiet_hours(datetime(2026, 1, 1, 12, 0), "21:00", "07:00")
    assert in_quiet_hours(datetime(2026, 1, 1, 13, 0), "12:00", "14:00")


def test_hourly_limiter():
    lim = HourlyLimiter(2)
    assert lim.allow(0) and lim.allow(1) and not lim.allow(2)
    assert lim.allow(3700)


def test_motion_detector():
    md = MotionDetector("medium")
    rng = np.random.default_rng(0)
    bg = rng.integers(90, 110, (240, 320), dtype=np.uint8)
    assert md.update(bg) is False          # first frame just sets the baseline
    assert md.update(bg) is False          # nothing changed
    moved = bg.copy(); moved[80:160, 120:200] = 250
    assert md.update(moved) is True


def test_daylight_check():
    y = np.full((480, 640), 120, np.uint8)
    grey = np.full((240, 320), 128, np.uint8)
    colour = np.full((240, 320), 150, np.uint8)
    assert looks_like_daylight(y, colour, grey)
    assert not looks_like_daylight(y, grey, grey)                 # black-and-white IR
    assert not looks_like_daylight(np.full((480, 640), 10, np.uint8), colour, grey)  # dark
