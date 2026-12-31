# language: Python 3.11, file: backend/muse_film_worker.py, target: Windows 11
# Automated bridge: Virtual Office HQ (localhost:8787) <-> HaHanhNhi-XuongSanXuatFilmViet (Muse Studio 127.0.0.1:28790)
import argparse
import glob
import json
import math
import os
import re
import shutil
import socket
import sqlite3
import struct
import subprocess
import sys
import time
import unicodedata
import urllib.request
from datetime import datetime
from pathlib import Path
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

OFFICE_API = (os.environ.get("HALICHI_OFFICE_API") or "http://127.0.0.1:8787").rstrip("/")
MUSE_PORT = 28790
MUSE_BASE_URL = f"http://127.0.0.1:{MUSE_PORT}"
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
HQ_DIR = os.path.dirname(BACKEND_DIR)
LOCAL_CONFIG_PATH = os.path.join(HQ_DIR, "config.local.json")


def load_local_config() -> dict:
    try:
        if os.path.isfile(LOCAL_CONFIG_PATH):
            with open(LOCAL_CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
    except Exception:
        pass
    return {}


LOCAL_CFG = load_local_config()


def resolve_binary(name: str, env_key: str, cfg_key: str, fallbacks: list[str]) -> str:
    env_val = (os.environ.get(env_key) or "").strip()
    if env_val and os.path.isfile(env_val):
        return env_val
    cfg_val = (LOCAL_CFG.get(cfg_key) or "").strip()
    if cfg_val and os.path.isfile(cfg_val):
        return cfg_val
    found = shutil.which(name)
    if found:
        return found
    for candidate in fallbacks:
        if candidate and os.path.isfile(candidate):
            return candidate
    return name


def resolve_pages_root() -> str:
    env_val = (os.environ.get("HALICHI_PAGES_ROOT") or "").strip()
    if env_val:
        return env_val
    cfg_val = (LOCAL_CFG.get("pagesRoot") or "").strip()
    if cfg_val:
        return cfg_val
    for rel in (("..", "01-pages"), ("..", "..", "01-pages")):
        cand = os.path.abspath(os.path.join(HQ_DIR, *rel))
        if os.path.isdir(cand):
            return cand
    local_pages = os.path.join(HQ_DIR, "output", "01-pages")
    os.makedirs(local_pages, exist_ok=True)
    return local_pages


FFMPEG = resolve_binary(
    "ffmpeg",
    "HALICHI_FFMPEG",
    "ffmpegExe",
    [
        os.path.join(HQ_DIR, "tools", "ffmpeg", "bin", "ffmpeg.exe"),
        r"C:\ffmpeg\bin\ffmpeg.exe",
    ],
)
PAGES_ROOT = resolve_pages_root()
PROJECT_ROOT = os.path.dirname(PAGES_ROOT)
TEMPLATE_PAGE_DIR = os.path.join(PAGES_ROOT, "_mau-page")
EXCLUDED_PAGES = {"tin-nay-nghia-la-gi"}
WORKER_ACCOUNTS = [1, 2, 3, 10, 11]


def resolve_muse_tool_dir() -> str:
    candidates = [
        (os.environ.get("HALICHI_MUSE_DIR") or "").strip(),
        (LOCAL_CFG.get("museToolDir") or "").strip(),
        r"D:\Tool khác\Tool Hani\HaHanhNhi-XuongSanXuatFilmViet",
        r"C:\Tool Hani\HaHanhNhi-XuongSanXuatFilmViet",
        r"C:\HaHanhNhi-XuongSanXuatFilmViet",
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "HaHanhNhi-XuongSanXuatFilmViet"),
        os.path.join(os.environ.get("USERPROFILE", ""), "Desktop", "HaHanhNhi-XuongSanXuatFilmViet"),
        os.path.join(os.environ.get("USERPROFILE", ""), "Downloads", "HaHanhNhi-XuongSanXuatFilmViet"),
        os.path.abspath(os.path.join(HQ_DIR, "..", "HaHanhNhi-XuongSanXuatFilmViet")),
    ]
    for c in candidates:
        if c and os.path.isdir(c) and os.path.isfile(os.path.join(c, "HaHanhNhi-XuongSanXuatFilmViet.exe")):
            return c
    for drive in ("C", "D", "E", "F"):
        if not os.path.isdir(f"{drive}:\\"):
            continue
        for pat in (
            f"{drive}:\\HaHanhNhi-XuongSanXuatFilmViet",
            f"{drive}:\\*\\HaHanhNhi-XuongSanXuatFilmViet",
            f"{drive}:\\*\\*\\HaHanhNhi-XuongSanXuatFilmViet",
        ):
            for m in glob.glob(pat):
                if os.path.isfile(os.path.join(m, "HaHanhNhi-XuongSanXuatFilmViet.exe")):
                    return m
    raise RuntimeError(
        "Không tìm thấy thư mục HaHanhNhi-XuongSanXuatFilmViet trên máy. "
        "Hãy copy tool vào ổ C:\\ hoặc D:\\ rồi chạy Cai-Dat-Moi-Truong.bat (hoặc điền museToolDir vào config.local.json)."
    )


def slugify_vi(text: str) -> str:
    if not text:
        return "bai-phim"
    s = text.replace("Đ", "D").replace("đ", "d")
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = s.lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "bai-phim"


def resolve_page_slug(page_name: str, market: str = "Việt Nam") -> str:
    raw_slug = slugify_vi(page_name or "phim-ngan")
    if raw_slug in EXCLUDED_PAGES or "tin-nay-nghia-la-gi" in raw_slug:
        raw_slug = "vn-phim-gia-dinh"
    prefix = "us-" if (market or "").strip().lower() in ("nuoc ngoai", "nước ngoài", "us", "global") else "vn-"
    if raw_slug.startswith(("vn-", "us-")):
        return raw_slug
    if "phim" not in raw_slug and prefix == "vn-":
        return f"vn-phim-{raw_slug}"
    return f"{prefix}{raw_slug}"


def ensure_page_folders(page_slug: str) -> tuple[str, str]:
    if page_slug in EXCLUDED_PAGES:
        raise ValueError(f"Page '{page_slug}' nằm ngoài phạm vi tool sản xuất phim.")
    page_dir = os.path.join(PAGES_ROOT, page_slug)
    if not os.path.isdir(page_dir):
        if os.path.isdir(TEMPLATE_PAGE_DIR):
            shutil.copytree(TEMPLATE_PAGE_DIR, page_dir)
        else:
            os.makedirs(page_dir, exist_ok=True)
    cho_duyet = os.path.join(page_dir, "03-noi-dung", "cho-duyet")
    da_dang = os.path.join(page_dir, "03-noi-dung", "da-dang")
    os.makedirs(cho_duyet, exist_ok=True)
    os.makedirs(da_dang, exist_ok=True)
    return cho_duyet, da_dang


_WORKER_SESSION_TOKEN = (os.environ.get("HALICHI_WORKER_TOKEN") or "").strip()


def _get_worker_token() -> str:
    global _WORKER_SESSION_TOKEN
    if _WORKER_SESSION_TOKEN:
        return _WORKER_SESSION_TOKEN
    try:
        with urllib.request.urlopen(f"{OFFICE_API}/api/state", timeout=10) as resp:
            st = json.loads(resp.read().decode("utf-8"))
            _WORKER_SESSION_TOKEN = str(st.get("sessionToken") or "").strip()
    except Exception:
        pass
    return _WORKER_SESSION_TOKEN


def post_office_json(endpoint: str, payload: dict) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    tok = _get_worker_token()
    hdrs = {"Content-Type": "application/json; charset=utf-8"}
    if tok:
        hdrs["X-Halichi-Token"] = tok
    req = urllib.request.Request(
        f"{OFFICE_API}{endpoint}",
        data=data,
        headers=hdrs,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw else {"ok": True}


def get_office_state() -> dict:
    global _WORKER_SESSION_TOKEN
    hdrs = {"X-Halichi-Token": _WORKER_SESSION_TOKEN} if _WORKER_SESSION_TOKEN else {}
    req = urllib.request.Request(f"{OFFICE_API}/api/state", headers=hdrs, method="GET")
    with urllib.request.urlopen(req, timeout=15) as resp:
        out = json.loads(resp.read().decode("utf-8"))
        if isinstance(out, dict) and out.get("sessionToken") and not _WORKER_SESSION_TOKEN:
            _WORKER_SESSION_TOKEN = str(out["sessionToken"])
        return out


def report_progress(rec_id: str, substep: int, pct: int, msg: str, status: str = "running"):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] [{rec_id}] ({pct}%) {msg}", flush=True)
    try:
        post_office_json(
            "/api/film-progress",
            {
                "id": rec_id,
                "substep": substep,
                "pct": pct,
                "msg": msg,
                "status": status,
            },
        )
    except Exception as exc:
        print(f"  [warn] report_progress error: {exc}", flush=True)


def resolve_muse_port(tool_dir: str) -> int:
    inst_path = os.path.join(tool_dir, "data", "instance_xuong_film_viet.json")
    try:
        with open(inst_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        port = int(data.get("port") or 0)
        if 1 <= port <= 65535:
            return port
    except Exception:
        pass
    return MUSE_PORT


def is_muse_port_open(port: int = MUSE_PORT) -> bool:
    for _ in range(3):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=4):
                return True
        except OSError:
            time.sleep(1)
    return False


def ensure_muse_running(tool_dir: str, db_path: str) -> int:
    global MUSE_PORT, MUSE_BASE_URL
    port = resolve_muse_port(tool_dir)
    if is_muse_port_open(port):
        MUSE_PORT = port
        MUSE_BASE_URL = f"http://127.0.0.1:{port}"
        return port
    proc_check = subprocess.run(
        ["tasklist", "/FI", "IMAGENAME eq HaHanhNhi-XuongSanXuatFilmViet.exe"],
        capture_output=True,
        text=True,
    )
    if "HaHanhNhi-XuongSanXuatFilmViet.exe" in proc_check.stdout:
        time.sleep(4)
        port = resolve_muse_port(tool_dir)
        if is_muse_port_open(port):
            MUSE_PORT = port
            MUSE_BASE_URL = f"http://127.0.0.1:{port}"
            return port

    try:
        conn = sqlite3.connect(db_path, timeout=15)
        conn.execute("UPDATE tasks SET status='queued', progress=0, error=NULL WHERE status='running'")
        conn.commit()
        conn.close()
    except Exception:
        pass

    exe_path = os.path.join(tool_dir, "HaHanhNhi-XuongSanXuatFilmViet.exe")
    env = os.environ.copy()
    env["MUSE_STUDIO_DATA"] = os.path.join(tool_dir, "data")
    env["MUSE_STUDIO_OUTPUT"] = os.path.join(
        os.environ.get("LOCALAPPDATA", r"C:\Users\ADMIN\AppData\Local"), "XuongPhim", "output"
    )
    subprocess.Popen([exe_path], cwd=tool_dir, env=env)
    for _ in range(35):
        time.sleep(2)
        port = resolve_muse_port(tool_dir)
        if is_muse_port_open(port):
            time.sleep(2)
            MUSE_PORT = port
            MUSE_BASE_URL = f"http://127.0.0.1:{port}"
            return port
    raise RuntimeError(f"Không thể khởi động cổng nội bộ {port} của Xưởng Sản Xuất Phim Việt.")


def resolve_worker_accounts(db_path: str) -> tuple[list[int], list[str]]:
    """Pre-shoot live health scan: discover ALL enabled & healthy Muse accounts (no fixed 5-account limit)
    and order them by least current load for balanced distribution."""
    try:
        if db_path and os.path.isfile(db_path):
            conn = sqlite3.connect(db_path, timeout=15)
            conn.row_factory = sqlite3.Row
            cols = {str(r[1]).lower() for r in conn.execute("PRAGMA table_info(accounts)").fetchall()}
            rows = conn.execute("SELECT * FROM accounts ORDER BY id ASC").fetchall()
            task_stats: dict[int, dict[str, int]] = {}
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
                    task_stats.setdefault(int(aid), {})[str(tr["status"] or "")] = int(tr["cnt"] or 0)
            except Exception:
                pass
            conn.close()

            tier1: list[tuple[int, int, str]] = []  # (running_load, id, name) — verified healthy
            tier2: list[tuple[int, int, str]] = []  # enabled fallback
            for r in rows:
                d = dict(r)
                aid = int(d.get("id") or 0)
                if aid <= 0:
                    continue
                enabled = bool(d.get("enabled", 1))
                if not enabled:
                    continue
                name = str(d.get("name") or f"muse {aid}").strip()
                ck = str(d.get("cookie_status") or "").strip().lower() if "cookie_status" in cols else ""
                st = task_stats.get(aid, {})
                done_c = int(st.get("done") or 0)
                run_c = int(st.get("running") or 0)
                err_c = int(st.get("error") or 0)
                if ck in ("expired", "invalid", "error", "dead", "logged_out"):
                    continue
                is_stuck = (run_c > 0 and done_c == 0)
                is_healthy = (ck == "ok" and not is_stuck) or (done_c > 0 and err_c == 0)
                if is_healthy:
                    tier1.append((run_c, aid, name))
                elif not is_stuck:
                    tier2.append((run_c, aid, name))

            chosen = tier1 if tier1 else tier2
            if not chosen:
                chosen = [
                    (0, int(dict(r).get("id") or 0), str(dict(r).get("name") or f"muse {dict(r).get('id')}"))
                    for r in rows
                    if int(dict(r).get("id") or 0) > 0 and bool(dict(r).get("enabled", 1))
                ]
            chosen.sort(key=lambda x: (x[0], x[1]))
            if chosen:
                return [x[1] for x in chosen], [x[2] for x in chosen]
    except Exception:
        pass
    return list(WORKER_ACCOUNTS), [f"muse #{i}" for i in WORKER_ACCOUNTS]


def configure_workers(tool_dir: str, db_path: str) -> list[str]:
    ensure_muse_running(tool_dir, db_path)
    live_ids, live_names = resolve_worker_accounts(db_path)
    WORKER_ACCOUNTS[:] = live_ids
    conn = sqlite3.connect(db_path, timeout=20)
    placeholders = ",".join("?" for _ in WORKER_ACCOUNTS)
    conn.execute(f"UPDATE accounts SET enabled=1, img_threads=1, vid_threads=1 WHERE id IN ({placeholders})", WORKER_ACCOUNTS)
    conn.commit()
    conn.close()
    for aid in WORKER_ACCOUNTS:
        req = urllib.request.Request(
            f"{MUSE_BASE_URL}/api/accounts/{aid}",
            data=json.dumps({"enabled": 1, "img_threads": 1, "vid_threads": 1}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="PATCH",
        )
        try:
            urllib.request.urlopen(req, timeout=8).read()
        except Exception:
            pass
    return live_names


def _try_wake_muse_queue(base_url: str, project_id: int = 1) -> str:
    """Best-effort trigger to wake Muse Studio's queue runner after inserting tasks."""
    for ep in ("/api/queue/start", "/api/queue/resume", "/api/tasks/start", "/api/run/start", "/api/start"):
        try:
            req = urllib.request.Request(
                f"{base_url.rstrip('/')}{ep}",
                data=json.dumps({"project_id": project_id}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=4) as resp:
                if 200 <= resp.status < 300:
                    return ep
        except Exception:
            continue
    return ""


def wait_for_muse_tasks(tool_dir: str, db_path: str, prefix: str, rec_id: str, substep: int, base_pct: int, span_pct: int, stage_label: str):
    start_ts = time.time()
    last_activity_ts = start_ts
    last_done_cnt = -1
    woke_ep = _try_wake_muse_queue(MUSE_BASE_URL, 1)
    if woke_ep:
        print(f"  [muse] woke queue via {woke_ep}", flush=True)
    err_retries: dict[int, int] = {}
    last_real_err = ""
    while True:
        ensure_muse_running(tool_dir, db_path)
        try:
            conn = sqlite3.connect(db_path, timeout=30)
            cur = conn.cursor()
            now = time.time()
            # Capture real error text before limited retries (max 2 retries per task)
            erows = cur.execute(
                "SELECT id, error, status FROM tasks WHERE name LIKE ? AND (status='error' OR status='draft' OR (status='running' AND updated_at < ?))",
                (f"{prefix}%", now - 180),
            ).fetchall()
            for tid, terr, tst in erows:
                if terr:
                    last_real_err = str(terr).strip()[:240]
                used = err_retries.get(int(tid), 0)
                if tst == "error" and used >= 2:
                    continue
                err_retries[int(tid)] = used + 1
                cur.execute(
                    "UPDATE tasks SET status='queued', thread_url=NULL, account_id=NULL, attempts=0, error=NULL, progress=0, updated_at=? WHERE id=?",
                    (now, int(tid)),
                )
            conn.commit()
            rows = cur.execute(
                "SELECT id, name, status, outputs, error FROM tasks WHERE name LIKE ? ORDER BY stt ASC, id ASC",
                (f"{prefix}%",),
            ).fetchall()
            conn.close()
        except Exception:
            time.sleep(3)
            continue

        total = len(rows)
        if total == 0:
            raise RuntimeError(f"Tác vụ Muse cho {prefix} không còn trong hàng chờ (đã bị dọn hoặc hủy) — dừng an toàn.")
        done_cnt = sum(1 for r in rows if r[2] == "done")
        run_cnt = sum(1 for r in rows if r[2] == "running")
        perm_err_rows = [r for r in rows if r[2] == "error" and err_retries.get(int(r[0]), 0) >= 2]
        if done_cnt > last_done_cnt or run_cnt > 0:
            last_activity_ts = time.time()
            last_done_cnt = done_cnt
        pct = base_pct + int(round((done_cnt / float(total)) * span_pct))
        report_progress(rec_id, substep, pct, f"{stage_label}: hoàn thành {done_cnt}/{total} (đang chạy {run_cnt})")

        if done_cnt >= total:
            return [(r[0], r[1], r[2], r[3]) for r in rows]
        if perm_err_rows:
            sample_err = str(perm_err_rows[0][4] or last_real_err or "Không rõ nguyên nhân")[:180]
            raise RuntimeError(f"Xưởng Phim Muse báo lỗi ở {stage_label} ({done_cnt}/{total} xong): {sample_err}")
        idle_s = time.time() - last_activity_ts
        # Fast fail if Muse never starts ANY queued task for 3 minutes (instead of hanging 90 minutes!)
        if run_cnt == 0 and idle_s > 180:
            _try_wake_muse_queue(MUSE_BASE_URL, 1)
            if idle_s > 240:
                raise TimeoutError(
                    f"Quá thời gian chờ tác vụ Muse cho {prefix} ({done_cnt}/{total} xong, đang chạy 0 — Xưởng Phim Muse không tự chạy hàng chờ)."
                )
        if time.time() - start_ts > 5400:
            raise TimeoutError(f"Quá thời gian chờ tác vụ Muse cho {prefix} ({done_cnt}/{total} xong).")
        time.sleep(8)


def find_speech_window(mp4_path: str) -> tuple[int, float, float, float]:
    cmd = [FFMPEG, "-v", "error", "-i", mp4_path, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    if not raw or len(raw) < 1600:
        return 0, 0.15, 2.4, 5.2
    samples = struct.unpack(f"<{len(raw)//2}h", raw)
    win = 800
    rms = [math.sqrt(sum(x * x for x in samples[i : i + win]) / float(win)) for i in range(0, len(samples) - win, win)]
    if not rms:
        return 0, 0.15, 2.4, 5.2
    sorted_r = sorted(rms)
    nf = sorted_r[int(len(sorted_r) * 0.20)]
    pk = sorted_r[int(len(sorted_r) * 0.92)]
    mx = int(max(rms))

    th = max(nf * 2.8, pk * 0.34, 1600.0)
    active = [i for i, r in enumerate(rms) if r >= th]
    if not active:
        th = max(nf * 2.0, pk * 0.25, 950.0)
        active = [i for i, r in enumerate(rms) if r >= th]
    if not active:
        return mx, 0.15, 2.4, min(6.0, len(rms) * 0.05)

    valid = [i for i in active if (i + 1 in active or i - 1 in active)] or active
    i_start = valid[0]
    max_span = int(7.2 / 0.05)
    capped = [i for i in valid if i <= i_start + max_span]
    i_end = capped[-1] if capped else valid[-1]

    span = max(8, i_end - i_start)
    s_low = i_start + int(span * 0.34)
    s_high = i_start + int(span * 0.66)
    min_idx = (s_low + s_high) // 2
    min_val = 1e9
    for idx in range(s_low, max(s_low + 1, s_high)):
        v = sum(rms[max(0, idx - 1) : min(len(rms), idx + 2)]) / 3.0
        if v < min_val:
            min_val = v
            min_idx = idx

    t_s = round(max(0.0, i_start * 0.05 - 0.10), 3)
    t_c = round(min_idx * 0.05, 3)
    t_e = round(min(9.90, (i_end + 1) * 0.05 + 0.16), 3)
    if t_e - t_s < 1.8:
        t_e = round(min(9.90, t_s + 3.8), 3)
    return mx, t_s, t_c, t_e


def format_srt_ts(seconds: float) -> str:
    seconds = max(0.0, seconds)
    ms = int(round((seconds - int(seconds)) * 1000))
    s = int(seconds)
    if ms >= 1000:
        s += 1
        ms -= 1000
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d},{ms:03d}"


def set_producer_seat_mode(producer_name: str, mode: str = "working"):
    seat_map = {
        "hạnh": "s-sx-hanh",
        "hạnh biên kịch việt": "s-sx-hanh",
        "hanh": "s-sx-hanh",
        "khôi": "s-sx-khoi",
        "khôi biên kịch mỹ": "s-sx-khoi",
        "khoi": "s-sx-khoi",
        "vũ": "s-sx-vu",
        "vũ đạo diễn": "s-sx-vu",
        "vu": "s-sx-vu",
        "nhi": "s-sx-nhi",
        "nhi mỹ thuật": "s-sx-nhi",
        "tuân": "s-sx-tuan",
        "tuân quay ai": "s-sx-tuan",
        "tuan": "s-sx-tuan",
        "chi": "s-sx-chi",
        "chi hậu kỳ": "s-sx-chi",
    }
    pid = seat_map.get((producer_name or "").strip().lower())
    if not pid:
        return
    try:
        post_office_json("/api/staff", {"action": "mode", "room": 2, "personId": pid, "mode": mode})
    except Exception:
        pass


def build_fallback_plan_from_record(rec: dict) -> dict:
    dur_code = rec.get("filmDuration") or "full_20"
    target_cnt = 20 if dur_code == "full_20" else (10 if dur_code == "medium_10" else 6)
    market = rec.get("market") or "Việt Nam"
    producer = (rec.get("producer") or "Hành").strip()
    page_name = (rec.get("page") or "").strip().lower()
    is_us = market.strip().lower() in ("nước ngoài", "nuoc ngoai", "us", "global") or page_name.startswith("us-")
    title = (rec.get("title") or ("Family Loyalty Test" if is_us else "Chuyện gia đình")).strip()
    clean_topic = title.split("|")[-1].strip() if "|" in title else title

    raw_script = (rec.get("script") or "").strip()
    parsed_lines = []
    if raw_script:
        for ln in raw_script.splitlines():
            ln = ln.strip()
            m = re.match(r"^(?:(?:Cảnh|Scene)\s*\d+[\.\:\-]?\s*)?([^:]{2,28}):\s*(.+)$", ln, flags=re.IGNORECASE)
            if m:
                parsed_lines.append((m.group(1).strip(), m.group(2).strip().strip('"')))

    if is_us:
        default_chars = [
            {
                "key": "Victoria",
                "account_id": 1,
                "visual_en": "54-year-old wealthy American socialite matriarch in a burgundy tailored tweed blazer and pearl necklace, sharp aristocratic cheekbones, sleek blonde chignon",
                "voice_en": "locked consistent authoritative mature American English female alto voice, 178Hz, crisp sharp General American accent",
            },
            {
                "key": "Liam",
                "account_id": 2,
                "visual_en": "32-year-old composed handsome American man in a charcoal tailored suit jacket over a crisp white shirt, steady piercing blue eyes",
                "voice_en": "locked consistent resolute young American English male baritone-tenor voice, 132Hz, clear confident General American accent",
            },
            {
                "key": "Arthur",
                "account_id": 10,
                "visual_en": "62-year-old dignified American master craftsman father with silver-streaked hair in a neat greychambray button-down shirt, calm wise eyes",
                "voice_en": "locked consistent warm dignified older American English male baritone voice, 108Hz, calm grounded General American accent",
            },
        ]
        location_en = (
            "Bright high-key luxury contemporary American estate dining room with warm cream paneled walls, "
            "crystal sconces, polished marble table edge in lower foreground, f/2.0 commercial ReelShort drama lighting"
        )
        hook_prop = "Immediately at 0.1s at the foreground marble table edge, the speaker pushes a handcrafted wooden keepsake box sharply across the table while confronting the listener."
        default_caption = f"{clean_topic} — Never judge someone's worth by the clothes they wear. Did Arthur make the right call walking out?"
        if not parsed_lines:
            base_beats = [
                ("Victoria", f"Bringing this cheap handmade box to our family dinner about {clean_topic}, are you trying to embarrass us in front of everyone?"),
                ("Arthur", "I spent three sleepless weeks carving every detail by hand, so please do not insult honest work just because it looks simple!"),
                ("Liam", "Watch your tone Victoria, my father personally supplied the rare timber keeping your flagship contract alive right now!"),
                ("Victoria", "Stop bluffing Liam, Sterling Corp can sign this ten-million-dollar deal before noon without a single piece from his tiny workshop!"),
                ("Arthur", "If our craftsmanship means nothing under this roof, I am revoking your license to use my patented joinery effective immediately!"),
                ("Liam", "Wait until your board realizes who actually holds the master patent—what happens when pride costs you everything?"),
                ("Victoria", "Hold on Liam, why did the lead investor just freeze the wire transfer demanding Arthur Carter's personal signature?"),
                ("Arthur", "That signature belongs to the founder you just humiliated at your own table, and my answer is final!"),
                ("Liam", "For three years I stayed quiet for family peace, but nobody disrespects my father and keeps my loyalty!"),
                ("Arthur", "Let us head home son, dignity is worth more than any seat at a table that only respects money!"),
            ]
            while len(base_beats) < target_cnt:
                base_beats.extend(base_beats[: max(1, target_cnt - len(base_beats))])
            parsed_lines = base_beats[:target_cnt]
    elif producer.lower() in ("tuân", "tuan") or ("gia-dinh" in page_name or "gia đình" in page_name):
        default_chars = [
            {
                "key": "Bà Khuê",
                "account_id": 1,
                "visual_en": "55-year-old stern Vietnamese mother-in-law in an emerald silk blouse with jade bracelet, neat updo hair, critical sharp gaze",
                "voice_en": "locked consistent stern mature Vietnamese female alto voice, 182Hz, sharp clear diction, native Northern Vietnamese Hanoi accent (chuẩn giọng Bắc Hà Nội 100%)",
            },
            {
                "key": "Ngọc Mai",
                "account_id": 2,
                "visual_en": "28-year-old resilient Vietnamese daughter-in-law in a modest cream linen collared blouse, hair tied neatly, sincere expressive eyes",
                "voice_en": "locked consistent clear warm young Vietnamese female soprano voice, 210Hz, emotional earnest diction, native Northern Vietnamese Hanoi accent (chuẩn giọng Bắc Hà Nội 100%)",
            },
            {
                "key": "Ông Bình",
                "account_id": 10,
                "visual_en": "60-year-old upright Vietnamese master artisan father in a neat olive cotton button-up shirt, silver-templed hair, calm compassionate eyes",
                "voice_en": "locked consistent deep calm elderly Vietnamese male baritone voice, 112Hz, warm authoritative diction, native Northern Vietnamese Hanoi accent (chuẩn giọng Bắc Hà Nội 100%)",
            },
        ]
        location_en = (
            "Bright high-key modern Vietnamese family living and dining room with warm cream walls, natural wood cabinets, "
            "polished wooden dining table edge in lower foreground, f/2.0 commercial short-drama softbox daylight"
        )
        hook_prop = "Immediately at 0.1s at the foreground wooden table edge, the speaker slides a traditional wrapped family gift box aside with a dismissive hand gesture while confronting the listener."
        default_caption = f"{clean_topic} — Trong một gia đình, sự tôn trọng đôi khi còn quý giá hơn vạn lời nói ngọt ngào. Theo bạn cách hành xử của Ông Bình và Ngọc Mai có đáng suy ngẫm không?"
        if not parsed_lines:
            base_beats = [
                ("Bà Khuê", f"Cả nhà đang bàn chuyện {clean_topic}, con mang cái hộp đồ thủ công cũ kỹ này đặt lên bàn làm gì cho chật chỗ?"),
                ("Ngọc Mai", "Thưa mẹ, đây là kỷ vật bố con cặm cụi phục chế suốt cả tháng trời để mừng ngày vui của gia đình mình đấy ạ!"),
                ("Ông Bình", "Món đồ tuy giản dị nhưng giữ nguyên kỹ thuật ghép mộng cổ truyền, tôi mang sang vì trân quý tình thông gia hai bên!"),
                ("Bà Khuê", "Thời buổi này người ta nhìn vào giá trị tiền mặt chứ mấy món đồ gỗ quê mùa ấy bán nổi vài đồng mà khoe mãi!"),
                ("Ngọc Mai", "Mẹ đừng nói vậy làm bố con buồn, chính vị khách quý mẹ đang mong gặp chiều nay lại đang tìm mua đúng mẫu chế tác này!"),
                ("Ông Bình", "Nếu bà đã chê món quà tấm lòng của gia đình tôi thấp kém, tôi xin phép cất lại mang về chứ không dám làm phiền nữa!"),
                ("Bà Khuê", "Khoan đã Ông Bình, sao đoàn thẩm định bảo tồn vừa gọi hỏi bức chạm gỗ độc bản có dấu triện của nghệ nhân Bình ở đâu?"),
                ("Ông Bình", "Dấu triện đó nằm ngay dưới đáy chiếc hộp bà vừa gạt ra mép bàn, nhưng chữ duyên hôm nay có lẽ không còn trọn vẹn!"),
                ("Ngọc Mai", "Con luôn hết lòng hiếu thảo với nhà chồng, nhưng con cũng mong bố đẻ của mình nhận được sự tôn trọng tối thiểu ạ!"),
                ("Ông Bình", "Mình về thôi con gái, giữ được cốt cách ngay thẳng thì đi đâu lòng mình cũng thanh thản nhẹ nhàng!"),
            ]
            while len(base_beats) < target_cnt:
                base_beats.extend(base_beats[: max(1, target_cnt - len(base_beats))])
            parsed_lines = base_beats[:target_cnt]
    else:
        default_chars = [
            {
                "key": "Bà Tuyền",
                "account_id": 1,
                "visual_en": "56-year-old wealthy Vietnamese matriarch in a burgundy tailored silk áo dài and pearl necklace, sharp aristocratic facial structure, high chignon hair",
                "voice_en": "locked consistent authoritative mature Vietnamese female contralto voice, 180Hz, crisp stern diction, native Northern Vietnamese Hanoi accent (Giọng nữ trưởng bối sắc lạnh, chuẩn giọng Bắc Hà Nội 100%)",
            },
            {
                "key": "Minh Khang",
                "account_id": 2,
                "visual_en": "33-year-old upright handsome Vietnamese man in a charcoal-navy tailored blazer over crisp white collared shirt, calm dignified expression",
                "voice_en": "locked consistent resolute young Vietnamese male tenor voice, 136Hz, clear confident dramatic timbre, native Northern Vietnamese Hanoi accent (Giọng nam trẻ đĩnh đạc, chuẩn giọng Bắc Hà Nội 100%)",
            },
            {
                "key": "Ông Hòa",
                "account_id": 10,
                "visual_en": "62-year-old dignified Vietnamese father with silver-streaked hair in a neat plain grey short-sleeve cotton button-down shirt, calm wise eyes",
                "voice_en": "locked consistent deep dignified elderly Vietnamese male baritone voice, 110Hz, calm paternal authority, native Northern Vietnamese Hanoi accent (Giọng người cha trầm ấm uy nghiêm, chuẩn giọng Bắc Hà Nội 100%)",
            },
        ]
        location_en = (
            "Bright high-key luxury contemporary Vietnamese banquet living room with warm cream wainscoting walls, "
            "soft crystal wall sconces, polished marble table edge in lower foreground, f/2.0 commercial ReelShort drama softbox lighting"
        )
        hook_prop = "Immediately at 0.1s at the foreground table edge, the speaker sweeps a hand firmly past a rustic woven gift basket on the table edge while confronting the listener."
        default_caption = f"{clean_topic} — Đừng bao giờ đánh giá thấp giá trị của người thân chỉ qua vẻ bề ngoài. Theo bạn cách xử lý ở cuối phim đã đủ thấm thía chưa?"
        if not parsed_lines:
            base_beats = [
                ("Bà Tuyền", f"Mang thứ quà quê sơ sài này tới buổi tiệc chủ đề {clean_topic}, ông bà định làm mất mặt gia đình tôi trước khách quý sao?"),
                ("Ông Hòa", "Món quà quê tuy mộc mạc nhưng là công sức cả mùa vụ tôi tự tay chuẩn bị, xin bà đừng vội nhìn bề ngoài mà buông lời cay nghiệt!"),
                ("Minh Khang", "Mẹ vợ nói quá lời rồi, chính đôi tay cha con đã thức trắng giữ từng tấc nguyên liệu quý cho dự án lớn hôm nay đấy!"),
                ("Bà Tuyền", "Cậu đừng đem chuyện dự án ra dọa tôi, bản hợp đồng lớn này nhà họ Đặng tự dưng cũng thừa sức ký kết không cần ai giúp!"),
                ("Ông Hòa", "Nếu nhà bà đã tự tin không cần nguồn nguyên liệu gốc của xưởng tôi, vậy tôi xin thu hồi toàn bộ lô hàng đặc tuyển ngay lúc này!"),
                ("Minh Khang", "Khi người nắm giữ chìa khóa thật sự quay lưng bước đi vì bị coi thường, theo bạn cái giá cho sự ngạo mạn này sẽ đắt đến mức nào?"),
                ("Bà Tuyền", "Khoan đã Minh Khang, tại sao bên đối tác thẩm định vừa gọi báo tạm dừng ký kết chỉ vì thiếu chữ ký xác nhận của Ông Hòa?"),
                ("Ông Hòa", "Chữ ký đó thuộc về người sáng lập xưởng chế tác gốc mà bà vừa đuổi ra cửa, giờ có hối hận e rằng cũng đã muộn rồi!"),
                ("Minh Khang", "Ba năm qua tôi nhẫn nhịn vì giữ hòa khí gia đình, nhưng ai chạm tới lòng tự trọng của cha mẹ tôi thì tôi tuyệt đối không nhượng bộ!"),
                ("Ông Hòa", "Đi về thôi con trai, sống ngay thẳng trọng tình nghĩa thì ở đâu mình cũng ngẩng cao đầu, người xem nói thử xem tôi làm vậy đúng không?"),
            ]
            while len(base_beats) < target_cnt:
                base_beats.extend(base_beats[: max(1, target_cnt - len(base_beats))])
            parsed_lines = base_beats[:target_cnt]

    char_map = {c["key"]: c for c in default_chars}
    acc_cycle = [1, 2, 3, 10, 11]
    for idx, (spk, _) in enumerate(parsed_lines):
        if spk not in char_map:
            char_map[spk] = {
                "key": spk,
                "account_id": acc_cycle[idx % len(acc_cycle)],
                "visual_en": (
                    f"35-year-old expressive American drama character ({spk}) in smart contemporary attire, realistic facial features"
                    if is_us
                    else f"35-year-old expressive Vietnamese drama character ({spk}) in smart contemporary attire, realistic facial features"
                ),
                "voice_en": (
                    "locked consistent clear expressive General American English drama voice"
                    if is_us
                    else "locked consistent clear expressive Vietnamese drama voice, native Northern Vietnamese Hanoi accent (phát âm chuẩn tiếng Việt miền Bắc 100%)"
                ),
            }

    char_keys = list(char_map.keys())
    scenes = []
    for i, (spk, line) in enumerate(parsed_lines, start=1):
        listener = next((k for k in char_keys if k != spk), spk)
        shot = "punchin_60_to_85" if (i in (1, max(2, len(parsed_lines) // 2))) else ("closeup_85mm" if i % 3 == 0 else "waist_60mm")
        hook_clause = (
            hook_prop
            if i == 1
            else f"{spk} on the left turns 3/4 toward {listener} on the right at chest-level eye line and gestures naturally while speaking."
        )
        scenes.append(
            {
                "idx": i,
                "speaker": spk,
                "listener": listener,
                "dialogue": line,
                "shot_type": shot,
                "motion_en": f"{hook_clause} {listener} keeps their lips 100% sealed shut.",
            }
        )

    return {
        "title": clean_topic,
        "market": market,
        "location_en": location_en,
        "characters": list(char_map.values()),
        "scenes": scenes,
        "caption": default_caption,
    }


def build_keyframe_prompt(scene: dict, char_by_key: dict, location_en: str) -> str:
    spk = char_by_key[scene["speaker"]]
    lst = char_by_key.get(scene.get("listener") or scene["speaker"], spk)
    extra = scene.get("keyframe_prompt_en") or ""
    is_close = scene.get("shot_type") == "closeup_85mm"
    if spk["key"] == lst["key"] or is_close:
        lens_desc = "85mm f/1.8 Single Close-Up Shot"
        staging = (
            f"Single-person 3/4 frontal emotional portrait from chest up of {spk['visual_en']} (matching Reference Image #1), "
            f"filling 72% of vertical frame height, both eyes clearly visible locking horizontal gaze 30 degrees off-camera, "
            f"ONLY ONE person visible in frame (0% secondary faces or mouths). {extra}"
        )
    else:
        lens_desc = "60mm f/2.0 Waist-Up 3/4 Over-The-Shoulder (OTS) Medium Shot"
        staging = (
            f"3/4 Over-The-Shoulder conversation framing from waist up (0% floor visible, NEVER 90-degree side profile): "
            f"in sharp midground focus filling 72% of vertical height stands primary speaker {spk['visual_en']} (matching Reference Image #1) "
            f"in a 3/4 frontal angle showing both eyes clearly and locking direct horizontal eye contact toward foreground listener; "
            f"at the opposite lower foreground edge (14% frame width, soft f/2.0 bokeh) is ONLY the back-of-shoulder and back-of-head edge of "
            f"{lst['visual_en']} (matching Reference Image #2) with listener's face and mouth 100% hidden from camera. {extra}"
        )
    return (
        f"Photorealistic 9:16 vertical High-Key Commercial Short-Drama {lens_desc} (ReelShort / Douyin commercial drama visual style, luminous porcelain-peach skin lighting, zero dark shadows). "
        f"SETTING & LIGHTING: {location_en} (matching Reference background anchor, dry indoor atmosphere). "
        f"STAGING: {staging} "
        "Speaker mouth naturally closed at 0.0s ready to speak. STRICT ZERO-TEXT RULE: 0% text, 0% subtitles, 0% letters, 0% logos, 0% lapel pins or red badges."
    )


def build_video_prompt(scene: dict, char_by_key: dict) -> str:
    spk = char_by_key[scene["speaker"]]
    is_close = scene.get("shot_type") == "closeup_85mm"
    lens = "85mm f/1.8 High-Key Commercial Short-Drama Close-Up shot" if is_close else "60mm f/2.0 High-Key Commercial Short-Drama Waist-Up Medium shot"
    return (
        f"Photorealistic live-action 9:16 vertical High-Key Commercial Short-Drama video ({lens}, ReelShort / Douyin commercial drama style). "
        "ABSOLUTE ZERO TEXT & ZERO SUBTITLES LOCK: Do NOT render or overlay ANY subtitles, captions, letters, logos, or watermarks anywhere on the video frames (0% text). "
        "Animate the attached opening frame faithfully in ONE continuous locked camera shot with NO camera cut and ZERO face/outfit/background drift. "
        f"Natural dramatic acting: {scene.get('motion_en', '')} "
        f"MANDATORY AUDIBLE SPEECH & IMMEDIATE LIP-SYNC AT 0.08s: Starting immediately at 0.08s at 1.0x natural speaking pace, ONLY {spk['visual_en']} visibly opens their mouth and speaks aloud with exact lip-sync in a {spk['voice_en']}: \"{scene['dialogue']}\" "
        "Immediately after the final word, the speaker closes their mouth cleanly. "
        "STRICT SILENT-LISTENER LOCK: Every other person in the frame MUST keep their lips 100% FIRMLY SEALED SHUT from 0.0s to the end. "
        "Clear spoken dialogue voice and quiet room tone only; no background music."
    )


def run_same_thread_multitab_pipeline(rec_id: str, rec: dict, plan: dict, tool_dir: str, work_dir: str, bgm_path: str) -> None:
    import asyncio
    from core.cinematic_camera import build_post_camera_motion_vf
    from core.muse_same_thread_director import run_fleet_episode_shoot
    from core.voiceprint_gate import build_8band_formant_eq_filter, compute_voiceprint

    producer_name = rec.get("producer") or "Hành"
    kf_dir = os.path.join(work_dir, "keyframes")
    raw_dir = os.path.join(work_dir, "raw_clips")
    merged_dir = os.path.join(work_dir, "merged_clips")
    for d in (kf_dir, raw_dir, merged_dir):
        os.makedirs(d, exist_ok=True)

    characters = plan.get("characters") or []
    scenes = sorted(plan.get("scenes") or [], key=lambda x: int(x["idx"]))
    char_by_key = {c["key"]: c for c in characters}
    max_tabs = int(plan.get("max_tabs_per_account") or 3)
    muse_port = resolve_muse_port(tool_dir)

    kf_jobs = []
    by_char_video: dict[str, list[dict]] = {c["key"]: [] for c in characters}
    for sc in scenes:
        s_no = int(sc["idx"])
        spk = sc["speaker"]
        kf_out = os.path.join(kf_dir, f"Canh_{s_no:02d}_KF.png")
        ref_paths = [
            (r if os.path.isabs(r) else os.path.join(HQ_DIR, r))
            for r in (sc.get("ref_files") or [])
        ]
        kf_jobs.append(
            {
                "scene": s_no,
                "refs": ref_paths,
                "prompt": sc["kf_prompt"],
                "out_png": kf_out,
                "label": f"S{s_no:02d}-KF",
            }
        )
        by_char_video.setdefault(spk, []).append(
            {
                "scene": s_no,
                "keyframe": kf_out,
                "out_mp4": os.path.join(raw_dir, f"Canh_{s_no:02d}_Raw.mp4"),
                "prompt_first_turn": sc["video_prompt_first"],
                "prompt_continuation": sc["video_prompt_cont"],
            }
        )

    asyncio.run(
        run_fleet_episode_shoot(
            tool_dir=Path(tool_dir),
            ffmpeg_exe=FFMPEG,
            kf_jobs=kf_jobs,
            by_char_video_jobs=by_char_video,
            max_tabs_per_account=max_tabs,
            muse_port=muse_port,
            progress_cb=lambda sub, pct, msg: report_progress(rec_id, sub, pct, msg),
        )
    )

    report_progress(rec_id, 3, 88, "Chặng 3/3 · Đang dựng hậu kỳ 1080x1920 Native 1.0x + Cận cảnh 100mm + 6 Chuyển động máy...")
    wm = None
    try:
        from faster_whisper import WhisperModel
        wm = WhisperModel("base", device="cpu", compute_type="int8")
    except Exception:
        wm = None

    s02_vp_json = os.path.join(HQ_DIR, "data", "series_refs", "s02", "s02_voiceprints.json")
    anchor_specs: dict[str, dict | None] = {}
    if os.path.isfile(s02_vp_json):
        try:
            with open(s02_vp_json, "r", encoding="utf-8") as vf:
                anchor_specs = json.load(vf)
        except Exception:
            anchor_specs = {}

    trimmed_files = []
    srt_rows = []
    cur_ts = 0.0

    for sc in scenes:
        s_idx = int(sc["idx"])
        spk = sc["speaker"]
        dlg = sc["dialogue"]
        raw_mp4 = os.path.join(raw_dir, f"Canh_{s_idx:02d}_Raw.mp4")
        out_trim = os.path.join(merged_dir, f"Canh_{s_idx:02d}_Trim.mp4")
        if spk not in anchor_specs or not anchor_specs[spk]:
            anchor_specs[spk] = compute_voiceprint(FFMPEG, raw_mp4)

        hold = 1.45 if s_idx == len(scenes) else 0.18
        words = []
        if wm is not None:
            try:
                segs, _ = wm.transcribe(raw_mp4, language="vi", word_timestamps=True, vad_filter=False)
                words = [w for sg in segs for w in (sg.words or []) if w.word and w.word.strip()]
            except Exception:
                words = []

        _, fb_s, fb_c, fb_e = find_speech_window(raw_mp4)
        if words:
            t_s = max(0.0, min(words[0].start - 0.12, 0.35)) if s_idx == 1 else max(0.0, words[0].start - 0.10)
            t_e = min(9.95, words[-1].end + hold)
        else:
            t_s = 0.15 if s_idx == 1 else max(0.0, fb_s - 0.08)
            t_e = min(9.95, fb_e + hold)
        if t_e <= t_s + 1.4:
            t_s, t_e = 0.30, 6.10
        span = round(t_e - t_s, 3)

        cur_prof = compute_voiceprint(FFMPEG, raw_mp4)
        eq_f = build_8band_formant_eq_filter(cur_prof, anchor_specs.get(spk))
        af_chain = f"highpass=f=80,{eq_f},dynaudnorm=f=150:g=9" if eq_f else "highpass=f=80,dynaudnorm=f=150:g=9"
        cam_mv = sc.get("camera_move") or "SLOW_PUSH_IN"
        cu_box = sc.get("emotional_cu_box")

        if cu_box and len(cu_box) == 3:
            c1_mv = sc.get("clause1_move") or "SUBTLE_TRUCK_LEFT"
            x0_n, y0_n, sz_n = float(cu_box[0]), float(cu_box[1]), float(cu_box[2])
            c1_wc = len(dlg.split(",", 1)[0].split())
            if len(words) >= c1_wc + 2:
                rel_comma = round(max(0.9, min(span - 0.9, 0.5 * (words[c1_wc - 1].end + words[c1_wc].start) - t_s)), 3)
            else:
                rel_comma = round(max(0.9, min(span - 0.9, (fb_c - t_s) if fb_c > t_s + 0.8 else span * 0.48)), 3)
            c2_dur = max(0.8, round(span - rel_comma, 3))
            vf_c1 = build_post_camera_motion_vf(c1_mv, rel_comma, "9:16")
            vf_c2 = f"crop=w=iw*{sz_n:.4f}:h=ih*{sz_n:.4f}:x=iw*{x0_n:.4f}:y=ih*{y0_n:.4f}:exact=1,scale=1080:1920:flags=lanczos,{build_post_camera_motion_vf('SLOW_PUSH_IN', c2_dur, '9:16')},cas=0.30"
            fade_tail = f",fade=t=out:st={max(0.3, span - 0.80):.3f}:d=0.80" if s_idx == len(scenes) else ""
            fc = (
                f"[0:v]trim=start={t_s:.3f}:end={t_e:.3f},setpts=PTS-STARTPTS,fps=30,split=2[v1][v2];"
                f"[v1]trim=start=0:end={rel_comma:.3f},setpts=PTS-STARTPTS,{vf_c1}[vc1];"
                f"[v2]trim=start={rel_comma:.3f}:end={span:.3f},setpts=PTS-STARTPTS,{vf_c2}[vc2];"
                f"[vc1][vc2]concat=n=2:v=1:a=0{fade_tail},format=yuv420p[vout];"
                f"[0:a]atrim=start={t_s:.3f}:end={t_e:.3f},asetpts=PTS-STARTPTS,{af_chain},aformat=channel_layouts=stereo[aout]"
            )
            subprocess.run(
                [FFMPEG, "-y", "-v", "error", "-i", raw_mp4, "-filter_complex", fc, "-map", "[vout]", "-map", "[aout]",
                 "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", out_trim],
                check=True,
            )
        else:
            fade1 = f",fade=t=out:st={max(0.2, span - 0.20):.3f}:d=0.20" if s_idx == 1 else ""
            vf = f"fps=30,{build_post_camera_motion_vf(cam_mv, span, '9:16')}{fade1},format=yuv420p"
            subprocess.run(
                [FFMPEG, "-y", "-v", "error", "-ss", f"{t_s:.3f}", "-to", f"{t_e:.3f}", "-i", raw_mp4, "-vf", vf, "-af", af_chain,
                 "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", out_trim],
                check=True,
            )

        trimmed_files.append(out_trim)
        srt_rows.append((s_idx, format_srt_ts(cur_ts + 0.05), format_srt_ts(cur_ts + max(0.5, span - (1.25 if s_idx == len(scenes) else 0.12))), dlg))
        cur_ts += span

    concat_txt = os.path.join(merged_dir, "concat_clean.txt")
    with open(concat_txt, "w", encoding="utf-8") as cf:
        for p in trimmed_files:
            cf.write(f"file '{Path(p).resolve().as_posix()}'\n")
    nobgm_mp4 = os.path.join(merged_dir, "nobgm_clean.mp4")
    subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", nobgm_mp4], check=True)

    page_slug = resolve_page_slug(rec.get("page") or "vn-rap-phim-hao-mon", rec.get("market") or "Việt Nam")
    cho_duyet_dir, _ = ensure_page_folders(page_slug)
    date_prefix = datetime.now().strftime("%Y-%m-%d")
    topic_slug = slugify_vi((rec.get("title") or "tap-phim").split("|")[-1])[:42]
    item_folder_name = f"{date_prefix}_{rec_id}_{topic_slug}"
    item_out_dir = os.path.join(cho_duyet_dir, item_folder_name)
    os.makedirs(item_out_dir, exist_ok=True)

    final_video_path = os.path.join(item_out_dir, "video-chinh.mp4")
    if os.path.exists(bgm_path):
        subprocess.run(
            [
                FFMPEG, "-y", "-v", "error", "-i", nobgm_mp4, "-stream_loop", "-1", "-i", bgm_path,
                "-filter_complex",
                f"[0:a]asplit=2[v][sc];"
                f"[1:a]atrim=0:{cur_ts:.3f},volume=0.13,afade=t=in:d=1.2,afade=t=out:st={max(0.5, cur_ts-1.5):.3f}:d=1.5[b];"
                f"[b][sc]sidechaincompress=threshold=0.03:ratio=5:attack=35:release=320[bd];"
                f"[v][bd]amix=inputs=2:duration=first:dropout_transition=0,loudnorm=I=-14:TP=-1.5:LRA=9[aout]",
                "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                final_video_path,
            ],
            check=True,
        )
    else:
        shutil.copy2(nobgm_mp4, final_video_path)

    first_kf = os.path.join(kf_dir, "Canh_01_KF.png")
    final_thumb_path = os.path.join(item_out_dir, "anh-bia.png")
    if os.path.isfile(first_kf):
        Image.open(first_kf).convert("RGB").save(final_thumb_path, "PNG")

    final_srt_path = os.path.join(item_out_dir, "phu-de.srt")
    with open(final_srt_path, "w", encoding="utf-8") as f_srt:
        for s_no, st_ts, et_ts, txt in srt_rows:
            f_srt.write(f"{s_no}\n{st_ts} --> {et_ts}\n{txt}\n\n")

    caption_text = (plan.get("caption") or rec.get("caption") or f"{rec.get('title')} — Cái kết xứng đáng!").strip()
    with open(os.path.join(item_out_dir, "caption.txt"), "w", encoding="utf-8") as f_cap:
        f_cap.write(caption_text + "\n")

    shutil.rmtree(work_dir, ignore_errors=True)
    media_base = f"/media/pages/{page_slug}/cho-duyet/{item_folder_name}"
    script_summary = "\n".join(f"Cảnh {int(s['idx']):02d} ({s['speaker']}): {s['dialogue']}" for s in scenes)
    post_office_json(
        "/api/film-complete",
        {
            "id": rec_id,
            "pageSlug": page_slug,
            "itemFolder": item_folder_name,
            "draft": f"{media_base}/video-chinh.mp4",
            "subs": f"{media_base}/phu-de.srt",
            "thumb": f"{media_base}/anh-bia.png",
            "muse": f"same-thread-multitab ({max_tabs} tabs/acc)",
            "script": script_summary,
            "caption": caption_text,
            "rights": f"Sản xuất tự động Đa Luồng Giữ Giọng Cùng Đoạn Chat ({len(scenes)} cảnh · {cur_ts:.1f}s)",
            "durationSec": round(cur_ts, 1),
        },
    )
    set_producer_seat_mode(producer_name, "auto")
    print(f"[DONE SAME-THREAD MULTITAB] {rec_id} -> {final_video_path} ({cur_ts:.1f}s)", flush=True)


def run_pipeline(rec_id: str, allow_fallback: bool = False):
    state = get_office_state()
    records = state.get("records") or []
    rec = next((r for r in records if r.get("id") == rec_id), None)
    if not rec:
        raise ValueError(f"Không tìm thấy hồ sơ {rec_id} trong Văn phòng ảo.")

    plan = rec.get("filmPlan")
    if isinstance(plan, str) and plan.strip():
        try:
            plan = json.loads(plan)
        except Exception:
            plan = None

    if not plan:
        has_manual_lines = bool(rec.get("script") and ":" in str(rec.get("script")))
        if not has_manual_lines and not allow_fallback:
            report_progress(
                rec_id,
                0,
                5,
                "🤖 Đang chờ Antigravity AI viết kịch bản phân cảnh tự động từ Key đã duyệt...",
                status="waiting_ai_script",
            )
            return
        plan = build_fallback_plan_from_record(rec)

    producer_name = rec.get("producer") or "Hành"
    set_producer_seat_mode(producer_name, "working")

    tool_dir = resolve_muse_tool_dir()
    db_path = os.path.join(tool_dir, "data", "muse_studio.db")
    refs_dir = os.path.join(tool_dir, "data", "refs")
    bgm_path = os.path.join(tool_dir, "data", "scene-postproduction", "music", "bgm_kVQbz5MG2Ms.mp3")
    os.makedirs(refs_dir, exist_ok=True)

    safe_tag = re.sub(r"[^A-Za-z0-9]", "", rec_id)[-8:].upper() or "JOB01"
    work_dir = os.path.join(tool_dir, "data", "auto_office_temp", f"{datetime.now().strftime('%Y%m%d')}_{rec_id}")
    kf_dir = os.path.join(work_dir, "keyframes")
    raw_dir = os.path.join(work_dir, "raw_clips")
    merged_dir = os.path.join(work_dir, "merged_clips")
    for d in (work_dir, kf_dir, raw_dir, merged_dir):
        os.makedirs(d, exist_ok=True)

    if isinstance(plan, dict) and plan.get("engine") == "same_thread_multitab":
        return run_same_thread_multitab_pipeline(rec_id, rec, plan, tool_dir, work_dir, bgm_path)

    report_progress(rec_id, 0, 8, "Đang quét các tài khoản Muse đang hoạt động tốt trên Máy Chủ...")
    active_names = configure_workers(tool_dir, db_path)
    report_progress(
        rec_id,
        0,
        10,
        f"Đã xác định {len(active_names)} tài khoản Muse sẵn sàng ({', '.join(active_names)}) — bắt đầu chia đều phân cảnh...",
    )

    characters = plan.get("characters") or []
    scenes = plan.get("scenes") or []
    if not characters or not scenes:
        plan = build_fallback_plan_from_record(rec)
        characters = plan["characters"]
        scenes = plan["scenes"]

    for idx, ch in enumerate(characters):
        if ch.get("account_id") not in WORKER_ACCOUNTS:
            ch["account_id"] = WORKER_ACCOUNTS[idx % len(WORKER_ACCOUNTS)]
    char_by_key = {c["key"]: c for c in characters}
    default_char = characters[0]
    location_en = plan.get("location_en") or "Bright high-key luxury Vietnamese living room interior, soft commercial drama lighting"

    # Step 1A: Generate Location + Character DNA Reference Images
    anchor_prefix = f"VP-{safe_tag}-REF-"
    conn = sqlite3.connect(db_path, timeout=30)
    cur = conn.cursor()
    cur.execute("DELETE FROM tasks WHERE name LIKE ?", (f"VP-{safe_tag}-%",))
    now = time.time()

    loc_task_name = f"{anchor_prefix}LOC"
    loc_prompt = (
        f"Photorealistic 9:16 vertical architectural interior background plate, empty room with NO people: {location_en}. "
        "Chest-level 0-degree horizontal camera angle, clean soft bokeh depth, 0% text, 0% watermarks."
    )
    cur.execute(
        """
        INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, attempts, created_at, updated_at)
        VALUES (1, 1, ?, 'image', ?, '9:16', 1, '[]', 'queued', 0, 'Tạo bối cảnh chuẩn khóa không gian...', ?, 0, ?, ?)
        """,
        (loc_task_name, loc_prompt, WORKER_ACCOUNTS[0], now, now),
    )

    for c_i, ch in enumerate(characters, start=2):
        c_task = f"{anchor_prefix}CHAR-{c_i:02d}"
        c_prompt = (
            f"Photorealistic 9:16 vertical studio character reference portrait from waist up on clean neutral cream soft-lit studio backdrop: "
            f"{ch['visual_en']}. Looking 3/4 toward camera, natural closed mouth, crisp facial identity, 0% text, 0% watermarks."
        )
        cur.execute(
            """
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, attempts, created_at, updated_at)
            VALUES (1, ?, ?, 'image', ?, '9:16', 1, '[]', 'queued', 0, ?, ?, 0, ?, ?)
            """,
            (c_i, c_task, c_prompt, f"Tạo DNA nhân vật {ch['key']}...", ch["account_id"], now, now),
        )
    conn.commit()
    conn.close()

    ref_rows = wait_for_muse_tasks(tool_dir, db_path, anchor_prefix, rec_id, 0, 12, 16, "Bước 1/4 · Tạo bối cảnh & DNA nhân vật")
    loc_ref_fn = f"vp_{safe_tag.lower()}_loc.png"
    char_ref_fns = {}

    for _, tname, _, out_json in ref_rows:
        outs = json.loads(out_json or "[]")
        if not outs or not os.path.exists(outs[0].get("path", "")):
            continue
        src_img = outs[0]["path"]
        if tname.endswith("-LOC"):
            shutil.copy2(src_img, os.path.join(refs_dir, loc_ref_fn))
        elif "-CHAR-" in tname:
            c_idx = int(tname.split("-CHAR-")[1]) - 2
            if 0 <= c_idx < len(characters):
                ck = characters[c_idx]["key"]
                fn = f"vp_{safe_tag.lower()}_char_{c_idx:02d}.png"
                shutil.copy2(src_img, os.path.join(refs_dir, fn))
                char_ref_fns[ck] = fn

    # Step 1B: Generate Scene Keyframes
    kf_prefix = f"VP-{safe_tag}-KF-"
    conn = sqlite3.connect(db_path, timeout=30)
    cur = conn.cursor()
    now = time.time()
    for sc in scenes:
        s_idx = int(sc["idx"])
        spk_key = sc.get("speaker") if sc.get("speaker") in char_by_key else default_char["key"]
        lst_key = sc.get("listener") if sc.get("listener") in char_by_key else spk_key
        sc["speaker"] = spk_key
        sc["listener"] = lst_key

        refs_list = []
        if spk_key in char_ref_fns:
            refs_list.append({"file": char_ref_fns[spk_key], "name": f"Reference Image #1 — {spk_key}"})
        if lst_key != spk_key and lst_key in char_ref_fns:
            refs_list.append({"file": char_ref_fns[lst_key], "name": f"Reference Image #2 — {lst_key}"})
        if os.path.exists(os.path.join(refs_dir, loc_ref_fn)):
            refs_list.append({"file": loc_ref_fn, "name": "Reference background anchor"})

        kf_prompt = build_keyframe_prompt(sc, char_by_key, location_en)
        acc_id = WORKER_ACCOUNTS[(s_idx - 1) % len(WORKER_ACCOUNTS)]
        cur.execute(
            """
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, attempts, created_at, updated_at)
            VALUES (1, ?, ?, 'image', ?, '9:16', 1, ?, 'queued', 0, ?, ?, 0, ?, ?)
            """,
            (s_idx, f"{kf_prefix}S{s_idx:02d}", kf_prompt, json.dumps(refs_list, ensure_ascii=False), f"Tạo Keyframe Cảnh {s_idx:02d}...", acc_id, now, now),
        )
    conn.commit()
    conn.close()

    kf_rows = wait_for_muse_tasks(tool_dir, db_path, kf_prefix, rec_id, 1, 28, 22, "Bước 2/4 · Tạo Keyframe các phân cảnh")
    scene_kf_ref = {}
    first_kf_local = None
    for _, tname, _, out_json in kf_rows:
        outs = json.loads(out_json or "[]")
        if outs and os.path.exists(outs[0].get("path", "")):
            s_idx = int(tname.split("-S")[1])
            local_kf = os.path.join(kf_dir, f"Canh_{s_idx:02d}.png")
            shutil.copy2(outs[0]["path"], local_kf)
            ref_fn = f"vp_{safe_tag.lower()}_kf_s{s_idx:02d}.png"
            shutil.copy2(local_kf, os.path.join(refs_dir, ref_fn))
            scene_kf_ref[s_idx] = ref_fn
            if first_kf_local is None or s_idx == 1:
                first_kf_local = local_kf

    # Step 2: Render Single-Take Lip-Sync Videos across 5 Muse Accounts
    vid_prefix = f"VP-{safe_tag}-VID-"
    conn = sqlite3.connect(db_path, timeout=30)
    cur = conn.cursor()
    acc_threads = {}
    for aid in WORKER_ACCOUNTS:
        row = cur.execute(
            "SELECT thread_url FROM tasks WHERE account_id=? AND thread_url IS NOT NULL AND thread_url != '' ORDER BY id DESC LIMIT 1",
            (aid,),
        ).fetchone()
        acc_threads[aid] = row[0] if row else None

    now = time.time()
    for sc in scenes:
        s_idx = int(sc["idx"])
        spk = char_by_key[sc["speaker"]]
        pref_acc = spk["account_id"]
        v_prompt = build_video_prompt(sc, char_by_key)
        r_list = [{"file": scene_kf_ref[s_idx], "name": f"Opening Frame Scene {s_idx:02d}"}] if s_idx in scene_kf_ref else []
        cur.execute(
            """
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, thread_url, attempts, created_at, updated_at)
            VALUES (1, ?, ?, 'video', ?, '9:16', 1, ?, 'queued', 0, ?, ?, ?, 0, ?, ?)
            """,
            (
                s_idx,
                f"{vid_prefix}S{s_idx:02d}",
                v_prompt,
                json.dumps(r_list, ensure_ascii=False),
                f"Quay Video Cảnh {s_idx:02d} ({sc['speaker']})...",
                pref_acc,
                acc_threads.get(pref_acc),
                now,
                now,
            ),
        )
    conn.commit()
    conn.close()

    vid_rows = wait_for_muse_tasks(tool_dir, db_path, vid_prefix, rec_id, 1, 50, 32, "Bước 2/4 · Quay Video AI trên 5 nick Muse")

    # Audio RMS Quality Gate (1 retry pass for any silent clip)
    silent_scenes = []
    for tid, tname, _, out_json in vid_rows:
        outs = json.loads(out_json or "[]")
        s_idx = int(tname.split("-S")[1])
        if not outs or not os.path.exists(outs[0].get("path", "")):
            silent_scenes.append((tid, s_idx))
            continue
        mx_rms, _, _, _ = find_speech_window(outs[0]["path"])
        if mx_rms < 2400:
            silent_scenes.append((tid, s_idx))

    if silent_scenes:
        report_progress(rec_id, 1, 83, f"Phát hiện {len(silent_scenes)} cảnh tiếng nhỏ, đang tự động quay bù...")
        scene_by_idx = {int(s["idx"]): s for s in scenes}
        conn = sqlite3.connect(db_path, timeout=30)
        cur = conn.cursor()
        now = time.time()
        for tid, s_idx in silent_scenes:
            cur.execute("DELETE FROM tasks WHERE id=?", (tid,))
            sc = scene_by_idx[s_idx]
            v_prompt = build_video_prompt(sc, char_by_key)
            r_list = [{"file": scene_kf_ref[s_idx], "name": f"Opening Frame Scene {s_idx:02d}"}] if s_idx in scene_kf_ref else []
            cur.execute(
                """
                INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, attempts, created_at, updated_at)
                VALUES (1, ?, ?, 'video', ?, '9:16', 1, ?, 'queued', 0, ?, 0, ?, ?)
                """,
                (s_idx, f"{vid_prefix}S{s_idx:02d}", v_prompt, json.dumps(r_list, ensure_ascii=False), f"Quay bù Cảnh {s_idx:02d}...", now, now),
            )
        conn.commit()
        conn.close()
        vid_rows = wait_for_muse_tasks(tool_dir, db_path, vid_prefix, rec_id, 1, 83, 5, "Bước 2/4 · Quay bù kiểm duyệt giọng nói")

    for _, tname, _, out_json in vid_rows:
        outs = json.loads(out_json or "[]")
        if outs and os.path.exists(outs[0].get("path", "")):
            s_idx = int(tname.split("-S")[1])
            shutil.copy2(outs[0]["path"], os.path.join(raw_dir, f"Canh_{s_idx:02d}_Raw.mp4"))

    # Step 3: Post-production FFmpeg Trim, Optical Punch-In, Transitions, Subtitles & BGM
    report_progress(rec_id, 2, 90, "Bước 3/4 · Đang dựng hậu kỳ FFmpeg, khớp phụ đề .srt & lồng nhạc nền...")
    trimmed_clips = []
    trimmed_durs = []
    trimmed_meta = []

    for sc in sorted(scenes, key=lambda x: int(x["idx"])):
        s_idx = int(sc["idx"])
        src_mp4 = os.path.join(raw_dir, f"Canh_{s_idx:02d}_Raw.mp4")
        if not os.path.exists(src_mp4):
            continue
        _, t_s, t_c, t_e = find_speech_window(src_mp4)
        dur = round(max(1.8, t_e - t_s), 3)
        out_mp4 = os.path.join(merged_dir, f"Canh_{s_idx:02d}_Trim.mp4")

        if sc.get("shot_type") == "punchin_60_to_85" and (t_c - t_s) >= 1.0 and (t_e - t_c) >= 1.0:
            xf_in = 0.14
            dur_1 = round((t_c - t_s) + xf_in * 0.5, 3)
            start_2 = round(t_c - xf_in * 0.5, 3)
            dur_2 = round(t_e - start_2, 3)
            xf_off = round(max(0.4, dur_1 - xf_in), 3)
            fc = (
                f"[0:v]scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,split=2[v1][v2];"
                f"[v1]trim=start={t_s:.3f}:duration={dur_1:.3f},setpts=PTS-STARTPTS,format=yuv420p[va];"
                f"[v2]trim=start={start_2:.3f}:duration={dur_2:.3f},setpts=PTS-STARTPTS,"
                f"crop=532:946:94:52,scale=720:1280:flags=lanczos,unsharp=3:3:0.55:3:3:0.0,format=yuv420p[vb];"
                f"[va][vb]xfade=transition=fade:duration={xf_in}:offset={xf_off}[vout];"
                f"[0:a]atrim=start={t_s:.3f}:duration={dur:.3f},asetpts=PTS-STARTPTS,aresample=24000,"
                f"afade=t=in:st=0:d=0.05,afade=t=out:st={max(0.1, dur - 0.08):.3f}:d=0.08[aout]"
            )
        else:
            fc = (
                f"[0:v]trim=start={t_s:.3f}:duration={dur:.3f},setpts=PTS-STARTPTS,"
                f"scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,"
                f"unsharp=3:3:0.45:3:3:0.0,format=yuv420p[vout];"
                f"[0:a]atrim=start={t_s:.3f}:duration={dur:.3f},asetpts=PTS-STARTPTS,aresample=24000,"
                f"afade=t=in:st=0:d=0.05,afade=t=out:st={max(0.1, dur - 0.08):.3f}:d=0.08[aout]"
            )

        subprocess.run(
            [
                FFMPEG, "-y", "-i", src_mp4,
                "-filter_complex", fc, "-map", "[vout]", "-map", "[aout]",
                "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-ar", "24000", "-ac", "1",
                out_mp4,
            ],
            check=True,
            capture_output=True,
        )
        trimmed_clips.append(out_mp4)
        trimmed_durs.append(dur)
        trimmed_meta.append(sc)

    if not trimmed_clips:
        raise RuntimeError("Không thu được video cảnh nào sau bước quay Muse.")

    curr_mp4 = trimmed_clips[0]
    curr_dur = trimmed_durs[0]
    srt_rows = [(1, format_srt_ts(0.0), format_srt_ts(max(0.5, curr_dur - 0.12)), f"{trimmed_meta[0]['speaker']}: {trimmed_meta[0]['dialogue']}")]

    for idx in range(1, len(trimmed_clips)):
        nxt_mp4 = trimmed_clips[idx]
        nxt_dur = trimmed_durs[idx]
        xf_d = 0.20
        offset = round(max(0.4, curr_dur - xf_d), 3)
        step_mp4 = os.path.join(merged_dir, f"chain_{idx + 1:02d}.mp4")
        fc_chain = (
            f"[0:v][1:v]xfade=transition=fade:duration={xf_d}:offset={offset},format=yuv420p[vout];"
            f"[0:a][1:a]acrossfade=d={xf_d}:c1=tri:c2=tri[aout]"
        )
        subprocess.run(
            [
                FFMPEG, "-y", "-i", curr_mp4, "-i", nxt_mp4,
                "-filter_complex", fc_chain, "-map", "[vout]", "-map", "[aout]",
                "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-ar", "24000", "-ac", "1",
                step_mp4,
            ],
            check=True,
            capture_output=True,
        )
        sub_st = offset
        sub_et = round(offset + nxt_dur - 0.12, 3)
        srt_rows.append((idx + 1, format_srt_ts(sub_st), format_srt_ts(sub_et), f"{trimmed_meta[idx]['speaker']}: {trimmed_meta[idx]['dialogue']}"))
        curr_mp4 = step_mp4
        curr_dur = round(curr_dur + nxt_dur - xf_d, 3)

    # Step 4: Save ONLY clean deliverables into 01-pages/<page-slug>/03-noi-dung/cho-duyet/<item-folder>/
    report_progress(rec_id, 3, 96, "Bước 4/4 · Đóng gói 4 file sạch vào thư mục Page & bàn giao sang Phòng Kiểm duyệt...")
    page_slug = resolve_page_slug(rec.get("page") or "VN Phim Gia Đình", rec.get("market") or "Việt Nam")
    cho_duyet_dir, _ = ensure_page_folders(page_slug)

    date_prefix = datetime.now().strftime("%Y-%m-%d")
    topic_slug = slugify_vi((rec.get("title") or "tap-phim").split("|")[-1])[:42]
    item_folder_name = f"{date_prefix}_{rec_id}_{topic_slug}"
    item_out_dir = os.path.join(cho_duyet_dir, item_folder_name)
    os.makedirs(item_out_dir, exist_ok=True)

    final_video_path = os.path.join(item_out_dir, "video-chinh.mp4")
    if os.path.exists(bgm_path):
        res_bgm = subprocess.run(
            [
                FFMPEG, "-y", "-i", curr_mp4, "-stream_loop", "-1", "-i", bgm_path,
                "-filter_complex",
                "[0:a]asplit=2[voice][sc];"
                "[1:a]volume=0.22,afade=t=in:st=0:d=1.2[bgm_raw];"
                "[bgm_raw][sc]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=350[bgm_duck];"
                "[voice][bgm_duck]amix=inputs=2:duration=first:dropout_transition=2:weights='1.0 0.82'[aout]",
                "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                final_video_path,
            ],
            capture_output=True,
        )
        if res_bgm.returncode != 0:
            shutil.copy2(curr_mp4, final_video_path)
    else:
        shutil.copy2(curr_mp4, final_video_path)

    final_thumb_path = os.path.join(item_out_dir, "anh-bia.png")
    if first_kf_local and os.path.exists(first_kf_local):
        Image.open(first_kf_local).convert("RGB").save(final_thumb_path, "PNG")
    else:
        subprocess.run([FFMPEG, "-y", "-ss", "0.3", "-i", final_video_path, "-frames:v", "1", final_thumb_path], capture_output=True)

    final_srt_path = os.path.join(item_out_dir, "phu-de.srt")
    with open(final_srt_path, "w", encoding="utf-8") as f_srt:
        for s_no, st_ts, et_ts, txt in srt_rows:
            f_srt.write(f"{s_no}\n{st_ts} --> {et_ts}\n{txt}\n\n")

    caption_text = (plan.get("caption") or rec.get("caption") or f"{rec.get('title')} — Bạn nghĩ sao về tình huống này?").strip()
    final_caption_path = os.path.join(item_out_dir, "caption.txt")
    with open(final_caption_path, "w", encoding="utf-8") as f_cap:
        f_cap.write(caption_text + "\n")

    script_summary = "\n".join(f"Cảnh {int(s['idx']):02d} ({s['speaker']}): {s['dialogue']}" for s in scenes)
    media_base = f"/media/pages/{page_slug}/cho-duyet/{item_folder_name}"

    post_office_json(
        "/api/film-complete",
        {
            "id": rec_id,
            "pageSlug": page_slug,
            "itemFolder": item_folder_name,
            "draft": f"{media_base}/video-chinh.mp4",
            "subs": f"{media_base}/phu-de.srt",
            "thumb": f"{media_base}/anh-bia.png",
            "muse": f"http://127.0.0.1:{MUSE_PORT}",
            "script": script_summary,
            "caption": caption_text,
            "rights": f"Sản xuất tự động nguyên gốc 100% qua Xưởng Sản Xuất Phim Việt ({len(scenes)} cảnh · {curr_dur:.1f}s)",
            "durationSec": round(curr_dur, 1),
        },
    )
    set_producer_seat_mode(producer_name, "auto")
    print(f"[DONE] Completed {rec_id} -> {final_video_path}", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Muse Studio Automated Film Production Worker")
    parser.add_argument("--record-id", required=True, help="ID hồ sơ trên Văn phòng ảo")
    parser.add_argument("--allow-fallback", action="store_true", help="Tự sinh kịch bản mẫu nếu chưa có filmPlan từ Antigravity")
    args = parser.parse_args()

    try:
        run_pipeline(args.record_id, allow_fallback=args.allow_fallback)
    except Exception as exc:
        try:
            st = get_office_state()
            r0 = next((r for r in (st.get("records") or []) if r.get("id") == args.record_id), None)
            if r0 and r0.get("producer"):
                set_producer_seat_mode(r0["producer"], "auto")
        except Exception:
            pass
        report_progress(args.record_id, 0, 0, f"❌ Lỗi sản xuất tự động: {exc}", status="error")
        sys.exit(1)


if __name__ == "__main__":
    main()
