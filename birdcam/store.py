"""Visitor log: a small SQLite database plus a folder of JPEG photos."""
from __future__ import annotations

import sqlite3
import threading
import time
from datetime import datetime
from pathlib import Path


class Store:
    def __init__(self, data_dir: Path):
        self.photo_dir = data_dir / "photos"
        self.photo_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.db = sqlite3.connect(str(data_dir / "visitors.db"), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute(
            """CREATE TABLE IF NOT EXISTS sightings (
                id INTEGER PRIMARY KEY,
                ts REAL NOT NULL,
                common TEXT NOT NULL,
                scientific TEXT NOT NULL,
                score REAL NOT NULL,
                unusual INTEGER NOT NULL,
                photo TEXT,
                notified INTEGER NOT NULL DEFAULT 0
            )"""
        )
        self.db.commit()

    def add(self, common: str, scientific: str, score: float, unusual: bool,
            jpeg: bytes, ts: float | None = None) -> int:
        ts = ts or time.time()
        day = datetime.fromtimestamp(ts).strftime("%Y-%m-%d")
        rel = Path(day) / f"{int(ts * 1000)}.jpg"
        (self.photo_dir / day).mkdir(exist_ok=True)
        (self.photo_dir / rel).write_bytes(jpeg)
        with self._lock:
            cur = self.db.execute(
                "INSERT INTO sightings (ts, common, scientific, score, unusual, photo) VALUES (?,?,?,?,?,?)",
                (ts, common, scientific, score, int(unusual), str(rel)),
            )
            self.db.commit()
            return int(cur.lastrowid)

    def mark_notified(self, sighting_id: int) -> None:
        with self._lock:
            self.db.execute("UPDATE sightings SET notified=1 WHERE id=?", (sighting_id,))
            self.db.commit()

    def recent(self, limit: int = 60) -> list[sqlite3.Row]:
        with self._lock:
            return self.db.execute("SELECT * FROM sightings ORDER BY ts DESC LIMIT ?", (limit,)).fetchall()

    def species_summary(self, days: int = 7) -> list[sqlite3.Row]:
        since = time.time() - days * 86400
        with self._lock:
            return self.db.execute(
                """SELECT common, scientific, COUNT(*) AS visits, MAX(ts) AS last_seen, MAX(unusual) AS unusual
                   FROM sightings WHERE ts >= ? GROUP BY scientific ORDER BY visits DESC""",
                (since,),
            ).fetchall()

    def delete(self, sighting_id: int) -> None:
        with self._lock:
            row = self.db.execute("SELECT photo FROM sightings WHERE id=?", (sighting_id,)).fetchone()
            if row and row["photo"]:
                (self.photo_dir / row["photo"]).unlink(missing_ok=True)
            self.db.execute("DELETE FROM sightings WHERE id=?", (sighting_id,))
            self.db.commit()

    def prune(self, keep_days: int) -> int:
        cutoff = time.time() - keep_days * 86400
        with self._lock:
            rows = self.db.execute("SELECT id, photo FROM sightings WHERE ts < ?", (cutoff,)).fetchall()
            for r in rows:
                if r["photo"]:
                    (self.photo_dir / r["photo"]).unlink(missing_ok=True)
            self.db.execute("DELETE FROM sightings WHERE ts < ?", (cutoff,))
            self.db.commit()
        for d in self.photo_dir.iterdir():  # remove empty day folders
            if d.is_dir() and not any(d.iterdir()):
                d.rmdir()
        return len(rows)
