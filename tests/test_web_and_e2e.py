import time
from pathlib import Path

import cv2
import numpy as np

from birdcam import config, notify
from birdcam.store import Store
from birdcam.watcher import Watcher
from birdcam.web import create_app

DATA = Path(__file__).parent / "data"


class DummyWatcher:
    def __init__(self):
        self.status = {"daylight": True, "motion": False, "last_guess": None, "last_frame": time.time()}
        self.preview_jpeg = self.zoom_jpeg = None
        self.reloads = []

    def reload_settings(self, restart_camera=False):
        self.reloads.append(restart_camera)

    def viewer(self, d):
        pass


def make_client(data_dir):
    config.ensure_exists()
    store = Store(data_dir)
    w = DummyWatcher()
    return create_app(w, store).test_client(), store, w


def test_installer_config_has_random_topic(data_dir):
    cfg = config.ensure_exists()
    assert cfg["notifications"]["ntfy_topic"].startswith("birdcam-")
    assert len(cfg["notifications"]["ntfy_topic"]) == len("birdcam-") + 16


def test_pages_render(data_dir):
    client, store, _ = make_client(data_dir)
    store.add("Northern Cardinal", "Cardinalis cardinalis", 0.91, False, b"\xff\xd8fake")
    store.add("Scarlet Macaw", "Ara macao", 0.8, True, b"\xff\xd8fake")
    for url in ("/", "/visitors", "/settings", "/api/status"):
        r = client.get(url)
        assert r.status_code == 200, url
    page = client.get("/visitors").get_data(as_text=True)
    assert "Northern Cardinal" in page and "unusual" in page


def test_settings_save_and_clamp(data_dir):
    client, _, w = make_client(data_dir)
    r = client.post("/settings", data={
        "notify_enabled": "on", "cooldown_minutes": "999", "max_per_hour": "5",
        "species_confidence": "80", "motion_sensitivity": "high",
        "quiet_start": "22:00", "quiet_end": "bogus", "keep_days": "30", "feeder_name": "Mom's feeder",
    })
    assert r.status_code == 302
    cfg = config.load()
    assert cfg["notifications"]["cooldown_minutes"] == 240        # clamped
    assert cfg["detection"]["species_confidence"] == 0.8
    assert cfg["notifications"]["quiet_start"] == "22:00"
    assert cfg["notifications"]["quiet_end"] == "07:00"           # bad value ignored
    assert cfg["notifications"]["include_photo"] is False         # unchecked box = off
    assert cfg["general"]["feeder_name"] == "Mom's feeder"
    assert cfg["camera"]["rotate_180"] is False                  # unticked box turns the default off
    assert w.reloads[-1] is True                                  # rotation change restarts camera


def test_feeder_box_validation(data_dir):
    client, _, _ = make_client(data_dir)
    assert client.post("/api/feeder-box", json={"box": [0.6, 0.7, 0.2, 0.1]}).status_code == 200
    assert config.load()["detection"]["feeder_box"] == [0.2, 0.1, 0.6, 0.7]  # normalised order
    assert client.post("/api/feeder-box", json={"box": [0.5, 0.5, 0.51, 0.51]}).status_code == 400
    assert client.post("/api/feeder-box", json={"box": "nope"}).status_code == 400


def test_prune_removes_old(data_dir):
    store = Store(data_dir)
    old = store.add("A", "A a", 0.9, False, b"x", ts=time.time() - 90 * 86400)
    store.add("B", "B b", 0.9, False, b"x")
    assert store.prune(60) == 1
    assert [r["common"] for r in store.recent()] == ["B"]


def test_end_to_end_with_fake_camera(data_dir, model_dir, monkeypatch, tmp_path):
    """Empty feeder, then a bird arrives: expect one logged visit and one notification."""
    frames = tmp_path / "frames"
    frames.mkdir()
    rng = np.random.default_rng(2)
    bg = rng.integers(60, 120, (1944, 2592, 3), dtype=np.uint8)
    bg[..., 1] += 40
    bg[..., 2] += 20
    bird = cv2.imread(str(DATA / "parrot.jpg"))
    bird = cv2.resize(bird, (int(400 * bird.shape[1] / bird.shape[0]), 400))
    with_bird = bg.copy()
    with_bird[780:1180, 1150:1150 + bird.shape[1]] = bird
    cv2.imwrite(str(frames / "a_empty.jpg"), bg)
    cv2.imwrite(str(frames / "b_bird.jpg"), with_bird)

    sent = []
    monkeypatch.setattr(notify, "send", lambda *a, **k: sent.append((a, k)) or True)
    monkeypatch.setenv("BIRDCAM_FAKE_IMAGES", str(frames))
    import birdcam.camera as cam_mod
    orig = cam_mod.FakeCamera.__init__
    monkeypatch.setattr(cam_mod.FakeCamera, "__init__",
                        lambda self, folder, seconds_per_image=2.0, rotate_180=False: orig(self, folder, 2.0, rotate_180))

    cfg = config.ensure_exists()
    cfg["detection"]["species_confidence"] = 0.4
    cfg["camera"]["rotate_180"] = False   # test photos are already upright
    config.save(cfg)
    store = Store(data_dir)
    w = Watcher(store, model_dir)
    w.start()
    deadline = time.time() + 30
    while time.time() < deadline and not sent:
        time.sleep(0.5)
    w.running = False
    rows = store.recent()
    assert rows, f"no visit logged; last status {w.status}"
    assert rows[0]["common"] == "Scarlet Macaw" and rows[0]["unusual"] == 1
    assert sent, "no notification sent"
    title = sent[0][0][2]
    assert title.startswith("Possible Scarlet Macaw")
    assert w.preview_jpeg is not None
