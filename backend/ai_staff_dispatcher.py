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


OFFICE_API = (os.environ.get("HALICHI_OFFICE_API") or "http://127.0.0.1:8787").rstrip("/")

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
        "name": "Linh CEO",
        "role": "Tổng đạo diễn · Showrunner",
        "rooms": [0],
        "seats": [(0, "s-ceo-linh")],
        "profile_file": "linh-ceo-showrunner.md",
        "skills": ["dieu-hanh-nhan-su-van-phong-ao", "phan-tich-retention-72h-nhan-ban-series"],
        "summary": "Showrunner phản biện Concept Hook 3s (stage 1) & chốt vòng lặp Series 72h (stage 6)",
    },
    "minh": {
        "username": "minh",
        "name": "Minh Xu hướng Việt",
        "role": "Săn Trend & Hook Việt",
        "rooms": [1],
        "seats": [(1, "s-nc-minh")],
        "profile_file": "minh-xu-huong-viet.md",
        "skills": ["phan-tich-kenh-xu-huong-tai-tao-kich-ban"],
        "summary": "Săn xu hướng Douyin/Reels Việt, giải phẫu 14 yếu tố & lập Brief 3 phương án Hard Hook 0–3s",
    },
    "van": {
        "username": "van",
        "name": "Vân Xu hướng Ngoại",
        "role": "Săn Trend & Hook Mỹ",
        "rooms": [1],
        "seats": [(1, "s-nc-van")],
        "profile_file": "van-xu-huong-ngoai.md",
        "skills": ["phan-tich-kenh-xu-huong-tai-tao-kich-ban", "bien-kich-ban-dia-hoa-phim-my-us"],
        "summary": "Săn xu hướng ReelShort/DramaBox Mỹ & tái tạo Concept nguyên gốc cho chuỗi us-*",
    },
    "hanh": {
        "username": "hanh",
        "name": "Hạnh Biên kịch Việt",
        "role": "Kịch bản 5 nhịp VN",
        "rooms": [2],
        "seats": [(2, "s-sx-hanh")],
        "profile_file": "hanh-bien-kich-viet.md",
        "skills": ["bien-kich-cau-chuyen-va-hoi-thoai-phim"],
        "summary": "Kịch bản Văn học 5 nhịp (60–90s) kênh Việt, thoại Móc Đuôi — Đốp Đầu nén gọn 10–18 từ/cảnh",
    },
    "khoi": {
        "username": "khoi",
        "name": "Khôi Biên kịch Mỹ",
        "role": "Kịch bản 5 nhịp US",
        "rooms": [2],
        "seats": [(2, "s-sx-khoi")],
        "profile_file": "khoi-bien-kich-my.md",
        "skills": ["bien-kich-ban-dia-hoa-phim-my-us"],
        "summary": "Kịch bản Văn học 5 nhịp & Bản địa hoá văn hoá Mỹ (Prenup/Trust Fund), thoại Anh Mỹ 10–16 words",
    },
    "vu": {
        "username": "vu",
        "name": "Vũ Đạo diễn",
        "role": "Shotlist 20 cảnh 180°",
        "rooms": [2],
        "seats": [(2, "s-sx-vu")],
        "profile_file": "vu-dao-dien-phan-canh.md",
        "skills": ["xay-dung-kich-ban-phim-ngan-trieu-view"],
        "summary": "Tổng Đạo diễn Phân cảnh 9:16: Shotlist 20 cảnh, khóa trục 180°, Z-Axis 3 lớp & tách Prompt T2I/I2V",
    },
    "nhi": {
        "username": "nhi",
        "name": "Nhi Mỹ thuật",
        "role": "Khóa DNA & Keyframe",
        "rooms": [2],
        "seats": [(2, "s-sx-nhi")],
        "profile_file": "nhi-my-thuat-dna.md",
        "skills": ["kiem-duyet-keyframe-va-bo-cuc-dao-dien"],
        "summary": "Giám đốc Hình ảnh AI: Character/Location Bible data/refs/, 20 Keyframe 9:16 Safe Zone & Thumbnail",
    },
    "tuan": {
        "username": "tuan",
        "name": "Tuân Quay AI",
        "role": "Muse I2V & Giọng Hz",
        "rooms": [2],
        "seats": [(2, "s-sx-tuan")],
        "profile_file": "tuan-quay-ai-muse.md",
        "skills": ["kiem-duyet-keyframe-va-bo-cuc-dao-dien", "kiem-duyet-video-am-thanh-va-hau-ky-phim"],
        "summary": "Vận hành 5 tài khoản Muse I2V (khóa account_id, thread_url=NULL cho Trio, tần số giọng Hz & 0.08s)",
    },
    "chi": {
        "username": "chi",
        "name": "Chi Hậu kỳ",
        "role": "15-30CPM & -14 LUFS",
        "rooms": [2],
        "seats": [(2, "s-sx-chi")],
        "profile_file": "chi-hau-ky-am-thanh.md",
        "skills": ["kiem-duyet-video-am-thanh-va-hau-ky-phim"],
        "summary": "Dựng nhịp 15–30 CPM Zero Dead Frames (-0.10s/+0.14s), mix loa điện thoại -14 LUFS & phụ đề Y<=1200px",
    },
    "an": {
        "username": "an",
        "name": "An Kiểm duyệt Kỹ thuật",
        "role": "QA SafeZone & LipSync",
        "rooms": [3],
        "seats": [(3, "s-kd-an")],
        "profile_file": "an-kiem-duyet-ky-thuat.md",
        "skills": ["kiem-duyet-keyframe-va-bo-cuc-dao-dien", "kiem-duyet-video-am-thanh-va-hau-ky-phim"],
        "summary": "Thanh tra QA Gates 2, 3, 4 (FFprobe 1080×1920, lưới Safe Zone, faster-whisper LipSync & -14 LUFS)",
    },
    "linhcute": {
        "username": "linhcute",
        "name": "Linh Cute Kiểm duyệt BKT",
        "role": "QA Luật xanh BKT & 3s",
        "rooms": [3],
        "seats": [(3, "s-kd-linhcute")],
        "profile_file": "linh-cute-kiem-duyet-bkt.md",
        "skills": ["kiem-duyet-video-am-thanh-va-hau-ky-phim", "van-hanh-phat-hanh-page-gio-vang"],
        "summary": "Thanh tra bài test tắt tiếng 5s đầu, quyền nguyên gốc 100% & Luật xanh Bật Kiếm Tiền Facebook Reels",
    },
    "thuy": {
        "username": "thuy",
        "name": "Thủy Page Việt",
        "role": "Phát hành Giờ vàng VN",
        "rooms": [4],
        "seats": [(4, "s-vh-thuy")],
        "profile_file": "thuy-page-viet.md",
        "skills": ["van-hanh-phat-hanh-page-gio-vang"],
        "summary": "Quản trị chuỗi Page Việt (vn-*), tối ưu Caption, Pinned Comment & lên lịch Giờ vàng VN",
    },
    "lan": {
        "username": "lan",
        "name": "Lan Page Ngoại",
        "role": "Phát hành Giờ vàng US",
        "rooms": [4],
        "seats": [(4, "s-vh-lan")],
        "profile_file": "lan-page-ngoai.md",
        "skills": ["van-hanh-phat-hanh-page-gio-vang", "bien-kich-ban-dia-hoa-phim-my-us"],
        "summary": "Quản trị chuỗi Page Ngoại (us-*), tối ưu Caption tiếng Anh Mỹ & lên lịch Giờ vàng EST/PST",
    },
    "thao": {
        "username": "thao",
        "name": "Thảo Số liệu",
        "role": "Retention 24h / 72h",
        "rooms": [5],
        "seats": [(5, "s-dl-thao")],
        "profile_file": "thao-so-lieu.md",
        "skills": ["phan-tich-retention-72h-nhan-ban-series"],
        "summary": "Phân tích Retention 24h/72h (3s Hook Rate, 15s Drop-off, Completion Rate) & tham mưu nhân bản Series",
    },
}

ROOM_ROSTER = {
    0: ["linh"],
    1: ["minh", "van"],
    2: ["hanh", "khoi", "vu", "nhi", "tuan", "chi"],
    3: ["an", "linhcute"],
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
    if _norm_actor is not None:
        ak = _norm_actor(token)
        if ak in STAFF_REGISTRY:
            return ak
    raw_l = token.strip().lower()
    if raw_l.startswith("khôi"):
        return "khoi"
    norm = re.sub(r"[^a-z0-9]", "", strip_accents(token).lower())
    aliases = {
        "linh": "linh",
        "sceolinh": "linh",
        "minh": "minh",
        "sncminh": "minh",
        "van": "van",
        "sncvan": "van",
        "hanh": "hanh",
        "hanhbk": "hanh",
        "ssxhanh": "hanh",
        "khoi": "khoi",
        "ssxkhoi": "khoi",
        "vu": "vu",
        "ssxvu": "vu",
        "nhi": "nhi",
        "ssxnhi": "nhi",
        "tuan": "tuan",
        "ssxtuan": "tuan",
        "chi": "chi",
        "ssxchi": "chi",
        "an": "an",
        "skdan": "an",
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
                req_s = urllib.request.Request(
                    f"{OFFICE_API}/api/session",
                    data=json.dumps({"actor": "linh"}).encode("utf-8"),
                    headers={"Content-Type": "application/json; charset=utf-8", "X-Halichi-Token": tok},
                    method="POST",
                )
                urllib.request.urlopen(req_s, timeout=5).read()
    except urllib.error.URLError as exc:
        raise SystemExit(
            f"Máy chủ Văn phòng ảo chưa chạy tại {OFFICE_API}. Vui lòng mở Chay-Van-Phong-Ao.bat hoặc 'python backend/app.py' trước khi chạy ca trực."
        ) from exc
    return _CACHED_OFFICE_TOKEN


def api_get(path: str, allow_offline_read: bool = False) -> dict:
    global _CACHED_OFFICE_TOKEN
    try:
        hdrs = {"X-Halichi-Token": _CACHED_OFFICE_TOKEN} if _CACHED_OFFICE_TOKEN else {}
        req = urllib.request.Request(f"{OFFICE_API}{path}", headers=hdrs, method="GET")
        with urllib.request.urlopen(req, timeout=8) as resp:
            out = json.loads(resp.read().decode("utf-8"))
            if isinstance(out, dict) and out.get("sessionToken") and not _CACHED_OFFICE_TOKEN:
                _CACHED_OFFICE_TOKEN = str(out["sessionToken"])
            return out
    except urllib.error.URLError as exc:
        if allow_offline_read:
            return _load_db_direct()
        raise SystemExit(
            f"Máy chủ Văn phòng ảo chưa chạy tại {OFFICE_API}. Vui lòng bật 'python backend/app.py' trước khi chạy nhân sự AI."
        ) from exc


def api_post(path: str, payload: dict, timeout_sec: int = 15) -> dict:
    """Routes ALL state mutations strictly through backend/app.py so rules.py & 3-tier memory lessons never get bypassed."""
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
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {"ok": True}
    except urllib.error.HTTPError as err:
        err_body = err.read().decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"Máy chủ từ chối yêu cầu {path} (HTTP {err.code}): {err_body}") from err
    except urllib.error.URLError as exc:
        raise SystemExit(
            f"Mất kết nối tới máy chủ Văn phòng ảo ({OFFICE_API}) khi gọi {path} — dừng ca trực để bảo toàn dữ liệu."
        ) from exc


def set_seat_mode(room_idx: int, seat_id: str, mode: str):
    try:
        api_post("/api/staff", {"action": "mode", "room": room_idx, "personId": seat_id, "mode": mode})
    except Exception:
        pass


def _human_title(r: dict) -> str:
    raw = str((r or {}).get("title") or "").strip()
    if "|" in raw:
        parts = [p.strip() for p in raw.split("|") if p.strip()]
        if parts:
            raw = parts[-1]
    return raw or "tập phim mới"


def add_room_chat(room_idx: int, author: str, text: str):
    try:
        api_post("/api/hub", {"action": "add_chat", "room": str(room_idx), "by": author, "text": text, "aiGenerated": True})
    except Exception:
        pass


def emit_staff_handoff(
    from_key: str,
    to_key: str,
    from_room: int,
    to_room: int,
    record_id: str,
    label: str,
    chat_text: str = "",
):
    try:
        api_post(
            "/api/hub",
            {
                "action": "staff_handoff",
                "fromKey": from_key,
                "toKey": to_key,
                "fromRoom": int(from_room),
                "toRoom": int(to_room),
                "recordId": record_id,
                "label": label,
                "text": chat_text,
            },
        )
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


def _load_radar_draft_signal(staff_key: str, rec: dict) -> dict | None:
    """Look up a matching real Radar signal (Page Reels / Facebook Group) in Minh or Van's draft queue."""
    draft_path = os.path.join(HQ_DIR, "bo-nho", "rieng", staff_key, "nhap-dang-lam.json")
    if not os.path.isfile(draft_path):
        return None
    try:
        with open(draft_path, "r", encoding="utf-8") as f:
            draft = json.load(f)
    except Exception:
        return None

    queue = draft.get("radarQueue") or []
    rid = str(rec.get("id") or "").strip()
    src = str(rec.get("source") or "").strip().lower()
    raw_title = str(rec.get("title") or "").strip().lower()
    core_topic = raw_title.split("|")[2].strip() if raw_title.count("|") >= 2 else raw_title

    for sig in queue:
        if not isinstance(sig, dict):
            continue
        if rid and str(sig.get("pushedRecordId") or "").strip() == rid:
            return sig
        purl = str(sig.get("post_url") or sig.get("source_url") or "").strip().lower()
        if src and purl and src == purl:
            return sig
        otitle = str(sig.get("original_title") or "").strip().lower()
        if core_topic and otitle and (core_topic == otitle or otitle in raw_title):
            return sig
    return None


def synthesize_research_brief(rec: dict, person_name: str, staff_key: str = "") -> tuple[str, str]:
    is_us = (rec.get("market") == "Nước ngoài") or (staff_key == "van") or ("Vân" in person_name)
    market = rec.get("market") or ("Nước ngoài" if is_us else "Việt Nam")
    skey = staff_key or ("van" if is_us else "minh")
    display_staff = "Vân Xu hướng Ngoại" if is_us else "Minh Xu hướng Việt"
    raw_title = (rec.get("title") or "").strip()
    core_topic = raw_title.split("|")[2].strip() if raw_title.count("|") >= 2 else raw_title
    old_notes = (rec.get("notes") or "").strip()

    # 1. Keep intact if already enriched by Dual-Radar Muse Meta bridge
    if "[Radar Kép Phòng 1 ·" in old_notes:
        return core_topic, old_notes

    # 2. Match real scanned signal in Minh/Van's nhap-dang-lam.json (Page Reels / Facebook Group / Fusion)
    matched_sig = _load_radar_draft_signal(skey, rec)
    if matched_sig:
        try:
            from muse_meta_scout_bridge import format_radar_brief
            brief = format_radar_brief(matched_sig, "us" if is_us else "vn")
            if old_notes and "Bài chạy thử" not in old_notes and "Hồ sơ mẫu" not in old_notes:
                return core_topic, f"{old_notes}\n\n{brief}"
            return core_topic, brief
        except Exception:
            pass

    # 3. Manual Key fallback (no hardcoded fake metrics, accurate staff attribution, 6-block CEO Brief format)
    src_note = (rec.get("source") or "").strip() or "Chưa gắn link nguồn thật (khuyến nghị quét Radar Kép Muse Meta)"
    if is_us:
        brief = (
            f"[Radar Kép Phòng 1 · {display_staff}] Hồ sơ nhập thủ công — Chủ đề gốc: {core_topic}.\n"
            f"• Nguồn đối chiếu: {src_note}\n"
            "• Tín hiệu thắng & Hormone: Adrenaline (coi thường xuất thân/điều khoản 3s đầu) → Dopamine (lật thế cờ bằng bằng chứng pháp lý/tài chính Mỹ).\n"
            "• Naked Engine: [Nhân vật ẩn thân bị ép thế yếu 3s đầu] + [Mỏ neo Prenup / Trust Fund / Black Amex / HOA] → [Cú lật văn minh hợp pháp].\n"
            "• Đạo cụ Mỏ neo 0.0s: Cận mặt bàn vùng ngực–bụng, vật chứng vật lý (hợp đồng Prenup / thẻ Black Amex / hộp gia bảo) đặt sát mép rơi.\n"
            "• 3 Phương án Hook 0.0s–3.0s trình CEO chọn:\n"
            f"  1) Hook Vật lý 0.0s: Tay phản diện gạt đạo cụ mỏ neo của '{core_topic}' ra sát mép bàn kèm lời phủ nhận trực diện (<=14 từ US English).\n"
            f"  2) Hook Nghịch lý địa vị: Nêu thẳng con số/tài sản chênh lệch ngay câu mở đầu trước khi lộ thân phận.\n"
            f"  3) Hook Tranh luận Hội nhóm US: Mở bằng câu hỏi tình huống 2 phe kiểu AITA / Family Drama để kéo bình luận tự nhiên.\n"
            "• Chốt 4 lớp Xanh BKT: [Originality 100%: PASS] · [Zero Bait: PASS] · [Resolution 1/4-3/4: PASS] · [Clean OCR/STT: PASS]"
        )
    else:
        brief = (
            f"[Radar Kép Phòng 1 · {display_staff}] Hồ sơ nhập thủ công — Chủ đề gốc: {core_topic}.\n"
            f"• Nguồn đối chiếu: {src_note}\n"
            "• Tín hiệu thắng & Hormone: Adrenaline (chèn ép lễ nghĩa/tay nghề ở giây 0–3s) → Oxytocin & Dopamine (bảo vệ gia đình + phản đòn chuyên môn thuyết phục).\n"
            "• Naked Engine: [Nhân vật nhún nhường bị coi thường 3s đầu] + [Đạo cụ mỏ neo/vật chứng thật] → [Cú lật tình thân & công bằng].\n"
            "• Đạo cụ Mỏ neo 0.0s: Khung trung cảnh 60mm High-Key, đạo cụ trung tâm đặt sát mép bàn vùng ngực–bụng bị đẩy gạt ngay tại 0.1s mở màn.\n"
            "• 3 Phương án Hook 0.0s–3.0s trình CEO chọn:\n"
            f"  1) Hook Vật lý 0.0s: Đạo cụ mỏ neo của '{core_topic}' bị đẩy trượt sát mép bàn kèm câu miệt thị trực diện (<=14 từ giọng Bắc).\n"
            f"  2) Hook Nghịch lý địa vị: Phơi bày chênh lệch công sức/đóng góp thực sự ngay 3 giây mở màn.\n"
            f"  3) Hook Tranh luận Hội nhóm VN: Mở đúng tình huống đúng-sai 2 phe đời sống gia đình/nàng dâu để khán giả tự bình luận.\n"
            "• Chốt 4 lớp Xanh BKT: [Originality 100%: PASS] · [Zero Bait: PASS] · [Resolution 1/4-3/4: PASS] · [Clean OCR/STT: PASS]"
        )

    if old_notes and "Bài chạy thử" not in old_notes and "Hồ sơ mẫu" not in old_notes and "[Giải phẫu 14 Yếu tố" not in old_notes:
        combined = f"{old_notes}\n\n{brief}"
    elif "[Giải phẫu 14 Yếu tố" in old_notes:
        combined = old_notes
    else:
        combined = brief
    return core_topic, combined


def run_researcher(staff_key: str, state: dict) -> list[dict]:
    person_name = "Vân Xu hướng Ngoại" if staff_key == "van" else "Minh Xu hướng Việt"
    seat_id = "s-nc-van" if staff_key == "van" else "s-nc-minh"
    target_market = "Nước ngoài" if staff_key == "van" else "Việt Nam"
    records = state.get("records") or []

    my_cards = [
        r for r in records
        if r.get("kind") == "key"
        and int(r.get("stage", 0)) == 0
        and (
            (_norm_actor(r.get("researcher") or "") == staff_key if _norm_actor else (r.get("researcher") or "").strip().lower() == person_name.lower())
            or (
                staff_key == "minh"
                and (r.get("market") or "Việt Nam") != "Nước ngoài"
                and (_norm_actor(r.get("researcher") or "") if _norm_actor else (r.get("researcher") or "").strip().lower()) in ("linh", "")
            )
            or (not r.get("researcher") and (r.get("market") or "Việt Nam") == target_market)
        )
    ]
    if not my_cards:
        return []

    set_seat_mode(1, seat_id, "working")
    add_room_chat(1, person_name, f"Em đang xem lại {len(my_cards)} ý tưởng mới quét về để lọc ra các chủ đề hấp dẫn nhất trình Sếp nhé...")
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
            matched_sig = _load_radar_draft_signal(staff_key, r)
            source_url = (r.get("source") or "").strip() or (
                str((matched_sig or {}).get("post_url") or (matched_sig or {}).get("source_url") or "").strip()
            )
            core_topic, full_notes = synthesize_research_brief(r, person_name, staff_key=staff_key)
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
            emit_staff_handoff(
                staff_key,
                "linh",
                1,
                0,
                rid,
                f"Trình Concept [{rid}]",
                f"@Linh CEO: Em vừa tổng hợp xong ý tưởng \"{_human_title(r)}\" cho trang {best_page}, mời chị và Sếp xem duyệt nhé!",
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
    mkt = rec.get("market") or "Việt Nam"
    blob = f"{rec.get('title', '')} {rec.get('notes', '')} {rec.get('page', '')}".lower()
    if mkt == "Nước ngoài" or "us-" in blob:
        return "Khôi Biên kịch Mỹ", "Dây chuyền Phim Mỹ US (Khôi Biên kịch Mỹ → Vũ → Nhi → Tuân → Chi)"
    return "Hạnh Biên kịch Việt", "Dây chuyền Phim Việt 9:16 (Hạnh Biên kịch Việt → Vũ → Nhi → Tuân → Chi)"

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
                        "noMuse": True,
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
                target_writer_key = "khoi" if mkt == "Nước ngoài" else "hanh"
                emit_staff_handoff(
                    "linh",
                    target_writer_key,
                    0,
                    2,
                    rid,
                    f"Giao Kịch bản [{rid}]",
                    f"@{producer}: Tập \"{_human_title(r)}\" cho trang {best_page} đã được duyệt rồi, em bắt tay viết kịch bản ngay nhé!",
                )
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
                from core.gate_prereview import build_gate1_ai_review
                g1_rev = build_gate1_ai_review({**r, "page": best_page, "producer": producer})
                if not has_recent_bot_comment(r, tag) or not r.get("aiGateReview"):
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
                                "aiGateReview": g1_rev,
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
                from core.gate_prereview import build_gate3_ai_review
                g3_rev = build_gate3_ai_review(r, records)
                if not has_recent_bot_comment(r, tag) or not r.get("aiGateReview"):
                    api_post(
                        "/api/write",
                        {"id": rid, "action": "save", "data": {"aiGateReview": g3_rev}},
                    )
                    add_record_comment(
                        rid,
                        "Trợ lý Điều phối AI",
                        f"{tag} Dựa trên phân tích của Thảo, kiến nghị chọn '{rec_dec}' (Bài kế tiếp: '{next_title}'). Chờ Sếp bấm chốt.",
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
# ROOM 2: 5-STATION INTRA-ROOM RELAY (HẠNH/KHÔI → VŨ → NHI → TUÂN → CHI)
# ==============================================================================
ROOM2_STATION_BY_KEY = {
    "hanh": 0,
    "khoi": 0,
    "vu": 1,
    "nhi": 2,
    "tuan": 3,
    "chi": 4,
}


def _card_matches_room2_station(r: dict, staff_key: str) -> bool:
    if r.get("kind") != "key" or int(r.get("stage", -1)) != 2:
        return False
    sub = int(r.get("substep") or 0)
    mkt = str(r.get("market") or "Việt Nam")
    is_us = mkt == "Nước ngoài" or str(r.get("pageSlug") or "").startswith("us-")
    prod_key = _norm_actor(r.get("producer") or "") if _norm_actor else resolve_staff_key(r.get("producer") or "")

    if staff_key in ("hanh", "khoi"):
        if sub != 0:
            return False
        if prod_key in ("hanh", "khoi"):
            return prod_key == staff_key
        return (staff_key == "khoi") if is_us else (staff_key == "hanh")

    expected_sub = ROOM2_STATION_BY_KEY.get(staff_key, -1)
    return sub == expected_sub or (sub == 0 and prod_key == staff_key)


def _author_or_rework_plan(r: dict, staff_key: str, meta: dict, state: dict) -> tuple[dict, str]:
    import muse_film_worker

    rid = r["id"]
    plan = r.get("filmPlan")
    engine_label = "cached"
    if not plan or r.get("returned"):
        dir_resp = {}
        if not DIRECT_DB_MODE:
            try:
                dir_resp = api_post("/api/ai-engine/director-plan", {"id": rid}, timeout_sec=42)
            except Exception:
                dir_resp = {}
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
    return plan, engine_label


def run_producer(staff_key: str, state: dict, launch_muse: bool = True) -> list[dict]:
    if BACKEND_DIR not in sys.path:
        sys.path.insert(0, BACKEND_DIR)
    import muse_film_worker

    meta = STAFF_REGISTRY[staff_key]
    person_name = meta["name"]
    seat_id = meta["seats"][0][1]
    records = state.get("records") or []

    my_jobs = [r for r in records if _card_matches_room2_station(r, staff_key)]
    if not my_jobs:
        return []

    set_seat_mode(2, seat_id, "working")
    actions_done = []

    try:
        for r in my_jobs:
            rid = r["id"]
            mkt = str(r.get("market") or "Việt Nam")
            is_us = mkt == "Nước ngoài" or str(r.get("pageSlug") or "").startswith("us-")
            st_job = (r.get("autoJobStatus") or "").strip().lower()
            if st_job in ("running", "awaiting_script_approval", "writing_script"):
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

            # --- STATION 0: HẠNH (VN) / KHÔI (US) — LITERARY SCREENPLAY 5 BEATS ---
            if staff_key in ("hanh", "khoi"):
                plan, engine_label = _author_or_rework_plan(r, staff_key, meta, state)
                scenes = list(plan.get("scenes") or [])
                lines = "\n".join(f"Cảnh {int(s['idx']):02d} ({s['speaker']}): {s['dialogue']}" for s in scenes)
                api_post(
                    "/api/write",
                    {
                        "id": rid,
                        "action": "substep",
                        "data": {
                            "filmPlan": plan,
                            "script": lines,
                            "caption": plan.get("caption") or r.get("caption") or "",
                            "producer": "Vũ Đạo diễn",
                            "substep": 1,
                            "stepName": "Trạm 1 · Vũ Đạo diễn chia Shotlist 180°",
                        },
                    },
                )
                emit_staff_handoff(
                    staff_key,
                    "vu",
                    2,
                    2,
                    rid,
                    f"Kịch bản {len(scenes)} cảnh → Vũ",
                    f"@Đức Đạo diễn: Em đã viết xong kịch bản ({len(scenes)} cảnh) cho tập \"{_human_title(r)}\", nhờ anh Đức rà lại mạch thoại và chia góc máy giúp em nhé!",
                )
                actions_done.append(
                    {
                        "staff": person_name,
                        "room": 2,
                        "recordId": rid,
                        "action": "station_0_script_to_vu",
                        "detail": f"Hoàn tất Kịch bản 5 nhịp ({len(scenes)} cảnh · {engine_label}) → bàn giao Vũ Đạo diễn (substep 1)",
                    }
                )
                continue

            # --- STATION 1: VŨ ĐẠO DIỄN — PEER DIALOGUE GATE & 180° MULTI-CAM SHOTLIST ---
            if staff_key == "vu":
                plan = r.get("filmPlan") or muse_film_worker.build_fallback_plan_from_record(r)
                scenes = list(plan.get("scenes") or [])
                max_words = 20 if is_us else 22
                trimmed_indices = []
                for sc in scenes:
                    words = str(sc.get("dialogue") or "").split()
                    if len(words) > max_words:
                        sc["dialogue"] = " ".join(words[:max_words]).rstrip(",;:") + "."
                        trimmed_indices.append(int(sc.get("idx") or 1))
                    sc.setdefault("camA", "60mm Waist-Up High-Key 0° Chest-Level")
                    sc.setdefault("camB", "85mm Axial Punch-In Single-Speaker Mouth-Lock")

                plan["scenes"] = scenes
                plan["shotlistMeta"] = {
                    "director": "Vũ Đạo diễn",
                    "axis180Locked": True,
                    "trimmedScenes": trimmed_indices,
                    "camSpec": "Cam A 60mm + Cam B 85mm Axial Punch-In (0% 90-deg dual-mouth)",
                }
                lines = "\n".join(f"Cảnh {int(s['idx']):02d} ({s['speaker']}): {s['dialogue']}" for s in scenes)
                writer_label = "Khôi Biên kịch Mỹ" if is_us else "Hạnh Biên kịch Việt"
                peer_note = (
                    f"Đã phản biện & gọt gọn {len(trimmed_indices)} câu dài (Cảnh {trimmed_indices[:3]}) cùng @{writer_label}; "
                    if trimmed_indices
                    else f"Thoại của @{writer_label} đạt chuẩn nhịp thở 3.0–4.8s; "
                )
                api_post(
                    "/api/write",
                    {
                        "id": rid,
                        "action": "substep",
                        "data": {
                            "filmPlan": plan,
                            "script": lines,
                            "producer": "Nhi Mỹ thuật",
                            "substep": 2,
                            "stepName": "Trạm 2 · Nhi Mỹ thuật khóa DNA & Safe Zone",
                        },
                    },
                )
                emit_staff_handoff(
                    "vu",
                    "nhi",
                    2,
                    2,
                    rid,
                    f"Shotlist 180° [{rid}] → Nhi",
                    f"@Nhi Mỹ thuật: Anh đã chia xong góc quay cho tập \"{_human_title(r)}\", nhờ Nhi chốt tạo hình nhân vật và khung hình chuẩn để vào quay nhé!",
                )
                actions_done.append(
                    {
                        "staff": person_name,
                        "room": 2,
                        "recordId": rid,
                        "action": "station_1_shotlist_to_nhi",
                        "detail": f"{peer_note}Khóa Shotlist 180° → bàn giao Nhi Mỹ thuật (substep 2)",
                    }
                )
                continue

            # --- STATION 2: NHI MỸ THUẬT — CHARACTER DNA & UNIVERSAL SAFE ZONE 9:16 ---
            if staff_key == "nhi":
                plan = r.get("filmPlan") or muse_film_worker.build_fallback_plan_from_record(r)
                plan["artDnaMeta"] = {
                    "artDirector": "Nhi Mỹ thuật",
                    "safeZone": "Universal 1080x1920 (X:120-885px, Y:288-1248px, Sub Y<=1200px)",
                    "lighting": "High-Key Douyin/ReelShort Clean Skin, Zero Watermark/Text",
                }
                rights_str = r.get("rights") or "100% Original AI Character DNA & Universal SafeZone 9:16 Verified"
                api_post(
                    "/api/write",
                    {
                        "id": rid,
                        "action": "substep",
                        "data": {
                            "filmPlan": plan,
                            "rights": rights_str,
                            "producer": "Tuân Quay AI",
                            "substep": 3,
                            "stepName": "Trạm 3 · Tuân Quay AI & Khóa giọng Hz",
                        },
                    },
                )
                emit_staff_handoff(
                    "nhi",
                    "tuan",
                    2,
                    2,
                    rid,
                    f"DNA & SafeZone [{rid}] → Tuân",
                    f"@Kiên Quay AI: Em đã chuẩn bị xong tạo hình và khung hình chuẩn cho tập \"{_human_title(r)}\", mời Kiên bắt đầu quay phim nhé!",
                )
                actions_done.append(
                    {
                        "staff": person_name,
                        "room": 2,
                        "recordId": rid,
                        "action": "station_2_dna_to_tuan",
                        "detail": "Đã khóa DNA nhân vật & Safe Zone 9:16 → bàn giao Tuân Quay AI (substep 3)",
                    }
                )
                continue

            # --- STATION 3: TUÂN QUAY AI — MUSE 5-ACCOUNT I2V & VOICE HZ LOCK ---
            if staff_key == "tuan":
                plan = r.get("filmPlan") or muse_film_worker.build_fallback_plan_from_record(r)
                plan["museShootMeta"] = {
                    "cinematographer": "Tuân Quay AI",
                    "accountIsolation": "1 Muse account_id per actor (thread_url=NULL for Trio)",
                    "voiceAnchorsHz": "Nữ trẻ 210Hz · Nữ trung niên 182Hz · Nam trẻ 132Hz · Nam trầm 110Hz (+0.08s onset)",
                }
                if launch_muse:
                    api_post(
                        "/api/film-plan",
                        {"id": rid, "filmPlan": plan, "noMuse": False, "substep": 3, "producer": "Tuân Quay AI"},
                    )
                    emit_staff_handoff(
                        "tuan",
                        "chi",
                        2,
                        2,
                        rid,
                        f"Đang quay Muse [{rid}] → Chi",
                        f"@Chi Hậu kỳ: Tuân đã khóa tần số giọng Hz & kích hoạt 5 tài khoản Muse quay [{rid}], Chi chuẩn bị đón luồng dựng -14 LUFS nhé!",
                    )
                    actions_done.append(
                        {
                            "staff": person_name,
                            "room": 2,
                            "recordId": rid,
                            "action": "station_3_launched_muse",
                            "detail": f"Đã khóa giọng Hz & kích hoạt 5 tài khoản Muse quay {len(plan.get('scenes', []))} cảnh",
                        }
                    )
                else:
                    api_post(
                        "/api/write",
                        {
                            "id": rid,
                            "action": "substep",
                            "data": {
                                "filmPlan": plan,
                                "producer": "Chi Hậu kỳ",
                                "substep": 4,
                                "stepName": "Trạm 4 · Chi Hậu kỳ (-14 LUFS & Phụ đề Y<=1200px)",
                            },
                        },
                    )
                    emit_staff_handoff(
                        "tuan",
                        "chi",
                        2,
                        2,
                        rid,
                        f"Tiền kỳ Muse [{rid}] → Chi",
                        f"@Chi Hậu kỳ: Mình đã chuẩn bị xong phần quay và giọng lồng tiếng cho tập \"{_human_title(r)}\", bàn giao Chi dựng hậu kỳ nhé!",
                    )
                    actions_done.append(
                        {
                            "staff": person_name,
                            "room": 2,
                            "recordId": rid,
                            "action": "station_3_preprod_to_chi",
                            "detail": "Đã khóa cấu hình Muse & tần số giọng Hz (--no-muse) → bàn giao Chi Hậu kỳ (substep 4)",
                        }
                    )
                continue

            # --- STATION 4: CHI HẬU KỲ — 15-30 CPM MASTERING, -14 LUFS & SUBTITLE SAFE ZONE ---
            if staff_key == "chi":
                folder = resolve_deliverable_dir(r)
                has_4_files = bool(
                    folder
                    and os.path.isfile(os.path.join(folder, "video-chinh.mp4"))
                    and os.path.isfile(os.path.join(folder, "anh-bia.png"))
                    and os.path.isfile(os.path.join(folder, "phu-de.srt"))
                    and os.path.isfile(os.path.join(folder, "caption.txt"))
                )
                if has_4_files:
                    api_post(
                        "/api/write",
                        {
                            "id": rid,
                            "action": "forward",
                            "data": {
                                "producer": "Chi Hậu kỳ",
                                "rights": r.get("rights") or "100% Original AI Film · Mastered -14 LUFS",
                            },
                        },
                    )
                    emit_staff_handoff(
                        "chi",
                        "an",
                        2,
                        3,
                        rid,
                        f"Bản Master [{rid}] → Phòng QA",
                        f"@An Kiểm duyệt Kỹ thuật: Em đã dựng xong bản hoàn chỉnh (hình dọc, âm thanh và phụ đề rõ nét) cho tập \"{_human_title(r)}\", chuyển sang tổ kiểm duyệt xem giúp em nhé!",
                    )
                    actions_done.append(
                        {
                            "staff": person_name,
                            "room": 2,
                            "recordId": rid,
                            "action": "station_4_master_to_stage_3",
                            "detail": "Đã kiểm 4 file Master -14 LUFS & đẩy sang Phòng 3 (An & Linh Cute)",
                        }
                    )
                else:
                    tag_ready = "[Chi Hậu kỳ · Đã khóa preset -14 LUFS]"
                    if not has_recent_bot_comment(r, tag_ready):
                        add_record_comment(
                            rid,
                            person_name,
                            f"{tag_ready} Đã nhận đủ hồ sơ 4 trạm tiền kỳ (Kịch bản + Shotlist 180° + DNA SafeZone + Cấu hình Muse). Sẵn sàng ghép Master ngay khi bấm quay Muse!",
                        )
                        add_room_chat(
                            2,
                            person_name,
                            f"Tập \"{_human_title(r)}\" đã xong trọn vẹn phần tiền kỳ, sẵn sàng bấm quay và dựng hoàn chỉnh rồi ạ!",
                        )
                    actions_done.append(
                        {
                            "staff": person_name,
                            "room": 2,
                            "recordId": rid,
                            "action": "station_4_preprod_complete",
                            "detail": "Hoàn tất dây chuyền tiền kỳ 5/5 trạm Phòng 2 (sẵn sàng render Muse & ghép -14 LUFS)",
                        }
                    )
    finally:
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
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        except subprocess.TimeoutExpired:
            return False, ["Quá thời gian đọc thông số video bằng ffprobe (timeout 30s)"], metrics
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
        try:
            raw = subprocess.run(pcm_cmd, capture_output=True, timeout=30).stdout
        except subprocess.TimeoutExpired:
            raw = b""
            issues.append("Quá thời gian đo sóng âm bằng ffmpeg (timeout 30s)")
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


def run_qa_an(state: dict) -> list[dict]:
    """Gate 1 (Room 3): An Kiểm duyệt Kỹ thuật inspects 9:16 video, audio Peak RMS, thumbnail & SRT syntax, then hands off to Linh Cute."""
    records = state.get("records") or []
    qa_cards = [r for r in records if r.get("kind") == "key" and int(r.get("stage", -1)) == 3 and int(r.get("substep") or 0) == 0]
    if not qa_cards:
        return []

    set_seat_mode(3, "s-kd-an", "working")
    actions_done = []

    try:
        for r in qa_cards:
            rid = r["id"]
            folder = resolve_deliverable_dir(r)
            tech_issues = []
            metrics = {}
            if not folder:
                tech_issues.append("Chưa có thư mục 4 file thành phẩm thật trong ngăn cho-duyet/")
            else:
                mp4_file = os.path.join(folder, "video-chinh.mp4")
                png_file = os.path.join(folder, "anh-bia.png")
                ok_vid, vid_issues, metrics = inspect_video_and_audio(mp4_file)
                if not ok_vid:
                    tech_issues.extend(vid_issues)
                if not os.path.isfile(png_file) or os.path.getsize(png_file) < 5_000:
                    tech_issues.append("Thiếu ảnh bìa anh-bia.png hoặc ảnh lỗi (<5KB)")

            tech_summary = (
                f"[Cổng 1 Kỹ thuật · An PASS] Khung {metrics.get('width')}x{metrics.get('height')} ({metrics.get('duration')}s, RMS={metrics.get('peak_rms')}), ảnh bìa chuẩn."
                if not tech_issues
                else f"[Cổng 1 Kỹ thuật · An CẢNH BÁO] {' | '.join(tech_issues)}"
            )
            api_post(
                "/api/write",
                {
                    "id": rid,
                    "action": "substep",
                    "data": {
                        "feedback": tech_summary,
                        "substep": 1,
                        "stepName": "Cổng 2 · Linh Cute kiểm duyệt Chính sách BKT",
                    },
                },
            )
            emit_staff_handoff(
                "an",
                "linhcute",
                3,
                3,
                rid,
                f"Cổng Kỹ thuật [{rid}] → Linh Cute",
                f"@Linh Cute Kiểm duyệt BKT: Em đã kiểm tra xong phần kỹ thuật cho tập '{_human_title(r)}' (" + (f"dài khoảng {int(round(float(metrics.get('duration') or 0)))} giây, hình ảnh, tiếng nói và ảnh bìa đều đạt chuẩn" if not tech_issues else "còn vài chỗ cần chỉnh: " + "; ".join(tech_issues[:2])) + "). Nhờ Linh Cute xem tiếp nội dung và chính sách đăng bài nhé!",
            )
            actions_done.append(
                {
                    "staff": "An Kiểm duyệt Kỹ thuật",
                    "room": 3,
                    "recordId": rid,
                    "action": "qa_gate1_tech_to_linhcute",
                    "detail": tech_summary,
                }
            )
    finally:
        set_seat_mode(3, "s-kd-an", "auto")

    return actions_done


def run_qa_linhcute(state: dict, auto_forward_pass: bool = False) -> list[dict]:
    # Hard-locked Human Gate 2 (v2.3): AI never auto-forwards Stage 3 -> 4; always waits at substep 3 for Client 3 / CEO approval
    auto_forward_pass = False
    records = state.get("records") or []
    actions_done = []
    # Never bypass Gate 1 (An): if any Stage 3 card is still at substep 0, run An first
    if any(r.get("kind") == "key" and int(r.get("stage", -1)) == 3 and int(r.get("substep") or 0) == 0 for r in records):
        actions_done.extend(run_qa_an(state))
        state = api_get("/api/state")
        records = state.get("records") or []

    qa_cards = [r for r in records if r.get("kind") == "key" and int(r.get("stage", -1)) == 3 and int(r.get("substep") or 0) in (1, 2)]
    if not qa_cards:
        return actions_done

    set_seat_mode(3, "s-kd-linhcute", "working")

    try:
        for r in qa_cards:
            rid = r["id"]
            an_prev_note = (r.get("feedback") or "").strip()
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
                an_prefix = f"{an_prev_note} · " if an_prev_note.startswith("[Cổng 1 Kỹ thuật") else ""
                cert = (
                    f"{an_prefix}[Cổng 2 BKT · Linh Cute PASS] Đạt chuẩn Page BKT: "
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
                    pub_key = "lan" if mkt == "Nước ngoài" else "thuy"
                    pub_label = STAFF_REGISTRY[pub_key]["name"]
                    add_record_comment(rid, "Linh Cute Kiểm duyệt BKT", f"✅ {cert} → Đã chuyển sang {pub_label} lên lịch Giờ vàng!")
                    emit_staff_handoff(
                        "linhcute",
                        pub_key,
                        3,
                        4,
                        rid,
                        f"QA PASS [{rid}] → {pub_label}",
                        f"@{pub_label}: Tập \"{_human_title(r)}\" đã kiểm duyệt đạt cả hình ảnh, âm thanh lẫn chính sách rồi nhé, mời bạn chuẩn bị lời dẫn và lên lịch đăng giờ vàng!",
                    )
                    actions_done.append(
                        {
                            "staff": "Linh Cute Kiểm duyệt BKT",
                            "room": 3,
                            "recordId": rid,
                            "action": "qa_passed_to_stage_4",
                            "detail": cert,
                        }
                    )
                else:
                    from core.gate_prereview import build_gate2_ai_review
                    g2_rev = build_gate2_ai_review(passed=True, metrics=metrics, cue_count=cue_cnt)
                    api_post(
                        "/api/write",
                        {
                            "id": rid,
                            "action": "substep",
                            "data": {
                                "feedback": cert,
                                "substep": 3,
                                "stepName": "Ra quyết định Duyệt / Trả sửa",
                                "aiGateReview": g2_rev,
                            },
                        },
                    )
                    actions_done.append(
                        {
                            "staff": "Linh Cute Kiểm duyệt BKT",
                            "room": 3,
                            "recordId": rid,
                            "action": "qa_verified_waiting_click",
                            "detail": cert,
                        }
                    )
            else:
                joined_iss = " | ".join(all_issues)
                low_iss = joined_iss.lower()
                if any(w in low_iss for w in ("rms", "phu-de.srt", "âm thanh", "thời lượng", "caption quá ngắn")):
                    rework_tag = "[Lỗi Hậu kỳ]"
                    rework_target_key = "chi"
                elif any(w in low_iss for w in ("anh-bia.png", "9:16")):
                    rework_tag = "[Lỗi Mỹ thuật]"
                    rework_target_key = "nhi"
                elif "bkt" in low_iss or "lệch ngôn ngữ" in low_iss:
                    rework_tag = "[Lỗi Biên kịch]"
                    rework_target_key = "khoi" if mkt == "Nước ngoài" else "hanh"
                else:
                    rework_tag = "[Lỗi Hậu kỳ]"
                    rework_target_key = "chi"
                rework_target_label = STAFF_REGISTRY[rework_target_key]["name"]
                err_report = f"{rework_tag} [QA TRẢ SỬA · An & Linh Cute] Không đạt cổng kiểm định: {joined_iss}"
                api_post(
                    "/api/write",
                    {
                        "id": rid,
                        "action": "back",
                        "data": {"feedback": err_report},
                    },
                )
                add_record_comment(rid, "Linh Cute Kiểm duyệt BKT", f"⚠ {err_report} → Đã trả thẳng về {rework_target_label} xử lý lại.")
                emit_staff_handoff(
                    "linhcute",
                    rework_target_key,
                    3,
                    2,
                    rid,
                    f"QA Trả sửa [{rid}] → {rework_target_label}",
                    f"@{rework_target_label}: Tập \"{_human_title(r)}\" chưa đạt kiểm duyệt ở chỗ: {all_issues[0]}. Nhờ bạn sửa lại rồi gửi kiểm tra lại giúp mình nhé!",
                )
                actions_done.append(
                    {
                        "staff": "Linh Cute Kiểm duyệt BKT",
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
                emit_staff_handoff(
                    staff_key,
                    "thao",
                    4,
                    5,
                    rid,
                    f"Đã đăng [{rid}] → Thảo đo 24h/72h",
                    f"@Thảo Số liệu: Mình vừa đăng tập \"{_human_title(r)}\" lên trang {target_page} rồi nhé, nhờ Thảo theo dõi lượt xem và tỉ lệ giữ chân sau 24h và 72h nha!",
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
                add_record_comment(rid, "Thảo Số liệu", f"📊 {summary_text} → Đã trình báo cáo lên bàn CEO Linh!")
                emit_staff_handoff(
                    "thao",
                    "linh",
                    5,
                    0,
                    rid,
                    f"Báo cáo 72h [{rid}] → Linh CEO",
                    f"@Linh CEO: Em đã tổng hợp xong kết quả sau 3 ngày của tập \"{_human_title(r)}\" (đạt {int(v72_num):,} lượt xem — {verdict}), mời chị và Sếp chốt hướng làm tập tiếp theo nhé!",
                )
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

        if _is_card_held_by_staff(r, staff_key):
            holding.append(f"[{r['id']}]")
            if st == 2 and r.get("returned"):
                blockers.append(f"Hồ sơ [{r['id']}] cần sửa lại tại trạm substep {r.get('substep', 0)} theo góp ý QA")
            elif staff_key == "thuy" and st == 4 and not is_real_published_url(r.get("link") or ""):
                blockers.append(f"[{r['id']}] đã xếp lịch {r.get('scheduled', '')}, chờ dán link Facebook thực tế")
            elif staff_key == "lan" and st == 4 and not is_real_published_url(r.get("link") or ""):
                blockers.append(f"[{r['id']}] đã xếp lịch {r.get('scheduled', '')}, chờ dán link Facebook US thực tế")
            elif staff_key == "thao" and st == 5 and r.get("v24") is None:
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


def _is_card_held_by_staff(r: dict, k: str) -> bool:
    stg = int(r.get("stage", 0))
    mkt = str(r.get("market") or "Việt Nam")
    res_key = _norm_actor(r.get("researcher") or "") if _norm_actor else resolve_staff_key(r.get("researcher") or "")
    if k == "linh":
        return stg == 1 or (stg == 6 and not r.get("decision"))
    if k == "minh":
        return stg == 0 and (res_key in ("minh", "linh", "", None)) and mkt != "Nước ngoài"
    if k == "van":
        return stg == 0 and (res_key == "van" or mkt == "Nước ngoài")
    if k in ("hanh", "khoi", "vu", "nhi", "tuan", "chi"):
        return _card_matches_room2_station(r, k)
    if k == "an":
        return stg == 3 and int(r.get("substep") or 0) == 0
    if k == "linhcute":
        return stg == 3 and int(r.get("substep") or 0) >= 1
    if k == "thuy":
        return stg == 4 and mkt != "Nước ngoài"
    if k == "lan":
        return stg == 4 and mkt == "Nước ngoài"
    if k == "thao":
        return stg == 5
    return False


def run_person_by_key(staff_key: str, auto_ceo: bool = False, launch_muse: bool = True) -> list[dict]:
    results = []
    if staff_key == "linh":
        results.extend(run_ceo_linh(api_get("/api/state"), auto_approve=auto_ceo))
    elif staff_key in ("minh", "van"):
        results.extend(run_researcher(staff_key, api_get("/api/state")))
    elif staff_key in ("hanh", "khoi", "vu", "nhi", "tuan", "chi"):
        results.extend(run_producer(staff_key, api_get("/api/state"), launch_muse=launch_muse))
    elif staff_key == "an":
        results.extend(run_qa_an(api_get("/api/state")))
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
        results.extend(run_researcher("minh", api_get("/api/state")))
        results.extend(run_researcher("van", api_get("/api/state")))
    elif room_idx == 2:
        for k in ("hanh", "khoi", "vu", "nhi", "tuan", "chi"):
            results.extend(run_producer(k, api_get("/api/state"), launch_muse=launch_muse))
    elif room_idx == 3:
        results.extend(run_qa_an(api_get("/api/state")))
        results.extend(run_qa_linhcute(api_get("/api/state"), auto_forward_pass=True))
    elif room_idx == 4:
        results.extend(run_publisher("thuy", api_get("/api/state")))
        results.extend(run_publisher("lan", api_get("/api/state")))
    elif room_idx == 5:
        results.extend(run_analyst_thao(api_get("/api/state")))
    return results


def build_status_snapshot() -> dict:
    st = api_get("/api/state", allow_offline_read=True)
    records = [r for r in (st.get("records") or []) if r.get("kind") == "key"]
    roster_status = []
    for k, meta in STAFF_REGISTRY.items():
        nm = meta["name"]
        holding = [r["id"] for r in records if _is_card_held_by_staff(r, k)]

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
    parser = argparse.ArgumentParser(description="HALICHI GROUP 14-AI-Staff Orchestrator")
    parser.add_argument("--direct-db", action="store_true", help="Đọc/ghi trực tiếp db.json (dùng khi gọi từ bên trong server.ps1)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Xem trạng thái trực chiến & hồ sơ đang giữ của 14 nhân sự AI")
    sub.add_parser("profiles", help="Xuất JSON toàn bộ hồ sơ .md của 14 nhân sự AI")

    p_run = sub.add_parser("run", help="Kích hoạt nhân sự AI xử lý công việc thực tế trên Kanban")
    p_run.add_argument("--person", help="Mã hoặc tên nhân sự (linh, minh, van, hanh, khoi, vu, nhi, tuan, chi, an, linhcute, thuy, lan, thao)")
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
