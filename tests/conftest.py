import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

MODEL_DIR = Path(os.environ.get("BIRDCAM_MODELS", ROOT / ".models"))


@pytest.fixture
def model_dir():
    needed = ["ssd_mobilenet_v2_coco_quant_postprocess.tflite", "coco_labels.txt",
              "mobilenet_v2_1.0_224_inat_bird_quant.tflite", "inat_bird_labels.txt"]
    if not all((MODEL_DIR / n).exists() for n in needed):
        pytest.skip(f"models not downloaded to {MODEL_DIR} (see README: Development)")
    return MODEL_DIR


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    from birdcam import config
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "CONFIG_PATH", tmp_path / "config.yaml")
    return tmp_path
