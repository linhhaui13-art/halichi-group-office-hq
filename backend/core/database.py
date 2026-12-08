# language: Python 3.11, file: backend/core/database.py, target: Windows 11
"""SQLite WAL state database with automatic lossless migration and untracked mirror sync."""
from __future__ import annotations

import copy
import json
import os
import shutil
import sqlite3
import threading
from datetime import datetime, timezone

from .rules import EXCLUDED_SLUGS, is_excluded_news_page, resolve_film_page_slug

V21_DEFAULT_STAFF = [
    [{"id": "s-ceo-linh", "name": "Linh CEO", "role": "Tổng đạo diễn · Showrunner", "gender": "f", "color": "#e5c58e", "mode": "auto"}],
    [
        {"id": "s-nc-minh", "name": "Minh Xu hướng Việt", "role": "Săn Trend & Hook Việt", "gender": "m", "color": "#c084fc", "mode": "auto"},
        {"id": "s-nc-van", "name": "Vân Xu hướng Ngoại", "role": "Săn Trend & Hook Mỹ", "gender": "f", "color": "#83cabc", "mode": "auto"},
    ],
    [
        {"id": "s-sx-hanh", "name": "Hạnh Biên kịch Việt", "role": "Kịch bản 5 nhịp VN", "gender": "f", "color": "#f9a8d4", "mode": "auto"},
        {"id": "s-sx-khoi", "name": "Khôi Biên kịch Mỹ", "role": "Kịch bản 5 nhịp US", "gender": "m", "color": "#7dd3fc", "mode": "auto"},
        {"id": "s-sx-vu", "name": "Vũ Đạo diễn", "role": "Shotlist 20 cảnh 180°", "gender": "m", "color": "#c4b5fd", "mode": "auto"},
        {"id": "s-sx-nhi", "name": "Nhi Mỹ thuật", "role": "Khóa DNA & Keyframe", "gender": "f", "color": "#fda4af", "mode": "auto"},
        {"id": "s-sx-tuan", "name": "Tuân Quay AI", "role": "Muse I2V & Giọng Hz", "gender": "m", "color": "#8dcbd0", "mode": "auto"},
        {"id": "s-sx-chi", "name": "Chi Hậu kỳ", "role": "15-30CPM & -14 LUFS", "gender": "f", "color": "#fde047", "mode": "auto"},
    ],
    [
        {"id": "s-kd-an", "name": "An Kiểm duyệt Kỹ thuật", "role": "QA SafeZone & LipSync", "gender": "m", "color": "#67e8f9", "mode": "auto"},
        {"id": "s-kd-linhcute", "name": "Linh Cute Kiểm duyệt BKT", "role": "QA Luật xanh BKT & 3s", "gender": "f", "color": "#f5a9cb", "mode": "auto"},
    ],
    [
        {"id": "s-vh-thuy", "name": "Thủy Page Việt", "role": "Phát hành Giờ vàng VN", "gender": "f", "color": "#86efac", "mode": "auto"},
        {"id": "s-vh-lan", "name": "Lan Page Ngoại", "role": "Phát hành Giờ vàng US", "gender": "f", "color": "#93c5fd", "mode": "auto"},
    ],
    [{"id": "s-dl-thao", "name": "Thảo Số liệu", "role": "Retention 24h / 72h", "gender": "f", "color": "#fcd34d", "mode": "auto"}],
    [{"id": "s-kt-khang", "name": "Khang Kỹ Thuật", "role": "Bác sĩ Hệ thống AI · Superpowers", "gender": "m", "color": "#38bdf8", "mode": "auto"}],
]

V21_DEFAULT_ACCOUNTS = [
    {"username": "owner", "name": "Chủ dự án", "role": "Toàn quyền hệ thống & Bộ nhớ", "roleType": "ceo", "homeRoom": 0},
    {"username": "linh", "name": "Linh CEO", "role": "Tổng đạo diễn · Showrunner", "roleType": "ceo", "homeRoom": 0},
    {"username": "minh", "name": "Minh Xu hướng Việt", "role": "Săn Trend & Hook Việt", "roleType": "member", "homeRoom": 1},
    {"username": "van", "name": "Vân Xu hướng Ngoại", "role": "Săn Trend & Hook Mỹ", "roleType": "member", "homeRoom": 1},
    {"username": "hanh", "name": "Hạnh Biên kịch Việt", "role": "Kịch bản 5 nhịp VN", "roleType": "member", "homeRoom": 2},
    {"username": "khoi", "name": "Khôi Biên kịch Mỹ", "role": "Kịch bản 5 nhịp US", "roleType": "member", "homeRoom": 2},
    {"username": "vu", "name": "Vũ Đạo diễn", "role": "Shotlist 20 cảnh 180°", "roleType": "member", "homeRoom": 2},
    {"username": "nhi", "name": "Nhi Mỹ thuật", "role": "Khóa DNA & Keyframe", "roleType": "member", "homeRoom": 2},
    {"username": "tuan", "name": "Tuân Quay AI", "role": "Muse I2V & Giọng Hz", "roleType": "member", "homeRoom": 2},
    {"username": "chi", "name": "Chi Hậu kỳ", "role": "Dựng 15-30CPM & -14 LUFS", "roleType": "member", "homeRoom": 2},
    {"username": "an", "name": "An Kiểm duyệt Kỹ thuật", "role": "QA SafeZone & LipSync", "roleType": "reviewer", "homeRoom": 3},
    {"username": "linhcute", "name": "Linh Cute Kiểm duyệt BKT", "role": "QA Luật xanh BKT & 3s", "roleType": "reviewer", "homeRoom": 3},
    {"username": "thuy", "name": "Thủy Page Việt", "role": "Phát hành Giờ vàng VN", "roleType": "member", "homeRoom": 4},
    {"username": "lan", "name": "Lan Page Ngoại", "role": "Phát hành Giờ vàng US", "roleType": "member", "homeRoom": 4},
    {"username": "thao", "name": "Thảo Số liệu", "role": "Retention 24h / 72h", "roleType": "member", "homeRoom": 5},
    {"username": "khang", "name": "Khang Kỹ Thuật", "role": "Bác sĩ Hệ thống AI · Superpowers", "roleType": "tech", "homeRoom": 6},
]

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
    "incidents",
    "aiConfig",
    "schedulerConfig",
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _record_is_excluded(rec: dict) -> bool:
    for fld in ("pageSlug", "page"):
        val = str(rec.get(fld) or "")
        if val and is_excluded_news_page(val):
            return True
    return False


class OfficeDatabase:
    """Thread-safe SQLite WAL store replacing single-file db.json overwrites without dirtying git-tracked files."""

    def __init__(self, db_path: str, legacy_json_path: str | None = None):
        self.db_path = os.path.abspath(db_path)
        self.legacy_json_path = os.path.abspath(legacy_json_path) if legacy_json_path else None
        self.mirror_json_path = os.path.join(os.path.dirname(self.db_path), "db.mirror.json")
        self._lock = threading.RLock()
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_schema()
        self._migrate_legacy_if_empty()
        self._ensure_v21_roster()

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
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    token TEXT PRIMARY KEY,
                    actor TEXT NOT NULL,
                    human_role TEXT NOT NULL DEFAULT 'viewer',
                    issued_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def _import_seed_payload(self, conn: sqlite3.Connection, seed_data: dict, legacy_mtime: float, event_label: str) -> None:
        now = utc_now_iso()
        records = seed_data.get("records") or []
        conn.execute("DELETE FROM records")
        imported_count = 0
        for idx, rec in enumerate(records):
            if not isinstance(rec, dict) or not rec.get("id"):
                continue
            if _record_is_excluded(rec):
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
            imported_count += 1

        pages_clean = []
        for pg in seed_data.get("pages") or []:
            if not isinstance(pg, dict):
                continue
            raw_slug = str(pg.get("slug") or "")
            raw_name = str(pg.get("name") or "")
            if is_excluded_news_page(raw_slug) or is_excluded_news_page(raw_name):
                continue
            slug = resolve_film_page_slug(raw_slug or raw_name, str(pg.get("market") or "Việt Nam"))
            if not slug or slug in EXCLUDED_SLUGS:
                continue
            pg_copy = copy.deepcopy(pg)
            pg_copy["slug"] = slug
            pages_clean.append(pg_copy)

        existing_ai = self._get_kv_in_conn(conn, "aiConfig") or {"mode": "agy_cli", "staffModels": {}}
        existing_sched = self._get_kv_in_conn(conn, "schedulerConfig") or {
            "enabled": False,
            "intervalMinutes": 30,
            "autoCeo": False,
            "lastRunAt": None,
            "nextRunAt": None,
            "lastError": "",
            "consecutiveFailures": 0,
        }

        defaults = {
            "staff": copy.deepcopy(V21_DEFAULT_STAFF),
            "roles": seed_data.get("roles") or {"reviewer": "Linh Cute"},
            "strictAuth": bool(seed_data.get("strictAuth", False)),
            "accounts": copy.deepcopy(V21_DEFAULT_ACCOUNTS),
            "pages": pages_clean,
            "meetings": seed_data.get("meetings")
            or [{"room": i, "active": False, "link": "", "topic": ""} for i in range(6)],
            "eodReports": seed_data.get("eodReports") or [],
            "docs": seed_data.get("docs") or [],
            "roomChats": seed_data.get("roomChats") or {},
            "notifications": seed_data.get("notifications") or [],
            "incidents": seed_data.get("incidents") or [],
            "aiConfig": existing_ai,
            "schedulerConfig": existing_sched,
            "_legacyJsonMtime": legacy_mtime,
        }
        for k, v in defaults.items():
            conn.execute(
                "INSERT OR REPLACE INTO kv_store (key, value_json, updated_at) VALUES (?, ?, ?)",
                (k, json.dumps(v, ensure_ascii=False), now),
            )
        conn.execute(
            "INSERT INTO audit_log (t, actor, event_type, summary) VALUES (?, ?, ?, ?)",
            (now, "system", event_label, f"Đồng bộ an toàn {imported_count} hồ sơ từ db.json sang SQLite WAL."),
        )
        conn.commit()

    @staticmethod
    def _get_kv_in_conn(conn: sqlite3.Connection, key: str):
        row = conn.execute("SELECT value_json FROM kv_store WHERE key = ?", (key,)).fetchone()
        return json.loads(row["value_json"]) if row else None

    def _migrate_legacy_if_empty(self) -> None:
        """Imports legacy data/db.json ONLY once when SQLite is completely empty (never wipes existing v2 records on git pull)."""
        with self._lock, self._connect() as conn:
            rec_count = conn.execute("SELECT COUNT(*) AS c FROM records").fetchone()["c"]
            kv_count = conn.execute("SELECT COUNT(*) AS c FROM kv_store").fetchone()["c"]
            if rec_count > 0 or kv_count > 0:
                return
            legacy_exists = bool(self.legacy_json_path and os.path.isfile(self.legacy_json_path))
            legacy_mtime = os.path.getmtime(self.legacy_json_path) if legacy_exists else 0.0
            seed_data: dict = {}
            if legacy_exists and self.legacy_json_path:
                backup_path = os.path.join(os.path.dirname(self.legacy_json_path), "db.backup.json")
                if not os.path.isfile(backup_path):
                    try:
                        shutil.copy2(self.legacy_json_path, backup_path)
                    except OSError:
                        pass
                with open(self.legacy_json_path, "r", encoding="utf-8-sig") as f:
                    seed_data = json.load(f)
            self._import_seed_payload(conn, seed_data, legacy_mtime, "migration")

    def _ensure_v21_roster(self) -> None:
        """Upgrades legacy 9-seat staff/accounts tables in SQLite to the 14-seat v2.1 layout without touching Kanban records."""
        with self._lock, self._connect() as conn:
            cur_staff = self._get_kv_in_conn(conn, "staff")
            total_seats = sum(len(rm) for rm in cur_staff if isinstance(rm, list)) if isinstance(cur_staff, list) else 0
            has_old_linh_dup = any(
                isinstance(rm, list) and any(isinstance(p, dict) and p.get("id") in ("s-nc-linh", "s-sx-hanh-bk") or p.get("name") == "Hành Biên kịch Mỹ" for p in rm)
                for rm in (cur_staff or [])
            )
            if total_seats != 15 or has_old_linh_dup:
                now = utc_now_iso()
                conn.execute(
                    "INSERT OR REPLACE INTO kv_store (key, value_json, updated_at) VALUES (?, ?, ?)",
                    ("staff", json.dumps(V21_DEFAULT_STAFF, ensure_ascii=False), now),
                )
                conn.execute(
                    "INSERT OR REPLACE INTO kv_store (key, value_json, updated_at) VALUES (?, ?, ?)",
                    ("accounts", json.dumps(V21_DEFAULT_ACCOUNTS, ensure_ascii=False), now),
                )
                conn.commit()

    def explicit_reimport_from_legacy(self) -> str:
        """Explicitly backs up current office.db and re-imports data/db.json only when operator passes --reimport-legacy."""
        if not self.legacy_json_path or not os.path.isfile(self.legacy_json_path):
            raise FileNotFoundError(f"Không tìm thấy file {self.legacy_json_path}")
        ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        db_backup = f"{self.db_path}.bak-{ts}"
        if os.path.isfile(self.db_path):
            shutil.copy2(self.db_path, db_backup)
        with open(self.legacy_json_path, "r", encoding="utf-8-sig") as f:
            seed_data = json.load(f)
        with self._lock, self._connect() as conn:
            self._import_seed_payload(conn, seed_data, os.path.getmtime(self.legacy_json_path), "explicit_reimport")
        return db_backup

    def load_state_dict(self) -> dict:
        with self._lock, self._connect() as conn:
            rec_rows = conn.execute("SELECT payload_json FROM records ORDER BY sort_idx ASC, updated_at DESC").fetchall()
            records = [
                rec
                for r in rec_rows
                if isinstance((rec := json.loads(r["payload_json"])), dict) and not _record_is_excluded(rec)
            ]
            kv_rows = conn.execute("SELECT key, value_json FROM kv_store").fetchall()
            kv = {r["key"]: json.loads(r["value_json"]) for r in kv_rows}
        pages = [
            p
            for p in (kv.get("pages") or [])
            if isinstance(p, dict)
            and not is_excluded_news_page(str(p.get("slug") or ""))
            and not is_excluded_news_page(str(p.get("name") or ""))
        ]
        return {
            "records": records,
            "staff": kv.get("staff", [[] for _ in range(6)]),
            "roles": kv.get("roles", {"reviewer": "Linh Cute"}),
            "strictAuth": bool(kv.get("strictAuth", False)),
            "accounts": kv.get("accounts", []),
            "pages": pages,
            "meetings": kv.get("meetings", []),
            "eodReports": kv.get("eodReports", []),
            "docs": kv.get("docs", []),
            "roomChats": kv.get("roomChats", {}),
            "notifications": kv.get("notifications", []),
            "incidents": kv.get("incidents", []),
            "aiConfig": kv.get("aiConfig", {"mode": "agy_cli", "staffModels": {}}),
            "schedulerConfig": kv.get(
                "schedulerConfig",
                {
                    "enabled": False,
                    "intervalMinutes": 30,
                    "autoCeo": False,
                    "lastRunAt": None,
                    "nextRunAt": None,
                    "lastError": "",
                    "consecutiveFailures": 0,
                },
            ),
        }

    def save_state_dict(self, db: dict, sync_legacy_mirror: bool = True) -> None:
        """Atomically commits full state dict inside SQLite WAL and writes an untracked JSON mirror."""
        now = utc_now_iso()
        records = db.get("records") or []
        with self._lock, self._connect() as conn:
            existing_ids = {r["id"] for r in conn.execute("SELECT id FROM records").fetchall()}
            kept_ids: set[str] = set()
            for idx, rec in enumerate(records):
                if not isinstance(rec, dict) or not rec.get("id") or _record_is_excluded(rec):
                    continue
                rid = str(rec["id"])
                if rid in kept_ids:
                    continue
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

        # Write untracked data/db.mirror.json so git-tracked data/db.json stays 100% clean for team git pull
        if sync_legacy_mirror and os.environ.get("HALICHI_NO_JSON_MIRROR") != "1":
            try:
                tmp_path = self.mirror_json_path + ".tmp"
                mirror_payload = {
                    k: db[k]
                    for k in (
                        "records",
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
    "incidents",
                    )
                    if k in db
                }
                with open(tmp_path, "w", encoding="utf-8") as f:
                    json.dump(mirror_payload, f, ensure_ascii=False, indent=2)
                os.replace(tmp_path, self.mirror_json_path)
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

    def save_session(self, token: str, actor: str, human_role: str, issued_at: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO sessions (token, actor, human_role, issued_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(token) DO UPDATE SET
                    actor=excluded.actor,
                    human_role=excluded.human_role,
                    issued_at=excluded.issued_at
                """,
                (token, actor, human_role, issued_at),
            )
            conn.commit()

    def get_session(self, token: str) -> dict | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT token, actor, human_role, issued_at FROM sessions WHERE token = ?", (token,)).fetchone()
            if not row:
                return None
            return {"actor": row["actor"], "humanRole": row["human_role"], "issuedAt": row["issued_at"]}

    def load_recent_sessions(self, limit: int = 512) -> dict[str, dict]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT token, actor, human_role, issued_at FROM sessions ORDER BY issued_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            out: dict[str, dict] = {}
            for r in reversed(rows):
                out[r["token"]] = {"actor": r["actor"], "humanRole": r["human_role"], "issuedAt": r["issued_at"]}
            return out

    def clear_remote_sessions(self) -> int:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM sessions WHERE human_role != 'local_console'")
            conn.commit()
            return cur.rowcount
