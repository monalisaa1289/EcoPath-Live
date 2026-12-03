"""Crowd-sourced mismatch flags stored in SQLite.

Rule: when a spot collects FLAG_THRESHOLD flags, it is hidden for
FLAG_PAUSE_SECONDS (2.5 days). After the pause it returns automatically
with its counter reset.

How the reset works: each spot has a `cycle_start` time. Only flags newer
than `cycle_start` count. When a spot is paused, `cycle_start` is moved to
the end of the pause, so the next cycle starts from zero.

Note for deployment: on Streamlit Community Cloud the disk is wiped when the
app restarts, so flags survive only while the app is running. For permanent
storage, replace this class with one backed by Postgres (e.g. Supabase).
"""

from __future__ import annotations

import sqlite3
import time
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterator, Optional

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS flags (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    spot_id     TEXT NOT NULL,
    reason      TEXT NOT NULL,
    note        TEXT,
    reporter    TEXT NOT NULL,
    created_at  REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_flags_spot ON flags (spot_id, created_at);
CREATE INDEX IF NOT EXISTS idx_flags_reporter ON flags (reporter, created_at);
CREATE TABLE IF NOT EXISTS spot_status (
    spot_id      TEXT PRIMARY KEY,
    cycle_start  REAL NOT NULL DEFAULT 0,
    hidden_until REAL
);
"""


@dataclass(frozen=True)
class FlagStatus:
    count: int
    threshold: int
    hidden: bool
    hidden_until: Optional[float]


@dataclass(frozen=True)
class FlagResult:
    ok: bool
    message: str
    status: FlagStatus


class FlagStore:
    def __init__(self, path: str = config.DB_PATH):
        self.path = path
        with self._conn() as c:
            c.executescript(SCHEMA)

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        try:
            yield conn
        finally:
            conn.close()

    @staticmethod
    def _cycle(c: sqlite3.Connection, spot_id: str) -> tuple[float, Optional[float]]:
        row = c.execute(
            "SELECT cycle_start, hidden_until FROM spot_status WHERE spot_id = ?", (spot_id,)
        ).fetchone()
        return (row[0], row[1]) if row else (0.0, None)

    @staticmethod
    def _status(c: sqlite3.Connection, spot_id: str, now: float) -> FlagStatus:
        cycle_start, hidden_until = FlagStore._cycle(c, spot_id)
        hidden = hidden_until is not None and now < hidden_until
        count = c.execute(
            "SELECT COUNT(*) FROM flags WHERE spot_id = ? AND created_at >= ?",
            (spot_id, cycle_start),
        ).fetchone()[0]
        return FlagStatus(count, config.FLAG_THRESHOLD, hidden, hidden_until if hidden else None)

    def status(self, spot_id: str, now: Optional[float] = None) -> FlagStatus:
        now = time.time() if now is None else now
        with self._conn() as c:
            return self._status(c, spot_id, now)

    def hidden_spot_ids(self, now: Optional[float] = None) -> set[str]:
        now = time.time() if now is None else now
        with self._conn() as c:
            rows = c.execute(
                "SELECT spot_id FROM spot_status WHERE hidden_until IS NOT NULL AND hidden_until > ?",
                (now,),
            ).fetchall()
        return {r[0] for r in rows}

    def add_flag(
        self,
        spot_id: str,
        reason: str,
        reporter: str,
        note: str = "",
        now: Optional[float] = None,
    ) -> FlagResult:
        now = time.time() if now is None else now
        with self._conn() as c:
            c.execute("BEGIN IMMEDIATE")  # serialise concurrent flaggers
            try:
                result = self._add_flag_locked(c, spot_id, reason, reporter, note.strip()[:300], now)
                c.execute("COMMIT")
                return result
            except Exception:
                c.execute("ROLLBACK")
                raise

    def _add_flag_locked(self, c, spot_id, reason, reporter, note, now) -> FlagResult:
        status = self._status(c, spot_id, now)
        if status.hidden:
            return FlagResult(False, "This spot is already paused.", status)

        cycle_start, _ = self._cycle(c, spot_id)
        already = c.execute(
            "SELECT 1 FROM flags WHERE spot_id = ? AND reporter = ? AND created_at >= ? LIMIT 1",
            (spot_id, reporter, cycle_start),
        ).fetchone()
        if already:
            return FlagResult(False, "You have already flagged this spot.", status)

        recent = c.execute(
            "SELECT COUNT(*) FROM flags WHERE reporter = ? AND created_at >= ?",
            (reporter, now - 3600),
        ).fetchone()[0]
        if recent >= config.MAX_FLAGS_PER_REPORTER_PER_HOUR:
            return FlagResult(False, "Too many flags from you this hour. Try again later.", status)

        c.execute(
            "INSERT INTO flags (spot_id, reason, note, reporter, created_at) VALUES (?, ?, ?, ?, ?)",
            (spot_id, reason, note, reporter, now),
        )
        status = self._status(c, spot_id, now)

        if status.count >= config.FLAG_THRESHOLD:
            until = now + config.FLAG_PAUSE_SECONDS
            c.execute(
                """INSERT INTO spot_status (spot_id, cycle_start, hidden_until) VALUES (?, ?, ?)
                   ON CONFLICT(spot_id) DO UPDATE SET cycle_start = excluded.cycle_start,
                                                     hidden_until = excluded.hidden_until""",
                (spot_id, until, until),
            )
            status = self._status(c, spot_id, now)
            return FlagResult(True, "Thanks. This spot reached 10 flags and is paused for 2.5 days.", status)

        return FlagResult(True, f"Thanks. Flag recorded ({status.count}/{config.FLAG_THRESHOLD}).", status)
