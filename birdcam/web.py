"""The web page at http://birdcam.local : live view, visitor log, settings."""
from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path

from flask import (Flask, Response, abort, jsonify, redirect, render_template,
                   request, send_from_directory, url_for)

from . import config as config_mod
from . import notify
from .store import Store
from .watcher import Watcher


def create_app(watcher: Watcher, store: Store) -> Flask:
    app = Flask(__name__)

    @app.context_processor
    def theme():
        return {"theme": config_mod.load()["general"].get("theme", "auto")}

    @app.template_filter("when")
    def when(ts: float) -> str:
        dt = datetime.fromtimestamp(ts)
        if dt.date() == datetime.now().date():
            return dt.strftime("Today %-I:%M %p")
        return dt.strftime("%a %b %-d, %-I:%M %p")

    # ---- live view -------------------------------------------------------
    @app.get("/")
    def live():
        return render_template("live.html", cfg=config_mod.load(), page="live")

    @app.get("/stream.mjpg")
    def stream():
        view = request.args.get("view", "full")

        def frames():
            if view == "zoom":
                watcher.viewer(+1)
            try:
                last = None
                while True:
                    img = watcher.zoom_jpeg if view == "zoom" else watcher.preview_jpeg
                    if img is not None and img is not last:
                        last = img
                        yield (b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: "
                               + str(len(img)).encode() + b"\r\n\r\n" + img + b"\r\n")
                    time.sleep(0.1)
            finally:
                if view == "zoom":
                    watcher.viewer(-1)

        return Response(frames(), mimetype="multipart/x-mixed-replace; boundary=frame")

    @app.get("/api/status")
    def status():
        s = dict(watcher.status)
        s["alive"] = time.time() - s.get("last_frame", 0) < 10
        return jsonify(s)

    @app.post("/api/feeder-box")
    def feeder_box():
        box = (request.get_json(silent=True) or {}).get("box")
        if not (isinstance(box, list) and len(box) == 4 and all(isinstance(v, (int, float)) for v in box)):
            abort(400)
        x1, y1, x2, y2 = (min(max(float(v), 0.0), 1.0) for v in box)
        x1, x2 = sorted((x1, x2))
        y1, y2 = sorted((y1, y2))
        if x2 - x1 < 0.05 or y2 - y1 < 0.05:
            abort(400)
        cfg = config_mod.load()
        cfg["detection"]["feeder_box"] = [round(v, 4) for v in (x1, y1, x2, y2)]
        config_mod.save(cfg)
        watcher.reload_settings()
        return jsonify(ok=True)

    # ---- visitors --------------------------------------------------------
    @app.get("/visitors")
    def visitors():
        return render_template("visitors.html", page="visitors",
                               sightings=store.recent(90), summary=store.species_summary(7))

    @app.get("/photos/<path:rel>")
    def photo(rel: str):
        return send_from_directory(store.photo_dir, rel, max_age=86400)

    @app.post("/visitors/<int:sid>/delete")
    def delete(sid: int):
        store.delete(sid)
        return redirect(url_for("visitors"))

    # ---- settings --------------------------------------------------------
    @app.get("/settings")
    def settings():
        return render_template("settings.html", cfg=config_mod.load(), page="settings",
                               saved=request.args.get("saved"), tested=request.args.get("tested"))

    @app.post("/settings")
    def save_settings():
        f = request.form
        cfg = config_mod.load()
        n, d, g, c = cfg["notifications"], cfg["detection"], cfg["general"], cfg["camera"]
        old_rotation = c["rotation"]

        def num(key, lo, hi, cast=float, default=None):
            try:
                return min(max(cast(f.get(key)), lo), hi)
            except (TypeError, ValueError):
                return default

        n["enabled"] = "notify_enabled" in f
        n["include_photo"] = "include_photo" in f
        n["cooldown_minutes"] = num("cooldown_minutes", 1, 240, int, n["cooldown_minutes"])
        n["max_per_hour"] = num("max_per_hour", 1, 60, int, n["max_per_hour"])
        n["quiet_hours_enabled"] = "quiet_enabled" in f
        for key in ("quiet_start", "quiet_end"):
            val = f.get(key, "")
            try:
                datetime.strptime(val, "%H:%M")
                n[key] = val
            except ValueError:
                pass
        d["species_confidence"] = num("species_confidence", 30, 99, int, int(d["species_confidence"] * 100)) / 100
        if f.get("motion_sensitivity") in ("low", "medium", "high"):
            d["motion_sensitivity"] = f["motion_sensitivity"]
        d["daylight_only"] = "daylight_only" in f
        try:
            if int(f.get("rotation", "")) in config_mod.ROTATIONS:
                c["rotation"] = int(f["rotation"])
        except ValueError:
            pass
        if f.get("theme") in ("auto", "light", "dark"):
            g["theme"] = f["theme"]
        g["keep_days"] = num("keep_days", 1, 365, int, g["keep_days"])
        name = (f.get("feeder_name") or "").strip()[:40]
        if name:
            g["feeder_name"] = name
        config_mod.save(cfg)
        watcher.reload_settings(restart_camera=c["rotation"] != old_rotation)
        return redirect(url_for("settings", saved=1))

    @app.post("/settings/test-notification")
    def test_notification():
        n = config_mod.load()["notifications"]
        ok = notify.send(n["ntfy_server"], n["ntfy_topic"], "Bird camera test",
                         "If you can read this, notifications work!", tags="white_check_mark")
        return redirect(url_for("settings", tested="ok" if ok else "fail"))

    @app.post("/settings/new-topic")
    def new_topic():
        cfg = config_mod.load()
        cfg["notifications"]["ntfy_topic"] = config_mod.new_topic()
        config_mod.save(cfg)
        watcher.reload_settings()
        return redirect(url_for("settings", saved=1))

    return app
