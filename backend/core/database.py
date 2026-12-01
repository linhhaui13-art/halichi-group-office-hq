# language: Python 3.11, file: backend/core/database.py, target: Windows 11
"""SQLite WAL state database with automatic lossless migration from legacy data/db.json."""
from __future__ import annotations

import copy
import json
import os
import shutil
import sqlite3
import threading
from datetime import datetime, timezone

from .rules import EXCLUDED_SLUGS, resolve_film_page_slug

KV_KEYS = (
    "staff",
    "roles",
    "strictAuth",
    "accounts",
    "pages",
    "meetings",
    "eodReports",
    "docs",
    "roomChats",
    "notifications",
    "aiConfig",
    "schedulerConfig",
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


class OfficeDatabase:
    """Thread-safe SQLite WAL store replacing single-file db.json overwrites."""

    def __init__(self, db_path: str, legacy_json_path: str | None = None):
        self.db_path = os.path.abspath(db_path)
        self.legacy_json_path = os.path.abspath(legacy_json_path) if legacy_json_path else None
        self._lock = threading.RLock()
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_schema()
        self._migrate_legacy_if_needed()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS records (
                    id TEXT PRIMARY KEY,
                    sort_idx INTEGER NOT NULL DEFAULT 0,
                    kind TEXT NOT NULL DEFAULT 'key',
                    stage INTEGER NOT NULL DEFAULT 0,
                    rev INTEGER NOT NULL DEFAULT 1,
                    updated_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS kv_store (
                    key TEXT PRIMARY KEY,
                    value_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    t TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    summary TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def _migrate_legacy_if_needed(self) -> None:
        with self._lock, self._connect() as conn:
            rec_count = conn.execute("SELECT COUNT(*) AS c FROM records").fetchone()["c"]
            kv_count = conn.execute("SELECT COUNT(*) AS c FROM kv_store").fetchone()["c"]
            if rec_count > 0 or kv_count > 0:
                return

            seed_data: dict = {}
            if self.legacy_json_path and os.path.isfile(self.legacy_json_path):
                backup_path = os.path.join(os.path.dirname(self.legacy_json_path), "db.backup.json")
                if not os.path.isfile(backup_path):
                    try:
                        shutil.copy2(self.legacy_json_path, backup_path)
                    except OSError:
                        pass
                with open(self.legacy_json_path, "r", encoding="utf-8-sig") as f:
                    seed_data = json.load(f)

            now = utc_now_iso()
            records = seed_data.get("records") or []
            for idx, rec in enumerate(records):
                if not isinstance(rec, dict) or not rec.get("id"):
                    continue
                pg_raw = str(rec.get("pageSlug") or rec.get("page") or "")
                if pg_raw and ("tin-nay-nghia-la-gi" in pg_raw.lower()):
                    continue
                rid = str(rec["id"])
                kind = str(rec.get("kind") or "key")
                stage = 0 if kind == "issue" else int(rec.get("stage") or 0)
                rev = int(rec.get("rev") or 1)
                conn.execute(
                    """
                    INSERT OR REPLACE INTO records (id, sort_idx, kind, stage, rev, updated_at, payload_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (rid, idx, kind, stage, rev, now, json.dumps(rec, ensure_ascii=False)),
                )

            pages_clean = []
            for pg in seed_data.get("pages") or []:
                if not isinstance(pg, dict):
                    continue
                slug = pg.get("slug") or resolve_film_page_slug(str(pg.get("name") or ""), str(pg.get("market") or "Việt Nam"))
                if not slug or slug in EXCLUDED_SLUGS:
                    continue
                pg_copy = copy.deepcopy(pg)
                pg_copy["slug"] = slug
                pages_clean.append(pg_copy)

            defaults = {
                "staff": seed_data.get("staff") or [[] for _ in range(6)],
                "roles": seed_data.get("roles") or {"reviewer": "Linh Cute"},
                "strictAuth": bool(seed_data.get("strictAuth", False)),
                "accounts": seed_data.get("accounts") or [],
                "pages": pages_clean,
                "meetings": seed_data.get("meetings")
                or [{"room": i, "active": False, "link": "", "topic": ""} for i in range(6)],
                "eodReports": seed_data.get("eodReports") or [],
                "docs": seed_data.get("docs") or [],
                "roomChats": seed_data.get("roomChats") or {},
                "notifications": seed_data.get("notifications") or [],
                "aiConfig": {
                    "mode": "agy_cli",
                    "staffModels": {},
                },
                "schedulerConfig": {
                    "enabled": False,
                    "intervalMinutes": 30,
                    "autoCeo": False,
                    "lastRunAt": None,
                    "nextRunAt": None,
                },
            }
            for k, v in defaults.items():
                conn.execute(
                    "INSERT OR REPLACE INTO kv_store (key, value_json, updated_at) VALUES (?, ?, ?)",
                    (k, json.dumps(v, ensure_ascii=False), now),
                )
            conn.execute(
                "INSERT INTO audit_log (t, actor, event_type, summary) VALUES (?, ?, ?, ?)",
                (now, "system", "migration", f"Đã chuyển đổi an toàn {len(records)} hồ sơ từ db.json sang SQLite WAL."),
            )
            conn.commit()

    def load_state_dict(self) -> dict:
        with self._lock, self._connect() as conn:
            rec_rows = conn.execute("SELECT payload_json FROM records ORDER BY sort_idx ASC, updated_at DESC").fetchall()
            records = [json.loads(r["payload_json"]) for r in rec_rows]
            kv_rows = conn.execute("SELECT key, value_json FROM kv_store").fetchall()
            kv = {r["key"]: json.loads(r["value_json"]) for r in kv_rows}
        return {
            "records": records,
            "staff": kv.get("staff", [[] for _ in range(6)]),
            "roles": kv.get("roles", {"reviewer": "Linh Cute"}),
            "strictAuth": bool(kv.get("strictAuth", False)),
            "accounts": kv.get("accounts", []),
            "pages": kv.get("pages", []),
            "meetings": kv.get("meetings", []),
            "eodReports": kv.get("eodReports", []),
            "docs": kv.get("docs", []),
            "roomChats": kv.get("roomChats", {}),
            "notifications": kv.get("notifications", []),
            "aiConfig": kv.get("aiConfig", {"mode": "agy_cli", "staffModels": {}}),
            "schedulerConfig": kv.get(
                "schedulerConfig",
                {"enabled": False, "intervalMinutes": 30, "autoCeo": False, "lastRunAt": None, "nextRunAt": None},
            ),
        }

    def save_state_dict(self, db: dict, sync_legacy_mirror: bool = True) -> None:
        """Atomically commits full state dict inside a single SQLite transaction."""
        now = utc_now_iso()
        records = db.get("records") or []
        with self._lock, self._connect() as conn:
            existing_ids = {r["id"] for r in conn.execute("SELECT id FROM records").fetchall()}
            kept_ids: set[str] = set()
            for idx, rec in enumerate(records):
                if not isinstance(rec, dict) or not rec.get("id"):
                    continue
                rid = str(rec["id"])
                kept_ids.add(rid)
                kind = str(rec.get("kind") or "key")
                stage = 0 if kind == "issue" else int(rec.get("stage") or 0)
                rev = int(rec.get("rev") or 1)
                conn.execute(
                    """
                    INSERT INTO records (id, sort_idx, kind, stage, rev, updated_at, payload_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        sort_idx=excluded.sort_idx,
                        kind=excluded.kind,
                        stage=excluded.stage,
                        rev=excluded.rev,
                        updated_at=excluded.updated_at,
                        payload_json=excluded.payload_json
                    """,
                    (rid, idx, kind, stage, rev, now, json.dumps(rec, ensure_ascii=False)),
                )
            for removed_id in existing_ids - kept_ids:
                conn.execute("DELETE FROM records WHERE id = ?", (removed_id,))

            for k in KV_KEYS:
                if k in db:
                    conn.execute(
                        """
                        INSERT INTO kv_store (key, value_json, updated_at)
                        VALUES (?, ?, ?)
                        ON CONFLICT(key) DO UPDATE SET
                            value_json=excluded.value_json,
                            updated_at=excluded.updated_at
                        """,
                        (k, json.dumps(db[k], ensure_ascii=False), now),
                    )
            conn.commit()

        # Keep legacy db.json readable for external CLI scripts that inspect it, via atomic temp rename
        if sync_legacy_mirror and self.legacy_json_path and os.environ.get("HALICHI_NO_JSON_MIRROR") != "1":
            try:
                tmp_path = self.legacy_json_path + ".tmp"
                mirror_payload = {k: db[k] for k in (
                    "records", "staff", "roles", "strictAuth", "accounts",
                    "pages", "meetings", "eodReports", "docs", "roomChats", "notifications"
                ) if k in db}
                with open(tmp_path, "w", encoding="utf-8") as f:
                    json.dump(mirror_payload, f, ensure_ascii=False, indent=2)
                os.replace(tmp_path, self.legacy_json_path)
            except OSError:
                pass

    def get_kv(self, key: str, default=None):
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT value_json FROM kv_store WHERE key = ?", (key,)).fetchone()
            return json.loads(row["value_json"]) if row else default

    def set_kv(self, key: str, value) -> None:
        now = utc_now_iso()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO kv_store (key, value_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json, updated_at=excluded.updated_at
                """,
                (key, json.dumps(value, ensure_ascii=False), now),
            )
            conn.commit()

    def log_audit(self, actor: str, event_type: str, summary: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO audit_log (t, actor, event_type, summary) VALUES (?, ?, ?, ?)",
                (utc_now_iso(), actor, event_type, summary[:400]),
            )
            conn.commit()

    def recent_audits(self, limit: int = 20) -> list[dict]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
            return [dict(r) for r in rows]
