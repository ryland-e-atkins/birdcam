"""Start the bird camera: `python -m birdcam`."""
from __future__ import annotations

import logging
import os
from pathlib import Path

from waitress import serve

from . import config as config_mod
from .store import Store
from .watcher import Watcher
from .web import create_app


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    config_mod.ensure_exists()
    data = config_mod.DATA_DIR
    model_dir = Path(os.environ.get("BIRDCAM_MODELS", data / "models"))
    store = Store(data)
    watcher = Watcher(store, model_dir)
    watcher.start()
    port = int(os.environ.get("BIRDCAM_PORT", "80"))
    logging.getLogger("birdcam").info("Web page on port %d", port)
    serve(create_app(watcher, store), host="0.0.0.0", port=port, threads=8, ident="birdcam")


if __name__ == "__main__":
    main()
