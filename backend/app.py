# language: Python 3.11, file: backend/app.py, target: Windows 11
"""Async Virtual Office HQ v2.0 Server (aiohttp + SQLite WAL + WebSocket + 3-Tier Memory + agy.exe CLI)."""
from __future__ import annotations

import argparse
import asyncio
import json
import mimetypes
import os
import random
import shutil
import subprocess
import sys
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
from core.database import OfficeDatabase, utc_now_iso
from core.memory_manager import STAFF_DISPLAY_NAMES, MemoryManager
from core.rules import (
    EXCLUDED_SLUGS,
    STAFF_KEYS,
    can_write_memory,
    normalize_actor_key,
    resolve_film_page_slug,
)

VN_TZ = timezone(timedelta(hours=7))

ROSTER_META = [
    {
        "key": "linh",
        "name": "Linh",
        "file": "linh-ceo-va-key-viet.md",
        "summary": "CEO Điều phối trung tâm, cân bằng tải Sản xuất, chốt vòng 72h & Săn Key Phim Việt",
        "skills": ["phan-tich-kenh-xu-huong-tai-tao-kich-ban"],
    },
    {
        "key": "van",
        "name": "Vân",
        "file": "van-nghien-cuu-key-ngoai.md",
        "summary": "Săn xu hướng ReelShort/Shorts Mỹ & Tái tạo Key Phim Ngoại (US)",
        "skills": ["phan-tich-kenh-xu-huong-tai-tao-kich-ban"],
    },
    {
        "key": "hanh",
        "name": "Hành",
        "file": "hanh-dao-dien-video-chinh.md",
        "summary": "Tổng Đạo diễn Phim Hào môn, Thương trường & Tập chuẩn 10–20 cảnh",
        "skills": [
            "bien-kich-cau-chuyen-va-hoi-thoai-phim",
            "xay-dung-kich-ban-phim-ngan-trieu-view",
            "kiem-duyet-keyframe-va-bo-cuc-dao-dien",
            "kiem-duyet-video-am-thanh-va-hau-ky-phim",
        ],
    },
    {
        "key": "tuan",
        "name": "Tuân",
        "file": "tuan-san-xuat-phim-viet.md",
        "summary": "Đạo diễn Phim Gia đình Việt, Làng nghề, Tình thân & DNA Keyframe",
        "skills": [
            "bien-kich-cau-chuyen-va-hoi-thoai-phim",
            "xay-dung-kich-ban-phim-ngan-trieu-view",
            "kiem-duyet-keyframe-va-bo-cuc-dao-dien",
            "kiem-duyet-video-am-thanh-va-hau-ky-phim",
        ],
    },
    {
        "key": "vu",
        "name": "Vũ",
        "file": "vu-san-xuat-phim-ngoai.md",
        "summary": "Đạo diễn US Family Drama Shorts (Thoại & Phụ đề tiếng Anh Mỹ)",
        "skills": [
            "bien-kich-cau-chuyen-va-hoi-thoai-phim",
            "xay-dung-kich-ban-phim-ngan-trieu-view",
            "kiem-duyet-keyframe-va-bo-cuc-dao-dien",
            "kiem-duyet-video-am-thanh-va-hau-ky-phim",
        ],
    },
    {
        "key": "linhcute",
        "name": "Linh Cute",
        "file": "linh-cute-kiem-duyet-bkt.md",
        "summary": "Thanh tra QA 4 cổng kỹ thuật (FFprobe, RMS Audio, SRT, An toàn Page BKT)",
        "skills": ["kiem-duyet-keyframe-va-bo-cuc-dao-dien", "kiem-duyet-video-am-thanh-va-hau-ky-phim"],
    },
    {
        "key": "thuy",
        "name": "Thủy",
        "file": "thuy-van-hanh-page-viet.md",
        "summary": "Quản trị Page Phim Việt (vn-*), tối ưu Caption & Lịch Giờ vàng VN",
        "skills": ["dieu-hanh-nhan-su-van-phong-ao"],
    },
    {
        "key": "lan",
        "name": "Lan",
        "file": "lan-van-hanh-page-ngoai.md",
        "summary": "Quản trị Page Phim Ngoại (us-*), tối ưu Caption Anh & Giờ vàng Mỹ",
        "skills": ["dieu-hanh-nhan-su-van-phong-ao"],
    },
    {
        "key": "thao",
        "name": "Thảo",
        "file": "thao-du-lieu-bao-cao.md",
        "summary": "Đo kiểm 24h/72h, đối chiếu Outlier vs. Baseline & Đề xuất Series",
        "skills": ["phan-tich-kenh-xu-huong-tai-tao-kich-ban"],
    },
]

ROOM_NAMES = [
    "CEO & Điều phối",
    "Nghiên cứu",
    "Sản xuất",
    "Kiểm duyệt",
    "Page & Hội nhóm",
    "Dữ liệu & Báo cáo",
]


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
    counts = {"choDuyet": 0, "daDang": 0}
    for key, sub in (("choDuyet", "cho-duyet"), ("daDang", "da-dang")):
        folder = os.path.join(pages_read_root, slug, "03-noi-dung", sub)
        if os.path.isdir(folder):
            try:
                counts[key] = sum(
                    1 for entry in os.scandir(folder) if entry.is_dir()
                )
            except OSError:
                pass
    return counts


class VirtualOfficeApp:
    def __init__(self, port: int = 8787):
        self.port = port
        self.public_dir = os.path.join(ROOT_DIR, "public")
        self.nhan_su_dir = os.path.join(ROOT_DIR, "nhan-su")
        self.pages_read_root = _resolve_pages_read_root()
        self.pages_write_root = _resolve_pages_write_root()

        db_path = os.environ.get("HALICHI_DB_PATH") or os.path.join(ROOT_DIR, "data", "office.db")
        legacy_json = os.environ.get("HALICHI_LEGACY_JSON") or os.path.join(ROOT_DIR, "data", "db.json")
        mem_root = os.environ.get("HALICHI_MEMORY_ROOT") or os.path.join(ROOT_DIR, "bo-nho")

        self.db = OfficeDatabase(db_path=db_path, legacy_json_path=legacy_json)
        self.memory = MemoryManager(memory_root=mem_root, db_path=db_path)
        self.agy = AgySubscriptionEngine()
        self.ws_clients: set[web.WebSocketResponse] = set()
        self._scheduler_task: asyncio.Task | None = None

    async def broadcast(self, event_type: str, payload: dict | None = None) -> None:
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
            os.makedirs(os.path.join(target_dir, "03-noi-dung", "da-dang"), exist_ok=True)
        return slug

    def _spawn_muse_worker(self, rec_id: str, allow_fallback: bool = False) -> None:
        if os.environ.get("HALICHI_DISABLE_MUSE") == "1":
            return
        worker_script = os.path.join(BACKEND_DIR, "muse_film_worker.py")
        if not os.path.isfile(worker_script):
            return
        data_dir = os.path.dirname(self.db.db_path)
        os.makedirs(data_dir, exist_ok=True)
        log_out = open(os.path.join(data_dir, f"worker_{rec_id}.log"), "a", encoding="utf-8")
        log_err = open(os.path.join(data_dir, f"worker_{rec_id}.err.log"), "a", encoding="utf-8")
        cmd = [sys.executable, worker_script, "--record-id", rec_id]
        if allow_fallback:
            cmd.append("--allow-fallback")
        env = os.environ.copy()
        env["HALICHI_OFFICE_API"] = f"http://localhost:{self.port}"
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        subprocess.Popen(cmd, cwd=ROOT_DIR, env=env, stdout=log_out, stderr=log_err, creationflags=flags)

    def _build_enriched_state(self) -> dict:
        state = self.db.load_state_dict()
        clean_pages = []
        for pg in state.get("pages") or []:
            if not isinstance(pg, dict):
                continue
            slug = pg.get("slug") or resolve_film_page_slug(str(pg.get("name") or ""), str(pg.get("market") or "Việt Nam"))
            if not slug or slug in EXCLUDED_SLUGS:
                continue
            pg_out = dict(pg)
            pg_out["slug"] = slug
            pg_out["folderRel"] = f"01-pages/{slug}"
            inv = _get_page_inventory(slug, self.pages_read_root)
            pg_out["choDuyetCount"] = inv["choDuyet"]
            pg_out["daDangCount"] = inv["daDang"]
            clean_pages.append(pg_out)

        mem_ov = self.memory.get_overview()
        return {
            "records": state["records"],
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
            "memorySummary": {
                "totalDocs": mem_ov["totalDocs"],
                "totalRules": mem_ov["totalRules"],
                "recentEvents": mem_ov["recentEvents"][:6],
            },
            "wsClients": len(self.ws_clients),
            "engineVersion": "2.0-sqlite-fts5-agy",
        }

    # --- WebSocket Handler ---
    async def handle_ws(self, request: web.Request) -> web.WebSocketResponse:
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

    # --- Legacy & Upgraded REST Handlers ---
    async def handle_records(self, request: web.Request) -> web.Response:
        state = self.db.load_state_dict()
        return web.json_response(state["records"])

    async def handle_state(self, request: web.Request) -> web.Response:
        return web.json_response(self._build_enriched_state())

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
                cmd.extend(["--room", str(int(body["room"]))])
            else:
                cmd.append("--all")
            if body.get("autoCeo"):
                cmd.append("--auto-ceo")
            if body.get("noMuse") or os.environ.get("HALICHI_DISABLE_MUSE") == "1":
                cmd.append("--no-muse")

        env = os.environ.copy()
        env["HALICHI_OFFICE_API"] = f"http://localhost:{self.port}"
        env["HALICHI_PAGES_ROOT"] = self.pages_write_root
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            cwd=ROOT_DIR,
            env=env,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            creationflags=flags,
        )
        stdout_b, stderr_b = await proc.communicate()
        out_s = (stdout_b or b"").decode("utf-8", errors="replace").strip()
        err_s = (stderr_b or b"").decode("utf-8", errors="replace").strip()
        if proc.returncode != 0:
            raise RuntimeError(f"Lỗi chạy AI Nhân sự: {err_s} {out_s}".strip())
        parsed = json.loads(out_s) if out_s else {"ok": True, "actions": []}
        await self.broadcast("ai_staff_ran", {"count": parsed.get("count", 0), "actions": parsed.get("actions", [])})
        return parsed

    async def handle_ai_staff_run(self, request: web.Request) -> web.Response:
        body = await request.json() if request.can_read_body else {}
        try:
            res = await self._run_dispatcher_subprocess(body)
            return web.json_response(res)
        except Exception as exc:
            return web.Response(text=str(exc), status=500)

    async def handle_film_queue(self, request: web.Request) -> web.Response:
        state = self.db.load_state_dict()
        items = [
            {
                "id": r.get("id"),
                "title": r.get("title"),
                "market": r.get("market"),
                "page": r.get("page"),
                "producer": r.get("producer"),
                "filmDuration": r.get("filmDuration") or "short_6",
                "scriptMode": r.get("scriptMode") or "antigravity_ai",
                "notes": r.get("notes"),
                "feedback": r.get("feedback"),
                "source": r.get("source"),
                "autoJobStatus": r.get("autoJobStatus"),
                "autoJobPct": r.get("autoJobPct"),
                "autoJobMsg": r.get("autoJobMsg"),
            }
            for r in state["records"]
            if r.get("kind") == "key" and int(r.get("stage", -1)) == 2
        ]
        return web.json_response({"ok": True, "count": len(items), "items": items})

    async def handle_film_plan(self, request: web.Request) -> web.Response:
        body = await request.json()
        now_iso = utc_now_iso()
        rec_id = str(body.get("id") or "")
        plan_obj = body.get("filmPlan") or {}
        state = self.db.load_state_dict()
        target = next((r for r in state["records"] if r.get("id") == rec_id), None)
        if not target:
            return web.Response(text=f"Không tìm thấy hồ sơ {rec_id}", status=404)

        target["filmPlan"] = plan_obj
        if plan_obj.get("caption"):
            target["caption"] = str(plan_obj["caption"])
        if plan_obj.get("scenes"):
            target["script"] = "\n".join(
                f"Cảnh {int(s['idx'])} ({s['speaker']}): {s['dialogue']}" for s in plan_obj["scenes"]
            )
        target["stage"] = 2
        target["substep"] = 0
        target["autoJobStatus"] = "running"
        target["autoJobPct"] = 8
        target["autoJobMsg"] = "🎬 Đã nhận kịch bản từ Antigravity AI — đang bật Xưởng Phim Muse quay tự động..."
        hist = list(target.get("history") or [])
        hist.append({"t": now_iso, "msg": "Antigravity AI hoàn tất kịch bản phân cảnh & kích hoạt Xưởng Phim Muse"})
        target["history"] = hist
        target["rev"] = int(target.get("rev") or 1) + 1

        producer_key = normalize_actor_key(str(target.get("producer") or "hanh"))
        self.memory.update_working_draft(producer_key, rec_id, "shooting_muse", "Đang quay trên 5 tài khoản Muse")

        self.db.save_state_dict(state)
        self._spawn_muse_worker(rec_id, False)
        await self.broadcast("state_updated", {"id": rec_id, "event": "film_plan"})
        return web.json_response({"ok": True, "id": rec_id, "status": "running"})

    async def handle_film_trigger(self, request: web.Request) -> web.Response:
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
            self.memory.update_working_draft(producer_key, rec_id, str(body.get("status") or "running"), str(body.get("msg") or ""))
            await self.broadcast("film_progress", {"id": rec_id, "pct": target.get("autoJobPct"), "msg": target.get("autoJobMsg")})
        return web.json_response({"ok": True})

    async def handle_film_complete(self, request: web.Request) -> web.Response:
        body = await request.json()
        now_iso = utc_now_iso()
        rec_id = str(body.get("id") or "")
        state = self.db.load_state_dict()
        target = next((r for r in state["records"] if r.get("id") == rec_id), None)
        if not target:
            return web.Response(text=f"Không tìm thấy hồ sơ {rec_id}", status=404)

        p_slug = str(body.get("pageSlug") or "")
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
        target["substep"] = 0
        target["returned"] = False
        target["stage"] = 3

        hist = list(target.get("history") or [])
        hist.append(
            {
                "t": now_iso,
                "msg": f"🎬 Xưởng Phim hoàn tất bản dựng v{len(vers)} ({body.get('durationSec')}s) → Lưu vào 01-pages/{p_slug}/03-noi-dung/cho-duyet/ & tự đẩy sang Kiểm duyệt",
            }
        )
        target["history"] = hist
        target["rev"] = int(target.get("rev") or 1) + 1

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
        self.memory.update_working_draft(producer_key, None, "idle", f"Đã bàn giao {rec_id} sang Kiểm duyệt")

        self.db.save_state_dict(state)
        await self.broadcast("state_updated", {"id": rec_id, "stage": 3, "event": "film_complete"})
        return web.json_response({"ok": True, "id": rec_id, "stage": 3})

    async def handle_roles(self, request: web.Request) -> web.Response:
        body = await request.json()
        state = self.db.load_state_dict()
        state["roles"]["reviewer"] = str(body.get("reviewer") or "Linh Cute")
        self.db.save_state_dict(state)
        await self.broadcast("state_updated", {"event": "roles"})
        return web.json_response({"ok": True, "roles": state["roles"]})

    async def handle_staff(self, request: web.Request) -> web.Response:
        body = await request.json()
        sub = str(body.get("action") or "")
        room_idx = int(body.get("room") or 0)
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
        rec_id = str(body.get("id") or "")
        action = str(body.get("action") or "")
        data = body.get("data") or {}
        state = self.db.load_state_dict()
        recs = state["records"]

        if action == "delete" and rec_id:
            state["records"] = [r for r in recs if r.get("id") != rec_id]
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"deleted": rec_id})
            return web.json_response({"ok": True, "deleted": rec_id})

        if action == "seed_room":
            target_room = max(0, min(5, int(data.get("room") or 0)))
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
            res_who = "Linh" if mkt == "Việt Nam" else "Vân"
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
                "filmDuration": "short_6",
                "scriptMode": "antigravity_ai",
                "researcher": res_who,
                "producer": "Tuân" if target_room == 2 else "Hành",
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
            new_id = "HL-" + uuid.uuid4().hex[:8].upper()
            kind = "issue" if body.get("kind") == "issue" else "key"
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
                res_name = str(data.get("researcher") or "").strip() or ("Linh" if mkt == "Việt Nam" else "Vân")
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
                new_rec = {
                    "id": new_id,
                    "kind": "key",
                    "rev": 1,
                    "stage": 0,
                    "title": str(data.get("title") or "").strip(),
                    "market": mkt,
                    "page": pg_name,
                    "pageSlug": pg_slug,
                    "filmDuration": str(data.get("filmDuration") or "short_6"),
                    "scriptMode": "antigravity_ai",
                    "researcher": res_name,
                    "producer": "Hành",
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

        target = next((r for r in recs if r.get("id") == rec_id), None)
        if not target:
            return web.Response(text=f"Không tìm thấy hồ sơ {rec_id}", status=404)

        if isinstance(data, dict):
            for k, v in data.items():
                if k in ("v24", "e24", "v72", "e72", "amount", "substep"):
                    target[k] = _parse_optional_num(v)
                elif isinstance(v, (dict, list, bool)):
                    target[k] = v
                else:
                    target[k] = str(v) if v is not None else ""

        if target.get("page"):
            ensured = self._ensure_film_page_structure(str(target["page"]), str(target.get("market") or "Việt Nam"))
            if not ensured:
                return web.Response(
                    text=f"Page '{target.get('page')}' nằm ngoài phạm vi tool sản xuất phim. Hãy chọn Page phim khác.",
                    status=400,
                )
            target["pageSlug"] = ensured
            if not any(p.get("slug") == ensured or p.get("name") == target["page"] for p in state["pages"]):
                state["pages"].insert(
                    0,
                    {
                        "id": "pg-" + uuid.uuid4().hex[:6],
                        "name": str(target["page"]),
                        "slug": ensured,
                        "kind": "Page BKT",
                        "market": str(target.get("market") or "Việt Nam"),
                        "owner": "Lan" if target.get("market") == "Nước ngoài" else "Thủy",
                        "status": "Đang vận hành",
                        "url": "https://facebook.com",
                    },
                )

        hist = list(target.get("history") or [])
        cur_stage = 0 if target.get("kind") == "issue" else int(target.get("stage") or 0)
        log_msg = "Cập nhật hồ sơ"
        should_launch_worker = False
        launch_allow_fallback = False
        learned_doc = None

        if action == "substep":
            step_label = str(data.get("stepName") or "Bước tiếp theo") if isinstance(data, dict) else "Bước tiếp theo"
            log_msg = f"Chuyển bước trong phòng → {step_label}"
        elif action == "close":
            target["closed"] = True
            log_msg = "CEO đánh dấu đã xử lý"
        elif action == "forward":
            target["substep"] = 0
            target["returned"] = False
            if cur_stage == 0:
                target["stage"] = 1
                log_msg = f"{target.get('researcher', 'Nghiên cứu')} gửi CEO chốt key"
            elif cur_stage == 1:
                if not target.get("page"):
                    def_pg = "US Family Drama Shorts" if target.get("market") == "Nước ngoài" else "VN Phim Gia Đình"
                    target["page"] = def_pg
                    target["pageSlug"] = self._ensure_film_page_structure(def_pg, str(target.get("market") or "Việt Nam"))
                target["stage"] = 2
                sc_mode = str(target.get("scriptMode") or "antigravity_ai")
                launch_allow_fallback = sc_mode == "instant_auto"
                target["autoJobPct"] = 5
                if launch_allow_fallback or target.get("filmPlan") or (":" in str(target.get("script") or "")):
                    target["autoJobStatus"] = "running"
                    target["autoJobMsg"] = "🎬 Đang khởi chạy tự động Xưởng Sản Xuất Phim Việt (5 tài khoản Muse)..."
                else:
                    target["autoJobStatus"] = "waiting_ai_script"
                    target["autoJobMsg"] = "🤖 Đã vào hàng đợi — chờ AI Đạo diễn viết kịch bản chuẩn 4 Skill & tự quay trên Muse..."
                should_launch_worker = True
                log_msg = f"CEO duyệt key → Kích hoạt sản xuất phim tự động 100% cho {target.get('producer')} (Page: {target.get('page')})"
            elif cur_stage == 2:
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
                target["stage"] = 3
                log_msg = f"{target.get('producer')} lưu phiên bản {len(vers)} và gửi Kiểm duyệt"
            elif cur_stage == 3:
                target["stage"] = 4
                log_msg = "Kiểm duyệt đạt chuẩn → chuyển sang Phòng Page lên lịch đăng"
            elif cur_stage == 4:
                if not target.get("actual"):
                    target["actual"] = datetime.now(VN_TZ).strftime("%Y-%m-%dT%H:%M")
                if target.get("pageSlug") and target.get("itemFolder"):
                    for root_cand in (self.pages_write_root, self.pages_read_root):
                        if root_cand != self.pages_write_root and os.environ.get("HALICHI_ALLOW_EXTERNAL_WRITE") != "1":
                            continue
                        src_f = os.path.join(root_cand, target["pageSlug"], "03-noi-dung", "cho-duyet", target["itemFolder"])
                        dst_p = os.path.join(root_cand, target["pageSlug"], "03-noi-dung", "da-dang")
                        dst_f = os.path.join(dst_p, target["itemFolder"])
                        if os.path.isdir(src_f):
                            os.makedirs(dst_p, exist_ok=True)
                            if os.path.isdir(dst_f):
                                shutil.rmtree(dst_f)
                            shutil.move(src_f, dst_f)
                            target["folderState"] = "da-dang"
                            for uf in ("draft", "subs", "thumb"):
                                if target.get(uf):
                                    target[uf] = str(target[uf]).replace("/cho-duyet/", "/da-dang/")
                            for vi in target.get("versions") or []:
                                for uf in ("draft", "subs", "thumb"):
                                    if isinstance(vi, dict) and vi.get(uf):
                                        vi[uf] = str(vi[uf]).replace("/cho-duyet/", "/da-dang/")
                target["stage"] = 5
                who = "Thủy" if target.get("market") == "Việt Nam" else "Lan"
                log_msg = f"{who} xác nhận đã đăng bài trên {target.get('page')} (đã tự dời thư mục sang ngăn da-dang/)"
            elif cur_stage == 5:
                target["stage"] = 6
                log_msg = "Thảo hoàn tất số liệu 72h và gửi báo cáo cho CEO"
        elif action == "back":
            target["substep"] = 0
            target["returned"] = True
            if cur_stage == 1:
                target["stage"] = 0
                log_msg = f"CEO yêu cầu {target.get('researcher')} bổ sung nghiên cứu"
            elif cur_stage == 3:
                fb_note = str(target.get("feedback") or "").strip() or "Cần kiểm tra lại khẩu hình & phụ đề chuẩn QA BKT"
                target["feedback"] = fb_note
                target["stage"] = 2
                target["autoJobStatus"] = "returned"
                target["autoJobMsg"] = f"⚠ Phòng Kiểm duyệt trả sửa: {fb_note}"
                log_msg = f"Phòng Kiểm duyệt trả bản dựng cho {target.get('producer')} chỉnh sửa (đã ghi vào Bộ nhớ riêng)"
                learned_doc = self.memory.record_qa_return_lesson(target, fb_note)
                notifs = list(state.get("notifications") or [])
                notifs.insert(
                    0,
                    {
                        "id": "nt-" + uuid.uuid4().hex[:7],
                        "text": f"🧠 {target.get('producer', 'Đạo diễn')} vừa tự ghi nhớ bài học từ QA [{rec_id}]: {fb_note[:90]}",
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

        hist.append({"t": now_iso, "msg": log_msg})
        target["history"] = hist
        target["rev"] = int(target.get("rev") or 1) + 1
        self.db.save_state_dict(state)

        if should_launch_worker:
            self._spawn_muse_worker(target["id"], launch_allow_fallback)

        await self.broadcast("state_updated", {"id": target["id"], "action": action, "stage": target.get("stage")})
        if learned_doc:
            await self.broadcast(
                "memory_learned",
                {
                    "tier": learned_doc["tier"],
                    "target": learned_doc["target"],
                    "rule": learned_doc["rules"][-1] if learned_doc.get("rules") else "",
                },
            )
        return web.json_response(
            {
                "id": target["id"],
                "ok": True,
                "memoryLearned": bool(learned_doc),
            }
        )

    async def handle_decision(self, request: web.Request) -> web.Response:
        body = await request.json()
        now_iso = utc_now_iso()
        rec_id = str(body.get("id") or "")
        data = body.get("data") or {}
        state = self.db.load_state_dict()
        recs = state["records"]
        target = next((r for r in recs if r.get("id") == rec_id), None)
        if not target:
            return web.Response(text="Không tìm thấy hồ sơ", status=404)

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
            res_person = "Linh" if mkt == "Việt Nam" else "Vân"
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
                "filmDuration": target.get("filmDuration") or "short_6",
                "scriptMode": target.get("scriptMode") or "antigravity_ai",
                "researcher": res_person,
                "producer": target.get("producer") or "Hành",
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
            return web.json_response({"answer": ai_res["text"], "engine": ai_res["engine"], "model": ai_res["model"]})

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

        if act == "toggle_strict_auth":
            state["strictAuth"] = bool(body.get("strictAuth"))
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"event": "strict_auth"})
            return web.json_response({"ok": True, "strictAuth": state["strictAuth"]})

        if act == "knock_room":
            rm = max(0, min(5, int(body.get("room") or 0)))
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
            rm = max(0, min(5, int(body.get("room") or 0)))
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
            rm = int(body.get("room") or 0)
            for m in state["meetings"]:
                if int(m.get("room", -1)) == rm:
                    m["link"] = str(body.get("link") or "").strip()
                    if body.get("topic"):
                        m["topic"] = str(body["topic"]).strip()
            self.db.save_state_dict(state)
            await self.broadcast("state_updated", {"event": "save_meeting_link"})
            return web.json_response({"ok": True})

        if act == "add_chat":
            rm_key = str(body.get("room") or "0")
            by = str(body.get("by") or "Linh")
            txt = str(body.get("text") or "").strip()
            if txt:
                chats = state.setdefault("roomChats", {})
                lst = list(chats.get(rm_key) or [])
                lst.append({"by": by, "text": txt, "t": now_iso})
                chats[rm_key] = lst[-40:]
                self.db.save_state_dict(state)
                await self.broadcast("room_chat", {"room": rm_key, "by": by, "text": txt})
            return web.json_response({"ok": True})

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
        actor = str(body.get("actor") or "owner")
        tier = str(body.get("tier") or "")
        target = str(body.get("target") or "")
        mode = str(body.get("mode") or "append")

        if not can_write_memory(actor, tier, target):
            return web.json_response(
                {
                    "ok": False,
                    "error": f"Từ chối phân quyền: Nhân sự '{actor}' không được phép ghi vào bộ nhớ tầng '{tier}' ({target}).",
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
        actor = str(body.get("actor") or "owner")
        tier = str(body.get("tier") or "rieng")
        target = str(body.get("target") or "hanh")
        max_items = int(body.get("maxItems") or 50)
        try:
            doc = self.memory.compact_doc(actor, tier, target, max_items=max_items)
            await self.broadcast("memory_learned", {"tier": doc["tier"], "target": doc["target"], "compacted": True})
            return web.json_response(doc)
        except PermissionError as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=403)
        except (ValueError, FileNotFoundError) as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=400)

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

    # --- Subscription AI Engine Handlers ---
    async def handle_ai_engine_status(self, request: web.Request) -> web.Response:
        force = request.query.get("refresh") == "1"
        if force:
            self.agy.discover_models(force_refresh=True)
        ai_cfg = self.db.get_kv("aiConfig", {})
        return web.json_response(self.agy.get_status(ai_cfg))

    async def handle_ai_engine_config(self, request: web.Request) -> web.Response:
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

    # --- Background Scheduler (Stretch Feature) ---
    async def handle_scheduler_get(self, request: web.Request) -> web.Response:
        cfg = self.db.get_kv(
            "schedulerConfig",
            {"enabled": False, "intervalMinutes": 30, "autoCeo": False, "lastRunAt": None, "nextRunAt": None},
        )
        return web.json_response({"ok": True, "scheduler": cfg})

    async def handle_scheduler_post(self, request: web.Request) -> web.Response:
        body = await request.json()
        cfg = self.db.get_kv(
            "schedulerConfig",
            {"enabled": False, "intervalMinutes": 30, "autoCeo": False, "lastRunAt": None, "nextRunAt": None},
        )
        if "enabled" in body:
            cfg["enabled"] = bool(body["enabled"])
        if "intervalMinutes" in body:
            cfg["intervalMinutes"] = max(5, min(240, int(body["intervalMinutes"] or 30)))
        if "autoCeo" in body:
            cfg["autoCeo"] = bool(body["autoCeo"])
        if cfg["enabled"]:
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
                await self._run_dispatcher_subprocess({"mode": "all", "autoCeo": bool(cfg.get("autoCeo")), "noMuse": True})
                cfg["lastRunAt"] = utc_now_iso()
                nxt = now + timedelta(minutes=int(cfg.get("intervalMinutes") or 30))
                cfg["nextRunAt"] = nxt.strftime("%Y-%m-%dT%H:%M:%SZ")
                self.db.set_kv("schedulerConfig", cfg)
                await self.broadcast("scheduler_updated", cfg)
            except asyncio.CancelledError:
                break
            except Exception:
                pass

    # --- Media & Static Files ---
    async def handle_media_pages(self, request: web.Request) -> web.StreamResponse:
        rel_media = request.match_info.get("tail", "").lstrip("/")
        parts = [p for p in rel_media.split("/") if p]
        if len(parts) < 4:
            return web.Response(text="Đường dẫn media không hợp lệ", status=400)
        p_slug, p_state, p_folder = parts[0], parts[1], parts[2]
        p_file = os.path.join(*parts[3:])
        if p_slug in EXCLUDED_SLUGS or p_state not in ("cho-duyet", "da-dang"):
            return web.Response(text="Page hoặc thư mục nằm ngoài phạm vi tool phim", status=403)

        for root_cand in (self.pages_write_root, self.pages_read_root):
            root_full = os.path.abspath(root_cand)
            target_media = os.path.abspath(os.path.join(root_full, p_slug, "03-noi-dung", p_state, p_folder, p_file))
            if target_media.startswith(root_full) and os.path.isfile(target_media):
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
        if not target.startswith(pub_full) or not os.path.isfile(target):
            return web.Response(text="404 Not Found", status=404)
        ctype, _ = mimetypes.guess_type(target)
        headers = {"Cache-Control": "no-cache"}
        if ctype and ctype.startswith("text/"):
            headers["Content-Type"] = f"{ctype}; charset=utf-8"
        return web.FileResponse(target, headers=headers)

    def create_web_app(self) -> web.Application:
        @web.middleware
        async def cors_and_nocache(request: web.Request, handler):
            if request.method == "OPTIONS":
                return web.Response(
                    status=204,
                    headers={
                        "Access-Control-Allow-Origin": "*",
                        "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
                        "Access-Control-Allow-Headers": "Content-Type",
                    },
                )
            resp = await handler(request)
            resp.headers["Access-Control-Allow-Origin"] = "*"
            if request.path.startswith("/api/"):
                resp.headers["Cache-Control"] = "no-store"
            return resp

        app = web.Application(middlewares=[cors_and_nocache], client_max_size=16 * 1024 * 1024)
        app.router.add_get("/ws", self.handle_ws)
        app.router.add_get("/api/records", self.handle_records)
        app.router.add_get("/api/state", self.handle_state)
        app.router.add_get("/api/ai-staff/profiles", self.handle_profiles)
        app.router.add_post("/api/ai-staff/run", self.handle_ai_staff_run)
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
        app.router.add_get("/api/memory/search", self.handle_memory_search)
        app.router.add_post("/api/memory/search", self.handle_memory_search)

        app.router.add_get("/api/ai-engine/status", self.handle_ai_engine_status)
        app.router.add_post("/api/ai-engine/config", self.handle_ai_engine_config)
        app.router.add_post("/api/ai-engine/ask", self.handle_ai_engine_ask)

        app.router.add_get("/api/scheduler", self.handle_scheduler_get)
        app.router.add_post("/api/scheduler", self.handle_scheduler_post)

        app.router.add_get("/media/pages/{tail:.*}", self.handle_media_pages)
        app.router.add_get("/{tail:.*}", self.handle_static)

        async def on_startup(_app: web.Application):
            self._scheduler_task = asyncio.create_task(self._scheduler_loop())

        async def on_cleanup(_app: web.Application):
            if self._scheduler_task:
                self._scheduler_task.cancel()
                try:
                    await self._scheduler_task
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
    parser.add_argument("--host", type=str, default=os.environ.get("HOST", "127.0.0.1"))
    args = parser.parse_args()

    office = VirtualOfficeApp(port=args.port)
    app = office.create_web_app()
    print("==========================================================")
    print("  HALICHI VIRTUAL OFFICE v2.0 (SQLite WAL + FTS5 + AGY)   ")
    print(f"  http://localhost:{args.port}/                            ")
    print("==========================================================", flush=True)
    web.run_app(app, host=args.host, port=args.port, print=None)


if __name__ == "__main__":
    main()
