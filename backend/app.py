# language: Python 3.11, file: backend/app.py, target: Windows 11
"""Async Virtual Office HQ v2.0 Server (aiohttp + SQLite WAL + WebSocket + 3-Tier Memory + agy.exe CLI)."""
from __future__ import annotations

import argparse
import asyncio
import json
import mimetypes
import os
import random
import secrets
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import uuid
from datetime import datetime, timedelta, timezone

from aiohttp import WSMsgType, web

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(BACKEND_DIR)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from core.agy_engine import AgySubscriptionEngine
from core.auth_roles import (
    ROLE_DEFAULT_ACTOR,
    ROLE_LABELS,
    RoleAuthManager,
    is_trusted_lan_or_tailscale_host,
)
from core.database import OfficeDatabase, utc_now_iso
from core.memory_manager import STAFF_DISPLAY_NAMES, MemoryManager
from core.outbox_publisher import (
    cleanup_all_staging_dirs,
    compute_next_golden_slot,
    polish_publish_bundle,
    reconcile_published_folders,
    stage_approved_package_atomic,
)
from core.render_queue import RenderJobQueue
from core.brain_sync import BrainGitSync
from core.wiki_vault import WikiVaultManager
from core.room_bus import (
    STAFF_HOME_ROOM,
    STAFF_SEAT_ID,
    run_bounded_room_dialogue,
    select_dialogue_participants,
)
from core.tunnel_manager import CloudflareTunnelManager, is_loopback_host
from core.telegram_bridge import TelegramOfficeBridge
from core.incident_healer import IncidentHealer
from core.station_review_hub import publish_station_review_to_chat
from core.station4_profiles import Station4ProfileManager
from core.station4_muse_autoconnect import run_station4_autoconnect_agent
from core.muse_live_login_portal import LiveMuseLoginPortal
from core.javis_chat_hub import JavisChatHub, read_git_head_summary
from core.gate_prereview import build_gate1_ai_review, build_gate3_ai_review
from core.rules import (
    EXCLUDED_SLUGS,
    STAFF_KEYS,
    STAFF_LABELS,
    apply_editable_fields,
    can_write_memory,
    compute_stage_transition,
    is_excluded_news_page,
    normalize_actor_key,
    resolve_film_page_slug,
)

VN_TZ = timezone(timedelta(hours=7))

ROSTER_META = [
    {
        "key": "linh",
        "name": "Linh CEO",
        "file": "linh-ceo-showrunner.md",
        "summary": "Tổng đạo diễn Showrunner: phản biện Hook 3s đầu vào (stage 1) & chốt vòng lặp Series 72h (stage 6)",
        "skills": ["dieu-hanh-nhan-su-van-phong-ao", "phan-tich-retention-72h-nhan-ban-series"],
    },
    {
        "key": "minh",
        "name": "Minh Xu hướng Việt",
        "file": "minh-xu-huong-viet.md",
        "summary": "Săn xu hướng Douyin/Reels Việt, giải phẫu 14 yếu tố & lập Brief 3 phương án Hard Hook 0–3s",
        "skills": ["phan-tich-kenh-xu-huong-tai-tao-kich-ban"],
    },
    {
        "key": "van",
        "name": "Vân Xu hướng Ngoại",
        "file": "van-xu-huong-ngoai.md",
        "summary": "Săn xu hướng ReelShort/DramaBox Mỹ & tái tạo Concept nguyên gốc cho chuỗi us-*",
        "skills": ["phan-tich-kenh-xu-huong-tai-tao-kich-ban", "bien-kich-ban-dia-hoa-phim-my-us"],
    },
    {
        "key": "hanh",
        "name": "Hạnh Biên kịch Việt",
        "file": "hanh-bien-kich-viet.md",
        "summary": "Kịch bản Văn học 5 nhịp (60–90s) kênh Việt, thoại Móc Đuôi — Đốp Đầu nén gọn 10–18 từ/cảnh",
        "skills": ["bien-kich-cau-chuyen-va-hoi-thoai-phim"],
    },
    {
        "key": "khoi",
        "name": "Khôi Biên kịch Mỹ",
        "file": "khoi-bien-kich-my.md",
        "summary": "Kịch bản Văn học 5 nhịp & Bản địa hoá văn hoá Mỹ (Prenup/Trust Fund), thoại Anh Mỹ 10–16 words",
        "skills": ["bien-kich-ban-dia-hoa-phim-my-us"],
    },
    {
        "key": "vu",
        "name": "Vũ Đạo diễn",
        "file": "vu-dao-dien-phan-canh.md",
        "summary": "Tổng Đạo diễn Phân cảnh 9:16: Shotlist 20 cảnh, khóa trục 180°, Z-Axis 3 lớp & tách Prompt T2I/I2V",
        "skills": ["xay-dung-kich-ban-phim-ngan-trieu-view"],
    },
    {
        "key": "nhi",
        "name": "Nhi Mỹ thuật",
        "file": "nhi-my-thuat-dna.md",
        "summary": "Giám đốc Hình ảnh AI: Character/Location Bible data/refs/, 20 Keyframe 9:16 Safe Zone & Thumbnail",
        "skills": ["kiem-duyet-keyframe-va-bo-cuc-dao-dien"],
    },
    {
        "key": "tuan",
        "name": "Tuân Quay AI",
        "file": "tuan-quay-ai-muse.md",
        "summary": "Vận hành 5 tài khoản Muse I2V (khóa account_id, thread_url=NULL cho Trio, tần số giọng Hz & 0.08s)",
        "skills": ["kiem-duyet-keyframe-va-bo-cuc-dao-dien", "kiem-duyet-video-am-thanh-va-hau-ky-phim"],
    },
    {
        "key": "chi",
        "name": "Chi Hậu kỳ",
        "file": "chi-hau-ky-am-thanh.md",
        "summary": "Dựng nhịp 15–30 CPM Zero Dead Frames (-0.10s/+0.14s), mix loa điện thoại -14 LUFS & phụ đề Y<=1200px",
        "skills": ["kiem-duyet-video-am-thanh-va-hau-ky-phim"],
    },
    {
        "key": "an",
        "name": "An Kiểm duyệt Kỹ thuật",
        "file": "an-kiem-duyet-ky-thuat.md",
        "summary": "Thanh tra QA Gates 2, 3, 4 (FFprobe 1080×1920, lưới Safe Zone, faster-whisper LipSync & -14 LUFS)",
        "skills": ["kiem-duyet-keyframe-va-bo-cuc-dao-dien", "kiem-duyet-video-am-thanh-va-hau-ky-phim"],
    },
    {
        "key": "linhcute",
        "name": "Linh Cute Kiểm duyệt BKT",
        "file": "linh-cute-kiem-duyet-bkt.md",
        "summary": "Thanh tra bài test tắt tiếng 5s đầu, quyền nguyên gốc 100% & Luật xanh Bật Kiếm Tiền Facebook Reels",
        "skills": ["kiem-duyet-video-am-thanh-va-hau-ky-phim", "van-hanh-phat-hanh-page-gio-vang"],
    },
    {
        "key": "thuy",
        "name": "Thủy Page Việt",
        "file": "thuy-page-viet.md",
        "summary": "Quản trị chuỗi Page Việt (vn-*), tối ưu Caption, Pinned Comment & lên lịch Giờ vàng VN",
        "skills": ["van-hanh-phat-hanh-page-gio-vang"],
    },
    {
        "key": "lan",
        "name": "Lan Page Ngoại",
        "file": "lan-page-ngoai.md",
        "summary": "Quản trị chuỗi Page Ngoại (us-*), tối ưu Caption tiếng Anh Mỹ & lên lịch Giờ vàng EST/PST",
        "skills": ["van-hanh-phat-hanh-page-gio-vang", "bien-kich-ban-dia-hoa-phim-my-us"],
    },
    {
        "key": "thao",
        "name": "Thảo Số liệu",
        "file": "thao-so-lieu.md",
        "summary": "Phân tích Retention 24h/72h (3s Hook Rate, 15s Drop-off, Completion Rate) & tham mưu nhân bản Series",
        "skills": ["phan-tich-retention-72h-nhan-ban-series"],
    },
    {
        "key": "khang",
        "name": "Khang Kỹ Thuật",
        "file": "khang-ky-thuat-he-thong.md",
        "summary": "Bác sĩ Hệ thống AI · Tự sơ cứu 3 tầng, Sổ Vắc-xin & Bộ kỹ năng obra/superpowers (15 skills)",
        "skills": [
            "superpowers/systematic-debugging",
            "superpowers/verification-before-completion",
            "superpowers/brainstorming",
            "superpowers/writing-plans",
            "superpowers/executing-plans",
            "superpowers/test-driven-development",
            "superpowers/dispatching-parallel-agents",
            "superpowers/subagent-driven-development",
            "superpowers/requesting-code-review",
            "superpowers/receiving-code-review",
            "superpowers/using-git-worktrees",
            "superpowers/finishing-a-development-branch",
            "superpowers/diagnosing-superpowers",
            "superpowers/using-superpowers",
            "superpowers/writing-skills",
        ],
    },
]

ROOM_NAMES = [
    "CEO & Điều phối",
    "Nghiên cứu",
    "Sản xuất",
    "Kiểm duyệt",
    "Page & Hội nhóm",
    "Dữ liệu & Báo cáo",
    "Kỹ thuật & Tự cứu (Khang AI)",
]

VALID_SESSION_ACTORS = frozenset(set(STAFF_KEYS) | {"owner", "viewer"})


def _is_subpath(root_dir: str, candidate_path: str) -> bool:
    try:
        root_norm = os.path.abspath(root_dir)
        cand_norm = os.path.abspath(candidate_path)
        return os.path.commonpath([root_norm, cand_norm]) == root_norm
    except ValueError:
        return False


def _parse_int_field(val, field_name: str, default: int = 0) -> int:
    if val is None or (isinstance(val, str) and not val.strip()):
        return default
    try:
        return int(val)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Trường số '{field_name}' không hợp lệ: {val!r}") from exc


def _load_local_cfg() -> dict:
    fp = os.path.join(ROOT_DIR, "config.local.json")
    if os.path.isfile(fp):
        try:
            with open(fp, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception:
            pass
    return {}


def _resolve_pages_read_root() -> str:
    env_p = (os.environ.get("HALICHI_PAGES_ROOT") or "").strip()
    if env_p:
        return os.path.abspath(env_p)
    cfg = _load_local_cfg()
    if cfg.get("pagesRoot"):
        return os.path.abspath(str(cfg["pagesRoot"]))
    parent_pages = os.path.abspath(os.path.join(os.path.dirname(ROOT_DIR), "01-pages"))
    if os.path.isdir(parent_pages):
        return parent_pages
    local_pages = os.path.join(ROOT_DIR, "output", "01-pages")
    os.makedirs(local_pages, exist_ok=True)
    return local_pages


def _resolve_pages_write_root() -> str:
    """Never writes outside ROOT_DIR unless explicitly unlocked via HALICHI_ALLOW_EXTERNAL_WRITE=1."""
    env_p = (os.environ.get("HALICHI_PAGES_ROOT") or "").strip()
    if env_p:
        return os.path.abspath(env_p)
    if os.environ.get("HALICHI_ALLOW_EXTERNAL_WRITE") == "1":
        return _resolve_pages_read_root()
    local_pages = os.path.join(ROOT_DIR, "output", "01-pages")
    os.makedirs(local_pages, exist_ok=True)
    return local_pages


def _parse_optional_num(val):
    if val is None:
        return None
    s = str(val).strip()
    if not s:
        return None
    try:
        f = float(s)
        return int(f) if f.is_integer() else f
    except ValueError:
        return None


def _get_page_inventory(slug: str, pages_read_root: str) -> dict[str, int]:
    counts = {"choDuyet": 0, "sanSangDang": 0, "daDang": 0}
    for key, sub in (("choDuyet", "cho-duyet"), ("sanSangDang", "san-sang-dang"), ("daDang", "da-dang")):
        folder = os.path.join(pages_read_root, slug, "03-noi-dung", sub)
        if os.path.isdir(folder):
            try:
                counts[key] = sum(1 for entry in os.scandir(folder) if entry.is_dir() and not entry.name.startswith("."))
            except OSError:
                pass
    return counts


class VirtualOfficeApp:
    def __init__(self, port: int = 8787, hq_config_dir: str | None = None):
        self.port = port
        self.hq_root = ROOT_DIR
        self.cfg_root = os.path.abspath(hq_config_dir) if hq_config_dir else ROOT_DIR
        self.public_dir = os.path.join(ROOT_DIR, "public")
        self.nhan_su_dir = os.path.join(ROOT_DIR, "nhan-su")
        self.pages_read_root = _resolve_pages_read_root()
        self.pages_write_root = _resolve_pages_write_root()

        db_path = os.environ.get("HALICHI_DB_PATH") or os.path.join(ROOT_DIR, "data", "office.db")
        legacy_json = os.environ.get("HALICHI_LEGACY_JSON") or os.path.join(ROOT_DIR, "data", "db.json")
        mem_root = os.environ.get("HALICHI_MEMORY_ROOT") or os.path.join(ROOT_DIR, "bo-nho")
        wiki_root = os.environ.get("HALICHI_WIKI_ROOT") or os.path.join(ROOT_DIR, "tri-thuc")

        self.db = OfficeDatabase(db_path=db_path, legacy_json_path=legacy_json)
        self.wiki = WikiVaultManager(vault_root=wiki_root, db_path=db_path, template_root=None)
        self.memory = MemoryManager(memory_root=mem_root, db_path=db_path, template_root=None, wiki_vault=self.wiki)
        self.agy = AgySubscriptionEngine()
        self.brain_sync = BrainGitSync(
            repo_root=ROOT_DIR,
            debounce_sec=30.0,
            pull_interval_sec=300.0,
            on_pulled_callback=self._on_brain_pulled_from_git,
        )
        self.tunnel = CloudflareTunnelManager(
            hq_root=self.cfg_root,
            local_port=port,
            on_change=self._on_tunnel_changed,
        )
        self.role_auth = RoleAuthManager(hq_root=self.cfg_root)
        self.render_queue = RenderJobQueue(
            db_path=db_path,
            spawn_fn=self._run_muse_worker_async,
            on_change=self._on_render_queue_changed,
            max_concurrent=1,
        )
        self.render_queue.recover_interrupted_jobs()
        self.telegram = TelegramOfficeBridge(
            hq_root=self.cfg_root,
            on_callback_action=self._handle_telegram_callback,
            on_status_query=self._build_telegram_status_summary,
        )
        self.ws_clients: set[web.WebSocketResponse] = set()
        self._scheduler_task: asyncio.Task | None = None
        self._model_warmup_task: asyncio.Task | None = None
        self._brain_sync_task: asyncio.Task | None = None
        self._muse_autoconnect_task: asyncio.Task | None = None
        self._outbox_watcher_task: asyncio.Task | None = None
        self._muse_status: dict = {
            "connected": False,
            "autoConnect": True,
            "port": 28790,
            "baseUrl": "http://127.0.0.1:28790",
            "toolDir": "",
            "dbPath": "",
            "lastCheck": None,
            "error": None,
        }

        # Per-process worker token + SQLite-backed session table
        self.worker_token: str = os.environ.get("HALICHI_WORKER_TOKEN") or secrets.token_urlsafe(24)
        self.sessions: dict[str, dict] = self.db.load_recent_sessions(512)
        self.javis_chat = JavisChatHub(self)
        self.healer = IncidentHealer(self)
        self.station4_profiles = Station4ProfileManager(ROOT_DIR)
        self._s4_connect_tasks: dict[str, tuple[asyncio.Task, asyncio.Event]] = {}
        self.live_login_portal = LiveMuseLoginPortal(ROOT_DIR)
        self._incident_tg_task: asyncio.Task | None = None
        self._kien_muse_monitor_task: asyncio.Task | None = None
        self._radar_live_status: dict = {
            "running": False,
            "market": "",
            "mode": "",
            "staff": "",
            "pct": 0,
            "step": "",
            "startedAt": "",
            "finishedAt": "",
            "ok": None,
            "lines": [],
        }

    def _extract_host_name(self, raw_host: str) -> str:
        if not raw_host:
            return ""
        parsed = urllib.parse.urlsplit(f"http://{raw_host.strip()}")
        return (parsed.hostname or "").lower()

    def _is_allowed_host(self, request: web.Request) -> bool:
        raw_host = (request.headers.get("Host") or "").strip()
        if not raw_host:
            return True
        h = self._extract_host_name(raw_host)
        if h in ("localhost", "127.0.0.1", "::1") or is_trusted_lan_or_tailscale_host(h):
            return True
        tun_st = self.tunnel.get_status(include_pin=False)
        if tun_st.get("customDomain"):
            cd = self._extract_host_name(str(tun_st["customDomain"]).replace("https://", "").replace("http://", ""))
            if cd and h == cd:
                return True
        if self.tunnel.is_running():
            if h.endswith(".trycloudflare.com"):
                return True
            if tun_st.get("publicUrl"):
                pub_h = (urllib.parse.urlsplit(str(tun_st["publicUrl"])).hostname or "").lower()
                if pub_h and h == pub_h:
                    return True
        return False

    def _is_remote_visitor(self, request: web.Request) -> bool:
        if request.headers.get("CF-Connecting-IP") or request.headers.get("X-Forwarded-For"):
            return True
        return not is_loopback_host(request.headers.get("Host") or "", request.remote or "")

    def _extract_request_pin(self, request: web.Request) -> str:
        q_pin = (request.query.get("pin") or "").strip()
        h_role_pin = (request.headers.get("X-Halichi-Role-Pin") or "").strip()
        h_pin = (request.headers.get("X-Halichi-Pin") or "").strip()
        c_pin = (request.cookies.get("halichi_pin") or "").strip()
        return q_pin or h_role_pin or h_pin or c_pin

    def _verify_any_remote_pin(self, pin: str) -> bool:
        if self.role_auth.verify_role_pin(pin) is not None:
            return True
        return self.tunnel.verify_pin(pin)

    def _is_allowed_origin(self, request: web.Request) -> bool:
        if not self._is_allowed_host(request):
            return False
        sec_site = (request.headers.get("Sec-Fetch-Site") or "").strip().lower()
        if sec_site and sec_site not in ("same-origin", "none"):
            return False
        origin = (request.headers.get("Origin") or "").strip()
        if not origin:
            return True
        if origin.lower() == "null":
            return False
        parsed = urllib.parse.urlsplit(origin)
        if parsed.scheme not in ("http", "https"):
            return False
        orig_host = (parsed.hostname or "").lower()
        req_host = self._extract_host_name(request.headers.get("Host") or "")
        if orig_host in ("localhost", "127.0.0.1", "::1") and req_host in ("localhost", "127.0.0.1", "::1", ""):
            req_port = request.url.port or (self.port if self.port > 0 else None)
            if req_port and parsed.port and parsed.port != req_port:
                return False
            return True
        return bool(req_host and orig_host == req_host)

    def _resolve_live_remote_role(self, request: web.Request) -> str:
        pin = self._extract_request_pin(request)
        matched = self.role_auth.verify_role_pin(pin)
        if matched:
            return matched
        return "viewer"

    def _issue_or_get_session(self, request: web.Request) -> tuple[str, str]:
        hdr_tok = (request.headers.get("X-Halichi-Token") or "").strip()
        if hdr_tok and hdr_tok == self.worker_token:
            return self.worker_token, "owner"
        is_remote = self._is_remote_visitor(request)
        pin_role = self.role_auth.verify_role_pin(self._extract_request_pin(request))
        live_role = self._resolve_live_remote_role(request) if is_remote else pin_role
        if hdr_tok:
            sess = self.sessions.get(hdr_tok) or self.db.get_session(hdr_tok)
            if sess:
                self.sessions[hdr_tok] = sess
                if live_role and sess.get("humanRole") != live_role:
                    sess["humanRole"] = live_role
                    if not self.role_auth.can_switch_actor(live_role, sess["actor"]) or sess["actor"] == "viewer":
                        sess["actor"] = ROLE_DEFAULT_ACTOR[live_role]
                    self.db.save_session(hdr_tok, sess["actor"], sess["humanRole"], sess["issuedAt"])
                return hdr_tok, sess["actor"]

        new_tok = secrets.token_urlsafe(24)
        now_iso = utc_now_iso()
        if live_role:
            h_role = live_role
            def_actor = ROLE_DEFAULT_ACTOR[live_role]
        elif not is_remote:
            h_role = "local_console"
            def_actor = "viewer"
        else:
            h_role = "viewer"
            def_actor = "viewer"
        self.sessions[new_tok] = {"actor": def_actor, "humanRole": h_role, "issuedAt": now_iso}
        self.db.save_session(new_tok, def_actor, h_role, now_iso)
        if len(self.sessions) > 512:
            oldest = next(iter(self.sessions))
            self.sessions.pop(oldest, None)
        return new_tok, def_actor

    def _resolve_request_actor(self, request: web.Request) -> str | None:
        hdr_tok = (request.headers.get("X-Halichi-Token") or "").strip()
        if not hdr_tok:
            return None
        if hdr_tok == self.worker_token:
            return "owner"
        sess = self.sessions.get(hdr_tok) or self.db.get_session(hdr_tok)
        if sess:
            self.sessions[hdr_tok] = sess
            if self._is_remote_visitor(request):
                live_role = self._resolve_live_remote_role(request)
                if sess.get("humanRole") != live_role:
                    sess["humanRole"] = live_role
                    sess["actor"] = ROLE_DEFAULT_ACTOR[live_role]
                    self.db.save_session(hdr_tok, sess["actor"], live_role, sess["issuedAt"])
            return sess["actor"]
        return None

    def _resolve_request_human_role(self, request: web.Request) -> str:
        hdr_tok = (request.headers.get("X-Halichi-Token") or "").strip()
        if hdr_tok and hdr_tok == self.worker_token:
            return "human_ceo"
        is_remote = self._is_remote_visitor(request)
        if is_remote:
            live_role = self._resolve_live_remote_role(request)
            if hdr_tok:
                sess = self.sessions.get(hdr_tok) or self.db.get_session(hdr_tok)
                if sess:
                    self.sessions[hdr_tok] = sess
                    if sess.get("humanRole") != live_role:
                        sess["humanRole"] = live_role
                        sess["actor"] = ROLE_DEFAULT_ACTOR[live_role]
                        self.db.save_session(hdr_tok, sess["actor"], live_role, sess["issuedAt"])
            return live_role
        if hdr_tok:
            sess = self.sessions.get(hdr_tok) or self.db.get_session(hdr_tok)
            if sess:
                self.sessions[hdr_tok] = sess
                return str(sess.get("humanRole") or "local_console")
        pin_role = self.role_auth.verify_role_pin(self._extract_request_pin(request))
        if pin_role:
            return pin_role
        return "local_console"

    def _is_root_architect(self, request: web.Request) -> bool:
        h_role = self._resolve_request_human_role(request)
        if h_role == "human_cto":
            return True
        actor = self._resolve_request_actor(request) or "viewer"
        return h_role == "local_console" and actor in ("owner", "linh")

    def _is_ceo_admin(self, request: web.Request) -> bool:
        h_role = self._resolve_request_human_role(request)
        if h_role in ("human_ceo", "human_cto"):
            return True
        actor = self._resolve_request_actor(request) or "viewer"
        return h_role == "local_console" and actor in ("owner", "linh")

    async def _on_brain_pulled_from_git(self) -> None:
        self.memory.sync_all_from_disk()
        self.wiki.sync_from_disk()
        await self.broadcast("cloud_synced", self.brain_sync.get_status(self.db.get_kv("cloudSyncConfig", {"enabled": True})))

    async def broadcast(self, event_type: str, payload: dict | None = None) -> None:
        if event_type in ("memory_learned", "wiki_updated"):
            self.brain_sync.mark_dirty()
        if not self.ws_clients:
            return
        msg = json.dumps(
            {"type": event_type, "t": utc_now_iso(), "data": payload or {}},
            ensure_ascii=False,
        )
        stale: list[web.WebSocketResponse] = []
        for ws in list(self.ws_clients):
            if ws.closed:
                stale.append(ws)
                continue
            try:
                await ws.send_str(msg)
            except Exception:
                stale.append(ws)
        for ws in stale:
            self.ws_clients.discard(ws)

    def _ensure_film_page_structure(self, page_name: str, market: str = "Việt Nam") -> str | None:
        slug = resolve_film_page_slug(page_name, market)
        if not slug:
            return None
        self.memory.ensure_page_memory(page_name or slug, market)
        existing_ext = os.path.join(self.pages_read_root, slug)
        if not os.path.isdir(existing_ext):
            target_dir = os.path.join(self.pages_write_root, slug)
            os.makedirs(os.path.join(target_dir, "03-noi-dung", "cho-duyet"), exist_ok=True)
            os.makedirs(os.path.join(target_dir, "03-noi-dung", "san-sang-dang"), exist_ok=True)
            os.makedirs(os.path.join(target_dir, "03-noi-dung", "da-dang"), exist_ok=True)
        return slug

    def _stage_record_at_gate2(self, rec: dict, all_records: list[dict], approved_by: str) -> dict:
        mkt = str(rec.get("market") or "Việt Nam")
        pg_name = str(rec.get("page") or ("US Family Drama Shorts" if mkt == "Nước ngoài" else "VN Phim Gia Đình"))
        rec["page"] = pg_name
        slug = rec.get("pageSlug") or self._ensure_film_page_structure(pg_name, mkt) or ""
        rec["pageSlug"] = slug
        sched = str(rec.get("scheduled") or "").strip() or compute_next_golden_slot(mkt, pg_name, all_records, str(rec.get("id") or ""))
        cap_txt, pinned_txt, hashtags = polish_publish_bundle(
            str(rec.get("caption") or ""),
            str(rec.get("title") or ""),
            mkt,
            pg_name,
        )
        rec["scheduled"] = sched
        rec["caption"] = cap_txt
        rec["pinnedComment"] = pinned_txt
        rec["humanApprovedBy"] = approved_by
        rec["humanApprovedAt"] = utc_now_iso()
        ext_outbox = str(self.role_auth._state.get("autoPublishOutboxDir") or "")
        st_info = stage_approved_package_atomic(
            record=rec,
            pages_root=self.pages_write_root,
            scheduled_iso=sched,
            caption_text=cap_txt,
            pinned_comment=pinned_txt,
            hashtags=hashtags,
            approved_by=approved_by,
            external_outbox_dir=ext_outbox,
            fallback_read_roots=[self.pages_read_root],
        )
        if st_info.get("staged") and st_info.get("folderName"):
            out_f = st_info["folderName"]
            rec["outboxStagedFolder"] = out_f
            rec["folderState"] = "san-sang-dang"
            rec["draft"] = f"/media/pages/{slug}/san-sang-dang/{out_f}/video-chinh.mp4"
            rec["subs"] = f"/media/pages/{slug}/san-sang-dang/{out_f}/phu-de.srt"
            rec["thumb"] = f"/media/pages/{slug}/san-sang-dang/{out_f}/anh-bia.png"
        return st_info

    async def _on_render_queue_changed(self, summary: dict) -> None:
        await self.broadcast("render_queue_updated", summary)

    async def _run_muse_worker_async(self, rec_id: str, allow_fallback: bool = False) -> int:
        if os.environ.get("HALICHI_DISABLE_MUSE") == "1":
            return 0
        worker_script = os.path.join(BACKEND_DIR, "muse_film_worker.py")
        if not os.path.isfile(worker_script):
            return 1
        data_dir = os.path.dirname(self.db.db_path)
        os.makedirs(data_dir, exist_ok=True)
        out_path = os.path.join(data_dir, f"worker_{rec_id}.log")
        err_path = os.path.join(data_dir, f"worker_{rec_id}.err.log")
        cmd = [sys.executable, worker_script, "--record-id", rec_id]
        if allow_fallback:
            cmd.append("--allow-fallback")
        env = os.environ.copy()
        env["HALICHI_OFFICE_API"] = f"http://127.0.0.1:{self.port}"
        env["HALICHI_PAGES_ROOT"] = self.pages_write_root
        env["HALICHI_WORKER_TOKEN"] = self.worker_token
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        with open(out_path, "a", encoding="utf-8") as log_out, open(err_path, "a", encoding="utf-8") as log_err:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                cwd=ROOT_DIR,
                env=env,
                stdout=log_out,
                stderr=log_err,
                creationflags=flags,
            )
            rc = await proc.wait()
        if rc != 0:
            err_tail = ""
            try:
                if os.path.isfile(err_path):
                    err_tail = open(err_path, "r", encoding="utf-8", errors="replace").read()[-1200:]
            except Exception:
                pass
            rec_title = "tập phim đang sản xuất"
            try:
                st_tmp = self.db.load_state_dict()
                rec_obj = next((r for r in (st_tmp.get("records") or []) if r.get("id") == rec_id), None)
                if rec_obj and rec_obj.get("title"):
                    raw_t = str(rec_obj["title"]).strip()
                    rec_title = raw_t.split("|")[-1].strip() or raw_t
            except Exception:
                pass
            asyncio.create_task(
                self._kien_report_muse_accounts(
                    trigger="render_error",
                    rec_title=rec_title,
                    extra_reason=err_tail,
                )
            )
            try:
                pass
            except Exception:
                pass
            asyncio.create_task(
                self.healer.report_incident(
                    source_staff="tuan",
                    summary=f"Quá trình sản xuất video «{rec_title}» bị dừng giữa chừng.",
                    raw_error=err_tail or f"exit_code={rc}",
                    context={"kind": "render", "recordId": rec_id, "room": "2"},
                )
            )
        return rc

    def _spawn_muse_worker(self, rec_id: str, allow_fallback: bool = False, requested_by: str = "producer") -> dict | None:
        job = self.render_queue.enqueue(rec_id, allow_fallback=allow_fallback, requested_by=requested_by)
        pos = int(job.get("position") or 0)
        q_sum = self.render_queue.get_summary()
        if job.get("status") == "queued" and (pos > 1 or int(q_sum.get("runningCount") or 0) >= self.render_queue.max_concurrent):
            state = self.db.load_state_dict()
            target = next((r for r in state["records"] if r.get("id") == rec_id), None)
            if target:
                target["autoJobStatus"] = "queued"
                target["autoJobMsg"] = f"⏳ Đang xếp hàng chờ quay trên Máy Chủ (Vị trí #{max(1, pos)})..."
                self.db.save_state_dict(state)
        return job

    def _build_enriched_state(
        self,
        session_token: str = "",
        session_actor: str = "viewer",
        session_human_role: str = "viewer",
    ) -> dict:
        state = self.db.load_state_dict()
        clean_records = [
            r
            for r in (state.get("records") or [])
            if isinstance(r, dict)
            and not is_excluded_news_page(str(r.get("pageSlug") or ""))
            and not is_excluded_news_page(str(r.get("page") or ""))
        ]
        clean_pages = []
        for pg in state.get("pages") or []:
            if not isinstance(pg, dict):
                continue
            raw_slug = str(pg.get("slug") or "")
            raw_name = str(pg.get("name") or "")
            if is_excluded_news_page(raw_slug) or is_excluded_news_page(raw_name):
                continue
            slug = resolve_film_page_slug(raw_slug or raw_name, str(pg.get("market") or "Việt Nam"))
            if not slug or slug in EXCLUDED_SLUGS:
                continue
            pg_out = dict(pg)
            pg_out["slug"] = slug
            pg_out["folderRel"] = f"01-pages/{slug}"
            inv = _get_page_inventory(slug, self.pages_read_root)
            pg_out["choDuyetCount"] = inv["choDuyet"]
            pg_out["sanSangDangCount"] = inv["sanSangDang"]
            pg_out["daDangCount"] = inv["daDang"]
            clean_pages.append(pg_out)

        mem_ov = self.memory.get_overview()
        wiki_ov = self.wiki.get_overview()
        is_root_arch = session_human_role == "human_cto" or (
            session_human_role == "local_console" and session_actor in ("owner", "linh")
        )
        is_ceo_session = session_human_role in ("human_ceo", "human_cto") or is_root_arch
        return {
            "records": clean_records,
            "staff": state["staff"],
            "roles": state["roles"],
            "strictAuth": state["strictAuth"],
            "accounts": state["accounts"],
            "pages": clean_pages,
            "meetings": state["meetings"],
            "eodReports": state["eodReports"],
            "docs": state["docs"],
            "roomChats": state["roomChats"],
            "notifications": state["notifications"],
            "aiEngine": self.agy.get_status(state.get("aiConfig")),
            "scheduler": state.get("schedulerConfig"),
            "cloudSync": self.brain_sync.get_status(self.db.get_kv("cloudSyncConfig", {"enabled": True})),
            "tunnel": self.tunnel.get_status(include_pin=is_ceo_session),
            "serverAccess": self.role_auth.get_public_summary(include_pins=is_ceo_session, include_cto_pin=is_root_arch, port=self.port),
            "renderQueue": self.render_queue.get_summary(),
            "telegram": self.telegram.get_status(),
            "memorySummary": {
                "totalDocs": mem_ov["totalDocs"],
                "totalRules": mem_ov["totalRules"],
                "recentEvents": mem_ov["recentEvents"][:6],
            },
            "wikiSummary": {
                "totalNotes": wiki_ov["totalNotes"],
                "totalLinks": wiki_ov["totalLinks"],
                "orphanCount": wiki_ov["orphanCount"],
            },
            "sessionToken": session_token,
            "sessionActor": session_actor,
            "sessionHumanRole": session_human_role,
            "sessionRoleLabel": ROLE_LABELS.get(session_human_role, "Ghế 1 · Chủ Tịch (Máy Chủ Trung Tâm)"),
            "isRootArchitect": is_root_arch,
            "wsClients": len(self.ws_clients),
            "engineVersion": "2.2-phase2-relay-tunnel-tg",
            "centralServerVersion": "2.3-central-3client",
        }

    # --- WebSocket Handler ---
    async def handle_ws(self, request: web.Request) -> web.StreamResponse:
        if not self._is_allowed_origin(request):
            return web.Response(text="Cross-origin WebSocket bị từ chối.", status=403)
        ws = web.WebSocketResponse(heartbeat=25.0)
        await ws.prepare(request)
        self.ws_clients.add(ws)
        try:
            await ws.send_str(
                json.dumps(
                    {
                        "type": "hello",
                        "t": utc_now_iso(),
                        "data": {"clients": len(self.ws_clients), "version": "2.0-sqlite-fts5-agy"},
                    },
                    ensure_ascii=False,
                )
            )
            async for msg in ws:
                if msg.type == WSMsgType.TEXT:
                    if msg.data == "ping":
                        await ws.send_str(json.dumps({"type": "pong", "t": utc_now_iso()}))
                elif msg.type == WSMsgType.ERROR:
                    break
        finally:
            self.ws_clients.discard(ws)
        return ws

    # --- Session Identity Handler ---
    async def handle_session(self, request: web.Request) -> web.Response:
        body = await request.json()
        tok = (request.headers.get("X-Halichi-Token") or "").strip()
        raw_actor = str(body.get("actor") or "").strip()
        actor_key = "viewer" if raw_actor.lower() == "viewer" else normalize_actor_key(raw_actor)
        if actor_key not in VALID_SESSION_ACTORS:
            return web.json_response(
                {"ok": False, "error": f"Tài khoản nhân sự '{raw_actor}' không hợp lệ."},
                status=400,
            )
        if tok == self.worker_token:
            return web.json_response({"ok": True, "actor": actor_key, "humanRole": "human_ceo"})
        sess = self.sessions.get(tok) or self.db.get_session(tok)
        if not sess:
            return web.json_response({"ok": False, "error": "Phiên làm việc không hợp lệ."}, status=401)
        self.sessions[tok] = sess
        sess_role = str(sess.get("humanRole") or "viewer")
        if sess_role != "local_console" and not self.role_auth.can_switch_actor(sess_role, actor_key):
            return web.json_response(
                {
                    "ok": False,
                    "error": f"Vai trò '{ROLE_LABELS.get(sess_role, sess_role)}' không có quyền chuyển sang nhân sự '{actor_key}'.",
                },
                status=403,
            )
        sess["actor"] = actor_key
        self.db.save_session(tok, actor_key, sess_role, sess.get("issuedAt") or utc_now_iso())
        return web.json_response({"ok": True, "actor": actor_key, "humanRole": sess_role})

    # --- Legacy & Upgraded REST Handlers ---
    async def handle_records(self, request: web.Request) -> web.Response:
        state = self.db.load_state_dict()
        return web.json_response(state["records"])

    async def handle_state(self, request: web.Request) -> web.Response:
        tok, actor = self._issue_or_get_session(request)
        h_role = self._resolve_request_human_role(request)
        if tok in self.sessions:
            h_role = str(self.sessions[tok].get("humanRole") or h_role)
        return web.json_response(
            self._build_enriched_state(session_token=tok, session_actor=actor, session_human_role=h_role)
        )

    async def handle_profiles(self, request: web.Request) -> web.Response:
        ai_cfg = self.db.get_kv("aiConfig", {})
        staff_models = self.agy.resolve_staff_models(ai_cfg.get("staffModels"))
        prof_dict = {}
        for item in ROSTER_META:
            fp = os.path.join(self.nhan_su_dir, item["file"])
            md = ""
            if os.path.isfile(fp):
                with open(fp, "r", encoding="utf-8") as f:
                    md = f.read()
            mem_doc = self.memory.get_doc("rieng", item["key"])
            prof_dict[item["key"]] = {
                "username": item["key"],
                "name": item["name"],
                "summary": item["summary"],
                "skills": item["skills"],
                "profileRelPath": "nhan-su/" + item["file"],
                "markdown": md,
                "assignedModel": staff_models.get(item["key"], ""),
                "privateRuleCount": len(mem_doc.get("rules") or []),
                "privateRules": (mem_doc.get("rules") or [])[-5:],
                "workingDraft": mem_doc.get("workingDraft") or {},
            }
        return web.json_response({"ok": True, "profiles": prof_dict})

    async def _run_dispatcher_subprocess(self, body: dict) -> dict:
        dispatcher = os.path.join(BACKEND_DIR, "ai_staff_dispatcher.py")
        if not os.path.isfile(dispatcher):
            raise FileNotFoundError("Chưa tìm thấy ai_staff_dispatcher.py")
        run_type = str(body.get("mode") or "person")
        cmd = [sys.executable, dispatcher]
        if run_type == "eod":
            who = str(body.get("person") or "all")
            cmd.extend(["eod", "--person", who])
        else:
            cmd.append("run")
            if run_type == "person" and body.get("person"):
                cmd.extend(["--person", str(body["person"])])
            elif run_type == "room" and body.get("room") is not None:
                cmd.extend(["--room", str(_parse_int_field(body["room"], "room", 0))])
            else:
                cmd.append("--all")
            if body.get("autoCeo"):
                cmd.append("--auto-ceo")
            if body.get("noMuse") or os.environ.get("HALICHI_DISABLE_MUSE") == "1":
                cmd.append("--no-muse")

        env = os.environ.copy()
        env["HALICHI_OFFICE_API"] = f"http://127.0.0.1:{self.port}"
        env["HALICHI_PAGES_ROOT"] = self.pages_write_root
        env["HALICHI_WORKER_TOKEN"] = self.worker_token
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            cwd=ROOT_DIR,
            env=env,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            creationflags=flags,
        )
        try:
            stdout_b, stderr_b = await asyncio.wait_for(proc.communicate(), timeout=300.0)
        except asyncio.TimeoutError as exc:
            if proc.returncode is None:
                try:
                    proc.kill()
                    await proc.wait()
                except Exception:
                    pass
            raise RuntimeError("Quá thời gian chạy ca trực AI (timeout 300s) — đã dừng tiến trình treo.") from exc
        out_s = (stdout_b or b"").decode("utf-8", errors="replace").strip()
        err_s = (stderr_b or b"").decode("utf-8", errors="replace").strip()
        if proc.returncode != 0:
            raise RuntimeError(f"Lỗi chạy AI Nhân sự: {err_s} {out_s}".strip())
        parsed = json.loads(out_s) if out_s else {"ok": True, "actions": []}
        await self.broadcast("ai_staff_ran", {"count": parsed.get("count", 0), "actions": parsed.get("actions", [])})
        return parsed

    async def _trigger_room2_relay_bg(self, no_muse: bool = False) -> None:
        try:
            await self._run_dispatcher_subprocess({"mode": "room", "room": 2, "noMuse": no_muse})
        except Exception as exc:
            self.db.log_audit("room2_relay", "auto_relay_error", str(exc)[:200])

    async def _trigger_gate2_qa_bg(self) -> None:
        if os.environ.get("HALICHI_DISABLE_AUTO_GATE_REVIEW") == "1":
            return
        if os.environ.get("HALICHI_DISABLE_MUSE") == "1" and os.environ.get("HALICHI_FORCE_AUTO_GATE_REVIEW") != "1":
            return
        try:
            await self._run_dispatcher_subprocess({"mode": "room", "room": 3, "noMuse": True})
        except Exception as exc:
            self.db.log_audit("gate2_auto_qa", "auto_qa_error", str(exc)[:200])

    async def handle_ai_staff_run(self, request: web.Request) -> web.Response:
        h_role = self._resolve_request_human_role(request)
        if h_role == "viewer":
            return web.Response(text="Khách xem không có quyền kích hoạt ca trực AI.", status=403)
        body = await request.json() if request.can_read_body else {}
        body = dict(body)
        run_type = str(body.get("mode") or "person").strip().lower()
        is_ceo = self._is_ceo_admin(request)
        if not is_ceo:
            if body.get("autoCeo") or run_type in ("all", "eod"):
                return web.Response(text="Chỉ Máy Con 1 (Tổng Chỉ Huy) mới được chạy tự trị toàn xưởng hoặc chế độ autoCeo.", status=403)
            if run_type == "room":
                rm = _parse_int_field(body.get("room"), "room", -1)
                if h_role == "human_producer" and rm not in (1, 2):
                    return web.Response(text="Máy Con 2 (Sản xuất) chỉ được chạy AI Phòng 1 và Phòng 2.", status=403)
                if h_role == "human_qa" and rm not in (3, 4, 5):
                    return web.Response(text="Máy Con 3 (Kiểm duyệt) chỉ được chạy AI Phòng 3, 4, 5.", status=403)
            elif run_type == "person":
                pk = normalize_actor_key(str(body.get("person") or ""))
                if not self.role_auth.can_switch_actor(h_role, pk) or pk in ("owner", "viewer"):
                    return web.Response(text=f"Vai trò hiện tại không có quyền chạy nhân sự '{pk}'.", status=403)
            if h_role == "human_qa":
                body["noMuse"] = True
        try:
            res = await self._run_dispatcher_subprocess(body)
            return web.json_response(res)
        except Exception as exc:
            asyncio.create_task(
                self.healer.report_incident(
                    source_staff=str(body.get("person") or "linh"),
                    summary=f"Ca trực nhân sự AI gặp lỗi khi thực thi ({run_type}).",
                    raw_error=str(exc),
                    context={"kind": "dispatcher", "room": str(body.get("room") or "0")},
                )
            )
            return web.Response(text=str(exc), status=500)

    async def _incident_escalation_loop(self) -> None:
        while True:
            try:
                await asyncio.sleep(60.0)
                await self.healer.check_telegram_escalations()
            except asyncio.CancelledError:
                break
            except Exception:
                await asyncio.sleep(30.0)

    async def launch_radar_scan_background(self, *, market: str, mode: str, linked_incident_id: str = "") -> str:
        log_dir = os.path.join(ROOT_DIR, "output", "radar_scans")
        os.makedirs(log_dir, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = os.path.join(log_dir, f"live_{market}_{ts}.log")
        bridge_py = os.path.join(BACKEND_DIR, "muse_meta_scout_bridge.py")
        cmd = [
            sys.executable,
            bridge_py,
            "run-muse",
            "--market",
            market,
            "--mode",
            mode,
            "--auto-push",
            "--run-staff",
        ]
        creation_flags = 0x00000008 | 0x00000200 if sys.platform == "win32" else 0
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        out_fh = open(log_file, "w", encoding="utf-8")
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            cwd=ROOT_DIR,
            env=env,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            creationflags=creation_flags,
        )
        asyncio.create_task(
            self._watch_radar_scan_process(
                proc=proc,
                out_fh=out_fh,
                log_file=log_file,
                market=market,
                mode=mode,
                linked_incident_id=linked_incident_id,
            )
        )
        staff_key = "van" if market == "us" else "minh"
        staff_name = "Vân Xu hướng Ngoại" if market == "us" else "Minh Xu hướng Việt"
        self._radar_live_status = {
            "running": True,
            "market": market,
            "mode": mode,
            "staff": staff_name,
            "staffKey": staff_key,
            "pct": 5,
            "step": f"{staff_name} đang khởi động Chrome Trạm Muse trên Máy Chủ...",
            "startedAt": utc_now_iso(),
            "finishedAt": "",
            "ok": None,
            "lines": [f"[Bắt đầu] Kích hoạt quét Radar ({market.upper()} · {mode}) cho {staff_name}..."],
        }
        await self.broadcast("radar_progress", dict(self._radar_live_status))
        try:
            st_chat = self.db.load_state_dict()
            msg_start = {
                "id": "m-" + uuid.uuid4().hex[:8],
                "channel": "1",
                "by": staff_name,
                "staffKey": staff_key,
                "text": f"📡 Em đã nhận lệnh quét Radar ({market.upper()}). Đang mở Chrome Trạm Muse trên Máy Chủ và cập nhật tiến độ trực tiếp cho Sếp...",
                "t": utc_now_iso(),
                "aiGenerated": True,
            }
            bucket = list((st_chat.get("roomChats") or {}).get("1") or [])
            bucket.append(msg_start)
            st_chat.setdefault("roomChats", {})["1"] = bucket[-80:]
            self.db.save_state_dict(st_chat)
            await self.broadcast("room_chat", {"room": "1", **msg_start})
        except Exception:
            pass
        return log_file

    async def _watch_radar_scan_process(
        self,
        *,
        proc: asyncio.subprocess.Process,
        out_fh,
        log_file: str,
        market: str,
        mode: str,
        linked_incident_id: str = "",
    ) -> None:
        try:
            import re as _re
            last_push = 0.0
            if proc.stdout is not None:
                while True:
                    raw_line = await proc.stdout.readline()
                    if not raw_line:
                        break
                    line_txt = raw_line.decode("utf-8", errors="replace").rstrip("\r\n")
                    try:
                        out_fh.write(line_txt + "\n")
                        out_fh.flush()
                    except Exception:
                        pass
                    clean_l = line_txt.strip()
                    if clean_l:
                        lines_buf = list(self._radar_live_status.get("lines") or [])
                        lines_buf.append(clean_l[:260])
                        self._radar_live_status["lines"] = lines_buf[-25:]
                        m_pct = _re.search(r"\((\d{1,3})%\)", clean_l)
                        if m_pct:
                            self._radar_live_status["pct"] = min(98, max(5, int(m_pct.group(1))))
                        if not clean_l.startswith(("Traceback", "File ", "  ")):
                            self._radar_live_status["step"] = clean_l[:180]
                        now_m = asyncio.get_running_loop().time()
                        if now_m - last_push >= 1.0 or m_pct:
                            last_push = now_m
                            await self.broadcast("radar_progress", dict(self._radar_live_status))
            rc = await proc.wait()
        finally:
            try:
                out_fh.close()
            except Exception:
                pass
        staff_key = "van" if market == "us" else "minh"
        self._radar_live_status["running"] = False
        self._radar_live_status["finishedAt"] = utc_now_iso()
        self._radar_live_status["ok"] = rc == 0
        if rc == 0:
            self._radar_live_status["pct"] = 100
            self._radar_live_status["step"] = "Hoàn tất quét Radar và đẩy dữ liệu về Phòng 1!"
        else:
            self._radar_live_status["step"] = f"Lượt quét dừng lỗi (mã {rc}) — đã chuyển Khang Kỹ Thuật xử lý."
        await self.broadcast("radar_progress", dict(self._radar_live_status))
        log_excerpt = ""
        try:
            if os.path.isfile(log_file):
                log_excerpt = open(log_file, "r", encoding="utf-8", errors="replace").read()[-2500:]
        except Exception:
            pass

        if rc == 0:
            if linked_incident_id:
                await self.healer.mark_resolved(
                    linked_incident_id,
                    resolved_by="Khang Kỹ Thuật",
                    note=f"Lượt quét Radar ({market.upper()}) đã chạy thành công và bàn giao dữ liệu về Phòng 1.",
                )
            await self.broadcast("state_updated", {"event": "radar_completed", "market": market})
            return

        # Scan failed -> Trigger 3-Tier Self-Healing Ladder (Minh/Vân calls Khang Kỹ Thuật!)
        reply_excerpt = ""
        try:
            log_dir = os.path.join(ROOT_DIR, "output", "radar_scans")
            mds = sorted(
                [os.path.join(log_dir, fn) for fn in os.listdir(log_dir) if fn.startswith("muse_") and fn.endswith(".md")],
                key=lambda p: os.path.getmtime(p),
                reverse=True,
            )
            if mds:
                reply_excerpt = open(mds[0], "r", encoding="utf-8", errors="replace").read()[-2000:]
        except Exception:
            pass
        await self.healer.report_incident(
            source_staff=staff_key,
            summary=f"Lượt quét Radar ({market.upper()} · {mode}) bị dừng lỗi giữa chừng (mã {rc}).",
            raw_error=log_excerpt[-800:] or f"exit_code={rc}",
            context={
                "kind": "radar",
                "market": market,
                "mode": mode,
                "room": "1",
                "logFile": os.path.basename(log_file),
                "logExcerpt": log_excerpt,
                "replyExcerpt": reply_excerpt,
            },
            existing_incident_id=linked_incident_id,
        )

    async def handle_review_to_chat(self, request: web.Request) -> web.Response:
        h_role = self._resolve_request_human_role(request)
        if h_role == "viewer":
            return web.Response(text="Khách xem không có quyền gọi nhân sự AI nhận xét.", status=403)
        body = await request.json() if request.can_read_body else {}
        rec_id = str(body.get("id") or "").strip()
        force = bool(body.get("force", False))
        if not rec_id:
            return web.json_response({"ok": False, "error": "Thiếu mã hồ sơ (id)."}, status=400)
        res = await publish_station_review_to_chat(self, rec_id, force=force)
        return web.json_response(res, status=200 if res.get("ok") else 400)

    async def handle_incidents_get(self, request: web.Request) -> web.Response:
        return web.json_response({"ok": True, "incidents": self.healer.list_incidents()})

    async def handle_incidents_report(self, request: web.Request) -> web.Response:
        h_role = self._resolve_request_human_role(request)
        if h_role == "viewer":
            return web.Response(text="Khách xem không có quyền báo sự cố.", status=403)
        body = await request.json() if request.can_read_body else {}
        inc = await self.healer.report_incident(
            source_staff=str(body.get("sourceStaff") or "minh"),
            summary=str(body.get("summary") or "Phát sinh sự cố cần kiểm tra"),
            raw_error=str(body.get("rawError") or ""),
            context=body.get("context") if isinstance(body.get("context"), dict) else {},
        )
        return web.json_response({"ok": True, "incident": inc})

    async def handle_incidents_action(self, request: web.Request) -> web.Response:
        h_role = self._resolve_request_human_role(request)
        if h_role == "viewer":
            return web.Response(text="Khách xem không có quyền xác nhận sự cố.", status=403)
        body = await request.json() if request.can_read_body else {}
        inc_id = str(body.get("incidentId") or "").strip()
        act_id = str(body.get("actionId") or "").strip()
        note = str(body.get("note") or "").strip()
        seat_names = {
            "local_console": "Chủ tịch (Máy Chủ)",
            "human_ceo": "Linh CEO",
            "human_cto": "Vũ CTO",
            "human_producer": "GĐSX Tuân",
            "human_qa": "Kiểm duyệt QA",
        }
        ok, msg, inc = await self.healer.handle_human_action(
            incident_id=inc_id,
            action_id=act_id,
            human_role=h_role,
            human_label=seat_names.get(h_role, "Điều hành viên"),
            note=note,
        )
        return web.json_response({"ok": ok, "message": msg, "incident": inc}, status=200 if ok else 400)

    async def handle_radar_status(self, request: web.Request) -> web.Response:
        try:
            import muse_meta_scout_bridge as radar_br
            st = radar_br.inspect_radar_status()
            st["liveScan"] = dict(self._radar_live_status)
            return web.json_response(st)
        except Exception as exc:
            return web.Response(text=f"Lỗi kiểm tra Radar Muse: {exc}", status=500)

    async def handle_radar_watchlist_get(self, request: web.Request) -> web.Response:
        try:
            import muse_meta_scout_bridge as radar_br
            return web.json_response({"ok": True, "watchlist": radar_br.load_watchlist(), "status": radar_br.inspect_radar_status()})
        except Exception as exc:
            return web.json_response({"ok": False, "error": f"Lỗi đọc danh sách theo dõi: {exc}"}, status=500)

    async def handle_radar_logs_get(self, request: web.Request) -> web.Response:
        try:
            log_dir = os.path.join(ROOT_DIR, "output", "radar_scans")
            if not os.path.isdir(log_dir):
                return web.json_response({"ok": True, "logs": [], "latestText": "", "latestFile": ""})
            files = sorted(
                [
                    os.path.join(log_dir, fn)
                    for fn in os.listdir(log_dir)
                    if fn.endswith((".log", ".md")) and os.path.isfile(os.path.join(log_dir, fn))
                ],
                key=lambda p: os.path.getmtime(p),
                reverse=True,
            )
            latest_file = files[0] if files else ""
            latest_text = ""
            if latest_file:
                with open(latest_file, "r", encoding="utf-8", errors="replace") as fh:
                    latest_text = fh.read()[-8000:]
            md_files = [p for p in files if p.endswith(".md")]
            latest_md = md_files[0] if md_files else ""
            latest_md_text = ""
            if latest_md:
                with open(latest_md, "r", encoding="utf-8", errors="replace") as fh:
                    latest_md_text = fh.read()[-8000:]
            return web.json_response({
                "ok": True,
                "latestFile": os.path.basename(latest_file) if latest_file else "",
                "latestMtime": datetime.fromtimestamp(os.path.getmtime(latest_file)).strftime("%Y-%m-%d %H:%M:%S") if latest_file else "",
                "latestText": latest_text,
                "latestReplyFile": os.path.basename(latest_md) if latest_md else "",
                "latestReplyText": latest_md_text,
                "liveScan": dict(self._radar_live_status),
                "files": [os.path.basename(p) for p in files[:10]],
            })
        except Exception as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=500)

    async def handle_radar_watchlist_post(self, request: web.Request) -> web.Response:
        h_role = self._resolve_request_human_role(request)
        if h_role in ("viewer", "human_qa"):
            return web.Response(text="Chỉ Máy Con 2 (Sản xuất) hoặc Tổng Chỉ Huy mới được chỉnh sửa danh sách Radar.", status=403)
        body = await request.json() if request.can_read_body else {}
        try:
            import muse_meta_scout_bridge as radar_br
            res = radar_br.mutate_watchlist(
                market=str(body.get("market") or "vn"),
                kind=str(body.get("kind") or "pages"),
                action=str(body.get("action") or "add"),
                name=str(body.get("name") or ""),
                url=str(body.get("url") or ""),
                niche=str(body.get("niche") or ""),
                index=_parse_int_field(body.get("index"), "index", -1),
            )
            return web.json_response(res)
        except Exception as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=400)

    async def handle_radar_scan(self, request: web.Request) -> web.Response:
        h_role = self._resolve_request_human_role(request)
        if h_role in ("viewer", "human_qa"):
            return web.Response(text="Chỉ Máy Con 2 (Sản xuất) hoặc Tổng Chỉ Huy mới được kích hoạt Radar săn xu hướng.", status=403)
        body = await request.json() if request.can_read_body else {}
        action = str(body.get("action") or "setup").strip().lower()
        market = "us" if str(body.get("market") or "vn").strip().lower() == "us" else "vn"
        mode = str(body.get("mode") or "both").strip().lower()
        if mode not in ("both", "pages", "groups"):
            mode = "both"
        try:
            import muse_meta_scout_bridge as radar_br

            if action == "setup":
                return web.json_response(radar_br.launch_setup_browser())

            if action == "prompt":
                return web.json_response({
                    "ok": True,
                    "market": market,
                    "mode": mode,
                    "prompt": radar_br.build_radar_prompt(market, mode),
                })

            # Pre-flight validation so UI never fails silently on background spawn
            st = radar_br.inspect_radar_status()
            if not st.get("engine_found"):
                return web.json_response({
                    "ok": False,
                    "code": "MISSING_ENGINE",
                    "error": (
                        "Máy Chủ chưa có bộ máy Trạm Muse Meta nên không thể tự mở Chrome quét ngầm. "
                        "Hãy gắn thư mục bộ máy Trạm Muse lên Máy Chủ hoặc bấm 'Copy Lệnh Quét' để dán tay vào muse.ai."
                    ),
                }, status=400)
            if not st.get("browser_exe"):
                return web.json_response({
                    "ok": False,
                    "code": "MISSING_BROWSER",
                    "error": "Máy Chủ chưa cài Google Chrome hoặc Microsoft Edge nên không thể mở Trạm Muse.",
                }, status=400)
            if not st.get("extension_installed"):
                return web.json_response({
                    "ok": False,
                    "code": "MISSING_EXTENSION",
                    "error": (
                        "Tiện ích 'Muse from Meta' chưa được cài trên Chrome riêng của Trạm 1. "
                        "Hãy bấm nút '1. Mở Chrome Trạm Muse', cài tiện ích + đăng nhập Muse & Facebook, "
                        "sau đó ĐÓNG cửa sổ Chrome đó lại rồi bấm Chạy Quét Tự Động."
                    ),
                }, status=400)
            pages_cnt = int(st.get(f"{market}_watchlist_pages") or 0)
            groups_cnt = int(st.get(f"{market}_watchlist_groups") or 0)
            mkt_label = "Mỹ (US)" if market == "us" else "Việt Nam (VN)"
            if mode == "pages" and pages_cnt == 0:
                return web.json_response({
                    "ok": False,
                    "code": "EMPTY_WATCHLIST",
                    "error": f"Danh sách Page Reels đối thủ thị trường {mkt_label} đang trống (0 Page). Hãy thêm link Page đối thủ ở bên dưới trước khi quét.",
                }, status=400)
            if mode == "groups" and groups_cnt == 0:
                return web.json_response({
                    "ok": False,
                    "code": "EMPTY_WATCHLIST",
                    "error": f"Danh sách Hội nhóm Facebook thị trường {mkt_label} đang trống (0 Nhóm). Hãy thêm link Hội nhóm ở bên dưới trước khi quét.",
                }, status=400)
            if mode == "both" and pages_cnt == 0 and groups_cnt == 0:
                return web.json_response({
                    "ok": False,
                    "code": "EMPTY_WATCHLIST",
                    "error": f"Danh sách theo dõi thị trường {mkt_label} đang trống (0 Page, 0 Nhóm). Hãy thêm ít nhất 1 link bên dưới trước khi quét.",
                }, status=400)

            # Background live scan on Muse Meta -> watched by IncidentHealer + Khang Kỹ Thuật
            log_file = await self.launch_radar_scan_background(market=market, mode=mode)
            staff_label = "Vân Xu hướng Ngoại" if market == "us" else "Minh Xu hướng Việt"
            mode_label = (
                "Page Reels đối thủ"
                if mode == "pages"
                else ("Hội Nhóm Facebook" if mode == "groups" else "Cả Page Reels + Hội Nhóm")
            )
            return web.json_response({
                "ok": True,
                "started": True,
                "market": market,
                "mode": mode,
                "staff": staff_label,
                "logFile": str(log_file),
                "message": (
                    f"Đã kích hoạt Trạm Muse Meta quét Radar Kép ({mode_label}) cho {staff_label}! "
                    "Cửa sổ Chrome sẽ tự mở — nếu chưa đăng nhập Muse/FB thì hãy đăng nhập ngay trên cửa sổ đó."
                ),
            })
        except Exception as exc:
            return web.Response(text=f"Lỗi chạy Radar Muse: {exc}", status=500)

    async def handle_film_queue(self, request: web.Request) -> web.Response:
        state = self.db.load_state_dict()
        items = [
            {
                "id": r.get("id"),
                "title": r.get("title"),
                "market": r.get("market"),
                "page": r.get("page"),
                "producer": r.get("producer"),
                "filmDuration": r.get("filmDuration") or "full_20",
                "scriptMode": r.get("scriptMode") or "antigravity_ai",
                "notes": r.get("notes"),
                "feedback": r.get("feedback"),
                "returned": bool(r.get("returned")),
                "source": r.get("source"),
                "autoJobStatus": r.get("autoJobStatus"),
                "autoJobPct": r.get("autoJobPct"),
                "autoJobMsg": r.get("autoJobMsg"),
            }
            for r in state["records"]
            if r.get("kind") == "key" and int(r.get("stage", -1)) == 2
        ]
        return web.json_response({"ok": True, "count": len(items), "items": items})

    async def handle_director_plan(self, request: web.Request) -> web.Response:
        """Recalls 3-tier memory (including QA return lessons) and invokes agy.exe for a Stage-2 producer."""
        body = await request.json()
        rec_id = str(body.get("id") or "")
        state = self.db.load_state_dict()
        target = next((r for r in state["records"] if r.get("id") == rec_id), None)
        if not target:
            return web.json_response({"ok": False, "error": f"Không tìm thấy hồ sơ {rec_id}"}, status=404)

        import muse_film_worker

        producer_raw = str(target.get("producer") or "Hành").strip()
        sk = normalize_actor_key(producer_raw)
        if sk not in STAFF_KEYS:
            return web.json_response(
                {"ok": False, "error": f"Nhân sự sản xuất '{producer_raw}' không thuộc danh sách 9 nhân sự AI."},
                status=400,
            )
        page = str(target.get("pageSlug") or target.get("page") or "")
        mkt = str(target.get("market") or "Việt Nam")
        topic_q = f"{target.get('title') or ''} {target.get('feedback') or ''}".strip()
        mem_bundle = self.memory.build_agent_memory_prompt(sk, page, mkt, topic_q, top_private=6)
        prof_fp = os.path.join(self.nhan_su_dir, next(x["file"] for x in ROSTER_META if x["key"] == sk))
        prof_md = open(prof_fp, "r", encoding="utf-8").read() if os.path.isfile(prof_fp) else ""

        base_plan = muse_film_worker.build_fallback_plan_from_record(target)
        plan, ai_res = await self.agy.author_director_plan(
            record=target,
            base_plan=base_plan,
            staff_key=sk,
            staff_profile_md=prof_md,
            memory_bundle=mem_bundle,
            ai_config=state.get("aiConfig"),
            timeout_sec=35,
        )
        return web.json_response(
            {
                "ok": True,
                "id": rec_id,
                "staff": sk,
                "filmPlan": plan,
                "engine": ai_res.get("engine"),
                "model": ai_res.get("model"),
                "requestedModel": ai_res.get("requestedModel"),
                "reason": ai_res.get("reason"),
                "memoryUsed": ai_res.get("memoryUsed"),
            }
        )

    async def handle_film_plan(self, request: web.Request) -> web.Response:
        body = await request.json()
        now_iso = utc_now_iso()
        rec_id = str(body.get("id") or "")
        plan_obj = body.get("filmPlan") or {}
        no_muse = bool(body.get("noMuse"))
        session_actor = self._resolve_request_actor(request) or "viewer"
        if session_actor not in ("owner", "linh", "hanh", "khoi", "vu", "nhi", "tuan", "chi"):
            return web.Response(text="Chỉ nhân sự Phòng Sản xuất, CEO Linh hoặc Worker mới được nộp filmPlan.", status=403)
        state = self.db.load_state_dict()
        target = next((r for r in state["records"] if r.get("id") == rec_id), None)
        if not target:
            return web.Response(text=f"Không tìm thấy hồ sơ {rec_id}", status=404)
        if int(target.get("stage", -1)) != 2:
            return web.Response(
                text=f"Chỉ hồ sơ đang ở Phòng Sản xuất (Stage 2) mới nhận filmPlan (hiện tại Stage {target.get('stage')}).",
                status=409,
            )

        target["filmPlan"] = plan_obj
        if plan_obj.get("caption"):
            target["caption"] = str(plan_obj["caption"])
        if plan_obj.get("scenes"):
            target["script"] = "\n".join(
                f"Cảnh {int(s['idx'])} ({s['speaker']}): {s['dialogue']}" for s in plan_obj["scenes"]
            )
        if body.get("producer"):
            target["producer"] = str(body["producer"]).strip()
        target["returned"] = False
        target["reworkedAt"] = now_iso
        req_substep = body.get("substep")
        mem_ctx = plan_obj.get("memoryContext") or {}
        eng_tag = f"{mem_ctx.get('engine')} ({mem_ctx.get('model') or 'nội bộ'})" if mem_ctx.get("engine") else "Antigravity AI"
        if no_muse:
            target["substep"] = int(req_substep) if req_substep is not None else 1
            target["autoJobStatus"] = "script_ready"
            target["autoJobPct"] = 25
            target["autoJobMsg"] = f"📝 Đã lên kịch bản phân cảnh bằng {eng_tag} kèm Bộ nhớ 3 Tầng (chờ lệnh quay Muse)"
        else:
            target["substep"] = int(req_substep) if req_substep is not None else 3
            target["autoJobStatus"] = "running"
            target["autoJobPct"] = 8
            target["autoJobMsg"] = f"🎬 Đã nhận kịch bản từ {eng_tag} — đang bật Xưởng Phim Muse quay tự động..."
        hist = list(target.get("history") or [])
        hist.append({"t": now_iso, "msg": f"Hoàn tất kịch bản phân cảnh ({eng_tag}) & nạp Bộ nhớ 3 Tầng"})
        target["history"] = hist
        target["rev"] = int(target.get("rev") or 1) + 1

        producer_key = normalize_actor_key(str(target.get("producer") or "hanh"))
        if producer_key in STAFF_KEYS:
            self.memory.update_working_draft(
                producer_key,
                rec_id,
                "script_ready" if no_muse else "shooting_muse",
                "Đã soạn kịch bản kèm ký ức 3 tầng" if no_muse else "Đang sản xuất trên các tài khoản Muse sẵn sàng",
            )

        self.db.save_state_dict(state)
        if not no_muse:
            self._spawn_muse_worker(rec_id, False)
        await self.broadcast("state_updated", {"id": rec_id, "event": "film_plan"})
        return web.json_response({"ok": True, "id": rec_id, "status": target["autoJobStatus"]})

    async def handle_film_trigger(self, request: web.Request) -> web.Response:
        h_role = self._resolve_request_human_role(request)
        if h_role in ("viewer", "human_qa"):
            return web.Response(text="Chỉ Máy Con 2 (Sản xuất) hoặc Tổng Chỉ Huy được kích hoạt Xưởng Phim.", status=403)
        body = await request.json()
        now_iso = utc_now_iso()
        rec_id = str(body.get("id") or "")
        mode = str(body.get("mode") or "fallback")
        state = self.db.load_state_dict()
        target = next((r for r in state["records"] if r.get("id") == rec_id), None)
        if not target:
            return web.Response(text=f"Không tìm thấy hồ sơ {rec_id}", status=404)
        if target.get("page"):
            ensured = self._ensure_film_page_structure(str(target["page"]), str(target.get("market") or "Việt Nam"))
            if ensured:
                target["pageSlug"] = ensured
        target["autoJobStatus"] = "running"
        target["autoJobPct"] = 6
        target["autoJobMsg"] = "🚀 Đang khởi động Xưởng Sản Xuất Phim Việt (5 nick Muse)..."
        hist = list(target.get("history") or [])
        hist.append({"t": now_iso, "msg": f"Kích hoạt chạy Xưởng Phim tự động ({mode})"})
        target["history"] = hist
        self.db.save_state_dict(state)
        self._spawn_muse_worker(rec_id, mode == "fallback")
        await self.broadcast("state_updated", {"id": rec_id, "event": "film_trigger"})
        return web.json_response({"ok": True, "id": rec_id})

    async def handle_film_progress(self, request: web.Request) -> web.Response:
        body = await request.json()
        rec_id = str(body.get("id") or "")
        state = self.db.load_state_dict()
        target = next((r for r in state["records"] if r.get("id") == rec_id), None)
        if target:
            if body.get("substep") is not None:
                target["substep"] = int(body["substep"])
            if body.get("pct") is not None:
                target["autoJobPct"] = int(body["pct"])
            if body.get("msg"):
                target["autoJobMsg"] = str(body["msg"])
            if body.get("status"):
                target["autoJobStatus"] = str(body["status"])
            self.db.save_state_dict(state)
            producer_key = normalize_actor_key(str(target.get("producer") or "hanh"))
            if producer_key in STAFF_KEYS:
                self.memory.update_working_draft(
                    producer_key, rec_id, str(body.get("status") or "running"), str(body.get("msg") or "")
                )
            await self.broadcast("film_progress", {"id": rec_id, "pct": target.get("autoJobPct"), "msg": target.get("autoJobMsg")})
        return web.json_response({"ok": True})

    async def handle_film_complete(self, request: web.Request) -> web.Response:
        body = await request.json()
        now_iso = utc_now_iso()
        vn_date = datetime.now(VN_TZ).strftime("%Y-%m-%d")
        rec_id = str(body.get("id") or "")
        session_actor = self._resolve_request_actor(request) or "viewer"
        if session_actor not in ("owner", "linh", "hanh", "khoi", "vu", "nhi", "tuan", "chi"):
            return web.Response(text="Chỉ Worker Xưởng Phim hoặc nhân sự Phòng Sản xuất mới được bàn giao thành phẩm.", status=403)
        state = self.db.load_state_dict()
        recs = state["records"]
        target_idx = next((i for i, r in enumerate(recs) if r.get("id") == rec_id), -1)
        if target_idx < 0:
            return web.Response(text=f"Không tìm thấy hồ sơ {rec_id}", status=404)
        target = recs[target_idx]
        if int(target.get("stage", -1)) != 2:
            return web.Response(
                text=f"Hồ sơ [{rec_id}] không còn ở Stage 2 (hiện tại Stage {target.get('stage')}), bỏ qua bàn giao muộn.",
                status=409,
            )

        p_slug = str(body.get("pageSlug") or "")
        if p_slug and is_excluded_news_page(p_slug):
            return web.Response(text="Page tin tức nằm ngoài phạm vi luồng Phim AI.", status=400)
        target["pageSlug"] = p_slug
        target["itemFolder"] = str(body.get("itemFolder") or "")
        target["folderState"] = "cho-duyet"
        target["draft"] = str(body.get("draft") or "")
        target["subs"] = str(body.get("subs") or "")
        target["thumb"] = str(body.get("thumb") or "")
        target["muse"] = str(body.get("muse") or "")
        if body.get("script"):
            target["script"] = str(body["script"])
        if body.get("caption"):
            target["caption"] = str(body["caption"])
        if body.get("rights"):
            target["rights"] = str(body["rights"])
        target["format"] = "Video"
        target["autoJobStatus"] = "done"
        target["autoJobPct"] = 100
        target["autoJobMsg"] = f"✅ Đã xuất bộ 4 file sạch vào 01-pages/{p_slug}/03-noi-dung/cho-duyet/ & chuyển thẳng sang Phòng Kiểm duyệt!"

        vers = list(target.get("versions") or [])
        vers.append(
            {
                "t": now_iso,
                "producer": target.get("producer"),
                "muse": target.get("muse"),
                "draft": target.get("draft"),
                "subs": target.get("subs"),
                "thumb": target.get("thumb"),
                "caption": target.get("caption"),
                "rights": target.get("rights"),
            }
        )
        target["versions"] = vers
        # Advance Stage 2 -> 3 through the formally verified state machine (F3)
        target, _ = compute_stage_transition(target, "forward", date_tag=vn_date)

        hist = list(target.get("history") or [])
        hist.append(
            {
                "t": now_iso,
                "msg": f"🎬 Xưởng Phim hoàn tất bản dựng v{len(vers)} ({body.get('durationSec')}s) → Lưu vào 01-pages/{p_slug}/03-noi-dung/cho-duyet/ & tự đẩy sang Kiểm duyệt",
            }
        )
        target["history"] = hist
        recs[target_idx] = target

        notifs = list(state.get("notifications") or [])
        notifs.insert(
            0,
            {
                "id": "nt-" + uuid.uuid4().hex[:7],
                "text": f"🎬 Phim [{target['id']}] {target.get('title')} đã quay & dựng xong tự động — chờ Phòng Kiểm duyệt xem duyệt!",
                "room": 3,
                "read": False,
                "t": now_iso,
            },
        )
        state["notifications"] = notifs[:30]

        producer_key = normalize_actor_key(str(target.get("producer") or "hanh"))
        if producer_key in STAFF_KEYS:
            self.memory.update_working_draft(producer_key, None, "idle", f"Đã bàn giao {rec_id} sang Kiểm duyệt")

        self.db.save_state_dict(state)
        await self.broadcast("state_updated", {"id": rec_id, "stage": 3, "event": "film_complete"})
        await self.broadcast(
            "staff_handoff",
            {
                "fromKey": "chi",
                "toKey": "an",
                "fromSeatId": STAFF_SEAT_ID["chi"],
                "toSeatId": STAFF_SEAT_ID["an"],
                "fromRoom": 2,
                "toRoom": 3,
                "fromName": STAFF_LABELS["chi"],
                "toName": STAFF_LABELS["an"],
                "recordId": rec_id,
                "label": f"Bản Master [{rec_id}] → QA",
                "text": f"@An Kiểm duyệt Kỹ thuật: Đã xuất đủ 4 file sạch [{rec_id}], mời Phòng 3 kiểm định!",
            },
        )
        asyncio.create_task(self.telegram.notify_record_gate(target, "stage_3"))
        asyncio.create_task(publish_station_review_to_chat(self, rec_id))
        asyncio.create_task(self._trigger_gate2_qa_bg())
        return web.json_response({"ok": True, "id": rec_id, "stage": 3})

    async def handle_roles(self, request: web.Request) -> web.Response:
        if not self._is_ceo_admin(request):
            return web.Response(text="Chỉ Tổng Chỉ Huy được chỉnh sửa phân công vai trò.", status=403)
        body = await request.json()
        state = self.db.load_state_dict()
        state["roles"]["reviewer"] = str(body.get("reviewer") or "Linh Cute")
        self.db.save_state_dict(state)
        await self.broadcast("state_updated", {"event": "roles"})
        return web.json_response({"ok": True, "roles": state["roles"]})

    async def handle_staff(self, request: web.Request) -> web.Response:
        h_role = self._resolve_request_human_role(request)
        if h_role == "viewer":
            return web.Response(text="Khách xem không được thay đổi sơ đồ nhân sự.", status=403)
        body = await request.json()
        sub = str(body.get("action") or "")
        if sub in ("add", "remove", "update") and not self._is_ceo_admin(request):
            return web.Response(text="Chỉ Tổng Chỉ Huy được thêm/xóa/đổi tên ghế nhân sự.", status=403)
        room_idx = _parse_int_field(body.get("room"), "room", 0)
        state = self.db.load_state_dict()
        staff_list = state["staff"]

        if sub == "mode":
            pid = str(body.get("personId") or "")
            new_mode = str(body.get("mode") or "auto")
            for rm in staff_list:
                for p in rm:
                    if p.get("id") == pid:
                        p["mode"] = new_mode
        elif sub == "add" and 0 <= room_idx < 6:
            nm = str(body.get("name") or "").strip()
            if nm:
                colors = ["#e5c58e", "#cca2fa", "#83cabc", "#7dd3fc", "#f5a9cb", "#86efac", "#fcd34d"]
                staff_list[room_idx].append(
                    {
                        "id": "s-" + uuid.uuid4().hex[:8],
                        "name": nm,
                        "role": str(body.get("role") or "Thành viên").strip(),
                        "gender": "m" if body.get("gender") == "m" else "f",
                        "color": random.choice(colors),
                        "mode": "auto",
                    }
                )
        elif sub == "remove" and 0 <= room_idx < 6:
            pid = str(body.get("personId") or "")
            staff_list[room_idx] = [p for p in staff_list[room_idx] if p.get("id") != pid]
        elif sub == "update" and 0 <= room_idx < 6:
            pid = str(body.get("personId") or "")
            for p in staff_list[room_idx]:
                if p.get("id") == pid:
                    if body.get("name"):
                        p["name"] = str(body["name"]).strip()
                    if body.get("role") is not None:
                        p["role"] = str(body["role"]).strip()
                    if body.get("gender"):
                        p["gender"] = str(body["gender"])

        self.db.save_state_dict(state)
        await self.broadcast("staff_pulse", {"staff": staff_list})
        return web.json_response({"ok": True, "staff": staff_list})

    async def handle_write(self, request: web.Request) -> web.Response:
        body = await request.json()
        now_iso = utc_now_iso()
        vn_date = datetime.now(VN_TZ).strftime("%Y-%m-%d")
        rec_id = str(body.get("id") or "")
        action = str(body.get("action") or "")
        data = body.get("data") if isinstance(body.get("data"), dict) else {}
        session_actor = self._resolve_request_actor(request) or "viewer"
        sess_role = self._resolve_request_human_role(request)
        state = self.db.load_state_dict()
        recs = state["records"]

        if action == "delete" and rec_id:
            if not self._is_ceo_admin(request):
                return web.Response(text="Chỉ Chủ dự án hoặc CEO Linh mới có quyền xóa hồ sơ.", status=403)
            state["records"] = [r for r in recs if r.get("id") != rec_id]
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"deleted": rec_id})
            return web.json_response({"ok": True, "deleted": rec_id})

        if action == "seed_room":
            if sess_role in ("human_producer", "human_qa", "viewer"):
                ok_seed, err_seed = self.role_auth.check_gate_permission(sess_role, 0, "seed_room", "key")
                if not ok_seed:
                    return web.Response(text=err_seed, status=403)
            target_room = max(0, min(5, _parse_int_field(data.get("room"), "room", 0)))
            seed_id = f"THU-P{target_room}-{uuid.uuid4().hex[:4].upper()}"
            vn_now = datetime.now(VN_TZ)
            stage_by_room = [1, 0, 2, 3, 4, 5]
            st = stage_by_room[target_room]
            titles_by_room = [
                "Việt | Phim ngắn | Bố mẹ quê mang giỏ quà lên biệt thự hào môn | Tập 01",
                "Ngoại | Drama | Người gác cổng ẩn danh là Chủ tịch tập đoàn | Tập 01",
                "Việt | Phim ngắn | Nàng dâu khinh chồng nghèo và cú lật hợp đồng | Tập 01",
                "Việt | Phim ngắn | Đừng bao giờ coi thường đôi tay người thợ mộc | Tập 01",
                "Ngoại | Drama | Cuộc hội ngộ sau 10 năm trước cổng tòa cao ốc | Tập 01",
                "Việt | Phim ngắn | Bữa cơm tất niên và bí mật chiếc hộp gỗ cũ | Tập 01",
            ]
            mkt = "Nước ngoài" if target_room in (1, 4) else "Việt Nam"
            res_who = "Minh Xu hướng Việt" if mkt == "Việt Nam" else "Vân Xu hướng Ngoại"
            def_page = "VN Phim Gia Đình" if mkt == "Việt Nam" else "US Family Drama Shorts"
            seed_slug = self._ensure_film_page_structure(def_page, mkt)
            seed_rec = {
                "id": seed_id,
                "sample": True,
                "kind": "key",
                "rev": 1,
                "stage": st,
                "substep": 0,
                "title": titles_by_room[target_room],
                "market": mkt,
                "page": def_page,
                "pageSlug": seed_slug,
                "filmDuration": "full_20",
                "scriptMode": "antigravity_ai",
                "researcher": res_who,
                "producer": "Khôi Biên kịch Mỹ" if mkt == "Nước ngoài" else "Hạnh Biên kịch Việt",
                "source": "https://facebook.com",
                "observed": vn_now.strftime("%Y-%m-%d"),
                "notes": "Hồ sơ mẫu tạo nhanh để kiểm tra luồng phòng ban.",
                "script": "",
                "draft": "",
                "subs": "",
                "caption": "",
                "rights": "",
                "format": "Video",
                "link": "https://facebook.com" if st >= 5 else "",
                "actual": (vn_now - timedelta(hours=26)).strftime("%Y-%m-%dT%H:%M") if st >= 5 else "",
                "versions": [],
                "history": [{"t": now_iso, "msg": "Khởi tạo hồ sơ chạy thử tại phòng"}],
            }
            recs.insert(0, seed_rec)
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"id": seed_id, "event": "seed_room"})
            return web.json_response({"id": seed_id, "ok": True})

        if not rec_id:
            kind = "issue" if body.get("kind") == "issue" else "key"
            if sess_role in ("human_producer", "human_qa", "viewer"):
                ok_cr, err_cr = self.role_auth.check_gate_permission(sess_role, 0, "create", kind)
                if not ok_cr:
                    return web.Response(text=err_cr, status=403)
            new_id = "HL-" + uuid.uuid4().hex[:8].upper()
            if kind == "issue":
                new_rec = {
                    "id": new_id,
                    "kind": "issue",
                    "rev": 1,
                    "title": str(data.get("title") or "").strip(),
                    "category": str(data.get("category") or ""),
                    "amount": _parse_optional_num(data.get("amount")),
                    "source": str(data.get("source") or ""),
                    "notes": str(data.get("notes") or ""),
                    "deadline": str(data.get("deadline") or ""),
                    "closed": False,
                    "history": [{"t": now_iso, "msg": "Tạo hồ sơ điều phối CEO"}],
                }
            else:
                mkt = str(data.get("market") or "Việt Nam")
                res_name = str(data.get("researcher") or "").strip() or (
                    "Minh Xu hướng Việt" if mkt == "Việt Nam" else "Vân Xu hướng Ngoại"
                )
                src_raw = str(data.get("source") or "").strip()
                if src_raw and is_excluded_news_page(src_raw):
                    return web.Response(
                        text="Link nguồn thuộc kênh tin tức tin-nay-nghia-la-gi nằm ngoài phạm vi sản xuất Phim AI.",
                        status=400,
                    )
                pg_name = str(data.get("page") or "").strip()
                pg_slug = ""
                if pg_name:
                    pg_slug = self._ensure_film_page_structure(pg_name, mkt) or ""
                    if not pg_slug:
                        return web.Response(
                            text=f"Page '{pg_name}' là kênh tin tức nằm ngoài phạm vi tool sản xuất phim. Vui lòng chọn Page phim khác.",
                            status=400,
                        )
                    if not any(p.get("slug") == pg_slug or p.get("name") == pg_name for p in state["pages"]):
                        state["pages"].insert(
                            0,
                            {
                                "id": "pg-" + uuid.uuid4().hex[:6],
                                "name": pg_name,
                                "slug": pg_slug,
                                "kind": "Page BKT",
                                "market": mkt,
                                "owner": "Thủy" if mkt == "Việt Nam" else "Lan",
                                "status": "Đang vận hành",
                                "url": "https://facebook.com",
                            },
                        )
                prod_raw = str(data.get("producer") or "Hạnh Biên kịch Việt").strip() or "Hạnh Biên kịch Việt"
                if normalize_actor_key(prod_raw) not in STAFF_KEYS:
                    return web.Response(
                        text=f"Nhân sự sản xuất '{prod_raw}' không nằm trong danh sách 14 nhân sự AI.",
                        status=400,
                    )
                new_rec = {
                    "id": new_id,
                    "kind": "key",
                    "rev": 1,
                    "stage": 0,
                    "title": str(data.get("title") or "").strip(),
                    "market": mkt,
                    "page": pg_name,
                    "pageSlug": pg_slug,
                    "filmDuration": str(data.get("filmDuration") or "full_20"),
                    "scriptMode": "antigravity_ai",
                    "researcher": res_name,
                    "producer": prod_raw,
                    "source": str(data.get("source") or ""),
                    "observed": str(data.get("observed") or ""),
                    "notes": str(data.get("notes") or ""),
                    "deadline": str(data.get("deadline") or ""),
                    "format": "Video",
                    "versions": [],
                    "history": [{"t": now_iso, "msg": f"Tạo hồ sơ key tại phòng Nghiên cứu ({res_name})"}],
                }
            recs.insert(0, new_rec)
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"id": new_id, "event": "create"})
            return web.json_response({"id": new_id, "ok": True})

        target_idx = next((i for i, r in enumerate(recs) if r.get("id") == rec_id), -1)
        if target_idx < 0:
            return web.Response(text=f"Không tìm thấy hồ sơ {rec_id}", status=404)
        target = recs[target_idx]

        # Optimistic concurrency control (F7)
        if body.get("revision") is not None:
            try:
                client_rev = int(body["revision"])
            except (TypeError, ValueError):
                return web.Response(text="Giá trị revision không hợp lệ.", status=400)
            cur_rev = int(target.get("rev") or 1)
            if client_rev != cur_rev:
                return web.Response(
                    text=f"Xung đột phiên bản trên [{rec_id}] (máy chủ đang ở rev {cur_rev}, biểu mẫu gửi rev {client_rev}). Đã tải lại dữ liệu mới nhất.",
                    status=409,
                )

        cur_stage = 0 if target.get("kind") == "issue" else int(target.get("stage") or 0)
        sess_role = self._resolve_request_human_role(request)
        if sess_role in ("human_producer", "human_qa", "viewer"):
            ok_perm, err_perm = self.role_auth.check_gate_permission(
                sess_role, cur_stage, action, str(target.get("kind") or "key")
            )
            if not ok_perm:
                return web.Response(text=err_perm, status=403)
        if state["strictAuth"] and action in ("forward", "back", "close"):
            if (target.get("kind") == "issue" or cur_stage == 1) and session_actor not in ("owner", "linh"):
                return web.Response(text="Chỉ Chủ dự án hoặc CEO Linh mới có quyền phê duyệt cổng này.", status=403)
            if target.get("kind") == "key" and cur_stage == 3 and session_actor not in ("owner", "linh", "linhcute", "an"):
                return web.Response(text="Chỉ Linh Cute, CEO Linh hoặc Chủ dự án mới có quyền duyệt Kiểm duyệt.", status=403)

        # Sanitize client editable fields (rejects id/stage tampering, strips rev/history/kind)
        try:
            patched = apply_editable_fields(target, data)
        except ValueError as exc:
            return web.Response(text=str(exc), status=400)

        if patched.get("source") and is_excluded_news_page(str(patched["source"])):
            return web.Response(
                text="Link nguồn thuộc kênh tin tức tin-nay-nghia-la-gi nằm ngoài phạm vi sản xuất Phim AI.",
                status=400,
            )

        if patched.get("producer") and normalize_actor_key(str(patched["producer"])) not in STAFF_KEYS:
            return web.Response(
                text=f"Nhân sự sản xuất '{patched.get('producer')}' không thuộc danh sách 14 nhân sự AI.",
                status=400,
            )

        if patched.get("page"):
            ensured = self._ensure_film_page_structure(str(patched["page"]), str(patched.get("market") or "Việt Nam"))
            if not ensured:
                return web.Response(
                    text=f"Page '{patched.get('page')}' nằm ngoài phạm vi tool sản xuất phim. Hãy chọn Page phim khác.",
                    status=400,
                )
            patched["pageSlug"] = ensured
            if not any(p.get("slug") == ensured or p.get("name") == patched["page"] for p in state["pages"]):
                state["pages"].insert(
                    0,
                    {
                        "id": "pg-" + uuid.uuid4().hex[:6],
                        "name": str(patched["page"]),
                        "slug": ensured,
                        "kind": "Page BKT",
                        "market": str(patched.get("market") or "Việt Nam"),
                        "owner": "Lan" if patched.get("market") == "Nước ngoài" else "Thủy",
                        "status": "Đang vận hành",
                        "url": "https://facebook.com",
                    },
                )

        hist = list(patched.get("history") or [])
        log_msg = "Cập nhật hồ sơ"
        should_launch_worker = False
        relay_no_muse = True
        launch_allow_fallback = False
        learned_doc = None
        no_muse = bool(body.get("noMuse"))
        force_auto_render = bool(body.get("forceAutoRender", False)) and sess_role in ("human_ceo", "human_cto", "local_console")
        should_draft_script = False

        if action == "substep":
            step_label = str(data.get("stepName") or "Bước tiếp theo")
            log_msg = f"Chuyển bước trong phòng → {step_label}"
            patched["rev"] = int(patched.get("rev") or 1) + 1
        elif action == "close":
            patched["closed"] = True
            log_msg = "CEO đánh dấu đã xử lý"
            patched["rev"] = int(patched.get("rev") or 1) + 1
        elif action in ("forward", "back") and patched.get("kind") == "key":
            # Execute formally verified state machine from backend/core/rules.py (F3)
            req_feedback = str(data.get("feedback") or "") if "feedback" in data else ""
            if action == "forward" and cur_stage == 1 and not patched.get("page"):
                def_pg = "US Family Drama Shorts" if patched.get("market") == "Nước ngoài" else "VN Phim Gia Đình"
                patched["page"] = def_pg
                patched["pageSlug"] = self._ensure_film_page_structure(def_pg, str(patched.get("market") or "Việt Nam"))

            try:
                patched, lesson_event = compute_stage_transition(
                    patched,
                    action,
                    feedback=req_feedback,
                    date_tag=vn_date,
                )
            except ValueError as exc:
                return web.Response(text=str(exc), status=400)

            if action == "forward":
                if cur_stage == 0:
                    log_msg = f"{patched.get('researcher', 'Nghiên cứu')} gửi CEO chốt key"
                elif cur_stage == 1:
                    patched["substep"] = 0
                    patched["autoJobPct"] = 5
                    patched["scriptApproved"] = False
                    patched["autoJobStatus"] = "writing_script"
                    patched["autoJobMsg"] = "Biên kịch AI đang viết kịch bản lời thoại để gửi Sếp duyệt..."
                    relay_no_muse = not force_auto_render
                    should_draft_script = True
                    should_launch_worker = False
                    log_msg = f"CEO duyệt Cổng 1 → Giao Phòng 2 ({patched.get('producer')}) soạn kịch bản & rà thoại (Page: {patched.get('page')})"
                elif cur_stage == 2:
                    vers = list(patched.get("versions") or [])
                    vers.append(
                        {
                            "t": now_iso,
                            "producer": patched.get("producer"),
                            "muse": patched.get("muse"),
                            "draft": patched.get("draft"),
                            "subs": patched.get("subs"),
                            "thumb": patched.get("thumb"),
                            "caption": patched.get("caption"),
                            "rights": patched.get("rights"),
                        }
                    )
                    patched["versions"] = vers
                    log_msg = f"{patched.get('producer')} lưu phiên bản {len(vers)} và gửi Kiểm duyệt"
                elif cur_stage == 3:
                    st_info = await asyncio.to_thread(self._stage_record_at_gate2, patched, recs, sess_role)
                    if st_info.get("staged"):
                        log_msg = f"Người thật ({sess_role}) duyệt Cổng 2 → Đã chép nguyên tử sang san-sang-dang/{st_info['folderName']} (Giờ vàng {patched.get('scheduled')})"
                    else:
                        log_msg = "Kiểm duyệt đạt chuẩn → chuyển sang Phòng Page lên lịch đăng"
                    if self.role_auth._state.get("autoAdvanceStage4To5"):
                        patched, _ = compute_stage_transition(patched, "forward", feedback="[Tự động] Chuyển thẳng sang Phòng 5 sau khi xuất ngăn đăng.", date_tag=vn_date)
                elif cur_stage == 4:
                    if not patched.get("actual"):
                        patched["actual"] = datetime.now(VN_TZ).strftime("%Y-%m-%dT%H:%M")
                    folder_tok = str(patched.get("outboxStagedFolder") or patched.get("itemFolder") or "").strip()
                    if patched.get("pageSlug") and folder_tok:
                        for root_cand in (self.pages_write_root, self.pages_read_root):
                            if root_cand != self.pages_write_root and os.environ.get("HALICHI_ALLOW_EXTERNAL_WRITE") != "1":
                                continue
                            for from_sub in ("san-sang-dang", "cho-duyet"):
                                src_f = os.path.join(root_cand, patched["pageSlug"], "03-noi-dung", from_sub, folder_tok)
                                dst_p = os.path.join(root_cand, patched["pageSlug"], "03-noi-dung", "da-dang")
                                dst_f = os.path.join(dst_p, folder_tok)
                                if os.path.isdir(src_f):
                                    os.makedirs(dst_p, exist_ok=True)
                                    if os.path.isdir(dst_f):
                                        shutil.rmtree(dst_f)
                                    shutil.move(src_f, dst_f)
                                    patched["folderState"] = "da-dang"
                                    for uf in ("draft", "subs", "thumb"):
                                        if patched.get(uf):
                                            patched[uf] = (
                                                str(patched[uf])
                                                .replace("/cho-duyet/", "/da-dang/")
                                                .replace("/san-sang-dang/", "/da-dang/")
                                            )
                                    for vi in patched.get("versions") or []:
                                        for uf in ("draft", "subs", "thumb"):
                                            if isinstance(vi, dict) and vi.get(uf):
                                                vi[uf] = (
                                                    str(vi[uf])
                                                    .replace("/cho-duyet/", "/da-dang/")
                                                    .replace("/san-sang-dang/", "/da-dang/")
                                                )
                    who = "Thủy" if patched.get("market") == "Việt Nam" else "Lan"
                    log_msg = f"{who} xác nhận đã đăng bài trên {patched.get('page')} (đã tự dời thư mục sang ngăn da-dang/)"
                elif cur_stage == 5:
                    log_msg = "Thảo hoàn tất số liệu 72h và gửi báo cáo cho CEO"
            elif action == "back":
                if cur_stage == 1:
                    log_msg = f"CEO yêu cầu {patched.get('researcher')} bổ sung nghiên cứu"
                elif cur_stage == 3 and lesson_event:
                    fb_note = patched["feedback"]
                    patched["autoJobMsg"] = f"⚠ Phòng Kiểm duyệt trả sửa: {fb_note}"
                    log_msg = f"Phòng Kiểm duyệt trả bản dựng cho {patched.get('producer')} chỉnh sửa (đã ghi vào Bộ nhớ riêng)"
                    learned_doc = self.memory.append_rule(
                        lesson_event["actor"],
                        lesson_event["tier"],
                        lesson_event["target"],
                        lesson_event["lesson"],
                        event_kind="qa_return_learned",
                    )
                    notifs = list(state.get("notifications") or [])
                    notifs.insert(
                        0,
                        {
                            "id": "nt-" + uuid.uuid4().hex[:7],
                            "text": f"🧠 {patched.get('producer', 'Đạo diễn')} vừa tự ghi nhớ bài học từ QA [{rec_id}]: {fb_note[:90]}",
                            "room": 2,
                            "read": False,
                            "t": now_iso,
                        },
                    )
                    state["notifications"] = notifs[:30]
        elif action == "save":
            if cur_stage == 4:
                log_msg = "Lưu lịch đăng dự kiến"
            elif cur_stage >= 5:
                log_msg = "Thảo cập nhật số liệu theo dõi"
            patched["rev"] = int(patched.get("rev") or 1) + 1
        else:
            return web.Response(text=f"Hành động '{action}' không hợp lệ.", status=400)

        hist.append({"t": now_iso, "msg": log_msg})
        patched["history"] = hist

        # Automatic Round-1 AI Pre-Review at Human Gates (Stage 1 Concept & Stage 6 72h Series)
        if patched.get("kind") == "key":
            eff_stg = int(patched.get("stage", -1))
            if eff_stg == 1 and (action in ("forward", "save") or not patched.get("aiGateReview")):
                g1 = build_gate1_ai_review(patched, self.memory)
                patched["aiGateReview"] = g1
                if not patched.get("producer") and g1.get("suggestedProducer"):
                    patched["producer"] = g1["suggestedProducer"]
            elif eff_stg == 6 and not patched.get("decision") and (action in ("forward", "save") or not patched.get("aiGateReview")):
                patched["aiGateReview"] = build_gate3_ai_review(patched, recs)

        recs[target_idx] = patched
        self.db.save_state_dict(state)

        if should_launch_worker:
            asyncio.create_task(self._trigger_room2_relay_bg(no_muse=relay_no_muse))
        if should_draft_script:
            asyncio.create_task(self._draft_script_for_review_bg(str(patched["id"])))

        await self.broadcast("state_updated", {"id": patched["id"], "action": action, "stage": patched.get("stage")})
        if patched.get("kind") == "key":
            new_stg = int(patched.get("stage", -1))
            if action == "forward" and new_stg in (1, 3, 6):
                asyncio.create_task(self.telegram.notify_record_gate(patched, f"stage_{new_stg}"))
                asyncio.create_task(publish_station_review_to_chat(self, str(patched["id"])))
                if new_stg == 3:
                    asyncio.create_task(self._trigger_gate2_qa_bg())
            elif action == "back" and cur_stage == 3:
                asyncio.create_task(self.telegram.notify_record_gate(patched, "qa_returned"))
                asyncio.create_task(
                    self.healer.report_incident(
                        source_staff="an",
                        summary=f"Kiểm duyệt trả sửa tập [{patched.get('id')}] {patched.get('title', '')}",
                        raw_error=str(patched.get("feedback") or "Cần chỉnh sửa lại theo ghi chú QA"),
                        context={"kind": "qa_return", "recordId": str(patched.get("id") or ""), "room": "2"},
                    )
                )
        learned_payload = None
        if learned_doc:
            fb_raw = str(patched.get("feedback") or "")
            prompt_bundle = self.memory.build_agent_memory_prompt(
                staff_key=learned_doc["target"],
                page_slug_or_name=str(patched.get("page") or ""),
                market=str(patched.get("market") or "Việt Nam"),
                topic_query=fb_raw,
            )
            learned_payload = {
                "tier": learned_doc["tier"],
                "target": learned_doc["target"],
                "producerName": str(patched.get("producer") or "Hành"),
                "actor": session_actor if session_actor != "viewer" else "linhcute",
                "feedback": fb_raw,
                "rule": learned_doc["rules"][-1] if learned_doc.get("rules") else "",
                "promptBlock": prompt_bundle.get("promptBlock", ""),
            }
            await self.broadcast("memory_learned", learned_payload)
        return web.json_response(
            {
                "id": patched["id"],
                "rev": patched["rev"],
                "ok": True,
                "memoryLearned": bool(learned_doc),
                "learnedLesson": learned_payload,
            }
        )

    async def handle_decision(self, request: web.Request) -> web.Response:
        body = await request.json()
        now_iso = utc_now_iso()
        rec_id = str(body.get("id") or "")
        data = body.get("data") if isinstance(body.get("data"), dict) else {}
        session_actor = self._resolve_request_actor(request) or "viewer"
        sess_role = self._resolve_request_human_role(request)
        if sess_role in ("human_producer", "human_qa", "viewer"):
            ok_perm, err_perm = self.role_auth.check_gate_permission(sess_role, 6, "decision_72h", "key")
            if not ok_perm:
                return web.Response(text=err_perm, status=403)
        state = self.db.load_state_dict()
        if state["strictAuth"] and session_actor not in ("owner", "linh"):
            return web.Response(text="Chỉ Chủ dự án hoặc CEO Linh mới có quyền chốt vòng lặp 72h.", status=403)

        recs = state["records"]
        target = next((r for r in recs if r.get("id") == rec_id), None)
        if not target:
            return web.Response(text="Không tìm thấy hồ sơ", status=404)

        # Restrict 72h outcome lessons strictly to Stage 6 cards with no prior decision (F11)
        if int(target.get("stage", -1)) != 6:
            return web.Response(
                text="Chỉ hồ sơ đã hoàn tất đo kiểm 72h (Stage 6) mới được chốt quyết định vòng lặp.",
                status=400,
            )
        if target.get("decision"):
            return web.Response(text="Hồ sơ này đã chốt quyết định 72h trước đó.", status=400)

        if body.get("revision") is not None and _parse_int_field(body["revision"], "revision") != int(target.get("rev") or 1):
            return web.Response(text="Xung đột phiên bản hồ sơ, vui lòng tải lại trước khi chốt.", status=409)

        dec = str(data.get("decision") or "Đổi góc")
        direction = str(data.get("direction") or "")
        new_title = str(data.get("title") or "").strip()
        target["decision"] = dec
        target["direction"] = direction

        hist = list(target.get("history") or [])
        hist.append({"t": now_iso, "msg": f"CEO chốt hướng sau 72h: {dec} (đã lưu đúc kết vào Bộ nhớ Page)"})

        if dec in ("Làm tiếp", "Đổi góc") and not target.get("childId"):
            child_id = "HL-" + uuid.uuid4().hex[:8].upper()
            mkt = str(target.get("market") or "Việt Nam")
            res_person = "Minh Xu hướng Việt" if mkt == "Việt Nam" else "Vân Xu hướng Ngoại"
            def_prod = "Khôi Biên kịch Mỹ" if mkt == "Nước ngoài" else "Hạnh Biên kịch Việt"
            child_rec = {
                "id": child_id,
                "parentId": target["id"],
                "kind": "key",
                "rev": 1,
                "stage": 0,
                "title": new_title or f"{target.get('title')} | Tập tiếp",
                "market": mkt,
                "page": target.get("page") or "",
                "pageSlug": target.get("pageSlug") or "",
                "filmDuration": target.get("filmDuration") or "full_20",
                "scriptMode": target.get("scriptMode") or "antigravity_ai",
                "researcher": res_person,
                "producer": def_prod,
                "source": target.get("link") or "",
                "observed": datetime.now(VN_TZ).strftime("%Y-%m-%d"),
                "notes": f"Từ báo cáo 72h [{target['id']}] ({dec}): {direction}",
                "format": "Video",
                "versions": [],
                "history": [{"t": now_iso, "msg": f"Khởi tạo tập tiếp từ quyết định '{dec}'"}],
            }
            target["childId"] = child_id
            recs.insert(0, child_rec)

        target["history"] = hist
        target["rev"] = int(target.get("rev") or 1) + 1
        self.db.save_state_dict(state)

        learned_page = self.memory.record_72h_outcome_lesson(target, dec, direction)
        await self.broadcast("state_updated", {"id": rec_id, "event": "decision_72h", "childId": target.get("childId")})
        if learned_page:
            await self.broadcast(
                "memory_learned",
                {
                    "tier": "pages",
                    "target": learned_page["target"],
                    "rule": learned_page["rules"][-1] if learned_page.get("rules") else "",
                },
            )
        return web.json_response({"id": target["id"], "childId": target.get("childId"), "ok": True})

    async def handle_assistant(self, request: web.Request) -> web.Response:
        body = await request.json()
        rm = max(0, min(5, int(body.get("room") or 0)))
        rec_id = str(body.get("id") or "")
        use_live_agy = bool(body.get("useAgy", False))
        state = self.db.load_state_dict()
        records = state["records"]
        room_staff_keys = {0: "linh", 1: "linh", 2: "hanh", 3: "linhcute", 4: "thuy", 5: "thao"}
        sk = room_staff_keys.get(rm, "linh")

        target = next((r for r in records if r.get("id") == rec_id), None) if rec_id else None
        pg = str(target.get("pageSlug") or target.get("page") or "") if target else ""
        mkt = str(target.get("market") or "Việt Nam") if target else "Việt Nam"
        topic = str(target.get("title") or "") if target else ROOM_NAMES[rm]
        mem_bundle = self.memory.build_agent_memory_prompt(sk, pg, mkt, topic)

        if use_live_agy:
            prof_fp = os.path.join(self.nhan_su_dir, next(x["file"] for x in ROSTER_META if x["key"] == sk))
            prof_md = open(prof_fp, "r", encoding="utf-8").read() if os.path.isfile(prof_fp) else ""
            task_q = (
                f"Phân tích nhanh hồ sơ [{target.get('id')}] '{target.get('title')}' ở stage {target.get('stage')} "
                f"và đề xuất bước tiếp theo dựa trên Bộ nhớ 3 Tầng."
                if target
                else f"Tóm tắt tình hình trực chiến tại Phòng {ROOM_NAMES[rm]} và ưu tiên cần xử lý."
            )
            ai_res = await self.agy.ask_staff(sk, prof_md, mem_bundle, task_q, state.get("aiConfig"), timeout_sec=35)
            return web.json_response(
                {
                    "answer": ai_res["text"],
                    "engine": ai_res["engine"],
                    "model": ai_res["model"],
                    "reason": ai_res.get("reason"),
                }
            )

        if target:
            priv_top = (mem_bundle.get("privateRules") or ["Giữ chuẩn 4 file sạch Page BKT."])[0]
            ans = (
                f"🧠 CỐ VẤN AI ({STAFF_DISPLAY_NAMES.get(sk, sk)}) — [{target['id']}] {target.get('title')}\n"
                f"• Trạng thái: Stage {target.get('stage', 0)} | Thị trường: {mkt} | Page: {target.get('page') or 'Tự phân tuyến'}\n"
                f"• Ký ức 3 Tầng đang kích hoạt: {mem_bundle['chungCount']} luật chung · {mem_bundle['pageCount']} ghi chú Page · {mem_bundle['privateCount']} bài học riêng.\n"
                f"• Bài học ưu tiên nhắc nhở: {priv_top}"
            )
            return web.json_response({"answer": ans})

        active_keys = [r for r in records if r.get("kind") != "issue" and (int(r.get("stage", 0)) < 6 or not r.get("decision"))]
        counts = {s: sum(1 for r in active_keys if int(r.get("stage", 0)) == s) for s in range(7)}
        ans = (
            f"✨ BÁO CÁO ĐIỀU HÀNH AI — PHÒNG {ROOM_NAMES[rm].upper()}\n"
            f"• Luồng toàn văn phòng: Nghiên cứu {counts[0]} | Chờ CEO duyệt {counts[1] + counts[6]} | "
            f"Sản xuất phim {counts[2]} | Kiểm duyệt {counts[3]} | Chờ đăng Page {counts[4]} | Đo 24h/72h {counts[5]}.\n"
            f"• Bộ nhớ Sống 3 Tầng: Đã nạp {mem_bundle['chungCount']} quy tắc công ty & {mem_bundle['privateCount']} sổ tay cá nhân."
        )
        return web.json_response({"answer": ans})

    async def handle_hub(self, request: web.Request) -> web.Response:
        body = await request.json()
        now_iso = utc_now_iso()
        act = str(body.get("action") or "")
        state = self.db.load_state_dict()

        session_actor = self._resolve_request_actor(request) or "viewer"
        sess_role = self._resolve_request_human_role(request)
        if sess_role == "viewer":
            return web.Response(text="Khách xem không có quyền thực hiện thao tác thay đổi dữ liệu văn phòng.", status=403)
        if act in ("toggle_strict_auth", "del_page", "del_doc", "ack_eod") and not self._is_ceo_admin(request):
            return web.Response(text="Chỉ Tổng Chỉ Huy mới có quyền thực hiện thao tác quản trị này.", status=403)
        if act == "toggle_strict_auth":
            state["strictAuth"] = bool(body.get("strictAuth"))
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"event": "strict_auth"})
            return web.json_response({"ok": True, "strictAuth": state["strictAuth"]})

        if act == "knock_room":
            rm = max(0, min(5, _parse_int_field(body.get("room"), "room", 0)))
            caller = str(body.get("caller") or "CEO")
            for m in state["meetings"]:
                if int(m.get("room", -1)) == rm:
                    m["lastKnock"] = now_iso
            state["notifications"].insert(
                0,
                {
                    "id": "nt-" + uuid.uuid4().hex[:7],
                    "text": f"🔔 {caller} vừa gõ cửa gọi Phòng {ROOM_NAMES[rm]}!",
                    "room": rm,
                    "read": False,
                    "t": now_iso,
                },
            )
            state["notifications"] = state["notifications"][:30]
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"event": "knock_room", "room": rm})
            return web.json_response({"ok": True})

        if act == "toggle_meeting":
            rm = max(0, min(5, _parse_int_field(body.get("room"), "room", 0)))
            caller = str(body.get("caller") or "CEO")
            new_state = False
            for m in state["meetings"]:
                if int(m.get("room", -1)) == rm:
                    new_state = not bool(m.get("active"))
                    m["active"] = new_state
            txt = (
                f"🎙 {caller} đã bật phòng họp trực tuyến tại Phòng {ROOM_NAMES[rm]}."
                if new_state
                else f"Phòng họp tại Phòng {ROOM_NAMES[rm]} đã kết thúc."
            )
            state["notifications"].insert(
                0,
                {"id": "nt-" + uuid.uuid4().hex[:7], "text": txt, "room": rm, "read": False, "t": now_iso},
            )
            state["notifications"] = state["notifications"][:30]
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"event": "toggle_meeting", "room": rm, "active": new_state})
            return web.json_response({"ok": True, "active": new_state})

        if act == "save_meeting_link":
            rm = _parse_int_field(body.get("room"), "room", 0)
            for m in state["meetings"]:
                if int(m.get("room", -1)) == rm:
                    m["link"] = str(body.get("link") or "").strip()
                    if body.get("topic"):
                        m["topic"] = str(body["topic"]).strip()
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"event": "save_meeting_link"})
            return web.json_response({"ok": True})

        if act == "staff_handoff":
            fk = normalize_actor_key(str(body.get("fromKey") or "linh"))
            tk = normalize_actor_key(str(body.get("toKey") or "linh"))
            f_room = max(0, min(5, _parse_int_field(body.get("fromRoom"), "fromRoom", STAFF_HOME_ROOM.get(fk, 0))))
            t_room = max(0, min(5, _parse_int_field(body.get("toRoom"), "toRoom", STAFF_HOME_ROOM.get(tk, 0))))
            f_name = STAFF_LABELS.get(fk, str(body.get("fromKey") or "Nhân sự"))
            t_name = STAFF_LABELS.get(tk, str(body.get("toKey") or "Nhân sự"))
            label = str(body.get("label") or f"{f_name} → {t_name}").strip()
            txt = str(body.get("text") or "").strip()
            rid = str(body.get("recordId") or "").strip()
            if txt:
                chats = state.setdefault("roomChats", {})
                rm_str = str(f_room)
                lst = list(chats.get(rm_str) or [])
                lst.append({"by": f_name, "text": txt, "t": now_iso, "aiGenerated": True, "handoffTo": tk})
                chats[rm_str] = lst[-40:]
                if t_room != f_room:
                    dst_str = str(t_room)
                    dst_lst = list(chats.get(dst_str) or [])
                    dst_lst.append({"by": f_name, "text": txt, "t": now_iso, "aiGenerated": True, "handoffTo": tk})
                    chats[dst_str] = dst_lst[-40:]
                self.db.save_state_dict(state)
                await self.broadcast(
                    "room_chat",
                    {"room": rm_str, "by": f_name, "staffKey": fk, "seatId": STAFF_SEAT_ID.get(fk, ""), "text": txt, "aiGenerated": True},
                )
            handoff_payload = {
                "fromKey": fk,
                "toKey": tk,
                "fromSeatId": STAFF_SEAT_ID.get(fk, ""),
                "toSeatId": STAFF_SEAT_ID.get(tk, ""),
                "fromRoom": f_room,
                "toRoom": t_room,
                "fromName": f_name,
                "toName": t_name,
                "recordId": rid,
                "label": label,
                "text": txt,
            }
            await self.broadcast("staff_handoff", handoff_payload)
            return web.json_response({"ok": True, "handoff": handoff_payload})

        if act == "add_chat":
            rm_idx = max(0, min(5, _parse_int_field(body.get("room"), "room", 0)))
            rm_key = str(rm_idx)
            by = str(body.get("by") or "Linh")
            txt = str(body.get("text") or "").strip()
            ai_gen = bool(body.get("aiGenerated"))
            sender_key = normalize_actor_key(by) if by.strip().lower() not in ("chủ dự án", "ethan", "owner") else "owner"
            scheduled_participants: list[str] = []
            if txt:
                chats = state.setdefault("roomChats", {})
                lst = list(chats.get(rm_key) or [])
                lst.append({"by": by, "text": txt, "t": now_iso, "aiGenerated": ai_gen})
                chats[rm_key] = lst[-40:]
                self.db.save_state_dict(state)
                await self.broadcast(
                    "room_chat",
                    {
                        "room": rm_key,
                        "by": by,
                        "staffKey": sender_key if sender_key in STAFF_KEYS else "",
                        "seatId": STAFF_SEAT_ID.get(sender_key, ""),
                        "text": txt,
                        "aiGenerated": ai_gen,
                    },
                )
                if not ai_gen:
                    scheduled_participants = select_dialogue_participants(txt, rm_idx, sender_key)
                    if scheduled_participants:
                        asyncio.create_task(
                            self._run_room_dialogue_bg(rm_idx, by, sender_key, txt, scheduled_participants)
                        )
            return web.json_response({"ok": True, "aiParticipants": scheduled_participants})

        if act == "add_comment":
            rid = str(body.get("recordId") or "")
            by = str(body.get("by") or "Linh")
            txt = str(body.get("text") or "").strip()
            rec = next((r for r in state["records"] if r.get("id") == rid), None)
            if rec and txt:
                cmts = list(rec.get("comments") or [])
                cmts.append({"by": by, "text": txt, "t": now_iso})
                rec["comments"] = cmts
                self.db.save_state_dict(state)
                await self.broadcast("state_updated", {"id": rid, "event": "comment"})
            return web.json_response({"ok": True})

        if act == "add_page":
            pg_name = str(body.get("name") or "").strip()
            pg_mkt = str(body.get("market") or "Việt Nam")
            slug = self._ensure_film_page_structure(pg_name, pg_mkt)
            if not slug:
                return web.Response(text=f"Page '{pg_name}' là kênh tin tức nằm ngoài phạm vi tool sản xuất phim.", status=400)
            state["pages"].insert(
                0,
                {
                    "id": "pg-" + uuid.uuid4().hex[:6],
                    "name": pg_name,
                    "slug": slug,
                    "kind": str(body.get("kind") or "Page BKT"),
                    "market": pg_mkt,
                    "owner": str(body.get("owner") or ("Thủy" if pg_mkt == "Việt Nam" else "Lan")).strip(),
                    "status": str(body.get("status") or "Đang vận hành"),
                    "url": str(body.get("url") or "https://facebook.com"),
                },
            )
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"event": "add_page", "slug": slug})
            return web.json_response({"ok": True, "slug": slug})

        if act == "del_page":
            pid = str(body.get("id") or "")
            state["pages"] = [p for p in state["pages"] if p.get("id") != pid]
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"event": "del_page"})
            return web.json_response({"ok": True})

        if act == "add_eod":
            author = str(body.get("author") or "Nhân sự")
            state["eodReports"].insert(
                0,
                {
                    "id": "eod-" + uuid.uuid4().hex[:6],
                    "author": author,
                    "room": int(body.get("room") or 0),
                    "date": datetime.now(VN_TZ).strftime("%Y-%m-%d"),
                    "done": str(body.get("done") or "").strip(),
                    "blockers": str(body.get("blockers") or "").strip(),
                    "plan": str(body.get("plan") or "").strip(),
                    "ack": False,
                    "t": now_iso,
                },
            )
            state["notifications"].insert(
                0,
                {
                    "id": "nt-" + uuid.uuid4().hex[:7],
                    "text": f"📋 {author} vừa nộp Báo cáo cuối ngày chờ CEO xem.",
                    "room": 0,
                    "read": False,
                    "t": now_iso,
                },
            )
            state["notifications"] = state["notifications"][:30]
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"event": "add_eod"})
            return web.json_response({"ok": True})

        if act == "ack_eod":
            eid = str(body.get("id") or "")
            for er in state["eodReports"]:
                if er.get("id") == eid:
                    er["ack"] = True
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"event": "ack_eod"})
            return web.json_response({"ok": True})

        if act == "add_doc":
            state["docs"].insert(
                0,
                {
                    "id": "doc-" + uuid.uuid4().hex[:6],
                    "category": str(body.get("category") or "").strip(),
                    "title": str(body.get("title") or "").strip(),
                    "content": str(body.get("content") or "").strip(),
                },
            )
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"event": "add_doc"})
            return web.json_response({"ok": True})

        if act == "del_doc":
            did = str(body.get("id") or "")
            state["docs"] = [d for d in state["docs"] if d.get("id") != did]
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"event": "del_doc"})
            return web.json_response({"ok": True})

        if act == "mark_notifs_read":
            for nt in state["notifications"]:
                nt["read"] = True
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"event": "mark_notifs_read"})
            return web.json_response({"ok": True})

        return web.Response(text="Hành động hub không hợp lệ", status=400)

    # --- 3-Tier Memory API Handlers ---
    async def handle_memory_overview(self, request: web.Request) -> web.Response:
        return web.json_response(self.memory.get_overview())

    async def handle_memory_export(self, request: web.Request) -> web.Response:
        ov = self.memory.get_overview()
        blocks = [f"# BẢN SAO LƯU BỘ NHỚ 3 TẦNG — HALICHI GROUP ({utc_now_iso()})\n"]
        for tier_key in ("chung", "pages", "rieng"):
            for item in ov["tiers"].get(tier_key, []):
                doc = self.memory.get_doc(item["tier"], item["target"])
                blocks.append(f"\n---\n<!-- {doc['relPath']} -->\n{doc['rawMarkdown']}")
        content = "\n".join(blocks)
        return web.Response(
            text=content,
            headers={
                "Content-Type": "text/markdown; charset=utf-8",
                "Content-Disposition": 'attachment; filename="HALICHI-Bo-Nho-3-Tang.md"',
            },
        )

    async def handle_memory_doc(self, request: web.Request) -> web.Response:
        tier = request.query.get("tier", "chung")
        target = request.query.get("target", "chi-dao-chu-du-an")
        try:
            return web.json_response(self.memory.get_doc(tier, target))
        except (ValueError, FileNotFoundError) as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=404)

    async def handle_memory_write(self, request: web.Request) -> web.Response:
        body = await request.json()
        # Server decides actor from authenticated session token — never defaults to 'owner' (F1)
        actor = self._resolve_request_actor(request) or "viewer"
        claimed = str(body.get("actor") or "").strip()
        if claimed and normalize_actor_key(claimed) != actor:
            return web.json_response(
                {"ok": False, "error": f"Từ chối giả mạo quyền '{claimed}' từ phiên làm việc '{actor}'."},
                status=403,
            )
        tier = str(body.get("tier") or "")
        target = str(body.get("target") or "")
        mode = str(body.get("mode") or "append")
        sess_role = self._resolve_request_human_role(request)
        if tier.strip().lower() == "chung" and sess_role in ("human_producer", "human_qa", "viewer"):
            return web.json_response(
                {"ok": False, "error": "Chỉ Máy Con 1 (Tổng Chỉ Huy) mới được ghi vào Bộ nhớ Tầng Chung."},
                status=403,
            )

        if not can_write_memory(actor, tier, target):
            return web.json_response(
                {
                    "ok": False,
                    "error": f"Từ chối phân quyền: Phiên '{actor}' không được phép ghi vào bộ nhớ tầng '{tier}' ({target}).",
                },
                status=403,
            )
        try:
            if mode == "raw":
                doc = self.memory.save_raw_markdown(actor, tier, target, str(body.get("rawMarkdown") or ""))
            else:
                doc = self.memory.append_rule(actor, tier, target, str(body.get("rule") or ""))
            await self.broadcast("memory_learned", {"tier": doc["tier"], "target": doc["target"], "actor": actor})
            return web.json_response(doc)
        except PermissionError as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=403)
        except ValueError as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=400)

    async def handle_memory_compact(self, request: web.Request) -> web.Response:
        body = await request.json()
        actor = self._resolve_request_actor(request) or "viewer"
        claimed = str(body.get("actor") or "").strip()
        if claimed and normalize_actor_key(claimed) != actor:
            return web.json_response(
                {"ok": False, "error": f"Từ chối giả mạo quyền '{claimed}' từ phiên làm việc '{actor}'."},
                status=403,
            )
        tier = str(body.get("tier") or "rieng")
        target = str(body.get("target") or "hanh")
        sess_role = self._resolve_request_human_role(request)
        if tier.strip().lower() == "chung" and sess_role in ("human_producer", "human_qa", "viewer"):
            return web.json_response(
                {"ok": False, "error": "Chỉ Máy Con 1 (Tổng Chỉ Huy) mới được gộp Bộ nhớ Tầng Chung."},
                status=403,
            )
        raw_max = body.get("maxItems")
        max_items = int(raw_max) if raw_max is not None and str(raw_max).strip() else None
        try:
            doc = self.memory.compact_doc(actor, tier, target, max_items=max_items)
            await self.broadcast("memory_learned", {"tier": doc["tier"], "target": doc["target"], "compacted": True})
            return web.json_response(doc)
        except PermissionError as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=403)
        except (ValueError, FileNotFoundError) as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=400)

    async def handle_memory_simulate_qa(self, request: web.Request) -> web.Response:
        """Runs a non-destructive QA-return -> Markdown -> FTS5 -> Prompt simulation in a throwaway sandbox (F4)."""
        tmp = tempfile.mkdtemp(prefix="halichi_qa_sim_")
        try:
            sim_db = os.path.join(tmp, "sim.db")
            sim_mem_dir = os.path.join(tmp, "bo-nho")
            sim_mm = MemoryManager(memory_root=sim_mem_dir, db_path=sim_db, template_root=None)
            sim_rec = {
                "id": "Tập 01 Hào Môn",
                "kind": "key",
                "rev": 3,
                "stage": 3,
                "substep": 0,
                "returned": False,
                "title": "Việt | Phim ngắn | Mẹ chồng thử lòng nàng dâu | Tập 01",
                "market": "Việt Nam",
                "page": "VN Rạp Phim Hào Môn",
                "producer": "Hành",
            }
            defect_note = "Cảnh 01 đạo cụ hộp gỗ chưa sát mép bàn 0.1s & phụ đề dòng 2 dài 24 chữ"
            vn_date = datetime.now(VN_TZ).strftime("%Y-%m-%d")
            next_rec, lesson_ev = compute_stage_transition(sim_rec, "back", feedback=defect_note, date_tag=vn_date)
            doc = sim_mm.append_rule(
                lesson_ev["actor"],
                lesson_ev["tier"],
                lesson_ev["target"],
                lesson_ev["lesson"],
                event_kind="qa_return_sandbox",
            )
            hits = sim_mm.search_fts("hộp gỗ sát mép bàn 0.1s", tier="rieng", target="hanh", limit=8)
            bundle = sim_mm.build_agent_memory_prompt(
                staff_key="hanh",
                page_slug_or_name="VN Rạp Phim Hào Môn",
                market="Việt Nam",
                topic_query="hộp gỗ sát mép bàn 0.1s",
            )
            del sim_mm
            return web.json_response(
                {
                    "ok": True,
                    "sandbox": True,
                    "transitionedStage": next_rec["stage"],
                    "qaNote": defect_note,
                    "rejectorActor": "linhcute",
                    "learnedRule": doc["rules"][-1] if doc.get("rules") else "",
                    "count": len(hits),
                    "agentPromptPreview": bundle,
                }
            )
        finally:
            import gc

            gc.collect()
            shutil.rmtree(tmp, ignore_errors=True)

    async def handle_memory_search(self, request: web.Request) -> web.Response:
        body = await request.json() if request.method == "POST" else dict(request.query)
        query = str(body.get("query") or "")
        tier = str(body.get("tier") or "")
        target = str(body.get("target") or "")
        staff_preview = str(body.get("staff") or "")
        hits = self.memory.search_fts(query=query, tier=tier, target=target, limit=15)
        bundle = None
        if staff_preview:
            bundle = self.memory.build_agent_memory_prompt(
                staff_key=staff_preview,
                page_slug_or_name=str(body.get("page") or ""),
                market=str(body.get("market") or "Việt Nam"),
                topic_query=query,
            )
        return web.json_response({"ok": True, "count": len(hits), "hits": hits, "agentPromptPreview": bundle})

    # --- Obsidian Second Brain Wiki Handlers ---
    async def handle_wiki_overview(self, request: web.Request) -> web.Response:
        return web.json_response(self.wiki.get_overview())

    async def handle_wiki_note(self, request: web.Request) -> web.Response:
        slug = str(request.query.get("slug") or "").strip()
        if not slug:
            return web.json_response({"ok": False, "error": "Thiếu mã định danh thẻ Wiki (slug)."}, status=400)
        try:
            return web.json_response(self.wiki.get_note(slug))
        except FileNotFoundError as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=404)

    async def handle_wiki_write(self, request: web.Request) -> web.Response:
        actor = self._resolve_request_actor(request) or "viewer"
        body = await request.json()
        title_or_slug = str(body.get("slug") or body.get("title") or "").strip()
        raw_mode = bool(body.get("rawMode"))
        content = str(body.get("rawMarkdown") if raw_mode else body.get("body") or "").strip()
        if not title_or_slug or not content:
            return web.json_response({"ok": False, "error": "Cần nhập tiêu đề và nội dung thẻ Wiki."}, status=400)
        roles = body.get("roles") if isinstance(body.get("roles"), list) else [str(body.get("roles") or "all")]
        pages = body.get("pages") if isinstance(body.get("pages"), list) else [str(body.get("pages") or "all")]
        try:
            saved = self.wiki.write_note(
                actor=actor,
                title_or_slug=title_or_slug,
                body_or_raw=content,
                category=str(body.get("category") or "bien-kich"),
                roles=roles,
                pages=pages,
                folder=str(body.get("folder") or ""),
                raw_mode=raw_mode,
            )
            await self.broadcast("wiki_updated", {"slug": saved["slug"], "title": saved["title"]})
            return web.json_response(saved)
        except PermissionError as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=403)
        except ValueError as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=400)

    async def handle_wiki_distill(self, request: web.Request) -> web.Response:
        actor = self._resolve_request_actor(request) or "viewer"
        body = await request.json()
        source_title = str(body.get("title") or "Tài liệu Tri thức Mới").strip()
        raw_text = str(body.get("rawText") or "").strip()
        roles = body.get("roles") if isinstance(body.get("roles"), list) else [x.strip() for x in str(body.get("roles") or "all").split(",") if x.strip()]
        pages = body.get("pages") if isinstance(body.get("pages"), list) else [x.strip() for x in str(body.get("pages") or "all").split(",") if x.strip()]
        ai_cfg = self.db.get_kv("aiConfig", {})
        try:
            res = await self.wiki.distill_raw_document(
                actor=actor,
                source_title=source_title,
                raw_text=raw_text,
                roles=roles,
                pages=pages,
                agy_router=self.agy,
                ai_config=ai_cfg,
            )
            await self.broadcast("wiki_updated", {"distilled": res["createdCount"]})
            return web.json_response(res)
        except PermissionError as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=403)
        except ValueError as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=400)

    async def handle_wiki_promote(self, request: web.Request) -> web.Response:
        actor = self._resolve_request_actor(request) or "viewer"
        body = await request.json()
        rule_text = str(body.get("rule") or "").strip()
        title = str(body.get("title") or "").strip()
        category = str(body.get("category") or "bien-kich").strip()
        roles = body.get("roles") if isinstance(body.get("roles"), list) else [str(body.get("roles") or "all")]
        try:
            saved = self.wiki.promote_rule_to_wiki(actor, rule_text, title=title, category=category, roles=roles)
            await self.broadcast("wiki_updated", {"slug": saved["slug"], "promoted": True})
            return web.json_response(saved)
        except PermissionError as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=403)
        except ValueError as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=400)

    async def handle_wiki_recall(self, request: web.Request) -> web.Response:
        body = await request.json() if request.method == "POST" else dict(request.query)
        staff = str(body.get("staff") or "hanh")
        page = str(body.get("page") or "")
        query = str(body.get("query") or "")
        res = self.wiki.recall_with_graph_hop(staff_key=staff, page_slug_or_name=page, topic_query=query)
        return web.json_response({"ok": True, **res})

    # --- Subscription AI Engine Handlers ---
    async def handle_ai_engine_status(self, request: web.Request) -> web.Response:
        force = request.query.get("refresh") == "1"
        if force:
            await self.agy.discover_models_async(force_refresh=True)
        ai_cfg = self.db.get_kv("aiConfig", {})
        return web.json_response(self.agy.get_status(ai_cfg))

    async def handle_ai_engine_config(self, request: web.Request) -> web.Response:
        if not self._is_ceo_admin(request):
            return web.json_response({"ok": False, "error": "Chỉ Tổng Chỉ Huy được cấu hình mô hình AI hệ thống."}, status=403)
        body = await request.json()
        ai_cfg = self.db.get_kv("aiConfig", {"mode": "agy_cli", "staffModels": {}})
        if body.get("mode") in ("agy_cli", "offline"):
            ai_cfg["mode"] = body["mode"]
        if isinstance(body.get("staffModels"), dict):
            sm = dict(ai_cfg.get("staffModels") or {})
            for k, v in body["staffModels"].items():
                sk = normalize_actor_key(k)
                if sk in STAFF_KEYS:
                    sm[sk] = str(v or "").strip()
            ai_cfg["staffModels"] = sm
        self.db.set_kv("aiConfig", ai_cfg)
        status = self.agy.get_status(ai_cfg)
        await self.broadcast("ai_config_updated", status)
        return web.json_response(status)

    async def handle_ai_engine_ask(self, request: web.Request) -> web.Response:
        body = await request.json()
        sk = normalize_actor_key(str(body.get("staff") or "linh"))
        if sk not in STAFF_KEYS:
            sk = "linh"
        prompt_q = str(body.get("prompt") or "").strip()
        if not prompt_q:
            return web.json_response({"ok": False, "error": "Câu lệnh giao việc không được để trống."}, status=400)
        page = str(body.get("page") or "")
        market = str(body.get("market") or "Việt Nam")
        mem_bundle = self.memory.build_agent_memory_prompt(sk, page, market, prompt_q)
        prof_fp = os.path.join(self.nhan_su_dir, next(x["file"] for x in ROSTER_META if x["key"] == sk))
        prof_md = open(prof_fp, "r", encoding="utf-8").read() if os.path.isfile(prof_fp) else ""
        ai_cfg = self.db.get_kv("aiConfig", {})
        res = await self.agy.ask_staff(sk, prof_md, mem_bundle, prompt_q, ai_cfg, timeout_sec=50)
        return web.json_response(res)

    # --- Background Scheduler (Stretch Feature, Hardened with Backoff & Error Reporting — F8) ---
    async def handle_scheduler_get(self, request: web.Request) -> web.Response:
        cfg = self.db.get_kv(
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
        )
        return web.json_response({"ok": True, "scheduler": cfg})

    async def handle_scheduler_post(self, request: web.Request) -> web.Response:
        if not self._is_ceo_admin(request):
            return web.json_response(
                {"ok": False, "error": "Chỉ Chủ dự án hoặc CEO Linh mới có quyền bật/chỉnh lịch trực tự động."},
                status=403,
            )
        body = await request.json()
        cfg = self.db.get_kv(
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
        )
        prev_auto_ceo = bool(cfg.get("autoCeo"))
        if "enabled" in body:
            cfg["enabled"] = bool(body["enabled"])
        if "intervalMinutes" in body:
            cfg["intervalMinutes"] = max(5, min(240, _parse_int_field(body.get("intervalMinutes"), "intervalMinutes", 30)))
        if "autoCeo" in body:
            next_auto_ceo = bool(body["autoCeo"])
            if next_auto_ceo and not prev_auto_ceo and not bool(body.get("confirmAutoCeo")):
                return web.json_response(
                    {"ok": False, "error": "Cần xác nhận confirmAutoCeo trước khi bật chế độ Tự trị 100%."},
                    status=400,
                )
            cfg["autoCeo"] = next_auto_ceo
        if cfg["enabled"]:
            cfg["consecutiveFailures"] = 0
            cfg["lastError"] = ""
            nxt = datetime.now(timezone.utc) + timedelta(minutes=int(cfg["intervalMinutes"]))
            cfg["nextRunAt"] = nxt.strftime("%Y-%m-%dT%H:%M:%SZ")
        else:
            cfg["nextRunAt"] = None
        self.db.set_kv("schedulerConfig", cfg)
        await self.broadcast("scheduler_updated", cfg)
        return web.json_response({"ok": True, "scheduler": cfg})

    async def _scheduler_loop(self) -> None:
        while True:
            await asyncio.sleep(15)
            try:
                cfg = self.db.get_kv("schedulerConfig", {})
                if not cfg or not cfg.get("enabled"):
                    continue
                next_str = cfg.get("nextRunAt")
                now = datetime.now(timezone.utc)
                if next_str:
                    nxt_dt = datetime.fromisoformat(next_str.replace("Z", "+00:00"))
                    if now < nxt_dt:
                        continue

                base_mins = max(5, int(cfg.get("intervalMinutes") or 30))
                delay_mins = base_mins
                try:
                    await self._run_dispatcher_subprocess(
                        {"mode": "all", "autoCeo": bool(cfg.get("autoCeo")), "noMuse": True}
                    )
                    cfg["lastRunAt"] = utc_now_iso()
                    cfg["lastError"] = ""
                    cfg["consecutiveFailures"] = 0
                except Exception as run_exc:
                    fails = int(cfg.get("consecutiveFailures") or 0) + 1
                    cfg["consecutiveFailures"] = fails
                    cfg["lastError"] = str(run_exc)[:240]
                    delay_mins = min(240, base_mins * (2 ** min(fails - 1, 3)))
                    self.db.log_audit("scheduler", "scheduler_error", cfg["lastError"])
                finally:
                    nxt = datetime.now(timezone.utc) + timedelta(minutes=delay_mins)
                    cfg["nextRunAt"] = nxt.strftime("%Y-%m-%dT%H:%M:%SZ")
                    self.db.set_kv("schedulerConfig", cfg)
                    await self.broadcast("scheduler_updated", cfg)
            except asyncio.CancelledError:
                break
            except Exception:
                pass

    async def handle_cloud_sync_get(self, request: web.Request) -> web.Response:
        cfg = self.db.get_kv("cloudSyncConfig", {"enabled": True})
        return web.json_response(self.brain_sync.get_status(cfg))

    async def handle_cloud_sync_post(self, request: web.Request) -> web.Response:
        actor = self._resolve_request_actor(request) or "viewer"
        if actor not in ("owner", "linh", "linhcute", "an"):
            return web.json_response(
                {"ok": False, "error": "Chỉ Chủ dự án, Linh CEO, An Kỹ thuật hoặc Linh Cute được điều khiển đồng bộ mây."},
                status=403,
            )
        body = await request.json()
        cfg = self.db.get_kv("cloudSyncConfig", {"enabled": True})
        if "enabled" in body:
            cfg["enabled"] = bool(body["enabled"])
            self.db.set_kv("cloudSyncConfig", cfg)
        if body.get("syncNow"):
            res = await self.brain_sync.sync_now(push_changes=True, pull_remote=True, reason="manual")
            self.memory.sync_all_from_disk()
            self.wiki.sync_from_disk()
            await self.broadcast("cloud_synced", res)
            return web.json_response(res)
        status = self.brain_sync.get_status(cfg)
        await self.broadcast("cloud_synced", status)
        return web.json_response(status)

    # --- Media & Static Files (Safe os.path.commonpath containment — F16) ---
    async def handle_media_pages(self, request: web.Request) -> web.StreamResponse:
        rel_media = request.match_info.get("tail", "").lstrip("/")
        parts = [p for p in rel_media.split("/") if p]
        if len(parts) < 4:
            return web.Response(text="Đường dẫn media không hợp lệ", status=400)
        p_slug, p_state, p_folder = parts[0], parts[1], parts[2]
        p_file = os.path.join(*parts[3:])
        if is_excluded_news_page(p_slug) or p_state not in ("cho-duyet", "san-sang-dang", "da-dang"):
            return web.Response(text="Page hoặc thư mục nằm ngoài phạm vi tool phim", status=403)

        for root_cand in (self.pages_write_root, self.pages_read_root):
            root_full = os.path.abspath(root_cand)
            target_media = os.path.abspath(os.path.join(root_full, p_slug, "03-noi-dung", p_state, p_folder, p_file))
            if _is_subpath(root_full, target_media) and os.path.isfile(target_media):
                return web.FileResponse(target_media)
        return web.Response(text="Không tìm thấy file media", status=404)

    async def handle_static(self, request: web.Request) -> web.StreamResponse:
        rel = request.match_info.get("tail", "").lstrip("/")
        if not rel:
            rel = "index.html"
        if rel == "office.webp":
            rel = "office.jpg"
        elif rel == "luong-ban-giao.webp":
            rel = "luong-ban-giao.png"
        pub_full = os.path.abspath(self.public_dir)
        target = os.path.abspath(os.path.join(pub_full, *rel.split("/")))
        if not _is_subpath(pub_full, target) or not os.path.isfile(target):
            return web.Response(text="404 Not Found", status=404)
        ctype, _ = mimetypes.guess_type(target)
        headers = {"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0", "Pragma": "no-cache"}
        if ctype and ctype.startswith("text/"):
            headers["Content-Type"] = f"{ctype}; charset=utf-8"
        return web.FileResponse(target, headers=headers)

    def _is_muse_autoconnect_enabled(self) -> bool:
        if os.environ.get("PYTEST_CURRENT_TEST"):
            return False
        env_flag = (os.environ.get("HALICHI_MUSE_AUTOCONNECT") or "").strip().lower()
        if env_flag in ("0", "false", "no", "off"):
            return False
        if env_flag in ("1", "true", "yes", "on"):
            return True
        cfg_path = os.path.join(ROOT_DIR, "config.local.json")
        if os.path.isfile(cfg_path):
            try:
                with open(cfg_path, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                if isinstance(cfg, dict) and "museAutoConnect" in cfg:
                    return bool(cfg["museAutoConnect"])
            except Exception:
                pass
        return True

    def _check_muse_connection_sync(self, auto_launch: bool = False) -> dict:
        import socket
        import muse_film_worker as mfw

        now_iso = utc_now_iso()
        status = dict(self._muse_status)
        status["autoConnect"] = self._is_muse_autoconnect_enabled()
        status["lastCheck"] = now_iso
        try:
            tool_dir = mfw.resolve_muse_tool_dir()
            db_path = os.path.join(tool_dir, "data", "muse_studio.db")
            port = mfw.resolve_muse_port(tool_dir)
            status["toolDir"] = tool_dir
            status["dbPath"] = db_path
            status["port"] = port
            status["baseUrl"] = f"http://127.0.0.1:{port}"

            connected = False
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=1.5):
                    connected = True
            except OSError:
                connected = False

            if not connected and auto_launch:
                port = mfw.ensure_muse_running(tool_dir, db_path)
                status["port"] = port
                status["baseUrl"] = f"http://127.0.0.1:{port}"
                connected = True

            status["connected"] = connected
            status["error"] = None if connected else f"Port {port} chưa mở (HaHanhNhi-XuongSanXuatFilmViet chưa chạy)"
        except Exception as exc:
            status["connected"] = False
            status["error"] = str(exc)

        self._muse_status = status
        return status

    async def _muse_autoconnect_loop(self) -> None:
        if not self._is_muse_autoconnect_enabled():
            return
        try:
            st = await asyncio.to_thread(self._check_muse_connection_sync, True)
            if st.get("connected"):
                print(f"[Muse Auto-Connect] Đã kết nối Xưởng Phim: {st.get('baseUrl')}", flush=True)
            else:
                print(f"[Muse Auto-Connect] Chưa kết nối được Xưởng Phim: {st.get('error')}", flush=True)
            await self.broadcast("muse_status", st)
        except Exception as exc:
            print(f"[Muse Auto-Connect] Lỗi khởi động: {exc}", flush=True)

        while True:
            await asyncio.sleep(30)
            if not self._is_muse_autoconnect_enabled():
                continue
            try:
                prev_connected = bool(self._muse_status.get("connected"))
                st = await asyncio.to_thread(self._check_muse_connection_sync, False)
                if not st.get("connected"):
                    st = await asyncio.to_thread(self._check_muse_connection_sync, True)
                if bool(st.get("connected")) != prev_connected:
                    await self.broadcast("muse_status", st)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                print(f"[Muse Auto-Connect] Lỗi giám sát định kỳ: {exc}", flush=True)

    async def handle_muse_status(self, request: web.Request) -> web.Response:
        st = await asyncio.to_thread(self._check_muse_connection_sync, False)
        return web.json_response({"ok": True, **st})

    async def handle_muse_connect(self, request: web.Request) -> web.Response:
        if self._resolve_request_human_role(request) == "viewer":
            return web.json_response({"ok": False, "error": "Khách xem không có quyền kết nối Xưởng Phim."}, status=403)
        st = await asyncio.to_thread(self._check_muse_connection_sync, True)
        await self.broadcast("muse_status", st)
        return web.json_response({"ok": bool(st.get("connected")), **st})

    def _read_muse_accounts_sync(self) -> dict:
        import sqlite3

        st = self._check_muse_connection_sync(False)
        base_url = str(st.get("baseUrl") or "http://127.0.0.1:28790").rstrip("/")
        db_path = str(st.get("dbPath") or "")
        worker_ids = [1, 2, 3, 10, 11]
        accounts_list: list[dict] = []

        try:
            req = urllib.request.Request(f"{base_url}/api/accounts", method="GET")
            with urllib.request.urlopen(req, timeout=5) as resp:
                raw = json.loads(resp.read().decode("utf-8", errors="replace"))
                if isinstance(raw, list):
                    accounts_list = raw
                elif isinstance(raw, dict) and isinstance(raw.get("accounts"), list):
                    accounts_list = raw["accounts"]
        except Exception:
            pass

        task_stats: dict[int, dict] = {}
        if db_path and os.path.isfile(db_path):
            try:
                conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=4.0)
                conn.row_factory = sqlite3.Row
                if not accounts_list:
                    rows = conn.execute("SELECT * FROM accounts ORDER BY id ASC").fetchall()
                    accounts_list = [dict(r) for r in rows]
                try:
                    trows = conn.execute(
                        "SELECT account_id, status, COUNT(*) as cnt FROM tasks "
                        "WHERE id > (SELECT COALESCE(MAX(id), 0) - 200 FROM tasks) "
                        "GROUP BY account_id, status"
                    ).fetchall()
                    for tr in trows:
                        aid = tr["account_id"]
                        if aid is None:
                            continue
                        bucket = task_stats.setdefault(int(aid), {})
                        bucket[str(tr["status"] or "unknown")] = int(tr["cnt"] or 0)
                except Exception:
                    pass
                conn.close()
            except Exception:
                pass

        out_accounts: list[dict] = []
        for a in accounts_list:
            aid = int(a.get("id") or 0)
            enabled = bool(a.get("enabled", 1))
            tstats = task_stats.get(aid, {})
            done_cnt = int(tstats.get("done") or 0)
            run_cnt = int(tstats.get("running") or 0)
            err_cnt = int(tstats.get("error") or 0)
            raw_st = str(a.get("status") or a.get("login_status") or a.get("state") or "").strip()
            raw_low = raw_st.lower()
            ck_low = str(a.get("cookie_status") or "").strip().lower()
            explicit_ok = bool(a.get("logged_in") or a.get("is_logged_in") or ck_low == "ok" or raw_low in ("ready", "online", "logged_in", "active", "connected"))
            if not enabled:
                disp_st = "Đang tắt"
                is_ok = False
            elif (err_cnt >= 3 and done_cnt == 0) or (err_cnt > 0 and err_cnt > done_cnt * 2):
                disp_st = f"Đang gặp lỗi liên tục ({err_cnt} lỗi — cần kiểm tra)"
                is_ok = False
            elif int(tstats.get("queued") or 0) > 0 and run_cnt == 0 and done_cnt == 0:
                q_cnt = int(tstats.get("queued") or 0)
                disp_st = f"Đang tồn {q_cnt} việc chờ (chưa chạy)"
                is_ok = False
            elif explicit_ok or done_cnt > 0:
                disp_st = "Hoạt động tốt" if run_cnt == 0 else f"Hoạt động tốt (đang chạy {run_cnt})"
                is_ok = True
            elif run_cnt > 0:
                disp_st = "Đang bị treo lượt chạy (cần kiểm tra)"
                is_ok = False
            elif err_cnt > 0:
                disp_st = "Đang báo lỗi (cần đăng nhập lại)"
                is_ok = False
            else:
                disp_st = "Chưa có lượt chạy (cần kiểm tra đăng nhập)"
                is_ok = False
            out_accounts.append(
                {
                    "id": aid,
                    "isWorker5": enabled,
                    "name": str(a.get("name") or a.get("email") or a.get("label") or f"Tài khoản Muse #{aid}"),
                    "email": str(a.get("email") or ""),
                    "enabled": enabled,
                    "status": disp_st,
                    "loggedIn": is_ok,
                    "error": str(a.get("last_error") or a.get("error") or a.get("error_msg") or ""),
                    "profileDir": str(a.get("profile_dir") or a.get("user_data_dir") or ""),
                    "recentTasks": tstats,
                }
            )
        out_accounts.sort(key=lambda x: (str(x.get("name") or "").lower(), int(x.get("id") or 0)))
        worker5 = [a for a in out_accounts if a["isWorker5"]]
        return {
            "ok": True,
            "connected": bool(st.get("connected")),
            "baseUrl": base_url,
            "toolDir": st.get("toolDir") or "",
            "worker5": worker5,
            "allAccounts": out_accounts,
        }

    async def handle_muse_accounts_get(self, request: web.Request) -> web.Response:
        data = await asyncio.to_thread(self._read_muse_accounts_sync)
        return web.json_response(data)

    def _open_muse_account_sync(self, aid: int) -> dict:
        import sqlite3
        from core.muse_live_login_portal import release_locked_chrome_profile

        st = self._check_muse_connection_sync(False)
        base_url = str(st.get("baseUrl") or "http://127.0.0.1:28790").rstrip("/")
        tool_dir = str(st.get("toolDir") or "").strip()
        db_path = str(st.get("dbPath") or "").strip()

        def _find_chrome() -> str:
            cands = [
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Google\Chrome\Application\chrome.exe"),
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            ]
            for c in cands:
                if c and os.path.isfile(c):
                    return c
            return ""

        chrome_exe = _find_chrome()

        if aid > 0:
            acc_name = f"muse #{aid}"
            profile_dir = ""
            if db_path and os.path.isfile(db_path):
                try:
                    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=4.0)
                    conn.row_factory = sqlite3.Row
                    row = conn.execute("SELECT * FROM accounts WHERE id = ?", (aid,)).fetchone()
                    conn.close()
                    if row:
                        rd = dict(row)
                        acc_name = str(rd.get("name") or acc_name).strip()
                        profile_dir = str(rd.get("profile_path") or rd.get("profile_dir") or rd.get("user_data_dir") or "").strip()
                except Exception:
                    pass
            if not profile_dir and tool_dir:
                cand_dir = os.path.join(tool_dir, "data", "profiles", f"acc_{aid}")
                if os.path.isdir(cand_dir):
                    profile_dir = cand_dir
                else:
                    os.makedirs(cand_dir, exist_ok=True)
                    profile_dir = cand_dir

            if chrome_exe and profile_dir:
                try:
                    req_p = urllib.request.Request(
                        f"{base_url}/api/accounts/{aid}",
                        data=json.dumps({"enabled": 0}).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="PATCH",
                    )
                    urllib.request.urlopen(req_p, timeout=4).read()
                except Exception:
                    pass
                try:
                    release_locked_chrome_profile(profile_dir)
                except Exception:
                    pass
                try:
                    si = None
                    if os.name == "nt":
                        si = subprocess.STARTUPINFO()
                        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                        si.wShowWindow = 1
                    subprocess.Popen(
                        [
                            chrome_exe,
                            f"--user-data-dir={profile_dir}",
                            "--no-first-run",
                            "--no-default-browser-check",
                            "--new-window",
                            "--window-position=80,60",
                            "--window-size=1280,820",
                            "https://muse.ai",
                        ],
                        startupinfo=si,
                        close_fds=True,
                    )
                    return {
                        "ok": True,
                        "openedVia": "chrome_profile",
                        "detail": f"Đã mở cửa sổ trình duyệt của tài khoản «{acc_name}» trên màn hình Máy Chủ Trung Tâm.",
                    }
                except Exception as exc:
                    return {"ok": False, "error": f"Không mở được trình duyệt cho {acc_name}: {exc}"}

        try:
            if chrome_exe:
                creation_flags = 0
                if os.name == "nt":
                    creation_flags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
                subprocess.Popen(
                    [chrome_exe, "--new-window", base_url],
                    creationflags=creation_flags,
                    close_fds=True,
                )
            else:
                os.startfile(base_url)
            return {"ok": True, "openedVia": "dashboard", "detail": "Đã mở giao diện Xưởng Phim Muse trên màn hình Máy Chủ Trung Tâm."}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    async def handle_muse_accounts_open(self, request: web.Request) -> web.Response:
        if self._resolve_request_human_role(request) == "viewer":
            return web.json_response({"ok": False, "error": "Khách xem không có quyền mở tài khoản Muse."}, status=403)
        body = await request.json()
        aid = int(body.get("accountId") or 0)
        res = await asyncio.to_thread(self._open_muse_account_sync, aid)
        return web.json_response(res)

    def _read_muse_diagnostics_sync(self) -> dict:
        import sqlite3

        st = self._check_muse_connection_sync(False)
        base_url = str(st.get("baseUrl") or "http://127.0.0.1:28790").rstrip("/")
        db_path = str(st.get("dbPath") or "")
        out: dict = {
            "ok": True,
            "connected": bool(st.get("connected")),
            "baseUrl": base_url,
            "dbPath": db_path,
            "accounts": [],
            "projects": [],
            "tasks": [],
            "taskCounts": {},
            "httpProbes": {},
            "workerLogs": {},
        }
        if db_path and os.path.isfile(db_path):
            try:
                conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=4.0)
                conn.row_factory = sqlite3.Row
                tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
                out["tables"] = tables
                if "accounts" in tables:
                    out["accounts"] = [dict(r) for r in conn.execute("SELECT * FROM accounts ORDER BY id ASC").fetchall()]
                    for a in out["accounts"]:
                        for sensitive in ("cookie", "cookies", "token", "password", "proxy_pass"):
                            if sensitive in a:
                                a[sensitive] = "***" if a[sensitive] else ""
                if "projects" in tables:
                    out["projects"] = [dict(r) for r in conn.execute("SELECT * FROM projects ORDER BY id ASC").fetchall()]
                if "settings" in tables:
                    out["settings"] = [dict(r) for r in conn.execute("SELECT * FROM settings").fetchall()]
                if "tasks" in tables:
                    out["taskCounts"] = {
                        str(r["status"]): int(r["cnt"])
                        for r in conn.execute("SELECT status, COUNT(*) as cnt FROM tasks GROUP BY status").fetchall()
                    }
                    trows = conn.execute(
                        "SELECT id, project_id, stt, name, type, status, progress, account_id, attempts, message, error, thread_url, created_at, updated_at "
                        "FROM tasks ORDER BY id DESC LIMIT 35"
                    ).fetchall()
                    out["tasks"] = [dict(r) for r in trows]
                conn.close()
            except Exception as exc:
                out["dbError"] = str(exc)

        # Discover real Muse Studio HTTP routes from its served UI HTML/JS (read-only)
        try:
            import re as _re
            with urllib.request.urlopen(f"{base_url}/", timeout=3.0) as resp:
                html_txt = resp.read().decode("utf-8", errors="replace")[:40000]
            found_routes = set(_re.findall(r"/api/[a-zA-Z0-9_/\-\$\{\}]+", html_txt))
            for sm in _re.findall(r'src="([^"]+\.js[^"]*)"', html_txt)[:5]:
                jurl = sm if sm.startswith("http") else f"{base_url}/{sm.lstrip('/')}"
                try:
                    with urllib.request.urlopen(jurl, timeout=3.0) as jr:
                        jtxt = jr.read().decode("utf-8", errors="replace")[:180000]
                    found_routes.update(_re.findall(r"/api/[a-zA-Z0-9_/\-\$\{\}]+", jtxt))
                except Exception:
                    pass
            out["discoveredRoutes"] = sorted(r for r in found_routes if any(k in r.lower() for k in ("run", "start", "queue", "task", "pause", "resume", "stop", "worker", "gen", "acc")))[:80]
        except Exception as exc:
            out["discoveredRoutesError"] = str(exc)[:140]

        for ep in ("/api/state", "/api/tasks?limit=3", "/api/run/status", "/api/queue/status", "/api/worker/status"):
            try:
                with urllib.request.urlopen(f"{base_url}{ep}", timeout=3.0) as resp:
                    txt = resp.read().decode("utf-8", errors="replace")[:4000]
                    out["httpProbes"][ep] = {"status": resp.status, "body": txt}
            except Exception as exc:
                out["httpProbes"][ep] = {"error": str(exc)[:160]}

        data_dir = os.path.dirname(self.db.db_path)
        try:
            logs = [fn for fn in os.listdir(data_dir) if fn.startswith("worker_") and fn.endswith(".log")]
            logs.sort(key=lambda fn: os.path.getmtime(os.path.join(data_dir, fn)), reverse=True)
            for fn in logs[:6]:
                fp = os.path.join(data_dir, fn)
                with open(fp, "r", encoding="utf-8", errors="replace") as lf:
                    out["workerLogs"][fn] = {
                        "mtime": datetime.fromtimestamp(os.path.getmtime(fp)).isoformat(),
                        "tail": lf.read()[-1400:],
                    }
        except Exception as exc:
            out["workerLogsError"] = str(exc)
        return out

    async def handle_muse_diagnostics_get(self, request: web.Request) -> web.Response:
        if not self._is_root_architect(request):
            return web.json_response({"ok": False, "error": "Chỉ Chủ tịch / Vũ CTO được xem chẩn đoán Muse."}, status=403)
        data = await asyncio.to_thread(self._read_muse_diagnostics_sync)
        return web.json_response(data)

    def format_kien_muse_report(self, data: dict, *, trigger: str = "morning", rec_title: str = "") -> tuple[str, bool]:
        connected = bool(data.get("connected"))
        accounts = list(data.get("worker5") or data.get("allAccounts") or [])
        if not connected:
            if trigger == "render_error" and rec_title:
                msg = (
                    f"Sếp ơi, trong lúc sản xuất tập «{rec_title}», em (Kiên Quay AI) kiểm tra thấy "
                    f"Xưởng Phim Muse trên Máy Chủ đang bị tắt hoặc mất kết nối nên không tạo được hình/video.\n"
                    f"Em đã báo Khang Kỹ Thuật kiểm tra mở lại giúp rồi ạ."
                )
            elif trigger == "morning":
                msg = (
                    "Chào buổi sáng Sếp! Em (Kiên Quay AI) vừa kiểm tra đầu ngày thì thấy Xưởng Phim Muse trên Máy Chủ "
                    "hiện chưa mở. Sếp kiểm tra mở Xưởng Phim Muse giúp em để xưởng sẵn sàng sản xuất video ạ."
                )
            else:
                msg = (
                    "Dạ Sếp, em (Kiên Quay AI) vừa kiểm tra thì thấy Xưởng Phim Muse trên Máy Chủ hiện đang tắt "
                    "hoặc chưa phản hồi. Sếp mở lại Xưởng Phim Muse giúp em nhé."
                )
            return msg, True

        if not accounts:
            msg = (
                "Sếp ơi, em (Kiên Quay AI) kiểm tra Xưởng Phim Muse trên Máy Chủ nhưng hiện chưa thấy "
                "tài khoản Muse nào đang bật để sản xuất video. Sếp mở Trạm 2 → nút «🎬 Tài khoản Muse» kiểm tra giúp em nhé."
            )
            return msg, True

        ok_list = [a for a in accounts if a.get("loggedIn")]
        warn_list = [a for a in accounts if not a.get("loggedIn")]
        lines: list[str] = []
        for a in accounts:
            name = str(a.get("name") or "Tài khoản Muse")
            st_txt = str(a.get("status") or "Cần kiểm tra")
            tstats = a.get("recentTasks") or {}
            done_c = int(tstats.get("done") or 0)
            run_c = int(tstats.get("running") or 0)
            err_c = int(tstats.get("error") or 0)
            parts = []
            if done_c:
                parts.append(f"hoàn thành {done_c} lượt")
            if run_c:
                parts.append(f"đang chạy {run_c} lượt")
            if err_c:
                parts.append(f"lỗi {err_c} lượt")
            detail_s = f" ({', '.join(parts)})" if parts else ""
            icon = "🟢" if a.get("loggedIn") else "🟡"
            lines.append(f"• {name}: {icon} {st_txt}{detail_s}")

        body = "\n".join(lines)
        has_issues = len(warn_list) > 0
        if trigger == "render_error":
            film_s = f"tập «{rec_title}»" if rec_title else "video"
            if has_issues:
                warn_names = ", ".join(str(a.get("name") or "") for a in warn_list)
                head = (
                    f"Sếp ơi, trong lúc sản xuất {film_s} vừa gặp lỗi không tạo được cảnh. "
                    f"Em (Kiên Quay AI) kiểm tra nhanh thì thấy {warn_names} đang có vấn đề:"
                )
            else:
                head = (
                    f"Sếp ơi, quá trình sản xuất {film_s} vừa bị gián đoạn giữa chừng. "
                    f"Em (Kiên Quay AI) kiểm tra lại tình trạng {len(accounts)} tài khoản Muse hiện tại:"
                )
            tail = "\nSếp bấm nút «🎬 Tài khoản Muse» ở Trạm 2 để xem hoặc mở kiểm tra trực tiếp trên Máy Chủ ạ."
            return f"{head}\n{body}{tail}", True

        if trigger == "live_watch":
            warn_names = ", ".join(str(a.get("name") or "") for a in warn_list)
            head = (
                f"Sếp ơi, trong lúc xưởng đang chạy sản xuất video, em (Kiên Quay AI) phát hiện "
                f"{warn_names} đang gặp trục trặc (bị treo hoặc báo lỗi):"
            )
            tail = "\nSếp kiểm tra nhanh giúp em ở nút «🎬 Tài khoản Muse» tại Trạm 2 để tránh chậm tiến độ nhé."
            return f"{head}\n{body}{tail}", True

        if trigger == "morning":
            if has_issues:
                head = (
                    f"Chào buổi sáng Sếp! Em (Kiên Quay AI) vừa kiểm tra toàn bộ {len(accounts)} tài khoản Muse đầu ngày — "
                    f"{len(ok_list)} tài khoản đang chạy tốt, còn {len(warn_list)} tài khoản cần Sếp xem lại giúp em:"
                )
                tail = "\nSếp bấm nút «🎬 Tài khoản Muse» ở Trạm 2 để mở kiểm tra nhanh các tài khoản màu vàng nhé."
            else:
                head = (
                    f"Chào buổi sáng Sếp! Em (Kiên Quay AI) vừa kiểm tra toàn bộ {len(accounts)} tài khoản Muse đầu ngày — "
                    f"tất cả đều đang hoạt động tốt, sẵn sàng sản xuất video ạ:"
                )
                tail = ""
            return f"{head}\n{body}{tail}", has_issues

        if has_issues:
            head = (
                f"Dạ Sếp, em (Kiên Quay AI) vừa kiểm tra trực tiếp {len(accounts)} tài khoản Muse trên Máy Chủ — "
                f"{len(ok_list)} tài khoản chạy tốt, {len(warn_list)} tài khoản cần kiểm tra lại:"
            )
            tail = "\nSếp có thể bấm nút «🎬 Tài khoản Muse» ở Trạm 2 để mở kiểm tra ngay ạ."
        else:
            head = (
                f"Dạ Sếp, em (Kiên Quay AI) vừa kiểm tra trực tiếp {len(accounts)} tài khoản Muse trên Máy Chủ — "
                f"tất cả đều đang hoạt động ổn định ạ:"
            )
            tail = ""
        return f"{head}\n{body}{tail}", has_issues

    async def _kien_report_muse_accounts(
        self,
        *,
        trigger: str = "morning",
        rec_title: str = "",
        extra_reason: str = "",
        channel: str = "2",
    ) -> dict:
        data = await asyncio.to_thread(self._read_muse_accounts_sync)
        msg_text, has_issues = self.format_kien_muse_report(data, trigger=trigger, rec_title=rec_title)
        now_iso = utc_now_iso()
        state = self.db.load_state_dict()
        entry = {
            "id": "m-" + uuid.uuid4().hex[:8],
            "channel": str(channel),
            "by": "Kiên Quay AI",
            "staffKey": "tuan",
            "text": msg_text,
            "t": now_iso,
            "aiGenerated": True,
        }
        chats = state.setdefault("roomChats", {})
        bucket = list(chats.get(str(channel)) or [])
        bucket.append(entry)
        chats[str(channel)] = bucket[-80:]
        self.db.save_state_dict(state)
        await self.broadcast(
            "room_chat",
            {
                "room": str(channel),
                "id": entry["id"],
                "by": "Kiên Quay AI",
                "staffKey": "tuan",
                "seatId": STAFF_SEAT_ID.get("tuan", ""),
                "text": msg_text,
                "t": now_iso,
                "aiGenerated": True,
            },
        )
        if has_issues or trigger in ("morning", "render_error", "live_watch"):
            try:
                title_n = (
                    "Kiên Quay AI · Báo cáo tài khoản Muse đầu ngày"
                    if trigger == "morning"
                    else "Kiên Quay AI · Cảnh báo tài khoản Muse khi sản xuất"
                )
                await self.broadcast(
                    "incident_alert",
                    {
                        "id": entry["id"],
                        "channel": str(channel),
                        "staff": "Kiên Quay AI",
                        "title": title_n,
                        "summary": msg_text.splitlines()[0][:180],
                        "severity": "warning" if has_issues else "info",
                    },
                )
            except Exception:
                pass
        return {"ok": True, "hasIssues": has_issues, "message": msg_text}

    async def _kien_morning_muse_check_loop(self) -> None:
        await asyncio.sleep(18.0)
        last_live_alert_ts = 0.0
        last_live_sig = ""
        while True:
            try:
                now_local = datetime.now()
                today_str = now_local.strftime("%Y-%m-%d")
                last_morning = str(self.db.get_kv("kienLastMorningMuseCheckDate", "") or "")
                if last_morning != today_str and now_local.hour >= 6:
                    await self._kien_report_muse_accounts(trigger="morning", channel="2")
                    self.db.set_kv("kienLastMorningMuseCheckDate", today_str)
                else:
                    rq_sum = self.render_queue.get_summary()
                    if int(rq_sum.get("runningCount") or 0) > 0:
                        data = await asyncio.to_thread(self._read_muse_accounts_sync)
                        accounts = list(data.get("worker5") or data.get("allAccounts") or [])
                        bad = [
                            a for a in accounts
                            if (not data.get("connected"))
                            or int((a.get("recentTasks") or {}).get("error") or 0) > 0
                            or (not a.get("loggedIn") and int((a.get("recentTasks") or {}).get("running") or 0) > 0)
                        ]
                        if (not data.get("connected")) or bad:
                            sig = "offline" if not data.get("connected") else ",".join(
                                f"{a.get('id')}:{a.get('status')}" for a in bad
                            )
                            now_ts = time.time()
                            if sig != last_live_sig or (now_ts - last_live_alert_ts) >= 1800.0:
                                await self._kien_report_muse_accounts(trigger="live_watch", channel="2")
                                last_live_sig = sig
                                last_live_alert_ts = now_ts
            except asyncio.CancelledError:
                break
            except Exception:
                pass
            await asyncio.sleep(600.0)

    # --- Phase 2 v2.2: Room Dialogue Bus + Cloudflare Tunnel + Telegram 1-Tap Bridge ---
    async def _append_ai_room_chat(
        self,
        room_idx: int,
        staff_key: str,
        author_label: str,
        text: str,
        handoff_to: str | None = None,
    ) -> None:
        now_iso = utc_now_iso()
        state = self.db.load_state_dict()
        rm_str = str(room_idx)
        chats = state.setdefault("roomChats", {})
        lst = list(chats.get(rm_str) or [])
        entry = {"by": author_label, "text": text, "t": now_iso, "aiGenerated": True}
        if handoff_to:
            entry["handoffTo"] = handoff_to
        lst.append(entry)
        chats[rm_str] = lst[-40:]
        self.db.save_state_dict(state)
        await self.broadcast(
            "room_chat",
            {
                "room": rm_str,
                "by": author_label,
                "staffKey": staff_key,
                "seatId": STAFF_SEAT_ID.get(staff_key, ""),
                "text": text,
                "aiGenerated": True,
                "handoffTo": handoff_to or "",
            },
        )
        if handoff_to and handoff_to in STAFF_KEYS:
            to_room = STAFF_HOME_ROOM.get(handoff_to, room_idx)
            await self.broadcast(
                "staff_handoff",
                {
                    "fromKey": staff_key,
                    "toKey": handoff_to,
                    "fromSeatId": STAFF_SEAT_ID.get(staff_key, ""),
                    "toSeatId": STAFF_SEAT_ID.get(handoff_to, ""),
                    "fromRoom": room_idx,
                    "toRoom": to_room,
                    "fromName": author_label,
                    "toName": STAFF_LABELS.get(handoff_to, handoff_to),
                    "recordId": "",
                    "label": f"{author_label} ⇄ {STAFF_LABELS.get(handoff_to, handoff_to)}",
                    "text": text,
                },
            )

    async def _run_room_dialogue_bg(
        self,
        room_idx: int,
        sender_name: str,
        sender_key: str,
        user_text: str,
        participants: list[str],
    ) -> None:
        try:
            await run_bounded_room_dialogue(
                room_idx=room_idx,
                sender_name=sender_name,
                sender_key=sender_key,
                user_text=user_text,
                participants=participants,
                nhan_su_dir=self.nhan_su_dir,
                agy_engine=self.agy,
                memory_manager=self.memory,
                load_state_fn=self.db.load_state_dict,
                append_ai_chat_fn=self._append_ai_room_chat,
            )
        except Exception as exc:
            self.db.log_audit("room_bus", "dialogue_error", str(exc)[:200])

    async def _on_tunnel_changed(self, status_payload: dict) -> None:
        await self.broadcast("tunnel_updated", status_payload)

    def _build_telegram_status_summary(self) -> str:
        state = self.db.load_state_dict()
        keys = [r for r in (state.get("records") or []) if r.get("kind") == "key"]
        c = {s: sum(1 for r in keys if int(r.get("stage", 0)) == s) for s in range(7)}
        return (
            f"📊 Sàn Kanban hiện tại ({len(keys)} hồ sơ):\n"
            f"• Phòng 1 Nghiên cứu: {c[0]} | Chờ CEO (Stage 1): {c[1]}\n"
            f"• Phòng 2 Sản xuất: {c[2]} | Phòng 3 Kiểm duyệt: {c[3]}\n"
            f"• Phòng 4 Chờ đăng: {c[4]} | Phòng 5 Đo 24h/72h: {c[5]} | Chốt 72h: {c[6]}"
        )

    async def _handle_telegram_callback(self, act_code: str, rec_id: str, actor: str) -> tuple[bool, str]:
        if act_code.startswith("inc_"):
            action_id = act_code[4:]
            ok, msg, _ = await self.healer.handle_human_action(
                incident_id=rec_id,
                action_id=action_id,
                human_role="local_console",
                human_label="Chủ tịch (Telegram)",
            )
            return ok, msg
        now_iso = utc_now_iso()
        vn_date = datetime.now(VN_TZ).strftime("%Y-%m-%d")
        state = self.db.load_state_dict()
        recs = state["records"]
        idx = next((i for i, r in enumerate(recs) if r.get("id") == rec_id), -1)
        if idx < 0:
            return False, f"Không tìm thấy hồ sơ {rec_id}."
        target = recs[idx]
        cur_stg = int(target.get("stage", -1))

        if act_code == "approve1":
            if cur_stg != 1:
                return False, f"Hồ sơ {rec_id} đã chuyển sang Stage {cur_stg}."
            mkt = str(target.get("market") or "Việt Nam")
            if not target.get("page"):
                def_pg = "US Family Drama Shorts" if mkt == "Nước ngoài" else "VN Phim Gia Đình"
                target["page"] = def_pg
                target["pageSlug"] = self._ensure_film_page_structure(def_pg, mkt)
            prod = "Khôi Biên kịch Mỹ" if mkt == "Nước ngoài" else "Hạnh Biên kịch Việt"
            target["producer"] = prod
            updated, _ = compute_stage_transition(target, "forward", feedback="[Telegram 1-Chạm] Chủ dự án duyệt sản xuất.", date_tag=vn_date)
            updated.setdefault("history", []).append({"t": now_iso, "msg": f"Chủ dự án duyệt 1 chạm qua Telegram → giao {prod}"})
            recs[idx] = updated
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"id": rec_id, "stage": 2, "event": "telegram_approve1"})
            to_k = "khoi" if mkt == "Nước ngoài" else "hanh"
            await self.broadcast(
                "staff_handoff",
                {
                    "fromKey": "linh",
                    "toKey": to_k,
                    "fromSeatId": STAFF_SEAT_ID["linh"],
                    "toSeatId": STAFF_SEAT_ID[to_k],
                    "fromRoom": 0,
                    "toRoom": 2,
                    "fromName": "Linh CEO (Telegram)",
                    "toName": prod,
                    "recordId": rec_id,
                    "label": f"Telegram Duyệt [{rec_id}]",
                    "text": f"@{prod}: Chủ dự án vừa bấm Duyệt 1 chạm từ Telegram cho [{rec_id}]!",
                },
            )
            if os.environ.get("HALICHI_DISABLE_MUSE") != "1":
                asyncio.create_task(self._trigger_room2_relay_bg(no_muse=True))
            return True, f"Đã duyệt {rec_id} chuyển sang Phòng 2 ({prod} · chờ Sản xuất rà thoại)."

        if act_code == "back1":
            if cur_stg != 1:
                return False, f"Hồ sơ {rec_id} không còn ở Stage 1."
            updated, _ = compute_stage_transition(target, "back", feedback="[Telegram] Yêu cầu làm rõ lại Hook 3s.", date_tag=vn_date)
            updated.setdefault("history", []).append({"t": now_iso, "msg": "Chủ dự án trả về Phòng Nghiên cứu qua Telegram"})
            recs[idx] = updated
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"id": rec_id, "stage": 0, "event": "telegram_back1"})
            return True, f"Đã trả {rec_id} về Phòng 1 bổ sung Hook."

        if act_code == "approve3":
            if cur_stg != 3:
                return False, f"Hồ sơ {rec_id} đã ở Stage {cur_stg}."
            updated, _ = compute_stage_transition(target, "forward", feedback="[Telegram 1-Chạm] Duyệt xuất bản tự động.", date_tag=vn_date)
            await asyncio.to_thread(self._stage_record_at_gate2, updated, recs, "human_ceo_telegram")
            if self.role_auth._state.get("autoAdvanceStage4To5"):
                updated, _ = compute_stage_transition(
                    updated, "forward", feedback="[Tự động] Chuyển thẳng sang Phòng 5 sau khi xuất ngăn đăng.", date_tag=vn_date
                )
            updated.setdefault("history", []).append({"t": now_iso, "msg": "Duyệt Cổng 2 qua Telegram → xuất sang ngăn san-sang-dang/"})
            recs[idx] = updated
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"id": rec_id, "stage": updated.get("stage", 4), "event": "telegram_approve3"})
            return True, f"Đã duyệt {rec_id} xuất sang ngăn san-sang-dang/."

        if act_code == "back3":
            if cur_stg != 3:
                return False, f"Hồ sơ {rec_id} không còn ở Stage 3."
            note = "[Lỗi Hậu kỳ] Chủ dự án trả sửa từ Telegram: Kiểm tra lại nhịp cắt 3s đầu và âm lượng."
            updated, lesson_ev = compute_stage_transition(target, "back", feedback=note, date_tag=vn_date)
            updated.setdefault("history", []).append({"t": now_iso, "msg": "Trả sửa từ Telegram về Phòng Sản xuất"})
            recs[idx] = updated
            self.db.save_state_dict(state)
            if lesson_ev:
                self.memory.append_rule(lesson_ev["actor"], lesson_ev["tier"], lesson_ev["target"], lesson_ev["lesson"], event_kind="qa_return_learned")
            await self.broadcast("state_updated", {"id": rec_id, "stage": 2, "event": "telegram_back3"})
            return True, f"Đã trả sửa {rec_id} về {updated.get('producer')} (substep {updated.get('substep')})."

        if act_code in ("dec_cont", "dec_pivot", "dec_stop"):
            if cur_stg != 6 or target.get("decision"):
                return False, f"Hồ sơ {rec_id} đã chốt hoặc chưa ở Stage 6."
            dec_map = {"dec_cont": "Làm tiếp", "dec_pivot": "Đổi góc", "dec_stop": "Dừng"}
            dec = dec_map[act_code]
            direction_txt = f"Chốt 1 chạm qua Telegram ({dec})"
            target["decision"] = dec
            target["direction"] = direction_txt
            target["rev"] = int(target.get("rev") or 1) + 1
            target.setdefault("history", []).append({"t": now_iso, "msg": f"Chốt vòng 72h qua Telegram: {dec}"})
            if dec in ("Làm tiếp", "Đổi góc") and not target.get("childId"):
                child_id = "HL-" + uuid.uuid4().hex[:8].upper()
                mkt = str(target.get("market") or "Việt Nam")
                res_person = "Minh Xu hướng Việt" if mkt == "Việt Nam" else "Vân Xu hướng Ngoại"
                def_prod = "Khôi Biên kịch Mỹ" if mkt == "Nước ngoài" else "Hạnh Biên kịch Việt"
                child_rec = {
                    "id": child_id,
                    "parentId": target["id"],
                    "kind": "key",
                    "rev": 1,
                    "stage": 0,
                    "title": f"{target.get('title')} | Tập tiếp",
                    "market": mkt,
                    "page": target.get("page") or "",
                    "pageSlug": target.get("pageSlug") or "",
                    "filmDuration": target.get("filmDuration") or "full_20",
                    "scriptMode": target.get("scriptMode") or "antigravity_ai",
                    "researcher": res_person,
                    "producer": def_prod,
                    "source": target.get("link") or "",
                    "observed": vn_date,
                    "notes": f"Từ báo cáo 72h [{target['id']}] ({dec}): {direction_txt}",
                    "format": "Video",
                    "versions": [],
                    "history": [{"t": now_iso, "msg": f"Khởi tạo tập tiếp từ quyết định Telegram '{dec}'"}],
                }
                target["childId"] = child_id
                recs.insert(0, child_rec)
            self.db.save_state_dict(state)
            self.memory.record_72h_outcome_lesson(target, dec, direction_txt)
            await self.broadcast("state_updated", {"id": rec_id, "stage": 6, "event": "telegram_decision", "childId": target.get("childId")})
            return True, f"Đã chốt vòng lặp 72h cho {rec_id}: {dec}."

        return False, f"Lệnh callback không hợp lệ: {act_code}"

    async def handle_tunnel_get(self, request: web.Request) -> web.Response:
        return web.json_response(self.tunnel.get_status(include_pin=self._is_ceo_admin(request)))

    async def handle_tunnel_post(self, request: web.Request) -> web.Response:
        if not self._is_ceo_admin(request):
            return web.json_response(
                {"ok": False, "error": "Chỉ Chủ dự án hoặc Linh CEO được bật/tắt Đường truyền Team."},
                status=403,
            )
        body = await request.json()
        act = str(body.get("action") or "save")
        if "accessPin" in body:
            cand_acc_pin = str(body["accessPin"] or "").strip()
            if cand_acc_pin and self.role_auth.verify_role_pin(cand_acc_pin) is not None:
                raise ValueError("Mã PIN Tunnel khách xem không được trùng với 3 Mã PIN Máy Con.")
        if any(k in body for k in ("requirePin", "accessPin", "namedTunnelToken", "customDomain")):
            self.tunnel.update_settings(
                require_pin=body.get("requirePin") if "requirePin" in body else None,
                access_pin=str(body["accessPin"]) if "accessPin" in body else None,
                named_token=str(body["namedTunnelToken"]) if "namedTunnelToken" in body else None,
                custom_domain=str(body["customDomain"]) if "customDomain" in body else None,
            )
        try:
            if act == "start":
                st = await self.tunnel.start(auto_install=bool(body.get("autoInstall", True)))
            elif act == "stop":
                st = await self.tunnel.stop()
            elif act == "install":
                await self.tunnel.install_binary()
                st = self.tunnel.get_status(include_pin=True)
            else:
                st = self.tunnel.get_status(include_pin=True)
            await self.broadcast("tunnel_updated", self.tunnel.get_status(include_pin=False))
            return web.json_response(st)
        except Exception as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=500)

    async def _reconcile_outbox_once(self) -> list[dict]:
        state = self.db.load_state_dict()
        events = await asyncio.to_thread(reconcile_published_folders, state, self.pages_write_root)
        if events:
            self.db.save_state_dict(state)
            for ev in events:
                await self.broadcast("state_updated", {"id": ev["recordId"], "stage": 5, "event": "outbox_published"})
        return events

    async def _outbox_watcher_loop(self) -> None:
        while True:
            await asyncio.sleep(30)
            try:
                await self._reconcile_outbox_once()
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                self.db.log_audit("outbox_watcher", "reconcile_error", str(exc)[:200])

    async def handle_publish_webhook(self, request: web.Request) -> web.Response:
        secret_hdr = (request.headers.get("X-Halichi-Webhook-Secret") or "").strip()
        h_role = self._resolve_request_human_role(request)
        if not self.role_auth.verify_webhook_secret(secret_hdr) and h_role not in ("human_ceo", "human_qa", "local_console"):
            return web.json_response({"ok": False, "error": "Thiếu hoặc sai mã X-Halichi-Webhook-Secret."}, status=401)
        body = await request.json()
        rec_id = str(body.get("id") or body.get("recordId") or "").strip()
        pub_url = str(body.get("link") or body.get("publishedUrl") or "").strip()
        state = self.db.load_state_dict()
        recs = state["records"]
        idx = next((i for i, r in enumerate(recs) if r.get("id") == rec_id), -1)
        if idx < 0:
            return web.json_response({"ok": False, "error": f"Không tìm thấy hồ sơ {rec_id}"}, status=404)
        rec = recs[idx]
        if int(rec.get("stage", -1)) == 4:
            if pub_url:
                rec["link"] = pub_url
            rec["actual"] = datetime.now(VN_TZ).strftime("%Y-%m-%dT%H:%M")
            slug = str(rec.get("pageSlug") or "")
            out_f = str(rec.get("outboxStagedFolder") or rec.get("itemFolder") or "")
            if slug and out_f:
                san_f = os.path.join(self.pages_write_root, slug, "03-noi-dung", "san-sang-dang", out_f)
                da_f = os.path.join(self.pages_write_root, slug, "03-noi-dung", "da-dang", out_f)
                if os.path.isdir(san_f):
                    os.makedirs(os.path.dirname(da_f), exist_ok=True)
                    if os.path.isdir(da_f):
                        shutil.rmtree(da_f, ignore_errors=True)
                    shutil.move(san_f, da_f)
                rec["folderState"] = "da-dang"
                for uf in ("draft", "subs", "thumb"):
                    if rec.get(uf):
                        rec[uf] = str(rec[uf]).replace("/san-sang-dang/", "/da-dang/").replace("/cho-duyet/", "/da-dang/")
            updated, _ = compute_stage_transition(
                rec, "forward", feedback="[Webhook] Xác nhận đã xuất bản tự động.", date_tag=datetime.now(VN_TZ).strftime("%Y-%m-%d")
            )
            updated.setdefault("history", []).append({"t": utc_now_iso(), "msg": f"Webhook xác nhận đã đăng: {pub_url or 'OK'}"})
            recs[idx] = updated
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"id": rec_id, "stage": 5, "event": "publish_webhook"})
        return web.json_response({"ok": True, "id": rec_id, "stage": recs[idx].get("stage")})

    async def handle_render_queue_get(self, request: web.Request) -> web.Response:
        return web.json_response(self.render_queue.get_summary())

    async def handle_render_queue_post(self, request: web.Request) -> web.Response:
        actor = self._resolve_request_actor(request) or "viewer"
        h_role = self._resolve_request_human_role(request)
        if h_role == "viewer" or actor == "viewer":
            return web.json_response({"ok": False, "error": "Khách xem không được thao tác Hàng đợi Quay."}, status=403)
        if h_role == "human_qa":
            return web.json_response(
                {"ok": False, "error": "Chỉ Máy Con 2 (Sản xuất) hoặc Tổng Chỉ Huy được điều khiển Hàng đợi Quay."},
                status=403,
            )
        body = await request.json()
        act = str(body.get("action") or "enqueue").strip().lower()
        target_id = str(body.get("id") or body.get("jobId") or "").strip()
        if act == "cancel":
            cancelled = self.render_queue.cancel(target_id)
            await self.broadcast("render_queue_updated", self.render_queue.get_summary())
            return web.json_response({"ok": True, "cancelled": cancelled, **self.render_queue.get_summary()})
        state = self.db.load_state_dict()
        rec = next((r for r in state["records"] if r.get("id") == target_id), None)
        if not rec:
            return web.json_response({"ok": False, "error": f"Không tìm thấy hồ sơ {target_id}."}, status=404)
        if is_excluded_news_page(str(rec.get("page") or "")) or is_excluded_news_page(str(rec.get("pageSlug") or "")):
            return web.json_response({"ok": False, "error": "Kênh tin tức không được phép vào Hàng đợi Quay."}, status=400)
        if int(rec.get("stage", 0)) < 2 and not self._is_ceo_admin(request):
            return web.json_response(
                {"ok": False, "error": "Hồ sơ chưa được duyệt qua Cổng 1 (Stage 2), không thể đưa vào Hàng đợi Quay."},
                status=400,
            )
        allow_fb = bool(body.get("allowFallback", False))
        job = self._spawn_muse_worker(target_id, allow_fallback=allow_fb, requested_by=actor)
        await self.broadcast("render_queue_updated", self.render_queue.get_summary())
        return web.json_response({"ok": True, "job": job, **self.render_queue.get_summary()})

    async def execute_cto_git_pull(self) -> str:
        def _pull_sync() -> str:
            proc = subprocess.run(
                ["git", "pull", "--rebase", "--autostash", "origin", "main"],
                cwd=self.hq_root,
                capture_output=True,
                text=True,
                timeout=35,
            )
            import sync_docs
            synced = sync_docs.sync_public_to_docs()
            self.memory.sync_all_from_disk()
            self.wiki.sync_from_disk()
            head, branch = read_git_head_summary(self.hq_root)
            out = (proc.stdout or proc.stderr or "Đã đồng bộ").strip().splitlines()
            tail = out[-1] if out else "OK"
            return f"{branch} @ {head} · {tail} (đồng bộ {len(synced)} mục docs/)"
        return await asyncio.to_thread(_pull_sync)

    async def handle_chat_send(self, request: web.Request) -> web.Response:
        h_role = self._resolve_request_human_role(request)
        actor = self._resolve_request_actor(request) or "viewer"
        if h_role == "viewer" or actor == "viewer":
            return web.json_response({"ok": False, "error": "Khách xem không có quyền gửi lệnh điều hành."}, status=403)
        body = await request.json()
        res = await self.javis_chat.process_chat_message(
            channel=str(body.get("channel") or "hq"),
            text=str(body.get("text") or ""),
            human_role=h_role,
            actor_key=actor,
            is_root_architect=self._is_root_architect(request),
            sender_display=str(body.get("senderDisplay") or "").strip() or None,
        )
        return web.json_response(res, status=200 if res.get("ok") else 400)

    def _build_cto_diagnostics(self) -> dict:
        head, branch = read_git_head_summary(self.hq_root)
        mem_ov = self.memory.get_overview()
        state = self.db.load_state_dict()
        return {
            "ok": True,
            "gitHead": head,
            "gitBranch": branch,
            "serverAccess": self.role_auth.get_public_summary(include_pins=True, include_cto_pin=True, port=self.port),
            "renderQueue": self.render_queue.get_summary(),
            "aiEngine": self.agy.get_status(state.get("aiConfig")),
            "memorySummary": {"totalDocs": mem_ov["totalDocs"], "totalRules": mem_ov["totalRules"]},
            "activeSessionsCount": len(self.sessions),
        }

    async def handle_guide_get(self, request: web.Request) -> web.Response:
        """Serves HUONG-DAN-SU-DUNG-VAN-PHONG-AO.md live for the in-app visual user guide."""
        guide_path = os.path.join(self.hq_root, "HUONG-DAN-SU-DUNG-VAN-PHONG-AO.md")
        if not os.path.isfile(guide_path):
            return web.json_response({"ok": False, "error": "Chưa tìm thấy tệp Cẩm nang hướng dẫn."}, status=404)
        try:
            with open(guide_path, "r", encoding="utf-8") as f:
                md_text = f.read()
            md_text = md_text.replace("](./docs/huong-dan/", "](/huong-dan/")
            md_text = md_text.replace("](docs/huong-dan/", "](/huong-dan/")
            mtime = datetime.fromtimestamp(os.path.getmtime(guide_path), tz=timezone.utc).isoformat()
            return web.json_response({
                "ok": True,
                "title": "Cẩm nang sử dụng Văn phòng ảo",
                "source": "HUONG-DAN-SU-DUNG-VAN-PHONG-AO.md",
                "updatedAt": mtime,
                "markdown": md_text,
            })
        except Exception as exc:
            return web.json_response({"ok": False, "error": f"Không đọc được Cẩm nang: {exc}"}, status=500)

    async def handle_cto_ops_get(self, request: web.Request) -> web.Response:
        if not self._is_root_architect(request):
            return web.json_response(
                {"ok": False, "error": "Chỉ Ghế Chủ tịch (Máy Chủ) hoặc Giám đốc Công nghệ Vũ (CTO) được truy cập Quản trị Hệ thống."},
                status=403,
            )
        return web.json_response(self._build_cto_diagnostics())

    async def handle_cto_ops_post(self, request: web.Request) -> web.Response:
        if not self._is_root_architect(request):
            return web.json_response(
                {"ok": False, "error": "Chỉ Ghế Chủ tịch (Máy Chủ) hoặc Giám đốc Công nghệ Vũ (CTO) được can thiệp hệ thống."},
                status=403,
            )
        body = await request.json() if request.can_read_body else {}
        act = str(body.get("action") or "status").strip().lower()
        if act == "status":
            return web.json_response(self._build_cto_diagnostics())
        if act == "git_pull":
            msg = await self.execute_cto_git_pull()
            return web.json_response({"ok": True, "message": msg, **self._build_cto_diagnostics()})
        if act == "sync_docs":
            import sync_docs
            synced = await asyncio.to_thread(sync_docs.sync_public_to_docs)
            self.memory.sync_all_from_disk()
            self.wiki.sync_from_disk()
            return web.json_response({"ok": True, "message": f"Đã đồng bộ {len(synced)} mục public/ -> docs/ và nạp lại Bộ nhớ.", **self._build_cto_diagnostics()})
        if act == "reset_muse_queue":
            import sqlite3
            cancelled_jobs = 0
            cleared_muse_tasks = 0
            dismissed_incs = 0
            reset_recs = 0
            rq_now = self.render_queue.get_summary(limit=50)
            for j in rq_now.get("jobs") or []:
                if j.get("status") == "queued":
                    if self.render_queue.cancel(str(j.get("jobId") or "")):
                        cancelled_jobs += 1
            # Mark stuck running render job failed/cancelled so queue stops looping
            try:
                with self.render_queue._lock, self.render_queue._connect() as conn:
                    conn.execute(
                        "UPDATE render_jobs SET status='cancelled', finished_at=?, error_msg='Dọn vòng lặp theo lệnh CTO' WHERE status IN ('queued','running')",
                        (utc_now_iso(),),
                    )
                    conn.commit()
            except Exception:
                pass
            # Terminate any orphaned muse_film_worker.py processes BEFORE cleaning Muse DB
            killed_workers = 0
            if os.name == "nt":
                try:
                    ps_kill = (
                        "$procs = Get-CimInstance Win32_Process -Filter \"Name='python.exe' OR Name='pythonw.exe'\" -ErrorAction SilentlyContinue; "
                        "$c = 0; "
                        "foreach ($p in $procs) { "
                        "  if ($p.CommandLine -and $p.CommandLine.Contains('muse_film_worker.py')) { "
                        "    Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue; $c++ "
                        "  } "
                        "}; Write-Output $c"
                    )
                    res_k = subprocess.run(
                        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_kill],
                        capture_output=True, text=True, timeout=12, creationflags=0x08000000,
                    )
                    for ln in (res_k.stdout or "").splitlines():
                        if ln.strip().isdigit():
                            killed_workers = int(ln.strip())
                except Exception:
                    pass
            # Clean stuck VP-% queued tasks in muse_studio.db
            try:
                st_m = await asyncio.to_thread(self._check_muse_connection_sync, False)
                mdb = str(st_m.get("dbPath") or "")
                if mdb and os.path.isfile(mdb):
                    conn = sqlite3.connect(mdb, timeout=15)
                    cur = conn.execute("DELETE FROM tasks WHERE name LIKE 'VP-%' AND status IN ('queued','error','running')")
                    cleared_muse_tasks = int(cur.rowcount or 0)
                    conn.commit()
                    conn.close()
            except Exception:
                pass
            # Dismiss looping auto_healing RENDER_JOB_FAILED incidents and reset stuck autoJobStatus
            st_db = self.db.load_state_dict()
            now_iso = utc_now_iso()
            for inc in st_db.get("incidents") or []:
                if isinstance(inc, dict) and inc.get("code") == "RENDER_JOB_FAILED" and inc.get("status") in ("auto_healing", "awaiting_human"):
                    inc["status"] = "dismissed"
                    inc["resolvedAt"] = now_iso
                    inc["resolvedBy"] = "Hệ thống (dọn vòng lặp)"
                    dismissed_incs += 1
            for rec in st_db.get("records") or []:
                if isinstance(rec, dict) and rec.get("stage") == 2 and rec.get("autoJobStatus") in ("running", "queued", "error"):
                    rec["autoJobStatus"] = "paused"
                    rec["autoJobPct"] = 0
                    rec["autoJobMsg"] = "⏸ Đã tạm dừng chờ kiểm tra lại Xưởng Phim Muse (bấm Sản xuất lại sau khi Muse sẵn sàng)."
                    reset_recs += 1
            self.db.save_state_dict(st_db)
            await self.broadcast("state_refresh", {})
            msg = f"Đã dừng {killed_workers} tiến trình quay ngầm cũ, hủy {cancelled_jobs} lượt chờ, dọn {cleared_muse_tasks} tác vụ kẹt trong Muse, đóng {dismissed_incs} thông báo lặp và đặt lại {reset_recs} tập ở Trạm 2."
            return web.json_response({"ok": True, "message": msg, **self._build_cto_diagnostics()})
        if act == "teach_memory":
            tier = str(body.get("tier") or "chung").strip()
            target = str(body.get("target") or "chi-dao-chu-du-an").strip()
            rule = str(body.get("rule") or "").strip()
            if len(rule) < 5:
                return web.json_response({"ok": False, "error": "Nội dung quy tắc quá ngắn."}, status=400)
            doc = self.memory.append_rule("owner", tier, target, rule, event_kind="append_rule")
            self.brain_sync.mark_dirty()
            return web.json_response({"ok": True, "doc": doc, **self._build_cto_diagnostics()})
        return web.json_response({"ok": False, "error": f"Tác vụ CTO không hợp lệ: {act}"}, status=400)

    async def handle_server_access_get(self, request: web.Request) -> web.Response:
        return web.json_response(
            self.role_auth.get_public_summary(
                include_pins=self._is_ceo_admin(request),
                include_cto_pin=self._is_root_architect(request),
                port=self.port,
            )
        )

    async def handle_server_access_post(self, request: web.Request) -> web.Response:
        if not self._is_ceo_admin(request):
            return web.json_response(
                {"ok": False, "error": "Chỉ Chủ tịch, CTO Vũ hoặc Linh CEO được thay đổi Mã PIN."},
                status=403,
            )
        body = await request.json()
        allow_cto = self._is_root_architect(request)
        pin_changed = any(k in body for k in ("ctoPin", "ceoPin", "producerPin", "qaPin"))
        self.role_auth.update_role_pins(
            cto_pin=str(body["ctoPin"]) if ("ctoPin" in body and allow_cto) else None,
            ceo_pin=str(body["ceoPin"]) if "ceoPin" in body else None,
            producer_pin=str(body["producerPin"]) if "producerPin" in body else None,
            qa_pin=str(body["qaPin"]) if "qaPin" in body else None,
            auto_publish_outbox_dir=str(body["autoPublishOutboxDir"]) if "autoPublishOutboxDir" in body else None,
            auto_advance_stage4_to_5=body.get("autoAdvanceStage4To5") if "autoAdvanceStage4To5" in body else None,
        )
        if pin_changed:
            cur_tok = (request.headers.get("X-Halichi-Token") or "").strip()
            self.db.clear_remote_sessions()
            for tk in list(self.sessions.keys()):
                if tk != cur_tok and self.sessions[tk].get("humanRole") != "local_console":
                    self.sessions.pop(tk, None)
            if cur_tok in self.sessions:
                s = self.sessions[cur_tok]
                self.db.save_session(cur_tok, s["actor"], s["humanRole"], s.get("issuedAt") or utc_now_iso())
        await self.broadcast("server_access_updated", self.role_auth.get_public_summary(include_pins=False, port=self.port))
        return web.json_response(self.role_auth.get_public_summary(include_pins=True, port=self.port))

    async def handle_tunnel_auth(self, request: web.Request) -> web.Response:
        ctype = (request.headers.get("Content-Type") or "").lower()
        pin_val = ""
        if ctype.startswith("application/json"):
            body = await request.json()
            pin_val = str(body.get("pin") or "").strip()
        else:
            post_data = await request.post()
            pin_val = str(post_data.get("pin") or "").strip()

        matched_role = self.role_auth.verify_role_pin(pin_val)
        if matched_role is None and not self.tunnel.verify_pin(pin_val):
            if ctype.startswith("application/json"):
                return web.json_response({"ok": False, "error": "Mã PIN Máy Con / Văn phòng không chính xác."}, status=401)
            return web.Response(
                text=self._render_pin_gate_html("Mã PIN không chính xác, vui lòng kiểm tra lại."),
                content_type="text/html",
                charset="utf-8",
                status=401,
            )

        resolved_role = matched_role or "viewer"
        if ctype.startswith("application/json"):
            resp = web.json_response(
                {
                    "ok": True,
                    "humanRole": resolved_role,
                    "roleLabel": ROLE_LABELS.get(resolved_role, "Khách Xem"),
                }
            )
        else:
            resp = web.HTTPFound("/")
        resp.set_cookie("halichi_pin", pin_val, httponly=True, samesite="Lax", max_age=86400 * 30)
        return resp

    def _render_pin_gate_html(self, err_msg: str = "") -> str:
        err_block = f'<p style="color:#f87171;margin:0 0 12px;font-size:14px">{err_msg}</p>' if err_msg else ""
        return (
            "<!DOCTYPE html><html lang='vi'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>HALICHI GROUP · Xác thực Mã PIN Văn phòng</title>"
            "<style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#0d1317;color:#e2e8f0;font-family:system-ui,sans-serif}"
            ".box{width:min(380px,90vw);background:#151f26;border:1px solid #263642;border-radius:14px;padding:26px;box-shadow:0 18px 42px rgba(0,0,0,.45)}"
            "h2{margin:0 0 8px;font-size:19px;color:#e5c58e}p{color:#94a3b8;font-size:14px;margin:0 0 16px}"
            "input{width:100%;box-sizing:border-box;padding:12px;border-radius:8px;border:1px solid #334155;background:#0b1115;color:#fff;font-size:16px;letter-spacing:3px;text-align:center;margin-bottom:12px}"
            "button{width:100%;padding:12px;border:0;border-radius:8px;background:#e5c58e;color:#0d1317;font-weight:700;font-size:15px;cursor:pointer}</style></head>"
            "<body><form class='box' method='post' action='/api/tunnel/auth'>"
            "<h2>🔒 HALICHI GROUP · Văn phòng Realtime</h2>"
            "<p>Nhập Mã PIN Văn phòng do Chủ dự án cấp để vào chung ca trực trực tuyến.</p>"
            f"{err_block}"
            "<input type='password' name='pin' placeholder='••••••' autofocus required>"
            "<button type='submit'>Mở cửa Văn phòng →</button></form></body></html>"
        )

    async def handle_telegram_get(self, request: web.Request) -> web.Response:
        return web.json_response(self.telegram.get_status())

    async def handle_telegram_post(self, request: web.Request) -> web.Response:
        actor = self._resolve_request_actor(request) or "viewer"
        if actor not in ("owner", "linh"):
            return web.json_response(
                {"ok": False, "error": "Chỉ Chủ dự án hoặc Linh CEO được cấu hình Bot Telegram."},
                status=403,
            )
        body = await request.json()
        act = str(body.get("action") or "save")
        st = self.telegram.save_config(
            enabled=body.get("enabled") if "enabled" in body else None,
            bot_token=str(body["botToken"]) if "botToken" in body else None,
            chat_id=str(body["chatId"]) if "chatId" in body else None,
            notify_stage1=body.get("notifyStage1") if "notifyStage1" in body else None,
            notify_stage3=body.get("notifyStage3") if "notifyStage3" in body else None,
            notify_stage6=body.get("notifyStage6") if "notifyStage6" in body else None,
        )
        if act == "test":
            try:
                await self.telegram.send_test_message()
                st = self.telegram.get_status()
            except Exception as exc:
                return web.json_response({"ok": False, "error": str(exc)}, status=400)
        await self.broadcast("telegram_updated", st)
        return web.json_response(st)

    async def _draft_script_for_review_bg(self, rec_id: str) -> None:
        """Authors the screenplay via Hanh (VN) / Khoi (US), parks record in Script Review, and notifies owner like Zalo."""
        try:
            state = self.db.load_state_dict()
            recs = list(state.get("records") or [])
            idx = next((i for i, r in enumerate(recs) if r.get("id") == rec_id), -1)
            if idx < 0:
                return
            rec = recs[idx]
            if int(rec.get("stage", -1)) != 2:
                return

            mkt = str(rec.get("market") or "Việt Nam")
            is_us = mkt == "Nước ngoài" or str(rec.get("pageSlug") or "").startswith("us-")
            staff_key = "khoi" if is_us else "hanh"
            staff_name = STAFF_LABELS.get(staff_key, "Hạnh Biên kịch Việt")

            def _build_plan_sync():
                import ai_staff_dispatcher as asd

                meta = asd.STAFF_REGISTRY[staff_key]
                return asd._author_or_rework_plan(rec, staff_key, meta, state)

            plan, _eng = await asyncio.to_thread(_build_plan_sync)
            scenes = list((plan or {}).get("scenes") or [])
            script_lines = "\n".join(
                f"Cảnh {int(s.get('idx') or i + 1):02d} ({s.get('speaker') or 'Nhân vật'}): {s.get('dialogue') or ''}"
                for i, s in enumerate(scenes)
            )
            caption_txt = str((plan or {}).get("caption") or rec.get("caption") or "").strip()

            # Reload fresh state to avoid clobbering concurrent updates
            fresh = self.db.load_state_dict()
            f_recs = list(fresh.get("records") or [])
            f_idx = next((i for i, r in enumerate(f_recs) if r.get("id") == rec_id), -1)
            if f_idx < 0:
                return
            target = dict(f_recs[f_idx])
            now_iso = utc_now_iso()
            clean_title = str(target.get("title") or "Tập phim mới").split("|")[-1].strip() or str(target.get("title") or "Tập phim mới")

            target["filmPlan"] = plan
            if script_lines:
                target["script"] = script_lines
            if caption_txt:
                target["caption"] = caption_txt
            target["producer"] = staff_name
            target["substep"] = 0
            target["scriptApproved"] = False
            target["autoJobStatus"] = "awaiting_script_approval"
            target["autoJobPct"] = 20
            target["autoJobMsg"] = "Đã viết xong kịch bản — đang chờ Sếp xem và duyệt trước khi sản xuất video."
            hist = list(target.get("history") or [])
            hist.append({"t": now_iso, "msg": f"{staff_name} hoàn tất kịch bản ({len(scenes)} cảnh) gửi Sếp duyệt"})
            target["history"] = hist
            target["rev"] = int(target.get("rev") or 1) + 1
            f_recs[f_idx] = target
            fresh["records"] = f_recs

            preview_lines = "\n".join(script_lines.splitlines()[:4]) if script_lines else ""
            chat_txt = (
                f"Sếp ơi, em vừa viết xong kịch bản cho tập \"{clean_title}\" ({len(scenes)} cảnh thoại) rồi ạ.\n"
                f"Sếp xem qua rồi bấm duyệt giúp em để tổ sản xuất bắt tay làm video nhé!"
            )
            action_card = {
                "kind": "script_review_card",
                "recordId": rec_id,
                "title": clean_title,
                "page": str(target.get("page") or ""),
                "sceneCount": len(scenes),
                "scriptPreview": preview_lines,
                "stage": 2,
            }
            msg_obj = {
                "id": "m-" + uuid.uuid4().hex[:8],
                "channel": "2",
                "by": staff_name,
                "staffKey": staff_key,
                "text": chat_txt,
                "t": now_iso,
                "aiGenerated": True,
                "actionCard": action_card,
            }
            chats = fresh.setdefault("roomChats", {})
            rm_list = list(chats.get("2") or [])
            rm_list.append(msg_obj)
            chats["2"] = rm_list[-80:]
            self.db.save_state_dict(fresh)

            await self.broadcast("state_updated", {"id": rec_id, "event": "script_ready_for_review", "stage": 2})
            await self.broadcast(
                "room_chat",
                {
                    "id": msg_obj["id"],
                    "room": "2",
                    "channel": "2",
                    "by": staff_name,
                    "staffKey": staff_key,
                    "seatId": STAFF_SEAT_ID.get(staff_key, ""),
                    "text": chat_txt,
                    "t": now_iso,
                    "aiGenerated": True,
                    "actionCard": action_card,
                },
            )
            await self.broadcast(
                "script_review_ready",
                {
                    "recordId": rec_id,
                    "title": clean_title,
                    "staffName": staff_name,
                    "staffKey": staff_key,
                    "room": "2",
                    "sceneCount": len(scenes),
                    "t": now_iso,
                },
            )
        except Exception as exc:
            print(f"[ScriptDraftBG] error for {rec_id}: {exc}", flush=True)

    async def handle_script_approve(self, request: web.Request) -> web.Response:
        if not self._can_manage_station4_profiles(request):
            return web.json_response({"ok": False, "error": "Tài khoản chỉ xem không được duyệt kịch bản."}, status=403)
        body = await request.json()
        rec_id = str(body.get("id") or "").strip()
        start_prod = bool(body.get("startProduction", True))
        state = self.db.load_state_dict()
        recs = list(state.get("records") or [])
        idx = next((i for i, r in enumerate(recs) if r.get("id") == rec_id), -1)
        if idx < 0:
            return web.json_response({"ok": False, "error": "Không tìm thấy tập phim cần duyệt kịch bản."}, status=404)
        target = dict(recs[idx])
        if body.get("script") is not None:
            target["script"] = str(body["script"])
        if body.get("caption") is not None:
            target["caption"] = str(body["caption"])
        if body.get("page"):
            pg_name = str(body["page"]).strip()
            target["page"] = pg_name
            slug = resolve_film_page_slug(pg_name, str(target.get("market") or "Việt Nam"))
            if slug:
                target["pageSlug"] = slug

        now_iso = utc_now_iso()
        clean_title = str(target.get("title") or "Tập phim").split("|")[-1].strip() or str(target.get("title") or "Tập phim")
        target["scriptApproved"] = True
        target["scriptApprovedAt"] = now_iso
        target["returned"] = False
        if int(target.get("substep") or 0) < 1:
            target["substep"] = 1
        if start_prod:
            target["autoJobStatus"] = "queued"
            target["autoJobPct"] = 25
            target["autoJobMsg"] = "Sếp đã duyệt kịch bản — đang đưa vào dây chuyền sản xuất video..."
        else:
            target["autoJobStatus"] = "script_approved"
            target["autoJobPct"] = 25
            target["autoJobMsg"] = "Sếp đã duyệt kịch bản — sẵn sàng bấm Sản xuất Video."
        hist = list(target.get("history") or [])
        hist.append({"t": now_iso, "msg": "Sếp đã duyệt kịch bản → Bắt đầu sản xuất video" if start_prod else "Sếp đã duyệt kịch bản"})
        target["history"] = hist
        target["rev"] = int(target.get("rev") or 1) + 1
        recs[idx] = target
        state["records"] = recs

        chat_txt = (
            f"Sếp đã duyệt kịch bản tập \"{clean_title}\" — tổ sản xuất bắt đầu sản xuất video ngay ạ!"
            if start_prod
            else f"Sếp đã duyệt kịch bản tập \"{clean_title}\" rồi nhé!"
        )
        msg_obj = {
            "id": "m-" + uuid.uuid4().hex[:8],
            "channel": "2",
            "by": "Hạnh Biên kịch Việt",
            "staffKey": "hanh",
            "text": chat_txt,
            "t": now_iso,
            "aiGenerated": True,
        }
        chats = state.setdefault("roomChats", {})
        rm_list = list(chats.get("2") or [])
        rm_list.append(msg_obj)
        chats["2"] = rm_list[-80:]
        self.db.save_state_dict(state)

        job = None
        if start_prod:
            job = self._spawn_muse_worker(rec_id, allow_fallback=True, requested_by="owner")
            await self.broadcast("render_queue_updated", self.render_queue.get_summary())

        await self.broadcast("state_updated", {"id": rec_id, "event": "script_approved", "stage": target.get("stage")})
        await self.broadcast("room_chat", {"room": "2", **msg_obj})
        return web.json_response({"ok": True, "record": target, "job": job})

    async def handle_script_rewrite(self, request: web.Request) -> web.Response:
        if not self._can_manage_station4_profiles(request):
            return web.json_response({"ok": False, "error": "Tài khoản chỉ xem không được yêu cầu viết lại kịch bản."}, status=403)
        body = await request.json()
        rec_id = str(body.get("id") or "").strip()
        fb = str(body.get("feedback") or "").strip()
        state = self.db.load_state_dict()
        recs = list(state.get("records") or [])
        idx = next((i for i, r in enumerate(recs) if r.get("id") == rec_id), -1)
        if idx < 0:
            return web.json_response({"ok": False, "error": "Không tìm thấy tập phim."}, status=404)
        target = dict(recs[idx])
        if fb:
            target["feedback"] = fb
        target["scriptApproved"] = False
        target["substep"] = 0
        target["autoJobStatus"] = "writing_script"
        target["autoJobPct"] = 10
        target["autoJobMsg"] = "Biên kịch AI đang viết lại kịch bản theo góp ý của Sếp..."
        target["rev"] = int(target.get("rev") or 1) + 1
        recs[idx] = target
        state["records"] = recs
        self.db.save_state_dict(state)
        await self.broadcast("state_updated", {"id": rec_id, "event": "script_rewriting", "stage": 2})
        asyncio.create_task(self._draft_script_for_review_bg(rec_id))
        return web.json_response({"ok": True, "id": rec_id})

    def _can_manage_station4_profiles(self, request: web.Request) -> bool:
        h_role = self._resolve_request_human_role(request)
        if h_role in ("human_ceo", "human_cto", "human_producer", "human_qa"):
            return True
        actor = self._resolve_request_actor(request) or "viewer"
        return h_role == "local_console" and actor != "viewer"

    async def handle_station4_profiles_get(self, request: web.Request) -> web.Response:
        return web.json_response(self.station4_profiles.list_payload())

    async def handle_station4_profiles_save(self, request: web.Request) -> web.Response:
        if not self._can_manage_station4_profiles(request):
            return web.json_response({"ok": False, "error": "Tài khoản chỉ xem không được thêm hoặc sửa hồ sơ Trạm 4."}, status=403)
        body = await request.json()
        prof = self.station4_profiles.upsert_profile(body)
        payload = self.station4_profiles.list_payload()
        await self.broadcast("station4_profiles_updated", payload)
        return web.json_response({"ok": True, "profile": prof, **payload})

    async def handle_station4_profiles_status(self, request: web.Request) -> web.Response:
        if not self._can_manage_station4_profiles(request):
            return web.json_response({"ok": False, "error": "Tài khoản chỉ xem không được cập nhật trạng thái đăng nhập."}, status=403)
        body = await request.json()
        prof = self.station4_profiles.update_login_status(
            str(body.get("id") or "").strip(),
            via_status=body.get("viaStatus"),
            muse_status=body.get("museStatus"),
        )
        payload = self.station4_profiles.list_payload()
        await self.broadcast("station4_profiles_updated", payload)
        return web.json_response({"ok": True, "profile": prof, **payload})

    async def handle_station4_profiles_delete(self, request: web.Request) -> web.Response:
        if not self._can_manage_station4_profiles(request):
            return web.json_response({"ok": False, "error": "Tài khoản chỉ xem không được xóa hồ sơ Trạm 4."}, status=403)
        body = await request.json()
        ok = self.station4_profiles.delete_profile(str(body.get("id") or "").strip())
        if not ok:
            return web.json_response({"ok": False, "error": "Không tìm thấy hồ sơ để xóa."}, status=404)
        payload = self.station4_profiles.list_payload()
        await self.broadcast("station4_profiles_updated", payload)
        return web.json_response({"ok": True, **payload})

    async def handle_station4_profiles_launch(self, request: web.Request) -> web.Response:
        if not self._can_manage_station4_profiles(request):
            return web.json_response({"ok": False, "error": "Tài khoản chỉ xem không được mở trình duyệt hồ sơ."}, status=403)
        body = await request.json()
        pid = str(body.get("id") or "").strip()
        mode = str(body.get("mode") or "both").strip()
        try:
            res = await asyncio.to_thread(self.station4_profiles.launch_profile, pid, mode)
        except Exception as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=400)
        payload = self.station4_profiles.list_payload()
        await self.broadcast("station4_profiles_updated", payload)
        return web.json_response({**res, "profiles": payload["profiles"]})

    def _stop_s4_autoconnect_task(self, profile_id: str) -> None:
        pair = self._s4_connect_tasks.pop(profile_id, None)
        if not pair:
            return
        task, ev = pair
        ev.set()
        if not task.done():
            task.cancel()

    def _start_s4_autoconnect_task(self, profile_id: str, cdp_port: int, page_name: str) -> None:
        self._stop_s4_autoconnect_task(profile_id)
        if cdp_port <= 0:
            return
        ev = asyncio.Event()

        async def _on_update(patch: dict) -> None:
            self.station4_profiles.patch_profile_runtime(profile_id, patch)
            await self.broadcast("station4_profiles_updated", self.station4_profiles.list_payload())

        async def _runner() -> None:
            try:
                await run_station4_autoconnect_agent(
                    profile_id=profile_id,
                    cdp_port=cdp_port,
                    page_name=page_name,
                    on_update=_on_update,
                    stop_event=ev,
                )
            except asyncio.CancelledError:
                pass
            finally:
                cur = self._s4_connect_tasks.get(profile_id)
                if cur and cur[1] is ev:
                    self._s4_connect_tasks.pop(profile_id, None)

        task = asyncio.create_task(_runner())
        self._s4_connect_tasks[profile_id] = (task, ev)

    async def handle_station4_open_and_connect(self, request: web.Request) -> web.Response:
        if not self._can_manage_station4_profiles(request):
            return web.json_response({"ok": False, "error": "Tài khoản chỉ xem không được mở hồ sơ trình duyệt."}, status=403)
        body = await request.json()
        pid = str(body.get("id") or "").strip()
        if not pid:
            pg = str(body.get("pageName") or "").strip()
            mkt = str(body.get("market") or "Việt Nam").strip()
            prof = self.station4_profiles.quick_get_or_create_for_page(pg, mkt)
            pid = prof["id"]
        else:
            prof = next((p for p in self.station4_profiles.list_payload().get("profiles", []) if p.get("id") == pid), None)
            if not prof:
                return web.json_response({"ok": False, "error": "Không tìm thấy hồ sơ trình duyệt này."}, status=404)

        try:
            res = await asyncio.to_thread(self.station4_profiles.launch_profile, pid, "both")
        except Exception as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=400)

        cdp_port = int(res.get("cdpPort") or 0)
        page_name = str((res.get("profile") or prof).get("pageName") or "")
        self.station4_profiles.patch_profile_runtime(
            pid,
            {
                "autoConnectState": "waiting_login",
                "autoConnectMsg": "Đã mở trình duyệt riêng trên Máy Chủ — mời Sếp đăng nhập Facebook Via & Muse, AI sẽ tự gửi lệnh và bấm Kết nối ngay sau đó!",
            },
        )
        self._start_s4_autoconnect_task(pid, cdp_port, page_name)
        payload = self.station4_profiles.list_payload()
        await self.broadcast("station4_profiles_updated", payload)
        return web.json_response({**res, "profiles": payload["profiles"]})

    async def handle_live_login_start(self, request: web.Request) -> web.Response:
        if not self._can_manage_station4_profiles(request):
            return web.json_response({"ok": False, "error": "Tài khoản chỉ xem không được mở màn hình đăng nhập."}, status=403)
        body = await request.json()
        prof_key = str(body.get("profileKey") or "room1").strip()
        inc_id = str(body.get("incidentId") or "").strip()
        start_tab = str(body.get("tab") or "muse").strip()
        muse_acc_id = int(body.get("museAccountId") or 0)
        profile_override = None
        acc_name = ""
        if muse_acc_id > 0:
            import sqlite3

            st_m = await asyncio.to_thread(self._check_muse_connection_sync, False)
            tool_dir = str(st_m.get("toolDir") or "").strip()
            db_path = str(st_m.get("dbPath") or "").strip()
            acc_name = f"muse #{muse_acc_id}"
            pdir = ""
            if db_path and os.path.isfile(db_path):
                try:
                    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=4.0)
                    conn.row_factory = sqlite3.Row
                    row = conn.execute("SELECT * FROM accounts WHERE id = ?", (muse_acc_id,)).fetchone()
                    conn.close()
                    if row:
                        rd = dict(row)
                        acc_name = str(rd.get("name") or acc_name).strip()
                        pdir = str(rd.get("profile_path") or rd.get("profile_dir") or rd.get("user_data_dir") or "").strip()
                except Exception:
                    pass
            if not pdir and tool_dir:
                pdir = os.path.join(tool_dir, "data", "profiles", f"acc_{muse_acc_id}")
            if not pdir:
                return web.json_response({"ok": False, "error": "Không tìm thấy thư mục hồ sơ của tài khoản Muse này trên Máy Chủ."}, status=404)
            profile_override = pdir
            prof_key = f"muse_acc_{muse_acc_id}"
            try:
                base_m = str(st_m.get("baseUrl") or "http://127.0.0.1:28790").rstrip("/")
                req_pause = urllib.request.Request(
                    f"{base_m}/api/accounts/{muse_acc_id}",
                    data=json.dumps({"enabled": 0}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="PATCH",
                )
                await asyncio.to_thread(lambda: urllib.request.urlopen(req_pause, timeout=4).read())
            except Exception:
                pass
            if not inc_id:
                inc_id = prof_key
        try:
            res = await self.live_login_portal.start(
                profile_key=prof_key,
                incident_id=inc_id,
                start_tab=start_tab,
                profile_dir_override=profile_override,
            )
            if acc_name:
                res["accountName"] = acc_name
            return web.json_response(res)
        except Exception as exc:
            return web.json_response({"ok": False, "error": f"Không mở được màn hình đăng nhập trực tiếp: {exc}"}, status=400)

    async def handle_live_login_frame(self, request: web.Request) -> web.Response:
        if not self._can_manage_station4_profiles(request):
            return web.Response(status=403)
        res = await self.live_login_portal.capture_frame()
        if not res.get("ok") or not res.get("jpeg"):
            return web.Response(status=204)
        return web.Response(
            body=res["jpeg"],
            content_type="image/jpeg",
            headers={
                "Cache-Control": "no-store",
                "X-Live-Tab": str(res.get("activeTab") or "muse"),
                "X-Fb-Logged": "1" if res.get("fbLogged") else "0",
                "X-Muse-Logged": "1" if res.get("museLogged") else "0",
                "X-Live-Msg": urllib.parse.quote(str(res.get("statusMsg") or "")[:180]),
            },
        )

    async def handle_live_login_input(self, request: web.Request) -> web.Response:
        if not self._can_manage_station4_profiles(request):
            return web.json_response({"ok": False, "error": "Không đủ quyền thao tác màn hình đăng nhập."}, status=403)
        body = await request.json()
        try:
            res = await self.live_login_portal.handle_input(body)
            return web.json_response(res)
        except Exception as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=400)

    async def handle_live_login_stop(self, request: web.Request) -> web.Response:
        if not self._can_manage_station4_profiles(request):
            return web.json_response({"ok": False, "error": "Không đủ quyền đóng màn hình đăng nhập."}, status=403)
        body = await request.json()
        retry_inc = bool(body.get("retryIncident", False))
        res = await self.live_login_portal.stop()
        inc_id = str(body.get("incidentId") or res.get("incidentId") or "").strip()
        if inc_id.startswith("muse_acc_"):
            try:
                re_aid = int(inc_id.replace("muse_acc_", "").strip())
                st_m = await asyncio.to_thread(self._check_muse_connection_sync, False)
                base_m = str(st_m.get("baseUrl") or "http://127.0.0.1:28790").rstrip("/")
                req_res = urllib.request.Request(
                    f"{base_m}/api/accounts/{re_aid}",
                    data=json.dumps({"enabled": 1}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="PATCH",
                )
                await asyncio.to_thread(lambda: urllib.request.urlopen(req_res, timeout=4).read())
            except Exception:
                pass
        retry_msg = ""
        if retry_inc and inc_id:
            try:
                ok_r, msg_r, _ = await self.healer.handle_human_action(
                    incident_id=inc_id,
                    action_id="retry_radar",
                    human_role=self._resolve_request_human_role(request),
                    human_label="Sếp",
                )
                retry_msg = msg_r if ok_r else ""
            except Exception:
                pass
        return web.json_response({**res, "retryMessage": retry_msg})

    async def handle_station4_profiles_close(self, request: web.Request) -> web.Response:
        if not self._can_manage_station4_profiles(request):
            return web.json_response({"ok": False, "error": "Tài khoản chỉ xem không được đóng trình duyệt hồ sơ."}, status=403)
        body = await request.json()
        pid = str(body.get("id") or "").strip()
        self._stop_s4_autoconnect_task(pid)
        closed = await asyncio.to_thread(self.station4_profiles.close_profile, pid)
        payload = self.station4_profiles.list_payload()
        await self.broadcast("station4_profiles_updated", payload)
        return web.json_response({"ok": True, "closed": closed, **payload})

    def create_web_app(self) -> web.Application:
        @web.middleware
        async def origin_and_session_guard(request: web.Request, handler):
            if request.method == "OPTIONS":
                if not self._is_allowed_origin(request):
                    return web.Response(text="Cross-origin preflight bị từ chối.", status=403)
                origin = (request.headers.get("Origin") or "").strip()
                hdrs = {
                    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
                    "Access-Control-Allow-Headers": "Content-Type, X-Halichi-Token, X-Halichi-Pin, X-Halichi-Role-Pin, X-Halichi-Webhook-Secret",
                }
                if origin:
                    hdrs["Access-Control-Allow-Origin"] = origin
                return web.Response(status=204, headers=hdrs)

            if not self._is_allowed_host(request):
                if request.path.startswith("/api/"):
                    return web.json_response(
                        {"ok": False, "error": "Host header không hợp lệ (DNS-Rebinding bị chặn)."},
                        status=403,
                    )
                return web.Response(text="Host header không hợp lệ.", status=403)

            # Remote Client PIN Guard (Tailscale / LAN / Cloudflare Tunnel; loopback 127.0.0.1 bypasses zero-friction)
            set_pin_cookie: str = ""
            if self._is_remote_visitor(request) and request.path not in ("/api/tunnel/auth", "/api/publish-webhook"):
                q_pin = (request.query.get("pin") or "").strip()
                c_pin = (request.cookies.get("halichi_pin") or "").strip()
                cand_pin = self._extract_request_pin(request)
                if not self._verify_any_remote_pin(cand_pin):
                    if request.path.startswith("/api/") or request.path == "/ws":
                        return web.json_response(
                            {"ok": False, "error": "Cần xác thực Mã PIN Máy Con / Văn phòng để truy cập từ xa."},
                            status=401,
                        )
                    return web.Response(
                        text=self._render_pin_gate_html(),
                        content_type="text/html",
                        charset="utf-8",
                        status=401,
                    )
                if q_pin and q_pin != c_pin:
                    set_pin_cookie = q_pin

            if request.path.startswith("/api/") and request.path != "/api/tunnel/auth":
                if not self._is_allowed_origin(request):
                    return web.json_response(
                        {"ok": False, "error": "Truy cập chéo miền (Cross-Origin) bị khóa để bảo vệ dữ liệu cục bộ."},
                        status=403,
                    )
                if request.method == "POST":
                    ctype = (request.headers.get("Content-Type") or "").lower()
                    if not ctype.startswith("application/json"):
                        return web.json_response(
                            {"ok": False, "error": "Bắt buộc Content-Type: application/json cho mọi lệnh ghi."},
                            status=415,
                        )
                    if self._resolve_request_actor(request) is None:
                        return web.json_response(
                            {"ok": False, "error": "Thiếu hoặc sai mã phiên cục bộ X-Halichi-Token."},
                            status=401,
                        )

            try:
                resp = await handler(request)
            except (ValueError, json.JSONDecodeError) as exc:
                return web.json_response({"ok": False, "error": str(exc)}, status=400)
            if set_pin_cookie:
                resp.set_cookie("halichi_pin", set_pin_cookie, httponly=True, samesite="Lax", max_age=86400 * 7)
            origin = (request.headers.get("Origin") or "").strip()
            if origin and self._is_allowed_origin(request):
                resp.headers["Access-Control-Allow-Origin"] = origin
            if request.path.startswith("/api/"):
                resp.headers["Cache-Control"] = "no-store"
            return resp

        app = web.Application(middlewares=[origin_and_session_guard], client_max_size=16 * 1024 * 1024)
        app.router.add_get("/ws", self.handle_ws)
        app.router.add_post("/api/session", self.handle_session)
        app.router.add_get("/api/records", self.handle_records)
        app.router.add_get("/api/state", self.handle_state)
        app.router.add_get("/api/ai-staff/profiles", self.handle_profiles)
        app.router.add_post("/api/ai-staff/run", self.handle_ai_staff_run)
        app.router.add_post("/api/review-to-chat", self.handle_review_to_chat)
        app.router.add_get("/api/incidents", self.handle_incidents_get)
        app.router.add_post("/api/incidents/report", self.handle_incidents_report)
        app.router.add_post("/api/incidents/action", self.handle_incidents_action)
        app.router.add_get("/api/radar-status", self.handle_radar_status)
        app.router.add_get("/api/radar-watchlist", self.handle_radar_watchlist_get)
        app.router.add_get("/api/radar-logs", self.handle_radar_logs_get)
        app.router.add_post("/api/radar-watchlist", self.handle_radar_watchlist_post)
        app.router.add_post("/api/radar-scan", self.handle_radar_scan)
        app.router.add_get("/api/film-queue", self.handle_film_queue)
        app.router.add_post("/api/film-plan", self.handle_film_plan)
        app.router.add_post("/api/film-trigger", self.handle_film_trigger)
        app.router.add_post("/api/film-progress", self.handle_film_progress)
        app.router.add_post("/api/film-complete", self.handle_film_complete)
        app.router.add_post("/api/roles", self.handle_roles)
        app.router.add_post("/api/staff", self.handle_staff)
        app.router.add_post("/api/write", self.handle_write)
        app.router.add_post("/api/decision", self.handle_decision)
        app.router.add_post("/api/assistant", self.handle_assistant)
        app.router.add_post("/api/hub", self.handle_hub)

        # Phase 1 v2.0 endpoints: 3-Tier Memory + agy.exe Subscription Engine + Shift Scheduler
        app.router.add_get("/api/memory/overview", self.handle_memory_overview)
        app.router.add_get("/api/memory/export", self.handle_memory_export)
        app.router.add_get("/api/memory/doc", self.handle_memory_doc)
        app.router.add_post("/api/memory/write", self.handle_memory_write)
        app.router.add_post("/api/memory/compact", self.handle_memory_compact)
        app.router.add_post("/api/memory/simulate-qa", self.handle_memory_simulate_qa)
        app.router.add_get("/api/memory/search", self.handle_memory_search)
        app.router.add_post("/api/memory/search", self.handle_memory_search)

        app.router.add_get("/api/wiki/overview", self.handle_wiki_overview)
        app.router.add_get("/api/wiki/note", self.handle_wiki_note)
        app.router.add_post("/api/wiki/write", self.handle_wiki_write)
        app.router.add_post("/api/wiki/distill", self.handle_wiki_distill)
        app.router.add_post("/api/wiki/promote", self.handle_wiki_promote)
        app.router.add_get("/api/wiki/recall", self.handle_wiki_recall)
        app.router.add_post("/api/wiki/recall", self.handle_wiki_recall)

        app.router.add_get("/api/ai-engine/status", self.handle_ai_engine_status)
        app.router.add_post("/api/ai-engine/config", self.handle_ai_engine_config)
        app.router.add_post("/api/ai-engine/ask", self.handle_ai_engine_ask)
        app.router.add_post("/api/ai-engine/director-plan", self.handle_director_plan)

        app.router.add_get("/api/scheduler", self.handle_scheduler_get)
        app.router.add_post("/api/scheduler", self.handle_scheduler_post)
        app.router.add_get("/api/cloud-sync", self.handle_cloud_sync_get)
        app.router.add_post("/api/cloud-sync", self.handle_cloud_sync_post)
        app.router.add_get("/api/tunnel", self.handle_tunnel_get)
        app.router.add_post("/api/tunnel", self.handle_tunnel_post)
        app.router.add_post("/api/tunnel/auth", self.handle_tunnel_auth)
        app.router.add_post("/api/chat/send", self.handle_chat_send)
        app.router.add_get("/api/guide", self.handle_guide_get)
        app.router.add_get("/api/cto-ops", self.handle_cto_ops_get)
        app.router.add_post("/api/cto-ops", self.handle_cto_ops_post)
        app.router.add_get("/api/server-access", self.handle_server_access_get)
        app.router.add_post("/api/server-access", self.handle_server_access_post)
        app.router.add_get("/api/render-queue", self.handle_render_queue_get)
        app.router.add_post("/api/render-queue", self.handle_render_queue_post)
        app.router.add_post("/api/publish-webhook", self.handle_publish_webhook)
        app.router.add_get("/api/telegram", self.handle_telegram_get)
        app.router.add_post("/api/telegram", self.handle_telegram_post)
        app.router.add_get("/api/muse/status", self.handle_muse_status)
        app.router.add_post("/api/muse/connect", self.handle_muse_connect)
        app.router.add_get("/api/muse/accounts", self.handle_muse_accounts_get)
        app.router.add_post("/api/muse/accounts/open", self.handle_muse_accounts_open)
        app.router.add_get("/api/muse/diagnostics", self.handle_muse_diagnostics_get)
        app.router.add_get("/api/station4/profiles", self.handle_station4_profiles_get)
        app.router.add_post("/api/station4/profiles", self.handle_station4_profiles_save)
        app.router.add_post("/api/station4/profiles/status", self.handle_station4_profiles_status)
        app.router.add_post("/api/station4/profiles/delete", self.handle_station4_profiles_delete)
        app.router.add_post("/api/station4/profiles/launch", self.handle_station4_profiles_launch)
        app.router.add_post("/api/station4/profiles/open-and-connect", self.handle_station4_open_and_connect)
        app.router.add_post("/api/live-login/start", self.handle_live_login_start)
        app.router.add_get("/api/live-login/frame", self.handle_live_login_frame)
        app.router.add_post("/api/live-login/input", self.handle_live_login_input)
        app.router.add_post("/api/live-login/stop", self.handle_live_login_stop)
        app.router.add_post("/api/station4/profiles/close", self.handle_station4_profiles_close)
        app.router.add_post("/api/script-approve", self.handle_script_approve)
        app.router.add_post("/api/script-rewrite", self.handle_script_rewrite)

        app.router.add_get("/media/pages/{tail:.*}", self.handle_media_pages)
        app.router.add_get("/{tail:.*}", self.handle_static)

        async def on_startup(_app: web.Application):
            await asyncio.to_thread(cleanup_all_staging_dirs, self.pages_write_root)
            self.render_queue.start_worker()
            self._model_warmup_task = asyncio.create_task(self.agy.discover_models_async(force_refresh=True))
            self._scheduler_task = asyncio.create_task(self._scheduler_loop())
            self._brain_sync_task = asyncio.create_task(self.brain_sync.background_loop(lambda: self.db.get_kv("cloudSyncConfig", {"enabled": True})))
            self._muse_autoconnect_task = asyncio.create_task(self._muse_autoconnect_loop())
            self._outbox_watcher_task = asyncio.create_task(self._outbox_watcher_loop())
            self._incident_tg_task = asyncio.create_task(self._incident_escalation_loop())
            self._kien_muse_monitor_task = asyncio.create_task(self._kien_morning_muse_check_loop())
            self.telegram.start_background()

        async def on_cleanup(_app: web.Application):
            await self.render_queue.stop_worker()
            await self.telegram.stop_background()
            await self.tunnel.stop()
            for t in (
                self._model_warmup_task,
                self._scheduler_task,
                self._brain_sync_task,
                self._muse_autoconnect_task,
                self._outbox_watcher_task,
                self._incident_tg_task,
                self._kien_muse_monitor_task,
            ):
                if t:
                    t.cancel()
                    try:
                        await t
                    except asyncio.CancelledError:
                        pass
            for ws in list(self.ws_clients):
                await ws.close()

        app.on_startup.append(on_startup)
        app.on_cleanup.append(on_cleanup)
        return app


def main() -> None:
    parser = argparse.ArgumentParser(description="HALICHI GROUP Virtual Office HQ v2.0 Server")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8787")))
    parser.add_argument("--host", type=str, default=os.environ.get("HOST", "0.0.0.0"))
    parser.add_argument(
        "--reimport-legacy",
        action="store_true",
        help="Sao lưu office.db hiện tại và nhập lại thủ công dữ liệu từ data/db.json",
    )
    args = parser.parse_args()

    office = VirtualOfficeApp(port=args.port)
    if args.reimport_legacy:
        bak = office.db.explicit_reimport_from_legacy()
        print(f"Đã sao lưu SQLite tại '{bak}' và nhập lại data/db.json thành công.", flush=True)
        return
    app = office.create_web_app()
    print("==========================================================", flush=True)
    print("  HALICHI VIRTUAL OFFICE v2.0 (SQLite WAL + FTS5 + AGY)   ", flush=True)
    print(f"  http://localhost:{args.port}/                            ", flush=True)
    print("==========================================================", flush=True)
    web.run_app(app, host=args.host, port=args.port, print=None)


if __name__ == "__main__":
    main()
