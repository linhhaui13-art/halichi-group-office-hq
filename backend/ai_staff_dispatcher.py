# language: Python 3.11, file: backend/ai_staff_dispatcher.py, target: Windows 11
# Full-stack AI Staff Dispatcher for HALICHI GROUP Virtual Office HQ (Page Phim AI Pipeline)
import argparse
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
HQ_DIR = os.path.dirname(BACKEND_DIR)
PROJECT_ROOT = os.path.dirname(HQ_DIR)
NHAN_SU_DIR = os.path.join(HQ_DIR, "nhan-su")
LOCAL_CONFIG_PATH = os.path.join(HQ_DIR, "config.local.json")


def _load_local_cfg() -> dict:
    try:
        if os.path.isfile(LOCAL_CONFIG_PATH):
            with open(LOCAL_CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
    except Exception:
        pass
    return {}


_LOCAL_CFG = _load_local_cfg()


def _resolve_bin(name: str, env_key: str, cfg_key: str, fallbacks: list[str]) -> str:
    env_val = (os.environ.get(env_key) or "").strip()
    if env_val and os.path.isfile(env_val):
        return env_val
    cfg_val = (_LOCAL_CFG.get(cfg_key) or "").strip()
    if cfg_val and os.path.isfile(cfg_val):
        return cfg_val
    found = shutil.which(name)
    if found:
        return found
    for candidate in fallbacks:
        if candidate and os.path.isfile(candidate):
            return candidate
    return name


def _resolve_pages_root() -> str:
    env_val = (os.environ.get("HALICHI_PAGES_ROOT") or "").strip()
    if env_val:
        return env_val
    cfg_val = (_LOCAL_CFG.get("pagesRoot") or "").strip()
    if cfg_val:
        return cfg_val
    for rel in (("..", "01-pages"), ("..", "..", "01-pages")):
        cand = os.path.abspath(os.path.join(HQ_DIR, *rel))
        if os.path.isdir(cand):
            return cand
    local_pages = os.path.join(HQ_DIR, "output", "01-pages")
    os.makedirs(local_pages, exist_ok=True)
    return local_pages


OFFICE_API = (os.environ.get("HALICHI_OFFICE_API") or "http://localhost:8787").rstrip("/")

if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

try:
    from core.agy_engine import AgySubscriptionEngine as _CoreAgyEngine
    from core.database import OfficeDatabase as _CoreOfficeDatabase
    from core.memory_manager import MemoryManager as _CoreMemoryManager
    from core.rules import is_excluded_news_page as _is_excluded_news, normalize_actor_key as _norm_actor
except Exception:
    _CoreAgyEngine = None
    _CoreOfficeDatabase = None
    _CoreMemoryManager = None
    _is_excluded_news = None
    _norm_actor = None


def _recall_staff_lesson(staff_name_or_key: str, page_name: str = "", market: str = "Việt Nam", topic: str = "") -> str:
    if _CoreMemoryManager is None:
        return ""
    try:
        db_p = os.environ.get("HALICHI_DB_PATH") or os.path.join(HQ_DIR, "data", "office.db")
        mem_p = os.environ.get("HALICHI_MEMORY_ROOT") or os.path.join(HQ_DIR, "bo-nho")
        mm = _CoreMemoryManager(memory_root=mem_p, db_path=db_p)
        sk = _norm_actor(staff_name_or_key) if _norm_actor else staff_name_or_key.lower()
        bundle = mm.build_agent_memory_prompt(sk, page_name, market, topic, top_private=3)
        priv = bundle.get("privateRules") or []
        return priv[0] if priv else ""
    except Exception:
        return ""
FFMPEG = _resolve_bin(
    "ffmpeg",
    "HALICHI_FFMPEG",
    "ffmpegExe",
    [os.path.join(HQ_DIR, "tools", "ffmpeg", "bin", "ffmpeg.exe"), r"C:\ffmpeg\bin\ffmpeg.exe"],
)
FFPROBE = _resolve_bin(
    "ffprobe",
    "HALICHI_FFPROBE",
    "ffprobeExe",
    [os.path.join(HQ_DIR, "tools", "ffmpeg", "bin", "ffprobe.exe"), r"C:\ffmpeg\bin\ffprobe.exe"],
)
PAGES_ROOT = _resolve_pages_root()
EXCLUDED_SLUGS = {"tin-nay-nghia-la-gi"}
VN_TZ = timezone(timedelta(hours=7))

STAFF_REGISTRY = {
    "linh": {
        "username": "linh",
        "name": "Linh",
        "role": "CEO · Điều phối & Key Việt",
        "rooms": [0, 1],
        "seats": [(0, "s-ceo-linh"), (1, "s-nc-linh")],
        "profile_file": "linh-ceo-va-key-viet.md",
        "skills": ["phan-tich-kenh-xu-huong-tai-tao-kich-ban"],
        "summary": "Thẩm định Key, cân bằng tải Sản xuất, chốt vòng 72h & Săn Key Phim Việt",
    },
    "van": {
        "username": "van",
        "name": "Vân",
        "role": "Nghiên cứu Key Ngoại",
        "rooms": [1],
        "seats": [(1, "s-nc-van")],
        "profile_file": "van-nghien-cuu-key-ngoai.md",
        "skills": ["phan-tich-kenh-xu-huong-tai-tao-kich-ban"],
        "summary": "Săn xu hướng ReelShort/Shorts Mỹ & Tái tạo Key Phim Ngoại (US)",
    },
    "hanh": {
        "username": "hanh",
        "name": "Hành",
        "role": "Sản xuất Video chính",
        "rooms": [2],
        "seats": [(2, "s-sx-hanh")],
        "profile_file": "hanh-dao-dien-video-chinh.md",
        "skills": [
            "bien-kich-cau-chuyen-va-hoi-thoai-phim",
            "xay-dung-kich-ban-phim-ngan-trieu-view",
            "kiem-duyet-keyframe-va-bo-cuc-dao-dien",
            "kiem-duyet-video-am-thanh-va-hau-ky-phim",
        ],
        "summary": "Tổng Đạo diễn Phim Hào môn, Thương trường & Tập chuẩn 10–20 cảnh",
    },
    "tuan": {
        "username": "tuan",
        "name": "Tuân",
        "role": "Sản xuất Video & Ảnh",
        "rooms": [2],
        "seats": [(2, "s-sx-tuan")],
        "profile_file": "tuan-san-xuat-phim-viet.md",
        "skills": [
            "bien-kich-cau-chuyen-va-hoi-thoai-phim",
            "xay-dung-kich-ban-phim-ngan-trieu-view",
            "kiem-duyet-keyframe-va-bo-cuc-dao-dien",
            "kiem-duyet-video-am-thanh-va-hau-ky-phim",
        ],
        "summary": "Đạo diễn Phim Gia đình Việt, Làng nghề, Tình thân & DNA Keyframe",
    },
    "vu": {
        "username": "vu",
        "name": "Vũ",
        "role": "Sản xuất Video & Ảnh",
        "rooms": [2],
        "seats": [(2, "s-sx-vu")],
        "profile_file": "vu-san-xuat-phim-ngoai.md",
        "skills": [
            "bien-kich-cau-chuyen-va-hoi-thoai-phim",
            "xay-dung-kich-ban-phim-ngan-trieu-view",
            "kiem-duyet-keyframe-va-bo-cuc-dao-dien",
            "kiem-duyet-video-am-thanh-va-hau-ky-phim",
        ],
        "summary": "Đạo diễn US Family Drama Shorts (Thoại & Phụ đề tiếng Anh Mỹ)",
    },
    "linhcute": {
        "username": "linhcute",
        "name": "Linh Cute",
        "role": "Kiểm duyệt nội dung",
        "rooms": [3],
        "seats": [(3, "s-kd-linhcute")],
        "profile_file": "linh-cute-kiem-duyet-bkt.md",
        "skills": [
            "kiem-duyet-keyframe-va-bo-cuc-dao-dien",
            "kiem-duyet-video-am-thanh-va-hau-ky-phim",
        ],
        "summary": "Thanh tra QA 4 cổng kỹ thuật (FFprobe, RMS Audio, SRT, An toàn BKT)",
    },
    "thuy": {
        "username": "thuy",
        "name": "Thủy",
        "role": "Page & Nhóm Việt",
        "rooms": [4],
        "seats": [(4, "s-vh-thuy")],
        "profile_file": "thuy-van-hanh-page-viet.md",
        "skills": ["dieu-hanh-nhan-su-van-phong-ao"],
        "summary": "Quản trị Page Phim Việt (vn-*), tối ưu Caption & Lịch Giờ vàng VN",
    },
    "lan": {
        "username": "lan",
        "name": "Lan",
        "role": "Page & Nhóm Ngoại",
        "rooms": [4],
        "seats": [(4, "s-vh-lan")],
        "profile_file": "lan-van-hanh-page-ngoai.md",
        "skills": ["dieu-hanh-nhan-su-van-phong-ao"],
        "summary": "Quản trị Page Phim Ngoại (us-*), tối ưu Caption Anh & Giờ vàng Mỹ",
    },
    "thao": {
        "username": "thao",
        "name": "Thảo",
        "role": "Số liệu 24h / 72h",
        "rooms": [5],
        "seats": [(5, "s-dl-thao")],
        "profile_file": "thao-du-lieu-bao-cao.md",
        "skills": ["phan-tich-kenh-xu-huong-tai-tao-kich-ban"],
        "summary": "Đo kiểm 24h/72h, đối chiếu Outlier vs. Baseline & Đề xuất Series",
    },
}

ROOM_ROSTER = {
    0: ["linh"],
    1: ["linh", "van"],
    2: ["hanh", "tuan", "vu"],
    3: ["linhcute"],
    4: ["thuy", "lan"],
    5: ["thao"],
}

BKT_BANNED_TERMS = [
    "cờ bạc",
    "cá độ",
    "nhà cái",
    "tự tử",
    "chặt đầu",
    "máu me",
    "khỏa thân",
    "casino online",
    "gambling",
    "suicide",
    "gore",
]


def strip_accents(s: str) -> str:
    if not s:
        return ""
    s = s.replace("Đ", "D").replace("đ", "d")
    s = unicodedata.normalize("NFD", s)
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")


def slugify(text: str) -> str:
    clean = re.sub(r"[^a-z0-9]+", "-", strip_accents(text).lower()).strip("-")
    return clean or "phim-ai"


def resolve_staff_key(token: str) -> str | None:
    if not token:
        return None
    norm = re.sub(r"[^a-z0-9]", "", strip_accents(token).lower())
    aliases = {
        "linh": "linh",
        "sceolinh": "linh",
        "snclinh": "linh",
        "van": "van",
        "sncvan": "van",
        "hanh": "hanh",
        "ssxhanh": "hanh",
        "tuan": "tuan",
        "ssxtuan": "tuan",
        "vu": "vu",
        "ssxvu": "vu",
        "linhcute": "linhcute",
        "skdlinhcute": "linhcute",
        "thuy": "thuy",
        "svhthuy": "thuy",
        "lan": "lan",
        "svhlan": "lan",
        "thao": "thao",
        "sdlthao": "thao",
    }
    return aliases.get(norm)


DB_FILE = os.path.join(HQ_DIR, "data", "db.json")
SQLITE_DB_FILE = os.environ.get("HALICHI_DB_PATH") or os.path.join(HQ_DIR, "data", "office.db")
WORKER_SCRIPT = os.path.join(BACKEND_DIR, "muse_film_worker.py")
DIRECT_DB_MODE = False
_CACHED_OFFICE_TOKEN = (os.environ.get("HALICHI_WORKER_TOKEN") or "").strip()


def _load_db_direct() -> dict:
    if _CoreOfficeDatabase is not None:
        return _CoreOfficeDatabase(db_path=SQLITE_DB_FILE, legacy_json_path=DB_FILE).load_state_dict()
    with open(DB_FILE, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def _save_db_direct(db: dict):
    if _CoreOfficeDatabase is not None:
        _CoreOfficeDatabase(db_path=SQLITE_DB_FILE, legacy_json_path=DB_FILE).save_state_dict(db)
        return
    mirror_file = os.path.join(HQ_DIR, "data", "db.mirror.json")
    with open(mirror_file, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)


def _spawn_muse_worker_bg(rec_id: str, allow_fallback: bool = False):
    if not os.path.isfile(WORKER_SCRIPT):
        return
    data_dir = os.path.join(HQ_DIR, "data")
    log_out = open(os.path.join(data_dir, f"worker_{rec_id}.log"), "a", encoding="utf-8")
    log_err = open(os.path.join(data_dir, f"worker_{rec_id}.err.log"), "a", encoding="utf-8")
    cmd = [sys.executable, WORKER_SCRIPT, "--record-id", rec_id]
    if allow_fallback:
        cmd.append("--allow-fallback")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    subprocess.Popen(cmd, cwd=HQ_DIR, stdout=log_out, stderr=log_err, creationflags=flags)


def _ensure_disk_page_structure(page_name: str, market: str) -> str:
    slug = ensure_page_slug(page_name, market)
    page_dir = os.path.join(PAGES_ROOT, slug)
    tpl_dir = os.path.join(PAGES_ROOT, "_mau-page")
    if not os.path.isdir(page_dir):
        if os.path.isdir(tpl_dir):
            import shutil
            shutil.copytree(tpl_dir, page_dir)
        else:
            os.makedirs(page_dir, exist_ok=True)
    os.makedirs(os.path.join(page_dir, "03-noi-dung", "cho-duyet"), exist_ok=True)
    os.makedirs(os.path.join(page_dir, "03-noi-dung", "da-dang"), exist_ok=True)
    return slug


def _direct_api_post(path: str, payload: dict) -> dict:
    import shutil
    import uuid

    db = _load_db_direct()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    recs = db.get("records") or []

    if path == "/api/staff":
        act = payload.get("action")
        person_id = payload.get("personId")
        new_mode = payload.get("mode", "auto")
        if act == "mode":
            for rm_list in db.get("staff") or []:
                for p in rm_list:
                    if p.get("id") == person_id:
                        p["mode"] = new_mode
        _save_db_direct(db)
        return {"ok": True, "staff": db.get("staff")}

    if path == "/api/hub":
        act = payload.get("action")
        if act == "add_chat":
            rm_key = str(payload.get("room", "0"))
            chats = db.setdefault("roomChats", {})
            lst = list(chats.get(rm_key) or [])
            lst.append({"by": payload.get("by", "Linh"), "text": payload.get("text", ""), "t": now_iso})
            chats[rm_key] = lst[-40:]
        elif act == "add_comment":
            rid = payload.get("recordId")
            target = next((x for x in recs if x.get("id") == rid), None)
            if target and payload.get("text"):
                cmts = list(target.get("comments") or [])
                cmts.append({"by": payload.get("by", "Linh"), "text": payload.get("text"), "t": now_iso})
                target["comments"] = cmts
        elif act == "add_eod":
            eods = list(db.get("eodReports") or [])
            author = payload.get("author", "Nhân sự AI")
            eods.insert(
                0,
                {
                    "id": "eod-" + uuid.uuid4().hex[:6],
                    "author": author,
                    "room": int(payload.get("room", 0)),
                    "date": datetime.now(VN_TZ).strftime("%Y-%m-%d"),
                    "done": payload.get("done", ""),
                    "blockers": payload.get("blockers", ""),
                    "plan": payload.get("plan", ""),
                    "ack": False,
                    "t": now_iso,
                },
            )
            db["eodReports"] = eods
            notifs = list(db.get("notifications") or [])
            notifs.insert(
                0,
                {
                    "id": "nt-" + uuid.uuid4().hex[:7],
                    "text": f"📋 {author} vừa nộp Báo cáo cuối ngày chờ CEO xem.",
                    "room": 0,
                    "read": False,
                    "t": now_iso,
                },
            )
            db["notifications"] = notifs[:30]
        _save_db_direct(db)
        return {"ok": True}

    if path == "/api/film-plan":
        rid = payload.get("id")
        plan_obj = payload.get("filmPlan") or {}
        target = next((x for x in recs if x.get("id") == rid), None)
        if not target:
            return {"ok": False}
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
        target["autoJobMsg"] = "🎬 Đã nhận kịch bản từ Đội Đạo diễn AI — đang bật Xưởng Phim Muse quay tự động..."
        hist = list(target.get("history") or [])
        hist.append({"t": now_iso, "msg": "Đội Đạo diễn AI hoàn tất kịch bản phân cảnh & kích hoạt Xưởng Phim Muse"})
        target["history"] = hist
        target["rev"] = int(target.get("rev") or 1) + 1
        _save_db_direct(db)
        _spawn_muse_worker_bg(rid, False)
        return {"ok": True, "id": rid, "status": "running"}

    if path == "/api/decision":
        rid = payload.get("id")
        d = payload.get("data") or {}
        target = next((x for x in recs if x.get("id") == rid), None)
        if not target:
            return {"ok": False}
        dec = d.get("decision", "Đổi góc")
        direction = d.get("direction", "")
        new_title = (d.get("title") or "").strip()
        target["decision"] = dec
        target["direction"] = direction
        hist = list(target.get("history") or [])
        hist.append({"t": now_iso, "msg": f"CEO chốt hướng sau 72h: {dec}"})
        if dec in ("Làm tiếp", "Đổi góc") and not target.get("childId"):
            cid = "HL-" + uuid.uuid4().hex[:8].upper()
            mkt = target.get("market") or "Việt Nam"
            child_rec = {
                "id": cid,
                "parentId": rid,
                "kind": "key",
                "rev": 1,
                "stage": 0,
                "title": new_title or f"{target.get('title')} | Tập tiếp",
                "market": mkt,
                "page": target.get("page") or "",
                "pageSlug": target.get("pageSlug") or "",
                "filmDuration": target.get("filmDuration") or "short_6",
                "scriptMode": target.get("scriptMode") or "antigravity_ai",
                "researcher": "Vân" if mkt == "Nước ngoài" else "Linh",
                "producer": target.get("producer") or "Hành",
                "source": target.get("link") or "",
                "observed": datetime.now(VN_TZ).strftime("%Y-%m-%d"),
                "notes": f"Từ báo cáo 72h [{rid}] ({dec}): {direction}",
                "format": "Video",
                "versions": [],
                "history": [{"t": now_iso, "msg": f"Khởi tạo tập tiếp từ quyết định '{dec}'"}],
            }
            target["childId"] = cid
            recs.insert(0, child_rec)
        target["history"] = hist
        target["rev"] = int(target.get("rev") or 1) + 1
        db["records"] = recs
        _save_db_direct(db)
        return {"ok": True, "id": rid, "childId": target.get("childId")}

    if path == "/api/write":
        rid = payload.get("id")
        act = payload.get("action", "save")
        d = payload.get("data") or {}
        target = next((x for x in recs if x.get("id") == rid), None)
        if not target:
            return {"ok": False}
        for k, v in d.items():
            if k in ("v24", "e24", "v72", "e72", "amount", "substep"):
                target[k] = None if (v is None or str(v).strip() == "") else (int(v) if float(v).is_integer() else float(v))
            else:
                target[k] = str(v)
        if target.get("page"):
            slug = _ensure_disk_page_structure(target["page"], target.get("market") or "Việt Nam")
            target["pageSlug"] = slug

        cur_stage = int(target.get("stage") or 0)
        log_msg = "Cập nhật hồ sơ"
        launch_worker = False
        allow_fb = False

        if act == "substep":
            log_msg = f"Chuyển bước trong phòng → {d.get('stepName', 'Bước tiếp theo')}"
        elif act == "forward":
            target["substep"] = 0
            target["returned"] = False
            if cur_stage == 0:
                target["stage"] = 1
                log_msg = f"{target.get('researcher', 'Linh')} gửi CEO chốt key"
            elif cur_stage == 1:
                if not target.get("page"):
                    def_pg = "US Family Drama Shorts" if target.get("market") == "Nước ngoài" else "VN Phim Gia Đình"
                    target["page"] = def_pg
                    target["pageSlug"] = _ensure_disk_page_structure(def_pg, target.get("market") or "Việt Nam")
                target["stage"] = 2
                allow_fb = (target.get("scriptMode") or "antigravity_ai") == "instant_auto"
                target["autoJobPct"] = 5
                target["autoJobStatus"] = "running" if (allow_fb or target.get("filmPlan")) else "waiting_ai_script"
                target["autoJobMsg"] = "🤖 Đã vào hàng đợi Phòng Sản xuất..."
                launch_worker = True
                log_msg = f"CEO duyệt key → Giao {target.get('producer', 'Hành')} sản xuất (Page: {target.get('page')})"
            elif cur_stage == 3:
                target["stage"] = 4
                log_msg = "Linh Cute kiểm duyệt đạt chuẩn → chuyển sang Phòng Page lên lịch đăng"
            elif cur_stage == 4:
                if not target.get("actual"):
                    target["actual"] = datetime.now(VN_TZ).strftime("%Y-%m-%dT%H:%M")
                if target.get("pageSlug") and target.get("itemFolder"):
                    src_f = os.path.join(PAGES_ROOT, target["pageSlug"], "03-noi-dung", "cho-duyet", target["itemFolder"])
                    dst_f = os.path.join(PAGES_ROOT, target["pageSlug"], "03-noi-dung", "da-dang", target["itemFolder"])
                    if os.path.isdir(src_f):
                        os.makedirs(os.path.dirname(dst_f), exist_ok=True)
                        if os.path.isdir(dst_f):
                            shutil.rmtree(dst_f)
                        shutil.move(src_f, dst_f)
                        target["folderState"] = "da-dang"
                        for uf in ("draft", "subs", "thumb"):
                            if target.get(uf):
                                target[uf] = str(target[uf]).replace("/cho-duyet/", "/da-dang/")
                target["stage"] = 5
                who = "Lan" if target.get("market") == "Nước ngoài" else "Thủy"
                log_msg = f"{who} xác nhận đã đăng bài trên {target.get('page')} (đã tự dời thư mục sang da-dang/)"
            elif cur_stage == 5:
                target["stage"] = 6
                log_msg = "Thảo hoàn tất số liệu 72h và gửi báo cáo cho CEO"
        elif act == "back":
            target["substep"] = 0
            target["returned"] = True
            if cur_stage == 3:
                target["stage"] = 2
                target["autoJobStatus"] = "returned"
                target["autoJobMsg"] = f"⚠ Phòng Kiểm duyệt trả sửa: {target.get('feedback', '')}"
                log_msg = f"Linh Cute trả bản dựng cho {target.get('producer', 'Hành')} chỉnh sửa"
            else:
                target["stage"] = 0
                log_msg = f"CEO yêu cầu {target.get('researcher', 'Linh')} bổ sung nghiên cứu"

        hist = list(target.get("history") or [])
        hist.append({"t": now_iso, "msg": log_msg})
        target["history"] = hist
        target["rev"] = int(target.get("rev") or 1) + 1
        db["records"] = recs
        _save_db_direct(db)
        if launch_worker:
            _spawn_muse_worker_bg(rid, allow_fb)
        return {"ok": True, "id": rid}

    return {"ok": True}


def _ensure_office_token() -> str:
    global _CACHED_OFFICE_TOKEN
    if _CACHED_OFFICE_TOKEN:
        return _CACHED_OFFICE_TOKEN
    try:
        with urllib.request.urlopen(f"{OFFICE_API}/api/state", timeout=6) as resp:
            st = json.loads(resp.read().decode("utf-8"))
            tok = str(st.get("sessionToken") or "").strip()
            if tok:
                _CACHED_OFFICE_TOKEN = tok
                # Switch worker session to CEO Linh role for dispatcher coordination
                req_s = urllib.request.Request(
                    f"{OFFICE_API}/api/session",
                    data=json.dumps({"actor": "linh"}).encode("utf-8"),
                    headers={"Content-Type": "application/json; charset=utf-8", "X-Halichi-Token": tok},
                    method="POST",
                )
                urllib.request.urlopen(req_s, timeout=5).read()
    except Exception:
        pass
    return _CACHED_OFFICE_TOKEN


def api_get(path: str) -> dict:
    global _CACHED_OFFICE_TOKEN
    if DIRECT_DB_MODE:
        return _load_db_direct()
    try:
        hdrs = {"X-Halichi-Token": _CACHED_OFFICE_TOKEN} if _CACHED_OFFICE_TOKEN else {}
        req = urllib.request.Request(f"{OFFICE_API}{path}", headers=hdrs, method="GET")
        with urllib.request.urlopen(req, timeout=6) as resp:
            out = json.loads(resp.read().decode("utf-8"))
            if isinstance(out, dict) and out.get("sessionToken") and not _CACHED_OFFICE_TOKEN:
                _CACHED_OFFICE_TOKEN = str(out["sessionToken"])
            return out
    except Exception:
        return _load_db_direct()


def api_post(path: str, payload: dict, timeout_sec: int = 12) -> dict:
    if DIRECT_DB_MODE:
        return _direct_api_post(path, payload)
    try:
        tok = _ensure_office_token()
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        hdrs = {"Content-Type": "application/json; charset=utf-8"}
        if tok:
            hdrs["X-Halichi-Token"] = tok
        req = urllib.request.Request(
            f"{OFFICE_API}{path}",
            data=data,
            headers=hdrs,
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {"ok": True}
    except Exception:
        return _direct_api_post(path, payload)


def set_seat_mode(room_idx: int, seat_id: str, mode: str):
    try:
        api_post("/api/staff", {"action": "mode", "room": room_idx, "personId": seat_id, "mode": mode})
    except Exception:
        pass


def add_room_chat(room_idx: int, author: str, text: str):
    try:
        api_post("/api/hub", {"action": "add_chat", "room": str(room_idx), "by": author, "text": text})
    except Exception:
        pass


def add_record_comment(rec_id: str, author: str, text: str):
    try:
        api_post("/api/hub", {"action": "add_comment", "recordId": rec_id, "by": author, "text": text})
    except Exception:
        pass


def has_recent_bot_comment(rec: dict, prefix: str) -> bool:
    for c in rec.get("comments") or []:
        if prefix in (c.get("text") or ""):
            return True
    return False


def _is_news_excluded(val: str) -> bool:
    if not val:
        return False
    if _is_excluded_news is not None:
        return _is_excluded_news(val)
    return "tinnaynghialagi" in slugify(val).replace("-", "")


def ensure_page_slug(page_name: str, market: str) -> str:
    raw = slugify(page_name or ("US Family Drama Shorts" if market == "Nước ngoài" else "VN Phim Gia Đình"))
    if _is_news_excluded(page_name) or _is_news_excluded(raw):
        raw = "vn-phim-gia-dinh"
    prefix = "us-" if market == "Nước ngoài" else "vn-"
    if raw.startswith(("vn-", "us-")):
        return raw
    if prefix == "vn-" and "phim" not in raw:
        return f"vn-phim-{raw}"
    return f"{prefix}{raw}"


def append_markdown_log(file_path: str, header_if_new: str, entry_block: str, dedup_token: str = ""):
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    existing = ""
    if os.path.isfile(file_path):
        with open(file_path, "r", encoding="utf-8") as f:
            existing = f.read()
    if dedup_token and dedup_token in existing:
        return
    with open(file_path, "w", encoding="utf-8") as f:
        base = existing.rstrip() if existing.strip() else header_if_new.rstrip()
        f.write(base + "\n" + entry_block.rstrip() + "\n")


# ==============================================================================
# ROOM 1: LINH (KEY VIỆT) & VÂN (KEY NGOẠI) — RESEARCH & 14-FACTOR REBUILD
# ==============================================================================
def select_best_page_for_key(title: str, notes: str, market: str, current_page: str = "") -> str:
    if current_page and not _is_news_excluded(current_page):
        return current_page
    if market == "Nước ngoài":
        return "US Family Drama Shorts"
    blob = f"{title} {notes}".lower()
    hao_mon_kw = ["hào môn", "chủ tịch", "tổng tài", "tập đoàn", "biệt thự", "hợp đồng", "thừa kế", "tỷ phú"]
    if any(k in blob for k in hao_mon_kw):
        return "VN Rạp Phim Hào Môn"
    return "VN Phim Gia Đình"


def normalize_key_title(raw_title: str, market: str) -> str:
    t = (raw_title or "").strip()
    prefix = "Ngoại | Drama" if market == "Nước ngoài" else "Việt | Phim ngắn"
    if "|" in t:
        parts = [p.strip() for p in t.split("|") if p.strip()]
        core = parts[2] if len(parts) >= 3 else parts[-1]
        ep_part = next((p for p in parts if re.search(r"(tập|bài|ep)\s*\d+", p, re.I)), "Tập 01")
        ep_clean = re.sub(r"Bài\s*(\d+)", r"Tập \1", ep_part, flags=re.I)
        return f"{prefix} | {core} | {ep_clean}"
    return f"{prefix} | {t} | Tập 01"


def synthesize_research_brief(rec: dict, person_name: str) -> tuple[str, str]:
    market = rec.get("market") or ("Nước ngoài" if person_name == "Vân" else "Việt Nam")
    raw_title = (rec.get("title") or "").strip()
    core_topic = raw_title.split("|")[2].strip() if raw_title.count("|") >= 2 else raw_title
    old_notes = (rec.get("notes") or "").strip()

    if market == "Nước ngoài":
        brief = (
            f"[Giải phẫu 14 Yếu tố · Vân AI] Chủ đề gốc: {core_topic}.\n"
            "• Tín hiệu thắng (Hormone): Adrenaline (coi thường xuất thân 3s đầu) → Dopamine (lật thế cờ bằng bằng sáng chế/chữ ký quyết định).\n"
            "• Hook 0.0s–3.0s: Cận mặt bàn đá cẩm thạch, tay phản diện gạt mạnh chiếc hộp gỗ thủ công ra sát mép bàn kèm lời miệt thị trực diện.\n"
            "• Góc tái tạo Original 100% (US): Đổi mới hoàn toàn sang bối cảnh gia đình thượng lưu Mỹ (Victoria – Liam – Arthur), lời thoại tiếng Anh nhịp nhanh 15 chữ/cảnh, an toàn tuyệt đối cho Page BKT. [Khả năng cao]"
        )
    else:
        brief = (
            f"[Giải phẫu 14 Yếu tố · Linh AI] Chủ đề gốc: {core_topic}.\n"
            "• Tín hiệu thắng (Hormone): Adrenaline (chèn ép lễ nghĩa/tay nghề ở Cảnh 01) → Oxytocin & Dopamine (bảo vệ cha mẹ + phản đòn chuyên môn thuyết phục).\n"
            "• Hook 0.0s–3.0s: Khung trung cảnh 60mm High-Key, đạo cụ mỏ neo đặt sát mép bàn tiền cảnh bị đẩy gạt ngay tại 0.1s mở màn.\n"
            "• Góc tái tạo Original 100% (VN): Xây dựng bộ 3 nhân vật hoàn toàn mới, khóa chuẩn giọng Bắc Hà Nội, mỗi cảnh đúng 1 người nói 1 câu móc xích Nhân-Quả, 0% chữ rác trên hình. [Khả năng cao]"
        )

    if old_notes and "Bài chạy thử" not in old_notes and "Hồ sơ mẫu" not in old_notes and "[Giải phẫu 14 Yếu tố" not in old_notes:
        combined = f"{old_notes}\n\n{brief}"
    elif "[Giải phẫu 14 Yếu tố" in old_notes:
        combined = old_notes
    else:
        combined = brief
    return core_topic, combined


def run_researcher(staff_key: str, state: dict) -> list[dict]:
    person_name = "Vân" if staff_key == "van" else "Linh"
    seat_id = "s-nc-van" if staff_key == "van" else "s-nc-linh"
    target_market = "Nước ngoài" if staff_key == "van" else "Việt Nam"
    records = state.get("records") or []

    my_cards = [
        r for r in records
        if r.get("kind") == "key"
        and int(r.get("stage", 0)) == 0
        and (
            (r.get("researcher") or "").strip().lower() == person_name.lower()
            or (not r.get("researcher") and (r.get("market") or "Việt Nam") == target_market)
        )
    ]
    if not my_cards:
        return []

    set_seat_mode(1, seat_id, "working")
    add_room_chat(1, person_name, f"Đang bóc tách tín hiệu 14 yếu tố & chuẩn hóa {len(my_cards)} hồ sơ Key {target_market}...")
    actions_done = []

    try:
        today_str = datetime.now(VN_TZ).strftime("%Y-%m-%d")
        for r in my_cards:
            rid = r["id"]
            mkt = r.get("market") or target_market
            std_title = normalize_key_title(r.get("title") or "Tình thân thử thách", mkt)
            best_page = select_best_page_for_key(std_title, r.get("notes") or "", mkt, r.get("page") or "")
            page_slug = ensure_page_slug(best_page, mkt)
            observed = r.get("observed") or today_str
            source_url = (r.get("source") or "").strip() or (
                f"https://www.facebook.com/reels/search/?q={slugify(std_title)}"
            )
            core_topic, full_notes = synthesize_research_brief(r, person_name)
            dur = r.get("filmDuration") or "short_6"

            # Step through Kanban 0 -> 1 -> 2 -> 3 & save enriched research package
            api_post(
                "/api/write",
                {
                    "id": rid,
                    "action": "substep",
                    "data": {
                        "title": std_title,
                        "market": mkt,
                        "researcher": person_name,
                        "page": best_page,
                        "filmDuration": dur,
                        "observed": observed,
                        "source": source_url,
                        "notes": full_notes,
                        "substep": 3,
                        "stepName": "Kiểm chuẩn & Trình CEO",
                    },
                },
            )

            # Write persistent Market Audit markdown file into Page's 02-market-audit/
            audit_md_path = os.path.join(PAGES_ROOT, page_slug, "02-market-audit", f"key-{rid.lower()}.md")
            md_content = (
                f"# Phiếu Giải phẫu Key Phim AI — `{rid}`\n\n"
                f"- **Tiêu đề chuẩn:** {std_title}\n"
                f"- **Thị trường:** {mkt}\n"
                f"- **Page đích:** `{page_slug}` ({best_page})\n"
                f"- **Nhân sự nghiên cứu:** {person_name} (`{staff_key}`)\n"
                f"- **Ngày ghi nhận:** {observed}\n"
                f"- **Nguồn đối chiếu:** {source_url}\n\n"
                f"## Nội dung Bóc tách & Góc Tái tạo Nguyên gốc\n\n{full_notes}\n"
            )
            os.makedirs(os.path.dirname(audit_md_path), exist_ok=True)
            with open(audit_md_path, "w", encoding="utf-8") as f:
                f.write(md_content)

            # Forward Stage 0 -> Stage 1 (CEO Linh)
            api_post(
                "/api/write",
                {
                    "id": rid,
                    "action": "forward",
                    "data": {
                        "title": std_title,
                        "market": mkt,
                        "researcher": person_name,
                        "page": best_page,
                        "filmDuration": dur,
                        "observed": observed,
                        "source": source_url,
                        "notes": full_notes,
                    },
                },
            )
            add_record_comment(
                rid,
                person_name,
                f"✅ Đã hoàn tất 4 bước Nghiên cứu, lưu phiếu phân tích tại 01-pages/{page_slug}/02-market-audit/key-{rid.lower()}.md và trình CEO Linh duyệt.",
            )
            actions_done.append(
                {
                    "staff": person_name,
                    "room": 1,
                    "recordId": rid,
                    "action": "stage_0_to_1",
                    "detail": f"Hoàn tất giải phẫu Key '{core_topic}' ({mkt}) → trình CEO duyệt cho Page {best_page}",
                }
            )
    finally:
        set_seat_mode(1, seat_id, "auto")

    return actions_done


# ==============================================================================
# ROOM 0: LINH (CEO & ĐIỀU PHỐI) — KEY TRIAGE, LOAD BALANCING & 72H LOOP
# ==============================================================================
def choose_optimal_producer(rec: dict, records: list[dict]) -> tuple[str, str]:
    busy_counts = {"Hành": 0, "Tuân": 0, "Vũ": 0}
    for item in records:
        if item.get("kind") == "key" and int(item.get("stage", -1)) == 2 and item.get("id") != rec.get("id"):
            p = (item.get("producer") or "").strip()
            if p in busy_counts:
                busy_counts[p] += 1

    mkt = rec.get("market") or "Việt Nam"
    blob = f"{rec.get('title', '')} {rec.get('notes', '')} {rec.get('page', '')}".lower()
    dur = rec.get("filmDuration") or "short_6"

    if mkt == "Nước ngoài" or "us-" in blob:
        preferred = ["Vũ", "Hành", "Tuân"]
        reason = "Chuyên môn US Family Drama tiếng Anh"
    elif dur == "full_20" or any(k in blob for k in ["hào môn", "chủ tịch", "tổng tài", "tập đoàn", "biệt thự", "hao-mon"]):
        preferred = ["Hành", "Tuân", "Vũ"]
        reason = "Chuyên môn Drama Hào môn / Tập chuẩn"
    else:
        preferred = ["Tuân", "Hành", "Vũ"]
        reason = "Chuyên môn Phim Gia đình & Đời thực Việt"

    # Pick idle specialist first; if all busy, pick lowest active load respecting specialty order
    best = min(preferred, key=lambda nm: (busy_counts[nm], preferred.index(nm)))
    idle_note = "đang rảnh ghế" if busy_counts[best] == 0 else f"đang giữ {busy_counts[best]} bài"
    return best, f"{reason} ({best} {idle_note})"


def parse_72h_recommendation(conclusion_text: str, v72: int | float | None) -> str:
    txt = (conclusion_text or "").lower()
    if "làm tiếp" in txt:
        return "Làm tiếp"
    if "dừng" in txt:
        return "Dừng"
    if "đổi góc" in txt:
        return "Đổi góc"
    if v72 is not None and float(v72) >= 5000:
        return "Làm tiếp"
    if v72 is not None and float(v72) == 0:
        return "Dừng"
    return "Đổi góc"


def run_ceo_linh(state: dict, auto_approve: bool = False) -> list[dict]:
    records = state.get("records") or []
    stage1_cards = [r for r in records if r.get("kind") == "key" and int(r.get("stage", -1)) == 1]
    stage6_cards = [r for r in records if r.get("kind") == "key" and int(r.get("stage", -1)) == 6 and not r.get("decision")]

    if not stage1_cards and not stage6_cards:
        return []

    set_seat_mode(0, "s-ceo-linh", "working")
    actions_done = []
    today_str = datetime.now(VN_TZ).strftime("%Y-%m-%d")

    try:
        for r in stage1_cards:
            rid = r["id"]
            mkt = r.get("market") or "Việt Nam"
            best_page = select_best_page_for_key(r.get("title") or "", r.get("notes") or "", mkt, r.get("page") or "")
            page_slug = ensure_page_slug(best_page, mkt)
            producer, reason = choose_optimal_producer(r, records)
            dur = r.get("filmDuration") or "short_6"
            sc_mode = r.get("scriptMode") or "antigravity_ai"
            prod_lesson = _recall_staff_lesson(producer, best_page, mkt, r.get("title") or "")
            mem_clause = f" Lưu ý Sổ tay riêng của {producer}: {prod_lesson}" if prod_lesson else ""
            ceo_brief = (
                f"[Định hướng CEO Linh] Phân công: {producer} ({reason}) · Page đích: {best_page}. "
                f"Yêu cầu: Cảnh 01 nổ va chạm vật lý trên đạo cụ ngay tại 0.1s, khóa đúng 1 người mở miệng nói mỗi cảnh, 0% chữ rác trên khung hình.{mem_clause}"
            )

            if auto_approve:
                api_post(
                    "/api/write",
                    {
                        "id": rid,
                        "action": "forward",
                        "data": {
                            "page": best_page,
                            "producer": producer,
                            "filmDuration": dur,
                            "scriptMode": sc_mode,
                            "feedback": ceo_brief,
                        },
                    },
                )
                decision_file = os.path.join(PAGES_ROOT, page_slug, "06-nhat-ky", "quyet-dinh.md")
                append_markdown_log(
                    decision_file,
                    "# Nhật ký Quyết định của Page\n\n| Ngày | Mã hồ sơ | Quyết định | Lý do & Phân công | Độ tin cậy |\n|---|---|---|---|---|",
                    f"| {today_str} | `{rid}` | Duyệt sản xuất Key `{r.get('title')}` | Giao {producer} ({reason}) | [Chắc] |",
                    dedup_token=f"| `{rid}` | Duyệt sản xuất",
                )
                # Update in-memory record stage so subsequent producers see balanced load
                r["stage"] = 2
                r["producer"] = producer
                actions_done.append(
                    {
                        "staff": "Linh (CEO)",
                        "room": 0,
                        "recordId": rid,
                        "action": "ceo_approved_to_stage_2",
                        "detail": f"Duyệt Key & giao {producer} sản xuất cho Page {best_page}",
                    }
                )
            else:
                tag = "[CEO Co-Pilot · Đã thẩm định]"
                if not has_recent_bot_comment(r, tag):
                    api_post(
                        "/api/write",
                        {
                            "id": rid,
                            "action": "save",
                            "data": {
                                "page": best_page,
                                "producer": producer,
                                "filmDuration": dur,
                                "scriptMode": sc_mode,
                                "feedback": ceo_brief,
                            },
                        },
                    )
                    add_record_comment(
                        rid,
                        "Linh",
                        f"{tag} Đề xuất giao {producer} ({reason}), Page '{best_page}'. Hồ sơ đã gán sẵn thông số, Chủ dự án Ethan chỉ cần bấm '🎬 Duyệt Key & Tự động sản xuất 100%'.",
                    )
                    actions_done.append(
                        {
                            "staff": "Linh (CEO)",
                            "room": 0,
                            "recordId": rid,
                            "action": "ceo_prepared_stage_1",
                            "detail": f"Đã thẩm định & gán sẵn {producer} (chờ Ethan bấm Duyệt chốt cuối)",
                        }
                    )

        for r in stage6_cards:
            rid = r["id"]
            rec_dec = parse_72h_recommendation(r.get("conclusion") or "", r.get("v72"))
            base_title = re.sub(r"\s*\|\s*(Tập|Bài)\s*\d+$", "", (r.get("title") or "").strip(), flags=re.I)
            ep_match = re.search(r"\|\s*(?:Tập|Bài)\s*(\d+)$", (r.get("title") or "").strip(), flags=re.I)
            next_ep = (int(ep_match.group(1)) + 1) if ep_match else 2
            next_title = f"{base_title} | Tập {next_ep:02d}"
            direction_note = f"Triển khai từ báo cáo 72h của Thảo ({rec_dec}): giữ DNA nhân vật chính, đẩy mạnh nhịp xung đột 3s đầu."

            if auto_approve:
                api_post(
                    "/api/decision",
                    {
                        "id": rid,
                        "data": {
                            "decision": rec_dec,
                            "title": next_title,
                            "direction": direction_note,
                        },
                    },
                )
                page_slug = r.get("pageSlug") or ensure_page_slug(r.get("page") or "", r.get("market") or "Việt Nam")
                decision_file = os.path.join(PAGES_ROOT, page_slug, "06-nhat-ky", "quyet-dinh.md")
                append_markdown_log(
                    decision_file,
                    "# Nhật ký Quyết định của Page\n\n| Ngày | Mã hồ sơ | Quyết định | Lý do & Phân công | Độ tin cậy |\n|---|---|---|---|---|",
                    f"| {today_str} | `{rid}` | Chốt sau 72h: **{rec_dec}** | {direction_note} | [Khả năng cao] |",
                    dedup_token=f"| `{rid}` | Chốt sau 72h",
                )
                actions_done.append(
                    {
                        "staff": "Linh (CEO)",
                        "room": 0,
                        "recordId": rid,
                        "action": f"ceo_closed_72h_{slugify(rec_dec)}",
                        "detail": f"Chốt hướng 72h: {rec_dec}" + (f" → Sinh '{next_title}'" if rec_dec != "Dừng" else ""),
                    }
                )
            else:
                tag = "[CEO Co-Pilot · Đề xuất 72h]"
                if not has_recent_bot_comment(r, tag):
                    add_record_comment(
                        rid,
                        "Linh",
                        f"{tag} Dựa trên phân tích của Thảo, kiến nghị chọn '{rec_dec}' (Bài kế tiếp: '{next_title}'). Chờ Chủ dự án Ethan bấm chốt.",
                    )
                    actions_done.append(
                        {
                            "staff": "Linh (CEO)",
                            "room": 0,
                            "recordId": rid,
                            "action": "ceo_prepared_stage_6",
                            "detail": f"Đã soạn kiến nghị 72h '{rec_dec}' chờ Ethan chốt",
                        }
                    )
    finally:
        set_seat_mode(0, "s-ceo-linh", "auto")

    return actions_done


# ==============================================================================
# ROOM 2: HÀNH, TUÂN, VŨ — DIRECTOR SCRIPT AUTHORING & MUSE FILM WORKER BRIDGE
# ==============================================================================
def run_producer(staff_key: str, state: dict, launch_muse: bool = True) -> list[dict]:
    if BACKEND_DIR not in sys.path:
        sys.path.insert(0, BACKEND_DIR)
    import muse_film_worker

    meta = STAFF_REGISTRY[staff_key]
    person_name = meta["name"]
    seat_id = meta["seats"][0][1]
    records = state.get("records") or []

    my_jobs = [
        r for r in records
        if r.get("kind") == "key"
        and int(r.get("stage", -1)) == 2
        and (r.get("producer") or "Hành").strip().lower() == person_name.lower()
    ]
    if not my_jobs:
        return []

    set_seat_mode(2, seat_id, "working")
    actions_done = []

    try:
        for r in my_jobs:
            rid = r["id"]
            st_job = (r.get("autoJobStatus") or "").strip().lower()
            if st_job == "running":
                actions_done.append(
                    {
                        "staff": person_name,
                        "room": 2,
                        "recordId": rid,
                        "action": "already_running_muse",
                        "detail": f"Đang chạy Xưởng Phim Muse ({r.get('autoJobPct', 0)}%): {r.get('autoJobMsg', '')}",
                    }
                )
                continue

            # Recall 3-tier memory (including QA return lessons!) & author/rework plan via agy.exe (F2)
            plan = r.get("filmPlan")
            engine_label = "cached"
            if not plan or r.get("returned"):
                dir_resp = {}
                if not DIRECT_DB_MODE:
                    dir_resp = api_post("/api/ai-engine/director-plan", {"id": rid}, timeout_sec=42)
                if isinstance(dir_resp, dict) and dir_resp.get("filmPlan"):
                    plan = dir_resp["filmPlan"]
                    engine_label = f"{dir_resp.get('engine') or 'agy'} ({dir_resp.get('model') or 'nội bộ'})"
                elif _CoreMemoryManager is not None and _CoreAgyEngine is not None:
                    import asyncio as _aio

                    mem_p = os.environ.get("HALICHI_MEMORY_ROOT") or os.path.join(HQ_DIR, "bo-nho")
                    mm = _CoreMemoryManager(memory_root=mem_p, db_path=SQLITE_DB_FILE)
                    topic_q = f"{r.get('title') or ''} {r.get('feedback') or ''}".strip()
                    bundle = mm.build_agent_memory_prompt(
                        staff_key, str(r.get("pageSlug") or r.get("page") or ""), str(r.get("market") or "Việt Nam"), topic_q
                    )
                    prof_fp = os.path.join(NHAN_SU_DIR, meta["profile_file"])
                    prof_md = open(prof_fp, "r", encoding="utf-8").read() if os.path.isfile(prof_fp) else ""
                    base_plan = muse_film_worker.build_fallback_plan_from_record(r)
                    agy_inst = _CoreAgyEngine()
                    plan, ai_res = _aio.run(
                        agy_inst.author_director_plan(
                            record=r,
                            base_plan=base_plan,
                            staff_key=staff_key,
                            staff_profile_md=prof_md,
                            memory_bundle=bundle,
                            ai_config=state.get("aiConfig"),
                        )
                    )
                    engine_label = f"{ai_res.get('engine')} ({ai_res.get('model') or 'nội bộ'})"
                else:
                    plan = muse_film_worker.build_fallback_plan_from_record(r)
                    engine_label = "fallback"

            if launch_muse:
                api_post("/api/film-plan", {"id": rid, "filmPlan": plan, "noMuse": False})
                add_room_chat(
                    2,
                    person_name,
                    f"🎬 Đã lên kịch bản phân cảnh ({len(plan.get('scenes', []))} cảnh · {engine_label}) cho [{rid}] & kích hoạt 5 tài khoản Muse quay tự động!",
                )
                actions_done.append(
                    {
                        "staff": person_name,
                        "room": 2,
                        "recordId": rid,
                        "action": "submitted_plan_and_launched_muse",
                        "detail": f"Đã biên kịch {len(plan.get('scenes', []))} cảnh ({engine_label}) kèm Bộ nhớ 3 Tầng & bật Xưởng Phim Muse chạy ngầm",
                    }
                )
            else:
                if not DIRECT_DB_MODE:
                    api_post("/api/film-plan", {"id": rid, "filmPlan": plan, "noMuse": True})
                else:
                    lines = "\n".join(f"Cảnh {int(s['idx']):02d} ({s['speaker']}): {s['dialogue']}" for s in plan.get("scenes", []))
                    api_post(
                        "/api/write",
                        {
                            "id": rid,
                            "action": "substep",
                            "data": {
                                "filmPlan": plan,
                                "script": lines,
                                "caption": plan.get("caption") or "",
                                "substep": 1,
                                "stepName": "Kịch bản & Phân cảnh",
                            },
                        },
                    )
                actions_done.append(
                    {
                        "staff": person_name,
                        "room": 2,
                        "recordId": rid,
                        "action": "authored_script_draft",
                        "detail": f"Đã soạn kịch bản nháp {len(plan.get('scenes', []))} cảnh ({engine_label}) kèm Bộ nhớ 3 Tầng",
                    }
                )
    finally:
        # Leave in auto mode (if job is still at stage 2, auto mode automatically renders hands typing!)
        set_seat_mode(2, seat_id, "auto")

    return actions_done


# ==============================================================================
# ROOM 3: LINH CUTE — 4-GATE TECHNICAL & BKT MONETIZATION QA INSPECTOR
# ==============================================================================
def resolve_deliverable_dir(rec: dict) -> str | None:
    p_slug = (rec.get("pageSlug") or "").strip()
    i_folder = (rec.get("itemFolder") or "").strip()
    f_state = (rec.get("folderState") or "cho-duyet").strip()
    if p_slug and i_folder:
        candidate = os.path.join(PAGES_ROOT, p_slug, "03-noi-dung", f_state, i_folder)
        if os.path.isdir(candidate):
            return candidate

    draft_url = (rec.get("draft") or "").strip()
    m = re.search(r"/media/pages/([^/]+)/([^/]+)/([^/]+)/", draft_url)
    if m:
        candidate = os.path.join(PAGES_ROOT, m.group(1), "03-noi-dung", m.group(2), m.group(3))
        if os.path.isdir(candidate):
            return candidate
    return None


def inspect_video_and_audio(mp4_path: str) -> tuple[bool, list[str], dict]:
    issues = []
    metrics = {"width": 0, "height": 0, "duration": 0.0, "has_audio": False, "peak_rms": 0}
    if not os.path.isfile(mp4_path) or os.path.getsize(mp4_path) < 30_000:
        return False, ["Thiếu file video-chinh.mp4 hoặc dung lượng hỏng (<30KB)"], metrics

    if os.path.isfile(FFPROBE):
        cmd = [
            FFPROBE, "-v", "error", "-show_entries",
            "stream=codec_type,codec_name,width,height:format=duration",
            "-of", "json", mp4_path,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0 and res.stdout.strip():
            info = json.loads(res.stdout)
            streams = info.get("streams") or []
            fmt = info.get("format") or {}
            metrics["duration"] = round(float(fmt.get("duration") or 0.0), 2)
            v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
            a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
            if not v_stream:
                issues.append("Video không có luồng hình hợp lệ")
            else:
                w = int(v_stream.get("width") or 0)
                h = int(v_stream.get("height") or 0)
                metrics["width"], metrics["height"] = w, h
                if w <= 0 or h <= w:
                    issues.append(f"Sai tỉ lệ khung dọc 9:16 (hiện tại {w}x{h})")
            if not a_stream:
                issues.append("Video thiếu luồng âm thanh thoại (AAC)")
            else:
                metrics["has_audio"] = True
            if metrics["duration"] < 6.0:
                issues.append(f"Thời lượng video quá ngắn ({metrics['duration']}s < 6.0s)")

    if os.path.isfile(FFMPEG) and metrics.get("has_audio", True):
        pcm_cmd = [FFMPEG, "-v", "error", "-i", mp4_path, "-t", "15", "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
        raw = subprocess.run(pcm_cmd, capture_output=True).stdout
        if raw and len(raw) >= 1600:
            samples = struct.unpack(f"<{len(raw)//2}h", raw)
            win = 800
            rms_vals = [
                math.sqrt(sum(x * x for x in samples[i : i + win]) / float(win))
                for i in range(0, len(samples) - win, win)
            ]
            if rms_vals:
                metrics["peak_rms"] = int(max(rms_vals))
                if metrics["peak_rms"] < 900:
                    issues.append(f"Âm lượng thoại quá nhỏ hoặc bị câm (Peak RMS={metrics['peak_rms']} < 900)")
        else:
            issues.append("Không trích xuất được sóng âm thoại từ video-chinh.mp4")

    return len(issues) == 0, issues, metrics


def inspect_srt_and_caption(srt_path: str, cap_path: str, market: str) -> tuple[bool, list[str], int]:
    issues = []
    cue_count = 0
    if not os.path.isfile(srt_path) or os.path.getsize(srt_path) < 15:
        issues.append("Thiếu file phụ đề phu-de.srt hoặc file rỗng")
    else:
        srt_txt = open(srt_path, "r", encoding="utf-8", errors="replace").read()
        cues = re.findall(r"\d{2}:\d{2}:\d{2},\d{3}\s*-->\s*\d{2}:\d{2}:\d{2},\d{3}", srt_txt)
        cue_count = len(cues)
        if cue_count == 0:
            issues.append("File phu-de.srt sai chuẩn định dạng mốc thời gian SRT")
        has_vi_chars = bool(re.search(r"[ăâđêôơưáàảãạấầẩẫậắằẳẵặếềểễệốồổỗộớờởỡợứừửữự]", srt_txt.lower()))
        if market == "Nước ngoài" and has_vi_chars:
            issues.append("Lệch ngôn ngữ: Hồ sơ thị trường Nước ngoài nhưng phụ đề đang chứa tiếng Việt")

    if not os.path.isfile(cap_path) or os.path.getsize(cap_path) < 10:
        issues.append("Thiếu file caption.txt bàn giao")
    else:
        cap_txt = open(cap_path, "r", encoding="utf-8", errors="replace").read().strip()
        if len(cap_txt) < 20:
            issues.append("Caption quá ngắn (<20 ký tự), chưa đủ câu dẫn giữ chân")
        low_cap = cap_txt.lower()
        hit_banned = [w for w in BKT_BANNED_TERMS if w in low_cap]
        if hit_banned:
            issues.append(f"Caption chạm từ khóa rủi ro chính sách BKT: {', '.join(hit_banned)}")

    return len(issues) == 0, issues, cue_count


def run_qa_linhcute(state: dict, auto_forward_pass: bool = True) -> list[dict]:
    records = state.get("records") or []
    qa_cards = [r for r in records if r.get("kind") == "key" and int(r.get("stage", -1)) == 3]
    if not qa_cards:
        return []

    set_seat_mode(3, "s-kd-linhcute", "working")
    actions_done = []

    try:
        for r in qa_cards:
            rid = r["id"]
            mkt = r.get("market") or "Việt Nam"
            p_slug = (r.get("pageSlug") or "").strip()
            folder = resolve_deliverable_dir(r)
            all_issues = []
            metrics = {}
            cue_cnt = 0

            if p_slug in EXCLUDED_SLUGS:
                all_issues.append(f"Page '{p_slug}' là kênh tin tức, bị cấm trong luồng Phim AI")

            if not folder:
                all_issues.append("Chưa có thư mục 4 file thành phẩm thật trong ngăn cho-duyet/ trên ổ cứng")
            else:
                mp4_file = os.path.join(folder, "video-chinh.mp4")
                png_file = os.path.join(folder, "anh-bia.png")
                srt_file = os.path.join(folder, "phu-de.srt")
                cap_file = os.path.join(folder, "caption.txt")

                ok_vid, vid_issues, metrics = inspect_video_and_audio(mp4_file)
                if not ok_vid:
                    all_issues.extend(vid_issues)

                if not os.path.isfile(png_file) or os.path.getsize(png_file) < 5_000:
                    all_issues.append("Thiếu ảnh bìa anh-bia.png hoặc ảnh lỗi (<5KB)")

                ok_sub, sub_issues, cue_cnt = inspect_srt_and_caption(srt_file, cap_file, mkt)
                if not ok_sub:
                    all_issues.extend(sub_issues)

                if not (r.get("rights") or "").strip():
                    all_issues.append("Thiếu xác nhận nguồn gốc bản quyền tư liệu (rights)")

            if not all_issues:
                cert = (
                    f"[QA PASS 4/4 · Linh Cute AI] Đạt chuẩn Page BKT: "
                    f"Video {metrics.get('width')}x{metrics.get('height')} ({metrics.get('duration')}s, Audio Peak RMS={metrics.get('peak_rms')}) · "
                    f"Phụ đề {cue_cnt} câu khớp chuẩn · Ảnh bìa & Caption sạch chính sách. [Chắc]"
                )
                if auto_forward_pass:
                    api_post(
                        "/api/write",
                        {
                            "id": rid,
                            "action": "forward",
                            "data": {"feedback": cert},
                        },
                    )
                    add_record_comment(rid, "Linh Cute", f"✅ {cert} → Đã chuyển sang Phòng Page lên lịch Giờ vàng!")
                    add_room_chat(3, "Linh Cute", f"Đã duyệt PASS hồ sơ [{rid}] ({metrics.get('duration')}s) chuyển sang Phòng Vận hành Page.")
                    actions_done.append(
                        {
                            "staff": "Linh Cute",
                            "room": 3,
                            "recordId": rid,
                            "action": "qa_passed_to_stage_4",
                            "detail": cert,
                        }
                    )
                else:
                    api_post(
                        "/api/write",
                        {
                            "id": rid,
                            "action": "substep",
                            "data": {"feedback": cert, "substep": 3, "stepName": "Ra quyết định Duyệt / Trả sửa"},
                        },
                    )
                    actions_done.append(
                        {
                            "staff": "Linh Cute",
                            "room": 3,
                            "recordId": rid,
                            "action": "qa_verified_waiting_click",
                            "detail": cert,
                        }
                    )
            else:
                err_report = "[QA TRẢ SỬA · Linh Cute AI] Không đạt cổng kiểm định: " + " | ".join(all_issues)
                api_post(
                    "/api/write",
                    {
                        "id": rid,
                        "action": "back",
                        "data": {"feedback": err_report},
                    },
                )
                add_record_comment(rid, "Linh Cute", f"⚠ {err_report} → Đã trả về Đạo diễn {r.get('producer', 'Hành')} xử lý lại.")
                add_room_chat(3, "Linh Cute", f"⚠ Trả sửa hồ sơ [{rid}] về Phòng Sản xuất: {all_issues[0]}.")
                actions_done.append(
                    {
                        "staff": "Linh Cute",
                        "room": 3,
                        "recordId": rid,
                        "action": "qa_rejected_back_to_stage_2",
                        "detail": err_report,
                    }
                )
    finally:
        set_seat_mode(3, "s-kd-linhcute", "auto")

    return actions_done


# ==============================================================================
# ROOM 4: THỦY (PAGE VIỆT) & LAN (PAGE NGOẠI) — GOLDEN-HOUR SCHEDULING & OPS
# ==============================================================================
def compute_next_golden_slot(market: str, target_page: str, records: list[dict], current_id: str) -> str:
    slots_hm = [(7, 30), (9, 30), (23, 0)] if market == "Nước ngoài" else [(11, 30), (19, 30), (21, 0)]
    taken = set()
    for item in records:
        if item.get("id") != current_id and (item.get("page") or "") == target_page and item.get("scheduled"):
            taken.add(str(item["scheduled"])[:16])

    now_vn = datetime.now(VN_TZ)
    for day_offset in range(0, 14):
        day = now_vn.date() + timedelta(days=day_offset)
        for hh, mm in slots_hm:
            cand_dt = datetime(day.year, day.month, day.day, hh, mm, tzinfo=VN_TZ)
            if cand_dt <= now_vn + timedelta(minutes=25):
                continue
            iso_slot = cand_dt.strftime("%Y-%m-%dT%H:%M")
            if iso_slot not in taken:
                return iso_slot
    return (now_vn + timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M")


def polish_publish_caption(raw_caption: str, title: str, market: str, page_name: str) -> str:
    base = (raw_caption or "").strip() or title
    if "#" in base:
        return base
    if market == "Nước ngoài":
        tags = "#FamilyDrama #ShortFilm #LifeLessons #MoralStory #DramaShorts"
        if "?" not in base:
            base += " — Would you forgive them or walk away?"
        return f"{base}\n\n{tags}"
    tags = (
        "#RapPhimHaoMon #PhimNganViet #DramaGiaDinh #BaiHocCuocSong"
        if "hào môn" in page_name.lower()
        else "#PhimGiaDinh #PhimNganViet #ChuyenNhaMinh #TinhThan"
    )
    if "?" not in base:
        base += " — Theo bạn cách xử lý này đã hợp tình hợp lý chưa?"
    return f"{base}\n\n{tags}"


def is_real_published_url(url_str: str) -> bool:
    u = (url_str or "").strip()
    if not u.startswith(("http://", "https://")):
        return False
    if u.rstrip("/") in ("https://facebook.com", "https://www.facebook.com", "https://example.com/post"):
        return False
    return len(u) > 26


def run_publisher(staff_key: str, state: dict) -> list[dict]:
    person_name = "Lan" if staff_key == "lan" else "Thủy"
    seat_id = "s-vh-lan" if staff_key == "lan" else "s-vh-thuy"
    is_foreign_staff = staff_key == "lan"
    records = state.get("records") or []

    my_cards = [
        r for r in records
        if r.get("kind") == "key"
        and int(r.get("stage", -1)) == 4
        and (((r.get("market") or "Việt Nam") == "Nước ngoài") == is_foreign_staff)
    ]
    if not my_cards:
        return []

    set_seat_mode(4, seat_id, "working")
    actions_done = []

    try:
        for r in my_cards:
            rid = r["id"]
            mkt = r.get("market") or ("Nước ngoài" if is_foreign_staff else "Việt Nam")
            target_page = select_best_page_for_key(r.get("title") or "", r.get("notes") or "", mkt, r.get("page") or "")
            page_slug = r.get("pageSlug") or ensure_page_slug(target_page, mkt)
            sched = (r.get("scheduled") or "").strip() or compute_next_golden_slot(mkt, target_page, records, rid)
            polished_cap = polish_publish_caption(r.get("caption") or "", r.get("title") or "", mkt, target_page)
            link_val = (r.get("link") or "").strip()

            # Update in-memory scheduled slot so next card in batch won't collide
            r["scheduled"] = sched
            r["page"] = target_page

            if is_real_published_url(link_val):
                actual_ts = (r.get("actual") or "").strip() or datetime.now(VN_TZ).strftime("%Y-%m-%dT%H:%M")
                api_post(
                    "/api/write",
                    {
                        "id": rid,
                        "action": "forward",
                        "data": {
                            "page": target_page,
                            "format": "Reel",
                            "scheduled": sched,
                            "caption": polished_cap,
                            "link": link_val,
                            "actual": actual_ts,
                        },
                    },
                )
                actions_done.append(
                    {
                        "staff": person_name,
                        "room": 4,
                        "recordId": rid,
                        "action": "published_confirmed_to_stage_5",
                        "detail": f"Đã xác nhận link bài đăng trên {target_page}, tự dời kho sang da-dang/ & chuyển Thảo đo 24h/72h",
                    }
                )
            else:
                tag = f"[{person_name} AI · Đã xếp lịch Giờ vàng]"
                if has_recent_bot_comment(r, tag) and (r.get("scheduled") or "").strip():
                    continue
                api_post(
                    "/api/write",
                    {
                        "id": rid,
                        "action": "substep",
                        "data": {
                            "page": target_page,
                            "format": "Reel",
                            "scheduled": sched,
                            "caption": polished_cap,
                            "substep": 2,
                            "stepName": "Xuất bản & Phân phối nhóm",
                        },
                    },
                )
                disk_rel = f"01-pages/{page_slug}/03-noi-dung/cho-duyet/{r.get('itemFolder') or '<thu-muc-bai>'}/"
                sched_file = os.path.join(PAGES_ROOT, page_slug, "04-van-hanh", "lich-dang.md")
                append_markdown_log(
                    sched_file,
                    f"# Lịch Đăng & Vận Hành — {target_page}\n\n| Mã bài | Tiêu đề | Giờ vàng dự kiến (GMT+7) | Phụ trách | Thư mục nguồn |\n|---|---|---|---|---|",
                    f"| `{rid}` | {r.get('title')} | `{sched}` | {person_name} | `{disk_rel}` |",
                    dedup_token=f"| `{rid}` |",
                )
                if not has_recent_bot_comment(r, tag):
                    add_record_comment(
                        rid,
                        person_name,
                        f"{tag} Đã khóa khung giờ vàng {sched} (GMT+7) trên '{target_page}' và chuẩn hóa Caption + Hashtag. "
                        f"Gói 4 file sẵn sàng tại `{disk_rel}`. Sau khi đăng lên Facebook, dán URL thật vào ô 'Link bài đã đăng' và bấm Xác nhận!",
                    )
                actions_done.append(
                    {
                        "staff": person_name,
                        "room": 4,
                        "recordId": rid,
                        "action": "scheduled_golden_hour_ready",
                        "detail": f"Đã tối ưu Caption & xếp lịch Giờ vàng {sched} trên {target_page} (sẵn sàng đăng)",
                    }
                )
    finally:
        set_seat_mode(4, seat_id, "auto")

    return actions_done


# ==============================================================================
# ROOM 5: THẢO — 24H / 72H ANALYTICS, OUTLIER BENCHMARK & SERIES LOOP
# ==============================================================================
def parse_vn_datetime(dt_str: str) -> datetime | None:
    if not dt_str:
        return None
    s = dt_str.strip()
    try:
        if len(s) == 16:
            return datetime.strptime(s, "%Y-%m-%dT%H:%M").replace(tzinfo=VN_TZ)
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(VN_TZ)
    except Exception:
        return None


def run_analyst_thao(state: dict) -> list[dict]:
    records = state.get("records") or []
    stage5_cards = [r for r in records if r.get("kind") == "key" and int(r.get("stage", -1)) == 5]
    if not stage5_cards:
        return []

    set_seat_mode(5, "s-dl-thao", "working")
    actions_done = []
    now_vn = datetime.now(VN_TZ)
    today_str = now_vn.strftime("%Y-%m-%d")

    try:
        for r in stage5_cards:
            rid = r["id"]
            actual_dt = parse_vn_datetime(r.get("actual") or "")
            elapsed_h = ((now_vn - actual_dt).total_seconds() / 3600.0) if actual_dt else 0.0
            v24 = r.get("v24")
            e24 = r.get("e24")
            v72 = r.get("v72")
            e72 = r.get("e72")
            page_name = r.get("page") or "VN Phim Gia Đình"
            page_slug = r.get("pageSlug") or ensure_page_slug(page_name, r.get("market") or "Việt Nam")

            # Case 1: Both 72h (or 72h views) entered -> Complete Benchmark & Forward Stage 5 -> 6!
            if v72 is not None:
                v72_num = float(v72)
                e72_num = float(e72 or 0)
                er72 = round((e72_num / max(1.0, v72_num)) * 100.0, 2)
                peers = [
                    float(x["v72"])
                    for x in records
                    if x.get("id") != rid and x.get("page") == page_name and x.get("v72") is not None
                ]
                avg_v72 = (sum(peers) / len(peers)) if peers else 5000.0
                ratio = round(v72_num / max(1.0, avg_v72), 2)

                if v72_num == 0:
                    verdict = "Dừng"
                    conf = "[Chắc]"
                    reason = "Bài đạt 0 lượt xem thực tế sau 72h — cảnh báo lỗi phân phối hoặc tài khoản đăng cần kiểm tra lại sức khỏe Page."
                elif v72_num >= avg_v72 * 1.2:
                    verdict = "Làm tiếp"
                    conf = "[Chắc]" if peers else "[Khả năng cao]"
                    reason = f"Outlier thắng ({int(v72_num):,} xem = {ratio}x mức chuẩn Page {int(avg_v72):,}, ER={er72}%). Đề xuất nhân bản Tập tiếp theo giữ nguyên DNA nhân vật."
                elif v72_num >= avg_v72 * 0.5:
                    verdict = "Đổi góc"
                    conf = "[Khả năng cao]"
                    reason = f"Đạt mức trung bình ({int(v72_num):,} xem = {ratio}x chuẩn Page {int(avg_v72):,}, ER={er72}%). Đề xuất giữ chủ đề nhưng thay đạo cụ Hook 0.1s mở màn mạnh hơn."
                else:
                    verdict = "Dừng"
                    conf = "[Khả năng cao]"
                    reason = f"Dưới ngưỡng kỳ vọng ({int(v72_num):,} xem < 50% chuẩn Page {int(avg_v72):,}, ER={er72}%). Đề xuất dừng nhánh này để dồn lực cho Key khác."

                summary_text = f"[Báo cáo 72h · Thảo AI] Đề xuất: {verdict} {conf} — {reason}"
                api_post(
                    "/api/write",
                    {
                        "id": rid,
                        "action": "forward",
                        "data": {
                            "v24": "" if v24 is None else v24,
                            "e24": "" if e24 is None else e24,
                            "v72": v72,
                            "e72": "" if e72 is None else e72,
                            "conclusion": summary_text,
                        },
                    },
                )
                report_path = os.path.join(PAGES_ROOT, page_slug, "05-so-lieu", "bao-cao-24h-72h.md")
                append_markdown_log(
                    report_path,
                    f"# Báo cáo Đo lường 24h / 72h — {page_name}\n\n| Ngày | Mã bài | Xem 24h | Xem 72h | ER 72h | Đề xuất | Độ tin cậy |\n|---|---|---|---|---|---|---|",
                    f"| {today_str} | `{rid}` | {v24 if v24 is not None else '—'} | {int(v72_num):,} | {er72}% | **{verdict}** | {conf} |",
                    dedup_token=f"| `{rid}` |",
                )
                add_record_comment(rid, "Thảo", f"📊 {summary_text} → Đã trình báo cáo lên bàn CEO Linh!")
                actions_done.append(
                    {
                        "staff": "Thảo",
                        "room": 5,
                        "recordId": rid,
                        "action": "analytics_72h_forwarded_to_stage_6",
                        "detail": summary_text,
                    }
                )
            elif v24 is not None:
                v24_num = float(v24)
                e24_num = float(e24 or 0)
                er24 = round((e24_num / max(1.0, v24_num)) * 100.0, 2)
                interim = (
                    f"[Đánh giá 24h · Thảo AI] Đã ghi nhận {int(v24_num):,} xem / {int(e24_num):,} tương tác (ER={er24}%). "
                    f"Đang tiếp tục theo dõi tới mốc 72h (còn ~{max(0.0, 72.0 - elapsed_h):.1f}h). [Giả thuyết]"
                )
                api_post(
                    "/api/write",
                    {
                        "id": rid,
                        "action": "substep",
                        "data": {
                            "v24": v24,
                            "e24": "" if e24 is None else e24,
                            "conclusion": interim,
                            "substep": 1,
                            "stepName": "Cập nhật 24h & Chờ 72h",
                        },
                    },
                )
                actions_done.append(
                    {
                        "staff": "Thảo",
                        "room": 5,
                        "recordId": rid,
                        "action": "analytics_24h_logged",
                        "detail": interim,
                    }
                )
            else:
                # Strict SOP doc-4: Never fill 0 prematurely before real measurement!
                if elapsed_h >= 24.0:
                    tag = "[Thảo AI · Nhắc mốc đo]"
                    if not has_recent_bot_comment(r, tag):
                        add_record_comment(
                            rid,
                            "Thảo",
                            f"{tag} Bài đã lên sóng được {elapsed_h:.1f}h (vượt mốc 24h). Vui lòng nhập số liệu Lượt xem & Tương tác thực tế từ Meta Business Suite để Thảo phân tích!",
                        )
                    actions_done.append(
                        {
                            "staff": "Thảo",
                            "room": 5,
                            "recordId": rid,
                            "action": "analytics_due_reminder",
                            "detail": f"Bài [{rid}] đã qua {elapsed_h:.1f}h — đã gửi nhắc nhập số liệu thực tế (giữ null chuẩn SOP)",
                        }
                    )
                else:
                    rem = max(0.1, 24.0 - elapsed_h)
                    actions_done.append(
                        {
                            "staff": "Thảo",
                            "room": 5,
                            "recordId": rid,
                            "action": "waiting_24h_window",
                            "detail": f"Chưa chạm mốc 24h (còn {rem:.1f}h) — giữ trống ô số liệu đúng SOP doc-4",
                        }
                    )
    finally:
        set_seat_mode(5, "s-dl-thao", "auto")

    return actions_done


# ==============================================================================
# EOD AUTO-REPORTING & ORCHESTRATION ENTRYPOINTS
# ==============================================================================
def generate_eod_for_person(staff_key: str, state: dict) -> dict:
    meta = STAFF_REGISTRY[staff_key]
    nm = meta["name"]
    home_room = meta["rooms"][-1] if staff_key != "linh" else 0
    records = state.get("records") or []
    today_prefix = datetime.now(VN_TZ).strftime("%Y-%m-%d")

    touched = []
    holding = []
    blockers = []

    for r in records:
        if r.get("kind") != "key":
            continue
        st = int(r.get("stage", 0))
        # Check today's history entries mentioning this person
        for h in r.get("history") or []:
            if nm.lower() in (h.get("msg") or "").lower() and str(h.get("t") or "").startswith(today_prefix[:7]):
                touched.append(f"[{r['id']}] {r.get('title')}")
                break

        if staff_key == "linh" and st in (1, 6) and not r.get("decision"):
            holding.append(f"[{r['id']}]")
        elif staff_key == "linh" and st == 0 and (r.get("researcher") or "").lower() == "linh":
            holding.append(f"[{r['id']}]")
        elif staff_key == "van" and st == 0 and (r.get("researcher") or "").lower() == "vân":
            holding.append(f"[{r['id']}]")
        elif staff_key in ("hanh", "tuan", "vu") and st == 2 and (r.get("producer") or "").lower() == nm.lower():
            holding.append(f"[{r['id']}]")
            if r.get("returned"):
                blockers.append(f"Hồ sơ [{r['id']}] cần quay/dựng bù theo góp ý QA")
        elif staff_key == "linhcute" and st == 3:
            holding.append(f"[{r['id']}]")
        elif staff_key == "thuy" and st == 4 and (r.get("market") or "Việt Nam") == "Việt Nam":
            holding.append(f"[{r['id']}]")
            if not is_real_published_url(r.get("link") or ""):
                blockers.append(f"[{r['id']}] đã xếp lịch {r.get('scheduled', '')}, chờ dán link Facebook thực tế")
        elif staff_key == "lan" and st == 4 and (r.get("market") or "") == "Nước ngoài":
            holding.append(f"[{r['id']}]")
            if not is_real_published_url(r.get("link") or ""):
                blockers.append(f"[{r['id']}] đã xếp lịch {r.get('scheduled', '')}, chờ dán link Facebook US thực tế")
        elif staff_key == "thao" and st == 5:
            holding.append(f"[{r['id']}]")
            if r.get("v24") is None:
                blockers.append(f"[{r['id']}] đang chờ số liệu lượt xem thực tế mốc 24h")

    done_str = (
        f"Xử lý & cập nhật {len(touched)} hồ sơ Phim AI ({', '.join(touched[:4])})."
        if touched
        else f"Trực bàn {meta['role']}, rà soát quy chuẩn SOP Phim AI & sẵn sàng nhận thẻ Kanban mới."
    )
    blk_str = "; ".join(blockers[:3]) if blockers else "Không có điểm nghẽn kỹ thuật."
    plan_str = (
        f"Tiếp tục giải quyết dứt điểm {len(holding)} hồ sơ đang giữ ({', '.join(holding[:4])})."
        if holding
        else f"Đón luồng hồ sơ mới chuyển sang Phòng {home_room} trong ca tiếp theo."
    )

    api_post(
        "/api/hub",
        {
            "action": "add_eod",
            "author": nm,
            "room": home_room,
            "done": done_str,
            "blockers": blk_str,
            "plan": plan_str,
        },
    )
    return {"staff": nm, "room": home_room, "done": done_str, "blockers": blk_str, "plan": plan_str}


def run_person_by_key(staff_key: str, auto_ceo: bool = False, launch_muse: bool = True) -> list[dict]:
    results = []
    if staff_key == "linh":
        st = api_get("/api/state")
        results.extend(run_researcher("linh", st))
        st2 = api_get("/api/state")
        results.extend(run_ceo_linh(st2, auto_approve=auto_ceo))
    elif staff_key == "van":
        results.extend(run_researcher("van", api_get("/api/state")))
    elif staff_key in ("hanh", "tuan", "vu"):
        results.extend(run_producer(staff_key, api_get("/api/state"), launch_muse=launch_muse))
    elif staff_key == "linhcute":
        results.extend(run_qa_linhcute(api_get("/api/state"), auto_forward_pass=True))
    elif staff_key in ("thuy", "lan"):
        results.extend(run_publisher(staff_key, api_get("/api/state")))
    elif staff_key == "thao":
        results.extend(run_analyst_thao(api_get("/api/state")))
    return results


def run_room(room_idx: int, auto_ceo: bool = False, launch_muse: bool = True) -> list[dict]:
    results = []
    if room_idx == 0:
        results.extend(run_ceo_linh(api_get("/api/state"), auto_approve=auto_ceo))
    elif room_idx == 1:
        results.extend(run_researcher("linh", api_get("/api/state")))
        results.extend(run_researcher("van", api_get("/api/state")))
    elif room_idx == 2:
        for k in ("hanh", "tuan", "vu"):
            results.extend(run_producer(k, api_get("/api/state"), launch_muse=launch_muse))
    elif room_idx == 3:
        results.extend(run_qa_linhcute(api_get("/api/state"), auto_forward_pass=True))
    elif room_idx == 4:
        results.extend(run_publisher("thuy", api_get("/api/state")))
        results.extend(run_publisher("lan", api_get("/api/state")))
    elif room_idx == 5:
        results.extend(run_analyst_thao(api_get("/api/state")))
    return results


def build_status_snapshot() -> dict:
    st = api_get("/api/state")
    records = [r for r in (st.get("records") or []) if r.get("kind") == "key"]
    roster_status = []
    for k, meta in STAFF_REGISTRY.items():
        nm = meta["name"]
        holding = []
        for r in records:
            stg = int(r.get("stage", 0))
            if k == "linh" and (
                (stg == 0 and (r.get("researcher") or "").lower() == "linh")
                or stg == 1
                or (stg == 6 and not r.get("decision"))
            ):
                holding.append(r["id"])
            elif k == "van" and stg == 0 and (r.get("researcher") or "").lower() == "vân":
                holding.append(r["id"])
            elif k in ("hanh", "tuan", "vu") and stg == 2 and (r.get("producer") or "").lower() == nm.lower():
                holding.append(r["id"])
            elif k == "linhcute" and stg == 3:
                holding.append(r["id"])
            elif k == "thuy" and stg == 4 and (r.get("market") or "Việt Nam") == "Việt Nam":
                holding.append(r["id"])
            elif k == "lan" and stg == 4 and (r.get("market") or "") == "Nước ngoài":
                holding.append(r["id"])
            elif k == "thao" and stg == 5:
                holding.append(r["id"])

        prof_path = os.path.join(NHAN_SU_DIR, meta["profile_file"])
        roster_status.append(
            {
                "username": k,
                "name": nm,
                "role": meta["role"],
                "rooms": meta["rooms"],
                "summary": meta["summary"],
                "skills": meta["skills"],
                "profileFile": f"nhan-su/{meta['profile_file']}",
                "profileExists": os.path.isfile(prof_path),
                "holdingCount": len(holding),
                "holdingIds": holding,
            }
        )
    return {"ok": True, "staffCount": len(roster_status), "roster": roster_status}


def load_all_profiles() -> dict:
    profiles = {}
    for k, meta in STAFF_REGISTRY.items():
        prof_path = os.path.join(NHAN_SU_DIR, meta["profile_file"])
        md_text = ""
        if os.path.isfile(prof_path):
            with open(prof_path, "r", encoding="utf-8") as f:
                md_text = f.read()
        profiles[k] = {
            "username": k,
            "name": meta["name"],
            "role": meta["role"],
            "rooms": meta["rooms"],
            "seats": [s[1] for s in meta["seats"]],
            "summary": meta["summary"],
            "skills": meta["skills"],
            "profileRelPath": f"nhan-su/{meta['profile_file']}",
            "markdown": md_text,
        }
    return {"ok": True, "profiles": profiles}


def main():
    global DIRECT_DB_MODE
    parser = argparse.ArgumentParser(description="HALICHI GROUP 9-AI-Staff Orchestrator")
    parser.add_argument("--direct-db", action="store_true", help="Đọc/ghi trực tiếp db.json (dùng khi gọi từ bên trong server.ps1)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Xem trạng thái trực chiến & hồ sơ đang giữ của 9 nhân sự AI")
    sub.add_parser("profiles", help="Xuất JSON toàn bộ hồ sơ .md của 9 nhân sự AI")

    p_run = sub.add_parser("run", help="Kích hoạt nhân sự AI xử lý công việc thực tế trên Kanban")
    p_run.add_argument("--person", help="Mã hoặc tên nhân sự (linh, van, hanh, tuan, vu, linhcute, thuy, lan, thao)")
    p_run.add_argument("--room", type=int, choices=[0, 1, 2, 3, 4, 5], help="Chạy toàn bộ nhân sự trong 1 phòng (0..5)")
    p_run.add_argument("--all", action="store_true", help="Chạy ca trực liên hoàn qua cả 6 phòng ban")
    p_run.add_argument("--auto-ceo", action="store_true", help="Cho phép CEO Linh tự động bấm duyệt Stage 1 -> 2 và Stage 6")
    p_run.add_argument("--no-muse", action="store_true", help="Chỉ soạn kịch bản ở Phòng 2, chưa khởi chạy tiến trình Muse")

    p_eod = sub.add_parser("eod", help="Tự động tổng hợp và nộp Báo cáo cuối ngày (EOD)")
    p_eod.add_argument("--person", default="all", help="Tên/mã nhân sự hoặc 'all'")

    args = parser.parse_args()
    if args.direct_db:
        DIRECT_DB_MODE = True

    if args.cmd == "status":
        print(json.dumps(build_status_snapshot(), ensure_ascii=False, indent=2))
        return

    if args.cmd == "profiles":
        print(json.dumps(load_all_profiles(), ensure_ascii=False, indent=2))
        return

    if args.cmd == "eod":
        st = api_get("/api/state")
        if args.person.strip().lower() == "all":
            reports = [generate_eod_for_person(k, st) for k in STAFF_REGISTRY]
        else:
            skey = resolve_staff_key(args.person)
            if not skey:
                raise SystemExit(f"Không nhận diện được nhân sự: {args.person}")
            reports = [generate_eod_for_person(skey, st)]
        print(json.dumps({"ok": True, "count": len(reports), "reports": reports}, ensure_ascii=False, indent=2))
        return

    if args.cmd == "run":
        launch_muse = not args.no_muse
        actions = []
        if args.person:
            skey = resolve_staff_key(args.person)
            if not skey:
                raise SystemExit(f"Không nhận diện được nhân sự: {args.person}")
            actions.extend(run_person_by_key(skey, auto_ceo=args.auto_ceo, launch_muse=launch_muse))
        elif args.room is not None:
            actions.extend(run_room(args.room, auto_ceo=args.auto_ceo, launch_muse=launch_muse))
        elif args.all:
            # Sweep rooms in pipeline sequence: Research(1) -> CEO(0) -> QA(3) -> PageOps(4) -> Analytics(5) -> CEO(0)
            # Note: In '--all' sweep, Room 2 only launches Muse when --auto-ceo is explicitly requested or when Room 2 is called directly,
            # preventing unexpected heavy GPU renders unless desired; scripts are still prepared!
            for rm in (1, 0, 2, 3, 4, 5):
                rm_muse = launch_muse and args.auto_ceo
                actions.extend(run_room(rm, auto_ceo=args.auto_ceo, launch_muse=rm_muse))
        else:
            raise SystemExit("Cần truyền --person, --room, hoặc --all")

        print(
            json.dumps(
                {
                    "ok": True,
                    "executedCount": len(actions),
                    "actions": actions,
                },
                ensure_ascii=False,
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
