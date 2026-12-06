# birdcam

A Raspberry Pi 4 bird feeder camera. It spots birds, identifies the species
on the Pi itself (no cloud AI), sends iPhone notifications through
[ntfy](https://ntfy.sh), and serves a local web page with a live view,
a visitor log and settings.

**Building the kit?** Start with the step-by-step guide: [docs/INSTRUCTIONS.md](docs/INSTRUCTIONS.md).

## How it works

```
camera (OV5647, 60°, 20° or 10° M12 lens by distance, through a window)
  ├─ 640x480 preview ──► motion check inside the "feeder box"
  │                       (cheap; runs on every frame)
  └─ 2592x1944 frame ──► only while something is moving:
        1. bird detector (SSD MobileNet v2, COCO "bird" class)
           • one pass over the whole feeder box
           • close-up passes around each motion area at 1.3x and 2.0x zoom,
             because this detector misses birds that fill < ~50% of its input
        2. species classifier on a square crop of each bird
           (Google iNaturalist MobileNet v2, ~965 species)
        3. SightingTracker: same species ≥ N times within T seconds and above
           the confidence threshold = a visit; per-species cooldown after that
        4. visit ─► SQLite + JPEG ─► ntfy notification (photo attached)
```

Species not on `birdcam/local_species.txt` (SW Ohio / N Kentucky) are **not
hidden**. They are logged and notified as "Possible X? Unusual for this area,
check the photo", because an off-list result is usually a misidentification.

Night (IR, black and white) frames are detected from low colour saturation and
skipped for identification. The live view still works.

| File | What it does |
|---|---|
| `birdcam/watcher.py` | Main loop: camera → motion → detect → classify → visit → notify |
| `birdcam/models.py` | LiteRT wrappers for both models, crop helpers, `locate_birds` |
| `birdcam/pipeline.py` | Pure decision logic (motion, daylight, tracker, quiet hours, rate cap) |
| `birdcam/camera.py` | Picamera2 wrapper; `FakeCamera` for laptops |
| `birdcam/web.py` + `templates/` | Flask pages served by waitress on port 80 |
| `birdcam/config.py` | One YAML file at `~/birdcam-data/config.yaml`; the Settings page edits it |
| `install.sh` | One-shot installer and updater (idempotent) |
| `hardware/` | All-in-one Pi 4 + camera enclosure: STLs and the parametric generator |
| `models.sha256` | Pinned checksums for the model files downloaded from `google-coral/test_data` |

## Publishing (do this once)

1. The repo lives at https://github.com/ryland-e-atkins/birdcam and must be
   **public**: the Pi downloads the installer and code without logging in.
2. The install command she runs:
   ```
   curl -fsSL https://raw.githubusercontent.com/ryland-e-atkins/birdcam/main/install.sh | bash
   ```
   Re-running the same command updates to the latest `main`, keeping her
   settings and photos.

## Bench test before gifting (not yet tested on real hardware)

The decision logic, models, web app and a full fake-camera run are tested
here (22 tests). The parts that only run on a Pi have **not** been run yet:

- [ ] Fresh SD card, follow the printed instructions exactly as she will (this also tests the doc).
- [ ] `rpicam-hello --list-cameras` shows the unmarked camera as `ov5647`. If not, add
      `camera_auto_detect=0` and `dtoverlay=ov5647` to `/boot/firmware/config.txt`.
- [ ] Service starts: `journalctl -u birdcam -f`. Watch for "Could not start the camera"
      (camera memory). The code falls back to fewer buffers, then to 1920x1440.
- [ ] Live view colours look normal in daylight. A pink or purple cast means the IR-cut
      filter is open: the board's light sensor is probably shaded by the case (see `LDR_HOLE` in hardware/make_housing.py).
- [ ] IR-cut auto-switch test: cover the light sensor with a finger; you should hear a
      click and the picture turns black and white. Uncover: click, colour returns.
- [ ] CPU while a bird is present: `top` should show the python process well under 400%.
      If it lags, reduce `hints[:2]` to `hints[:1]` in `models.locate_birds`.
- [ ] Real birds at the real distance: check the Visitors page for a day. Tune
      `species_confidence` (Settings page) and the feeder box first.
- [ ] Test notification from the Settings page arrives on an iPhone with the photo.

## Development (laptop)

```
pip install ai-edge-litert opencv-python-headless flask waitress pyyaml numpy pytest
mkdir -p .models && while read s f; do curl -fsSL -o .models/$f \
  https://raw.githubusercontent.com/google-coral/test_data/master/$f; done < models.sha256
python -m pytest -q
# Run the app with photos instead of a camera:
mkdir -p /tmp/bc && ln -s $PWD/.models /tmp/bc/models
BIRDCAM_DATA=/tmp/bc BIRDCAM_FAKE_IMAGES=/path/to/photos BIRDCAM_PORT=8080 python -m birdcam
```

## Known limits

- The COCO detector is weak on small birds. The motion-guided close-ups fix
  most of that; if small birds are still missed in real use, swap in a
  bird-specific detector in `models.Detector`.
- The bird classifier is from 2019 and global. Similar species (Carolina vs
  Black-capped Chickadee, Downy vs Hairy Woodpecker) will get mixed up.
- ntfy.sh attachments expire after a few hours. Photos are kept on the Pi for
  `keep_days`. ntfy.sh also rate-limits anonymous publishers. The cooldown and
  `max_per_hour` keep well under that in normal use, but I did not verify the
  exact current limits.
