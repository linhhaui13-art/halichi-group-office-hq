# language: Python 3.11, file: backend/muse_meta_scout_bridge.py, target: Windows 11
# Dual-Radar Bridge for Room 1 (Minh VN & Van US):
# Connects Muse AI from Meta (muse.ai + Chrome Extension + Facebook Connector) <-> Virtual Office HQ (localhost:8787)
# Supports BOTH Competitor Facebook Pages (Reels/Video outliers >=3x) AND Facebook Groups (high-debate drama stories).
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

BACKEND_DIR = Path(__file__).resolve().parent
HQ_DIR = BACKEND_DIR.parent
DATA_DIR = HQ_DIR / "data"
WATCHLIST_PATH = DATA_DIR / "watchlist_radar.json"
WATCHLIST_LOCAL_PATH = DATA_DIR / "watchlist_radar.local.json"
SKILL_SRC_DIR = DATA_DIR / "muse_skills" / "fb_dual_trend_scout"
SKILL_ZIP_PATH = DATA_DIR / "muse_skills" / "fb_dual_trend_scout.zip"
OUTPUT_SCAN_DIR = HQ_DIR / "output" / "radar_scans"
LOCAL_CFG_PATH = HQ_DIR / "config.local.json"
OFFICE_API = (os.environ.get("HALICHI_OFFICE_API") or "http://localhost:8787").rstrip("/")
VN_TZ = timezone(timedelta(hours=7))

EXCLUDED_TOKENS = ("tin-nay-nghia-la-gi", "tinnaynghialagi", "tin này nghĩa là gì")
GRADE_RANK = {"S": 4, "A": 3, "B": 2, "C": 1}

SENSITIVE_CMP_PATTERNS = [
    r"\blike\s*(và|and|&)?\s*share\b",
    r"\bcomment\s*(ngay|bên dưới|below)\b",
    r"\bfollow\s*(kênh|page|để)\b",
    r"\btự tử\b",
    r"\bsuicide\b",
    r"\bđâm chém\b",
    r"\bmáu me\b",
    r"\b18\+\b",
    r"\bnsfw\b",
    r"\bchính trị\b",
    r"\blàm giàu 100%\b",
    r"\bchữa khỏi 100%\b",
]


def _now_iso() -> str:
    return datetime.now(VN_TZ).strftime("%Y-%m-%dT%H:%M:%S+07:00")


def _today_str() -> str:
    return datetime.now(VN_TZ).strftime("%Y-%m-%d")


def _load_local_cfg() -> dict[str, Any]:
    if LOCAL_CFG_PATH.is_file():
        try:
            data = json.loads(LOCAL_CFG_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def normalize_market(market: str) -> str:
    m = (market or "vn").strip().lower()
    if m in ("us", "en", "global", "nuoc ngoai", "nước ngoài", "ngoai", "van"):
        return "us"
    return "vn"


def get_staff_meta(market: str) -> dict[str, str]:
    mkt = normalize_market(market)
    if mkt == "us":
        return {
            "market": "us",
            "market_label": "Nước ngoài",
            "staff_key": "van",
            "staff_name": "Vân Xu hướng Ngoại",
            "default_page": "US Family Drama Shorts",
            "draft_path": str(HQ_DIR / "bo-nho" / "rieng" / "van" / "nhap-dang-lam.json"),
        }
    return {
        "market": "vn",
        "market_label": "Việt Nam",
        "staff_key": "minh",
        "staff_name": "Minh Xu hướng Việt",
        "default_page": "Rạp Phim Hào Môn",
        "draft_path": str(HQ_DIR / "bo-nho" / "rieng" / "minh" / "nhap-dang-lam.json"),
    }


def _count_enabled_links(cfg: dict[str, Any]) -> int:
    mkts = cfg.get("markets") or {}
    total = 0
    for mk in ("vn", "us"):
        m = mkts.get(mk) or {}
        for lk in ("watchlist_pages", "watchlist_groups"):
            total += sum(1 for x in (m.get(lk) or []) if isinstance(x, dict) and x.get("enabled") and (x.get("url") or "").strip())
    return total


def _try_recover_watchlist_from_git_stash() -> dict[str, Any] | None:
    """Safely inspects git stash (read-only) to recover user watchlist links if an earlier git pull autostashed them."""
    for ref in ("stash@{0}", "stash@{1}", "stash@{2}"):
        try:
            proc = subprocess.run(
                ["git", "show", f"{ref}:data/watchlist_radar.json"],
                cwd=str(HQ_DIR),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=3,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                cand = json.loads(proc.stdout)
                if isinstance(cand, dict) and _count_enabled_links(cand) > 0:
                    return cand
        except Exception:
            continue
    return None


def load_watchlist() -> dict[str, Any]:
    if WATCHLIST_LOCAL_PATH.is_file():
        return json.loads(WATCHLIST_LOCAL_PATH.read_text(encoding="utf-8"))
    if not WATCHLIST_PATH.is_file():
        raise FileNotFoundError(f"Không tìm thấy cấu hình watchlist: {WATCHLIST_PATH}")
    base_cfg = json.loads(WATCHLIST_PATH.read_text(encoding="utf-8"))
    if _count_enabled_links(base_cfg) == 0:
        recovered = _try_recover_watchlist_from_git_stash()
        if recovered:
            save_watchlist(recovered)
            return recovered
    return base_cfg


def save_watchlist(cfg: dict[str, Any]) -> None:
    WATCHLIST_LOCAL_PATH.parent.mkdir(parents=True, exist_ok=True)
    WATCHLIST_LOCAL_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def mutate_watchlist(
    market: str,
    kind: str,
    action: str,
    name: str = "",
    url: str = "",
    niche: str = "",
    index: int = -1,
) -> dict[str, Any]:
    """Add, toggle, or remove an opponent Page / Facebook Group in data/watchlist_radar.json."""
    mkt = normalize_market(market)
    list_key = "watchlist_groups" if str(kind).strip().lower() in ("group", "groups", "watchlist_groups") else "watchlist_pages"
    act = str(action or "add").strip().lower()

    cfg = load_watchlist()
    mkts = cfg.setdefault("markets", {})
    mkt_obj = mkts.setdefault(mkt, {})
    items = list(mkt_obj.get(list_key) or [])

    if act == "add":
        clean_url = (url or "").strip()
        if not clean_url:
            raise ValueError("Link Page hoặc Hội nhóm không được để trống.")
        if not clean_url.startswith(("http://", "https://")):
            clean_url = f"https://{clean_url.lstrip('/')}"
        # Drop placeholder template rows (url == "") once user adds a real link
        items = [x for x in items if (x.get("url") or "").strip()]
        if any((x.get("url") or "").strip().lower() == clean_url.lower() for x in items):
            raise ValueError("Link này đã có sẵn trong danh sách theo dõi.")
        clean_name = (name or "").strip() or clean_url.rstrip("/").split("/")[-1] or "Nguồn theo dõi mới"
        clean_niche = (niche or "").strip() or ("Hội nhóm đối thủ/tâm sự" if list_key == "watchlist_groups" else "Page Reels đối thủ")
        items.append({"name": clean_name, "url": clean_url, "niche": clean_niche, "enabled": True})
    elif act == "toggle":
        if index < 0 or index >= len(items):
            raise IndexError("Không tìm thấy mục cần bật/tắt.")
        items[index]["enabled"] = not bool(items[index].get("enabled", True))
    elif act == "remove":
        if index < 0 or index >= len(items):
            raise IndexError("Không tìm thấy mục cần xóa.")
        items.pop(index)
    else:
        raise ValueError(f"Thao tác không hợp lệ: {act}")

    mkt_obj[list_key] = items
    save_watchlist(cfg)
    return {"ok": True, "watchlist": cfg, "status": inspect_radar_status()}


def pack_dual_radar_skill() -> Path:
    """Package data/muse_skills/fb_dual_trend_scout/ cleanly into fb_dual_trend_scout.zip for Muse Meta."""
    if not SKILL_SRC_DIR.is_dir():
        raise FileNotFoundError(f"Thiếu thư mục skill nguồn: {SKILL_SRC_DIR}")
    required = [
        SKILL_SRC_DIR / "skill.yaml",
        SKILL_SRC_DIR / "SKILL.md",
        SKILL_SRC_DIR / "references" / "command-guide.md",
    ]
    missing = [str(p) for p in required if not p.is_file()]
    if missing:
        raise FileNotFoundError(f"Thiếu file bắt buộc trong gói skill Muse: {missing}")

    SKILL_ZIP_PATH.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(SKILL_ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(SKILL_SRC_DIR.rglob("*")):
            if file_path.is_file():
                arcname = (Path("fb_dual_trend_scout") / file_path.relative_to(SKILL_SRC_DIR)).as_posix()
                zf.write(file_path, arcname)
    return SKILL_ZIP_PATH


def _contains_excluded(*values: Any) -> bool:
    joined = " ".join(str(v or "") for v in values).lower()
    return any(tok in joined for tok in EXCLUDED_TOKENS)


def build_radar_prompt(market: str = "vn", mode: str = "both") -> str:
    """Compile the exact Dual-Radar prompt for Muse Meta from data/watchlist_radar.json."""
    mkt = normalize_market(market)
    mode = (mode or "both").strip().lower()
    if mode not in ("both", "pages", "groups"):
        mode = "both"

    cfg = load_watchlist()
    th = cfg.get("thresholds") or {}
    mcfg = (cfg.get("markets") or {}).get(mkt) or {}

    active_pages = [
        f"- {p.get('name', 'Page')} ({p.get('niche', '')}): {p.get('url', '').strip()}"
        for p in (mcfg.get("watchlist_pages") or [])
        if p.get("enabled") and (p.get("url") or "").strip() and not _contains_excluded(p.get("name"), p.get("url"))
    ]
    active_groups = [
        f"- {g.get('name', 'Group')} ({g.get('niche', '')}): {g.get('url', '').strip()}"
        for g in (mcfg.get("watchlist_groups") or [])
        if g.get("enabled") and (g.get("url") or "").strip() and not _contains_excluded(g.get("name"), g.get("url"))
    ]

    kw_pages = (mcfg.get("discovery_keywords") or {}).get("pages") or []
    kw_groups = (mcfg.get("discovery_keywords") or {}).get("groups") or []
    max_days = int(th.get("max_days_old", 14))
    outlier_x = float(th.get("page_outlier_multiplier", 3.0))
    min_members = int(th.get("min_group_members", 30000))
    min_shares = int(th.get("min_group_shares", 20))

    page_block = "\n".join(active_pages) if active_pages else "(Chưa nạp link cố định — tự tìm kiếm theo từ khóa bên dưới)"
    group_block = "\n".join(active_groups) if active_groups else "(Chưa nạp link cố định — tự tìm kiếm nhóm công khai theo từ khóa bên dưới)"

    if mkt == "us":
        min_views = int(th.get("min_page_views_us", 100000))
        min_cmts = int(th.get("min_group_comments_us", 100))
        scope_label = {
            "both": "BOTH competitor Facebook Pages (Reels/Shorts) AND public US Facebook Groups",
            "pages": "ONLY competitor US Facebook Pages (Reels/Shorts)",
            "groups": "ONLY public US Facebook Groups (Family Drama / AITA / HOA / Prenup Confessions)",
        }[mode]
        lines = [
            f"Use custom skill `fb_dual_trend_scout` to run a DUAL-RADAR scan for the UNITED STATES market (`market = \"us\"`, date: {_today_str()}).",
            f"- Scan mode: {scope_label}. Hard exclude: `tin-nay-nghia-la-gi`.",
        ]
        if mode in ("both", "pages"):
            lines += [
                "- Watchlist US Competitor Pages:",
                page_block if active_pages else "  (No fixed URLs yet — discover active US short-drama/family-drama Reels Pages via keywords below)",
                f"- Page discovery keywords: {', '.join(kw_pages)}",
                f"- Page outlier threshold: posted <= {max_days} days ago, views >= {min_views:,}, outlier ratio >= {outlier_x:.1f}x Page baseline.",
            ]
        if mode in ("both", "groups"):
            lines += [
                "- Watchlist US Facebook Groups:",
                group_block if active_groups else "  (No fixed URLs yet — discover active public US drama/confession Groups via keywords below)",
                f"- Group discovery keywords: {', '.join(kw_groups)}",
                f"- Group debate threshold: public US groups >= {min_members:,} members, posted <= {max_days} days ago, >= {min_cmts} comments, >= {min_shares} shares, strong two-sided debate.",
            ]
        lines += [
            "- Output requirements:",
            "  1. Return up to 3 top Page Reels signals and/or 3 top Group debate signals (plus 1 Page x Group fusion signal if `both`). Never fabricate URLs or view numbers.",
            "  2. Rebuild every signal into a 100% Original US Micro-Drama concept (authentic US anchors: Prenup, Trust Fund, Black Amex, HOA, Boardroom Vote, Hospital Priority) with 3 distinct 0-3s Hooks and a 0.0s physical anchor prop, strictly passing all 4 Meta CMP gates.",
            "  3. Print a concise Vietnamese summary table first, then end with EXACTLY ONE fenced `json` block containing `\"schema\": \"HALICHI_RADAR_JSON_V1\"`.",
        ]
        return "\n".join(lines)

    min_views = int(th.get("min_page_views_vn", 50000))
    min_cmts = int(th.get("min_group_comments_vn", 80))
    scope_label = {
        "both": "Cả Page Reels đối thủ VÀ Hội Nhóm Facebook Việt Nam",
        "pages": "CHỈ quét Page Reels đối thủ Việt Nam",
        "groups": "CHỈ quét Hội Nhóm Facebook Việt Nam (tâm sự gia đình / nàng dâu / hào môn / đời sống)",
    }[mode]
    lines = [
        f"Sử dụng skill `fb_dual_trend_scout` chạy RADAR KÉP cho thị trường VIỆT NAM (`market = \"vn\"`, ngày {_today_str()}):",
        f"- Phạm vi quét: {scope_label}. Tuyệt đối bỏ qua `tin-nay-nghia-la-gi`.",
    ]
    if mode in ("both", "pages"):
        lines += [
            "- Danh sách Page Reels đối thủ theo dõi:",
            page_block,
            f"- Từ khóa săn Page Reels mở rộng: {', '.join(kw_pages)}",
            f"- Ngưỡng lọc Page Reels: đăng <= {max_days} ngày, lượt xem >= {min_views:,}, tỷ lệ đột biến >= {outlier_x:.1f}x trung bình Page.",
        ]
    if mode in ("both", "groups"):
        lines += [
            "- Danh sách Hội Nhóm theo dõi:",
            group_block,
            f"- Từ khóa săn Hội Nhóm mở rộng: {', '.join(kw_groups)}",
            f"- Ngưỡng lọc Hội Nhóm: nhóm công khai >= {min_members:,} thành viên, bài đăng <= {max_days} ngày, >= {min_cmts} bình luận, >= {min_shares} chia sẻ, tranh luận 2 chiều mạnh.",
        ]
    lines += [
        "- Yêu cầu đầu ra bắt buộc:",
        "  1. Chọn tối đa 3 tín hiệu Page Reels và/hoặc 3 tín hiệu Hội Nhóm chất lượng nhất (kèm 1 phương án Hợp lưu Page x Hội Nhóm nếu quét cả hai). Tuyệt đối không bịa link hay số liệu.",
        "  2. Tái tạo 100% Original Content chuẩn văn hoá Việt Nam, đủ 3 phương án Hook 0-3s + Đạo cụ mỏ neo 0.0s (vùng ngực-bụng), vượt qua đủ 4 chốt xanh Meta CMP.",
        "  3. Xuất bảng tóm tắt tiếng Việt ngắn gọn ở đầu, và kết thúc bằng ĐÚNG 1 khối `json` chuẩn `\"schema\": \"HALICHI_RADAR_JSON_V1\"`.",
    ]
    return "\n".join(lines)


def _to_int(val: Any) -> int:
    if val is None or isinstance(val, bool):
        return 0
    if isinstance(val, (int, float)):
        return int(val)
    s = str(val).strip().lower().replace(",", "").replace(" ", "")
    m = re.match(r"^([0-9]+(?:\.[0-9]+)?)\s*([kmb])?$", s)
    if m:
        num = float(m.group(1))
        suf = m.group(2)
        if suf == "k":
            num *= 1_000
        elif suf == "m":
            num *= 1_000_000
        elif suf == "b":
            num *= 1_000_000_000
        return int(num)
    digits = re.sub(r"[^0-9]", "", s)
    return int(digits) if digits else 0


def _to_float(val: Any) -> float:
    if val is None or isinstance(val, bool):
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    m = re.search(r"([0-9]+(?:\.[0-9]+)?)", str(val))
    return float(m.group(1)) if m else 0.0


def extract_radar_json(raw_text: str) -> dict[str, Any]:
    """Extract HALICHI_RADAR_JSON_V1 payload from raw JSON or Muse Markdown response."""
    text = (raw_text or "").strip()
    if not text:
        raise ValueError("Nội dung đầu vào rỗng, không có dữ liệu Radar.")

    # 1. Direct JSON document
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict) and ("signals" in parsed or parsed.get("schema") == "HALICHI_RADAR_JSON_V1"):
            return parsed
        if isinstance(parsed, list):
            return {"schema": "HALICHI_RADAR_JSON_V1", "signals": parsed}
    except Exception:
        pass

    # 2. Fenced ```json ... ``` blocks (prefer the last one matching HALICHI_RADAR_JSON_V1)
    blocks = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL | re.IGNORECASE)
    for blk in reversed(blocks):
        try:
            parsed = json.loads(blk)
            if isinstance(parsed, dict) and ("signals" in parsed or parsed.get("schema") == "HALICHI_RADAR_JSON_V1"):
                return parsed
        except Exception:
            continue

    # 3. Fallback: find outermost JSON containing "HALICHI_RADAR_JSON_V1" or "signals"
    marker_idx = text.find("HALICHI_RADAR_JSON_V1")
    if marker_idx == -1:
        marker_idx = text.find('"signals"')
    if marker_idx != -1:
        start = text.rfind("{", 0, marker_idx)
        end = text.rfind("}")
        if start != -1 and end > start:
            try:
                parsed = json.loads(text[start : end + 1])
                if isinstance(parsed, dict):
                    return parsed
            except Exception:
                pass

    raise ValueError(
        "Không tìm thấy khối JSON chuẩn `HALICHI_RADAR_JSON_V1` trong phản hồi Muse. "
        "Hãy kiểm tra lại phản hồi hoặc chạy đúng prompt từ `build-prompt`."
    )


def score_radar_signal(sig: dict[str, Any], market: str, thresholds: dict[str, Any] | None = None) -> dict[str, Any]:
    """Deterministic 0-100 Dual-Radar Scoring Engine (Page Reels / Facebook Group / Fusion)."""
    mkt = normalize_market(market)
    th = thresholds or {}
    meta = get_staff_meta(mkt)

    src_type_raw = str(sig.get("source_type") or "page_reel").strip().lower()
    if "fusion" in src_type_raw or "hop" in src_type_raw:
        src_type = "fusion"
    elif "group" in src_type_raw or "nhom" in src_type_raw or "nhóm" in src_type_raw:
        src_type = "facebook_group"
    else:
        src_type = "page_reel"

    src_name = str(sig.get("source_name") or "").strip()
    src_url = str(sig.get("source_url") or "").strip()
    post_url = str(sig.get("post_url") or src_url).strip()
    orig_title = str(sig.get("original_title") or sig.get("title") or "").strip()
    orig_concept = str(sig.get("original_concept") or "").strip()
    naked_engine = str(sig.get("naked_engine") or "").strip()
    anchor_prop = str(sig.get("anchor_prop_0s") or "").strip()
    debate_angle = str(sig.get("debate_angle") or "").strip()
    hormone = str(sig.get("hormone") or "Adrenaline -> Dopamine").strip()
    hooks = [str(h).strip() for h in (sig.get("hooks_3s") or []) if str(h).strip()]
    target_page = str(sig.get("target_page") or meta["default_page"]).strip()

    if _contains_excluded(src_name, src_url, post_url, target_page, orig_title):
        return {
            **sig,
            "source_type": src_type,
            "radar_score": 0,
            "radar_grade": "C",
            "rejected": True,
            "reject_reason": "Thuộc danh sách loại trừ cứng (tin-nay-nghia-la-gi).",
        }

    metrics = sig.get("metrics") or {}
    views = _to_int(metrics.get("views"))
    baseline = _to_int(metrics.get("baseline_views"))
    outlier_ratio = _to_float(metrics.get("outlier_ratio"))
    if outlier_ratio <= 0 and views > 0 and baseline > 0:
        outlier_ratio = round(views / baseline, 2)
    reactions = _to_int(metrics.get("reactions"))
    comments = _to_int(metrics.get("comments"))
    shares = _to_int(metrics.get("shares"))
    members = _to_int(metrics.get("group_members"))

    # Recency check
    pub_str = str(sig.get("published_date") or "").strip()
    age_days: int | None = None
    if re.match(r"^\d{4}-\d{2}-\d{2}", pub_str):
        try:
            dt = datetime.strptime(pub_str[:10], "%Y-%m-%d").replace(tzinfo=VN_TZ)
            age_days = max(0, (datetime.now(VN_TZ) - dt).days)
        except Exception:
            age_days = None

    min_views = int(th.get("min_page_views_us", 100000) if mkt == "us" else th.get("min_page_views_vn", 50000))
    min_cmts = int(th.get("min_group_comments_us", 100) if mkt == "us" else th.get("min_group_comments_vn", 80))
    min_shares = int(th.get("min_group_shares", 20))
    max_days = int(th.get("max_days_old", 14))

    reasons: list[str] = []
    score = 0

    if src_type == "page_reel":
        # 1. Outlier multiplier (0-35)
        if outlier_ratio >= 5.0:
            score += 35
            reasons.append(f"Outlier cực mạnh ({outlier_ratio:.1f}x baseline)")
        elif outlier_ratio >= 3.0:
            score += 28
            reasons.append(f"Đạt chuẩn Outlier ({outlier_ratio:.1f}x baseline)")
        elif outlier_ratio >= 2.0:
            score += 18
        elif views >= min_views * 2:
            score += 22
            reasons.append("View tuyệt đối cao dù thiếu baseline")
        else:
            score += 8

        # 2. Absolute view scale (0-20)
        if views >= min_views * 4:
            score += 20
        elif views >= min_views:
            score += 15
        elif views >= min_views * 0.5:
            score += 8

        # 3. Engagement / debate bonus (0-10)
        if comments >= min_cmts or shares >= min_shares:
            score += 10
        elif comments >= 30 or shares >= 10:
            score += 5

        # 4. Recency (0-10)
        if age_days is None or age_days <= max_days:
            score += 10
        elif age_days <= 30:
            score += 5

    elif src_type == "facebook_group":
        # 1. Comment debate volume (0-30)
        if comments >= min_cmts * 3:
            score += 30
            reasons.append(f"Tranh luận bùng nổ ({comments:,} bình luận)")
        elif comments >= min_cmts:
            score += 24
            reasons.append(f"Đạt ngưỡng tranh luận ({comments:,} bình luận)")
        elif comments >= min_cmts * 0.5:
            score += 14
        else:
            score += 6

        # 2. Comment-to-reaction debate ratio (0-20)
        cmt_ratio = (comments / reactions) if reactions > 0 else 0.0
        if cmt_ratio >= 0.25:
            score += 20
            reasons.append(f"Tỷ lệ cãi 2 phe rất cao ({cmt_ratio*100:.0f}% cmt/react)")
        elif cmt_ratio >= 0.15:
            score += 15
        elif cmt_ratio >= 0.08:
            score += 9
        elif debate_angle:
            score += 8

        # 3. Share velocity (0-15)
        if shares >= min_shares * 3:
            score += 15
        elif shares >= min_shares:
            score += 11
        elif shares >= 10:
            score += 6

        # 4. Group scale & recency (0-10)
        if members >= 50000:
            score += 6
        elif members >= 20000:
            score += 4
        elif members == 0:
            score += 3
        if age_days is None or age_days <= max_days:
            score += 4

    else:  # fusion (Page x Group)
        base_page = 28 if (outlier_ratio >= 3.0 or views >= min_views) else 16
        base_grp = 28 if (comments >= min_cmts or debate_angle) else 16
        score += base_page + base_grp + 19  # fusion synergy
        reasons.append("Hợp lưu Kép: Xung đột Hội Nhóm x Công thức Hook Page Reels")

    # Universal production-readiness score (0-25)
    if len(hooks) >= 3:
        score += 10
    elif len(hooks) >= 1:
        score += 5
    if anchor_prop:
        score += 7
    if naked_engine:
        score += 4
    if orig_title and orig_concept:
        score += 4

    # CMP 4-Gate safety audit
    cmp_flags = sig.get("cmp_flags") or {}
    cmp_issues: list[str] = []
    for k, label in (
        ("originality_pass", "Chưa đạt Originality 100%"),
        ("zero_bait_pass", "Dính Engagement Bait"),
        ("resolution_rule_pass", "Vi phạm Resolution Rule 1/4-3/4"),
        ("clean_visual_stt_pass", "Rủi ro hình ảnh/từ khóa OCR-STT"),
    ):
        if k in cmp_flags and cmp_flags[k] is False:
            cmp_issues.append(label)
            score -= 30

    full_text_check = " ".join([orig_title, orig_concept, " ".join(hooks), debate_angle])
    for pat in SENSITIVE_CMP_PATTERNS:
        if re.search(pat, full_text_check, flags=re.IGNORECASE):
            cmp_issues.append(f"Phát hiện cụm từ rủi ro CMP: `{pat}`")
            score -= 25

    score = max(0, min(100, int(round(score))))
    if cmp_issues:
        grade = "C"
    elif score >= 85:
        grade = "S"
    elif score >= 70:
        grade = "A"
    elif score >= 55:
        grade = "B"
    else:
        grade = "C"

    sig_key_raw = f"{mkt}|{post_url or src_url}|{orig_title.lower()}"
    sig_id = "RAD-" + hashlib.sha1(sig_key_raw.encode("utf-8")).hexdigest()[:8].upper()

    return {
        "signal_id": sig_id,
        "market": mkt,
        "source_type": src_type,
        "source_name": src_name or "Facebook Radar",
        "source_url": src_url,
        "post_url": post_url,
        "published_date": pub_str or _today_str(),
        "metrics": {
            "views": views,
            "baseline_views": baseline,
            "outlier_ratio": outlier_ratio,
            "reactions": reactions,
            "comments": comments,
            "shares": shares,
            "group_members": members,
        },
        "hormone": hormone,
        "naked_engine": naked_engine,
        "anchor_prop_0s": anchor_prop,
        "debate_angle": debate_angle,
        "original_title": orig_title or "Ý tưởng Radar mới",
        "target_page": target_page,
        "hooks_3s": hooks,
        "original_concept": orig_concept,
        "recommended_format": str(sig.get("recommended_format") or ("series_3_5" if grade == "S" else "single_ep")),
        "cmp_flags": {
            "originality_pass": len(cmp_issues) == 0 and bool(cmp_flags.get("originality_pass", True)),
            "zero_bait_pass": len(cmp_issues) == 0 and bool(cmp_flags.get("zero_bait_pass", True)),
            "resolution_rule_pass": len(cmp_issues) == 0 and bool(cmp_flags.get("resolution_rule_pass", True)),
            "clean_visual_stt_pass": len(cmp_issues) == 0 and bool(cmp_flags.get("clean_visual_stt_pass", True)),
        },
        "radar_score": score,
        "radar_grade": grade,
        "score_reasons": reasons,
        "cmp_issues": cmp_issues,
        "rejected": grade == "C",
        "ingested_at": _now_iso(),
    }


def format_radar_brief(sig: dict[str, Any], market: str | None = None) -> str:
    """Format a scored Radar signal into the standard 6-block Room 1 Brief for CEO Linh."""
    mkt = normalize_market(market or sig.get("market") or "vn")
    meta = get_staff_meta(mkt)
    src_type = sig.get("source_type") or "page_reel"
    src_label = {
        "page_reel": "Page Reels Đối Thủ",
        "facebook_group": "Hội Nhóm Facebook",
        "fusion": "Hợp lưu Page Reels × Hội Nhóm",
    }.get(src_type, src_type)

    m = sig.get("metrics") or {}
    metric_parts: list[str] = []
    if m.get("views"):
        ov = f" ({m['outlier_ratio']:.1f}x baseline)" if m.get("outlier_ratio") else ""
        metric_parts.append(f"Views: {m['views']:,}{ov}")
    if m.get("comments"):
        metric_parts.append(f"Bình luận: {m['comments']:,}")
    if m.get("shares"):
        metric_parts.append(f"Chia sẻ: {m['shares']:,}")
    if m.get("reactions"):
        metric_parts.append(f"Cảm xúc: {m['reactions']:,}")
    if m.get("group_members"):
        metric_parts.append(f"Thành viên nhóm: {m['group_members']:,}")
    metric_line = " · ".join(metric_parts) if metric_parts else "Chưa hiển thị đủ số liệu công khai"

    hooks = sig.get("hooks_3s") or []
    h1 = hooks[0] if len(hooks) > 0 else "Mở cảnh cận đạo cụ mỏ neo 0.0s sát mép bàn kèm câu thoại xung đột trực diện."
    h2 = hooks[1] if len(hooks) > 1 else "Câu mở màn phơi bày nghịch lý địa vị hoặc con số gây sốc ngay giây 0–3s."
    h3 = hooks[2] if len(hooks) > 2 else "Tình huống tranh luận 2 phe từ bình luận thật trong Hội Nhóm."

    fmt_label = "Đề xuất Series 3–5 tập" if sig.get("recommended_format") == "series_3_5" else "Tập đơn 60–90s"
    cmp_ok = not (sig.get("cmp_issues") or [])
    cmp_tag = (
        "[Originality 100%: PASS] · [Zero Bait: PASS] · [Resolution 1/4-3/4: PASS] · [Clean OCR/STT: PASS]"
        if cmp_ok
        else f"[CẢNH BÁO CMP: {', '.join(sig.get('cmp_issues') or [])}]"
    )

    lines = [
        f"[Radar Kép Phòng 1 · {meta['staff_name']}] Điểm Radar: {sig.get('radar_score', 0)}/100 (Hạng {sig.get('radar_grade', 'B')}) · {fmt_label}",
        f"• Nguồn thật ({src_label}): {sig.get('source_name', '')} | {sig.get('post_url') or sig.get('source_url') or 'N/A'} | {metric_line}",
        f"• Tín hiệu thắng & Hormone: {sig.get('hormone') or 'Adrenaline -> Dopamine'} | Tranh luận 2 chiều: {sig.get('debate_angle') or 'Nghịch lý công bằng & phản đòn văn minh'}",
        f"• Naked Engine: {sig.get('naked_engine') or 'Nhân vật bị coi thường 3s đầu -> bằng chứng vật lý -> cú lật hợp pháp.'}",
        f"• Đạo cụ Mỏ neo 0.0s: {sig.get('anchor_prop_0s') or 'Vật chứng trung tâm vùng ngực-bụng sát mép bàn.'}",
        "• 3 Phương án Hook 0.0s–3.0s trình CEO chọn:",
        f"  1) {h1}",
        f"  2) {h2}",
        f"  3) {h3}",
        f"• Góc Tái tạo Original 100% ({meta['market_label']} → Page {sig.get('target_page') or meta['default_page']}): {sig.get('original_concept') or sig.get('original_title')}",
        f"• Chốt 4 lớp Xanh BKT: {cmp_tag}",
    ]
    return "\n".join(lines)


def save_signals_to_staff_draft(
    market: str,
    scored_signals: list[dict[str, Any]],
    source_note: str = "",
) -> dict[str, Any]:
    """Merge scored signals into Minh/Van's nhap-dang-lam.json without duplicates."""
    meta = get_staff_meta(market)
    draft_path = Path(meta["draft_path"])
    draft_path.parent.mkdir(parents=True, exist_ok=True)

    existing: dict[str, Any] = {}
    if draft_path.is_file():
        try:
            existing = json.loads(draft_path.read_text(encoding="utf-8"))
        except Exception:
            existing = {}

    queue: list[dict[str, Any]] = list(existing.get("radarQueue") or [])
    known_ids = {str(x.get("signal_id")) for x in queue if x.get("signal_id")}
    known_urls = {str(x.get("post_url")).strip().lower() for x in queue if (x.get("post_url") or "").strip()}

    added = 0
    for sig in scored_signals:
        sid = str(sig.get("signal_id") or "")
        purl = str(sig.get("post_url") or "").strip().lower()
        if sid in known_ids or (purl and purl in known_urls):
            continue
        queue.insert(0, sig)
        known_ids.add(sid)
        if purl:
            known_urls.add(purl)
        added += 1

    # Keep latest 40 items in draft queue
    queue = queue[:40]
    existing.setdefault("staff", meta["staff_key"])
    existing.setdefault("activeRecordId", None)
    existing.setdefault("substep", 0)
    existing["radarQueue"] = queue
    existing["lastRadarScanAt"] = _now_iso()
    existing["note"] = source_note or f"Đã nạp {added} tín hiệu Radar mới ({len(queue)} mục trong hàng đợi)."
    existing["updatedAt"] = _now_iso()

    draft_path.write_text(json.dumps(existing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"draft_path": str(draft_path), "added": added, "total_queue": len(queue)}


def _fetch_office_token() -> str:
    tok = (os.environ.get("HALICHI_WORKER_TOKEN") or "").strip()
    if tok:
        return tok
    try:
        with urllib.request.urlopen(f"{OFFICE_API}/api/state", timeout=8) as resp:
            st = json.loads(resp.read().decode("utf-8"))
            return str(st.get("sessionToken") or "").strip()
    except Exception:
        return ""


def _office_get_state() -> dict[str, Any] | None:
    try:
        with urllib.request.urlopen(f"{OFFICE_API}/api/state", timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def _office_post(path: str, payload: dict[str, Any], token: str = "") -> dict[str, Any]:
    hdrs = {"Content-Type": "application/json; charset=utf-8"}
    if token:
        hdrs["X-Halichi-Token"] = token
    req = urllib.request.Request(
        f"{OFFICE_API}{path}",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=hdrs,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw else {"ok": True}


def push_qualified_signals_to_office(
    market: str,
    min_grade: str = "A",
    run_dispatcher: bool = False,
) -> list[dict[str, Any]]:
    """Create real stage-0 Key records on localhost:8787 from qualified signals in Minh/Van's draft queue."""
    mkt = normalize_market(market)
    meta = get_staff_meta(mkt)
    draft_path = Path(meta["draft_path"])
    if not draft_path.is_file():
        return []

    draft = json.loads(draft_path.read_text(encoding="utf-8"))
    queue = draft.get("radarQueue") or []
    min_rank = GRADE_RANK.get(min_grade.upper(), 3)

    state = _office_get_state()
    if state is None:
        raise RuntimeError(
            f"Văn phòng ảo chưa chạy tại {OFFICE_API}. Hãy bật `Chay-Van-Phong-Ao.bat --auto` rồi chạy lại `--auto-push`."
        )
    token = str(state.get("sessionToken") or "").strip() or _fetch_office_token()
    if token:
        try:
            _office_post("/api/session", {"actor": "linh"}, token=token)
        except Exception:
            pass
    existing_recs = state.get("records") or []
    existing_sources = {
        str(r.get("source") or "").strip().lower()
        for r in existing_recs
        if (r.get("source") or "").strip()
    }
    existing_titles = {
        str(r.get("title") or "").strip().lower()
        for r in existing_recs
        if (r.get("title") or "").strip()
    }

    pushed: list[dict[str, Any]] = []
    changed = False

    for sig in queue:
        if sig.get("pushedRecordId") or sig.get("rejected"):
            continue
        grade = str(sig.get("radar_grade") or "C").upper()
        if GRADE_RANK.get(grade, 0) < min_rank:
            continue

        src_url = str(sig.get("post_url") or sig.get("source_url") or "").strip()
        orig_title = str(sig.get("original_title") or "").strip()
        if not orig_title:
            continue
        if (src_url and src_url.lower() in existing_sources) or orig_title.lower() in existing_titles:
            sig["pushedRecordId"] = "DUPLICATE_SKIPPED"
            changed = True
            continue

        prefix = "US" if mkt == "us" else "VN"
        tag = "HỢP LƯU" if sig.get("source_type") == "fusion" else ("HỘI NHÓM" if sig.get("source_type") == "facebook_group" else "REELS")
        std_title = f"[{prefix} · {tag}] | {sig.get('target_page') or meta['default_page']} | {orig_title}"
        brief_text = format_radar_brief(sig, mkt)

        resp = _office_post(
            "/api/write",
            {
                "kind": "key",
                "data": {
                    "title": std_title,
                    "market": meta["market_label"],
                    "researcher": meta["staff_name"],
                    "page": sig.get("target_page") or meta["default_page"],
                    "source": src_url,
                    "observed": sig.get("published_date") or _today_str(),
                    "filmDuration": "full_20",
                    "notes": brief_text,
                },
            },
            token=token,
        )
        rec_id = str(resp.get("id") or "")
        # Auto-forward Stage 0 -> Stage 1 (Cần Sếp Duyệt Concept) immediately so it appears in Zalo right away
        if rec_id:
            try:
                _office_post(
                    "/api/write",
                    {
                        "id": rec_id,
                        "action": "forward",
                        "data": {
                            "title": std_title,
                            "market": meta["market_label"],
                            "researcher": meta["staff_name"],
                            "page": sig.get("target_page") or meta["default_page"],
                            "source": src_url,
                            "observed": sig.get("published_date") or _today_str(),
                            "filmDuration": "full_20",
                            "notes": brief_text,
                        },
                    },
                    token=token,
                )
            except Exception:
                pass
        sig["pushedRecordId"] = rec_id or "PUSHED"
        sig["pushedAt"] = _now_iso()
        changed = True
        if src_url:
            existing_sources.add(src_url.lower())
        existing_titles.add(orig_title.lower())
        pushed.append(
            {
                "record_id": rec_id,
                "signal_id": sig.get("signal_id"),
                "grade": grade,
                "score": sig.get("radar_score"),
                "title": std_title,
                "source": src_url,
            }
        )

    if changed:
        draft["radarQueue"] = queue
        draft["updatedAt"] = _now_iso()
        draft_path.write_text(json.dumps(draft, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if pushed and run_dispatcher:
        dispatcher_py = BACKEND_DIR / "ai_staff_dispatcher.py"
        if dispatcher_py.is_file():
            subprocess.run(
                [sys.executable, str(dispatcher_py), "run", "--person", meta["staff_key"]],
                cwd=str(HQ_DIR),
                check=False,
            )

    return pushed


MUSE_EXTENSION_ID = "jnakhhjmpmoohbjgfccbccfoifnmbdjd"
DEFAULT_ROOM1_ACCOUNT_ID = "dept_room1"


def resolve_muse_meta_engine_dir() -> Path | None:
    cfg = _load_local_cfg()
    candidates = [
        os.environ.get("HALICHI_MUSE_META_ENGINE") or "",
        str(cfg.get("museMetaEngineDir") or ""),
        str(Path(__file__).resolve().parent / "muse_meta_engine"),
        r"D:\Tool khác\Tool Hani\HALICHI_GOI_CHIA_SE_NHAN_SU_MUSE_HOI_NHOM_ALL_IN_ONE\HALICHI_PHONG_BAN_MUSE_AGENT_ALL_IN_ONE\engine",
        str(HQ_DIR.parent / "HALICHI_PHONG_BAN_MUSE_AGENT_ALL_IN_ONE" / "engine"),
    ]
    for raw in candidates:
        p = Path(raw.strip()) if raw and raw.strip() else None
        if p and (p / "muse_group_agent.py").is_file():
            return p
    return None


def resolve_chrome_exe() -> str | None:
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Google\Chrome\Application\chrome.exe"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    return None


def get_room1_profile_dir(account_id: str = DEFAULT_ROOM1_ACCOUNT_ID) -> Path:
    eng = resolve_muse_meta_engine_dir()
    if eng and eng != (Path(__file__).resolve().parent / "muse_meta_engine"):
        base = eng / "data" / "muse_chrome"
    else:
        base = DATA_DIR / "muse_chrome"
    safe_id = re.sub(r"[^A-Za-z0-9_\-]", "_", account_id or DEFAULT_ROOM1_ACCOUNT_ID)
    p = base / f"acc_{safe_id}"
    p.mkdir(parents=True, exist_ok=True)
    return p


def inspect_radar_status(account_id: str = DEFAULT_ROOM1_ACCOUNT_ID) -> dict[str, Any]:
    eng = resolve_muse_meta_engine_dir()
    prof = get_room1_profile_dir(account_id)
    ext_dir = prof / "Default" / "Extensions" / MUSE_EXTENSION_ID
    ext_installed = ext_dir.is_dir() and any(ext_dir.iterdir())
    has_profile_data = (prof / "Default" / "Preferences").is_file() or (prof / "Local State").is_file()

    cfg = load_watchlist() if (WATCHLIST_LOCAL_PATH.is_file() or WATCHLIST_PATH.is_file()) else {}
    mkts = cfg.get("markets") or {}
    vn_cfg = mkts.get("vn") or {}
    us_cfg = mkts.get("us") or {}

    def _count_queue(staff_key: str) -> int:
        dp = HQ_DIR / "bo-nho" / "rieng" / staff_key / "nhap-dang-lam.json"
        if not dp.is_file():
            return 0
        try:
            return len((json.loads(dp.read_text(encoding="utf-8")).get("radarQueue") or []))
        except Exception:
            return 0

    return {
        "ok": True,
        "account_id": account_id,
        "engine_found": eng is not None,
        "engine_dir": str(eng) if eng else "",
        "browser_exe": resolve_chrome_exe() or "",
        "profile_dir": str(prof),
        "profile_initialized": has_profile_data,
        "extension_installed": ext_installed,
        "skill_zip_ready": SKILL_ZIP_PATH.is_file(),
        "skill_zip_path": str(SKILL_ZIP_PATH),
        "vn_watchlist_pages": sum(1 for x in (vn_cfg.get("watchlist_pages") or []) if x.get("enabled") and (x.get("url") or "").strip()),
        "vn_watchlist_groups": sum(1 for x in (vn_cfg.get("watchlist_groups") or []) if x.get("enabled") and (x.get("url") or "").strip()),
        "us_watchlist_pages": sum(1 for x in (us_cfg.get("watchlist_pages") or []) if x.get("enabled") and (x.get("url") or "").strip()),
        "us_watchlist_groups": sum(1 for x in (us_cfg.get("watchlist_groups") or []) if x.get("enabled") and (x.get("url") or "").strip()),
        "minh_queue_count": _count_queue("minh"),
        "van_queue_count": _count_queue("van"),
    }


def launch_setup_browser(account_id: str = DEFAULT_ROOM1_ACCOUNT_ID) -> dict[str, Any]:
    """Launch the dedicated Room 1 Chrome/Edge profile detached with 3 setup tabs (Muse, Extension, Facebook)."""
    browser_exe = resolve_chrome_exe()
    if not browser_exe:
        raise RuntimeError("Không tìm thấy Google Chrome hoặc Microsoft Edge trên máy.")

    pack_dual_radar_skill()
    prof = get_room1_profile_dir(account_id)
    for lock_name in ("SingletonLock", "SingletonCookie", "SingletonSocket"):
        lp = prof / lock_name
        if lp.exists():
            try:
                lp.unlink()
            except Exception:
                pass

    urls = [
        "https://muse.ai",
        f"https://chromewebstore.google.com/detail/muse-from-meta/{MUSE_EXTENSION_ID}",
        "https://www.facebook.com/",
    ]
    cmd = [
        browser_exe,
        f"--user-data-dir={str(prof)}",
        "--no-first-run",
        "--no-default-browser-check",
        "--window-size=1380,900",
        *urls,
    ]
    creation_flags = 0x00000008 | 0x00000200 if sys.platform == "win32" else 0
    subprocess.Popen(cmd, creationflags=creation_flags, close_fds=True)

    return {
        "ok": True,
        "status": "NEEDS_LOGIN",
        "account_id": account_id,
        "browser_exe": browser_exe,
        "profile_dir": str(prof),
        "opened_urls": urls,
        "message": (
            "Đã mở cửa sổ Chrome riêng cho Trạm Muse Phòng 1 với 3 tab: "
            "(1) muse.ai, (2) Tiện ích Chrome 'Muse from Meta', (3) Facebook. "
            "Hãy đăng nhập Muse + cài tiện ích + đăng nhập nick FB làm việc, sau đó ĐÓNG cửa sổ Chrome đó lại rồi bấm Chạy Quét Tự Động!"
        ),
    }


async def run_live_muse_scan(
    market: str = "vn",
    mode: str = "both",
    account_id: str = "",
    install_skill: bool = True,
    auto_push: bool = False,
    run_dispatcher: bool = False,
    min_grade: str = "A",
) -> dict[str, Any]:
    """Execute live Dual-Radar scan on Muse AI (Meta) via MuseGroupAgentBridge."""
    mkt = normalize_market(market)
    meta = get_staff_meta(mkt)
    engine_dir = resolve_muse_meta_engine_dir()
    if engine_dir is None:
        raise RuntimeError(
            "Không tìm thấy module `muse_group_agent.py` của Trạm Muse Meta. "
            "Hãy điền `museMetaEngineDir` trong `config.local.json` hoặc dùng chế độ `build-prompt` + `ingest`."
        )

    zip_path = pack_dual_radar_skill()
    prompt = build_radar_prompt(mkt, mode)
    acc = account_id.strip() or DEFAULT_ROOM1_ACCOUNT_ID
    try:
        from core.muse_live_login_portal import release_locked_chrome_profile

        rel = release_locked_chrome_profile(get_room1_profile_dir(acc))
        if rel.get("killed") or rel.get("removedLocks"):
            print(f"[Muse Meta] Đã tự giải phóng phiên Chrome cũ bị khóa trước khi quét ({rel}).", flush=True)
    except Exception:
        pass

    if str(engine_dir) not in sys.path:
        sys.path.insert(0, str(engine_dir))
    import muse_group_agent as mga  # type: ignore

    bridge = mga.MUSE_BRIDGE

    async def _log_progress(pct: int, msg: str, turl: str = "") -> None:
        print(f"[Muse Meta · {meta['staff_name']}] ({pct}%) {msg}", flush=True)

    if install_skill:
        import base64

        print(f"[Muse Meta] Đang cài gói skill `{zip_path.name}` lên Muse Workspace...", flush=True)
        sess = bridge.get_session(acc)
        page = await sess.acquire_page(visible=True)
        try:
            await page.goto(mga.MUSE_NEW_THREAD_URL, wait_until="domcontentloaded", timeout=45000)
            await asyncio.sleep(1.8)
            auth = await mga.inspect_muse_page_auth(page)
            if not auth.get("ok"):
                await sess.set_window_shown(True)
                raise RuntimeError(
                    "Chưa đăng nhập Muse AI trên Chrome Profile Phòng 1! "
                    "Cửa sổ Chrome đã bật — hãy đăng nhập muse.ai + bật Facebook Connector rồi chạy lại."
                )

            attached_ok = False
            try:
                await bridge._attach_files_to_composer(page, [str(zip_path.resolve())])
                attached_ok = True
            except Exception:
                attached_ok = False

            if attached_ok:
                install_prompt = (
                    f"Tôi vừa đính kèm gói skill `{zip_path.name}` (Radar Kép Quét Page Reels + Hội Nhóm Phòng 1). "
                    "Hãy giải nén chính xác vào `~/workspace/custom-skills/fb_dual_trend_scout/` gồm đủ 3 file "
                    "(`skill.yaml`, `SKILL.md`, `references/command-guide.md`), xác minh tồn tại rồi trả lời ngắn gọn kèm `[SKILL_READY]`."
                )
            else:
                b64_zip = base64.b64encode(zip_path.read_bytes()).decode("ascii")
                install_prompt = (
                    "Hãy giải mã chuỗi Base64 ZIP dưới đây và giải nén vào `~/workspace/custom-skills/fb_dual_trend_scout/` "
                    "(gồm `skill.yaml`, `SKILL.md`, `references/command-guide.md`), sau đó xác nhận ngắn gọn kèm `[SKILL_READY]`:\n\n"
                    f"```base64\n{b64_zip}\n```"
                )

            baseline_msgs = await bridge._snapshot_assistant_texts(page)
            await bridge._type_and_submit_composer(
                page,
                install_prompt,
                submit=True,
                preserve_attachments=attached_ok,
            )
            await bridge._wait_for_assistant_completion(
                page,
                baseline_count=len(baseline_msgs),
                timeout_sec=150.0,
                on_progress=lambda p, m: _log_progress(p, m, ""),
            )
        finally:
            await sess.release_page(page, keep_open=True)

    print(f"[Muse Meta] Đang chạy Radar Kép ({mkt.upper()} · {mode})...", flush=True)
    res = await bridge.execute_5step_prompt_on_muse(
        account_id=acc,
        prompt=prompt,
        continue_thread_url="",
        visible=True,
        timeout_sec=420.0,
        require_marker="HALICHI_RADAR_JSON_V1",
        job_id=f"dual-radar-{mkt}-{int(datetime.now().timestamp())}",
        on_progress=_log_progress,
    )
    reply_text = str(res.get("assistant_reply") or "")
    OUTPUT_SCAN_DIR.mkdir(parents=True, exist_ok=True)
    raw_file = OUTPUT_SCAN_DIR / f"muse_{mkt}_{mode}_{datetime.now(VN_TZ).strftime('%Y%m%d_%H%M%S')}.md"
    raw_file.write_text(reply_text, encoding="utf-8")

    return ingest_raw_response(
        raw_text=reply_text,
        market=mkt,
        auto_push=auto_push,
        run_dispatcher=run_dispatcher,
        min_grade=min_grade,
        source_file=str(raw_file),
    )


def ingest_raw_response(
    raw_text: str,
    market: str,
    auto_push: bool = False,
    run_dispatcher: bool = False,
    min_grade: str = "A",
    source_file: str = "",
) -> dict[str, Any]:
    mkt = normalize_market(market)
    cfg = load_watchlist()
    th = cfg.get("thresholds") or {}
    payload = extract_radar_json(raw_text)
    raw_signals = payload.get("signals") or []
    if not isinstance(raw_signals, list):
        raise ValueError("Trường `signals` trong HALICHI_RADAR_JSON_V1 phải là mảng JSON.")

    scored = [score_radar_signal(s, mkt, th) for s in raw_signals if isinstance(s, dict)]
    scored.sort(key=lambda x: int(x.get("radar_score") or 0), reverse=True)
    save_info = save_signals_to_staff_draft(
        mkt,
        scored,
        source_note=f"Radar Kép Muse ({_today_str()}): {len(scored)} tín hiệu từ {source_file or 'Muse Meta'}.",
    )

    pushed: list[dict[str, Any]] = []
    if auto_push:
        pushed = push_qualified_signals_to_office(mkt, min_grade=min_grade, run_dispatcher=run_dispatcher)

    return {
        "ok": True,
        "market": mkt,
        "parsed_count": len(scored),
        "qualified_count": sum(1 for s in scored if GRADE_RANK.get(s["radar_grade"], 0) >= GRADE_RANK.get(min_grade.upper(), 3)),
        "draft": save_info,
        "pushed": pushed,
        "signals": scored,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="HALICHI Room 1 Dual-Radar Bridge (Muse Meta Page + Group Scout <-> Virtual Office 8787)"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("pack-skill", help="Đóng gói data/muse_skills/fb_dual_trend_scout.zip để nạp lên Muse Meta")

    p_stat = sub.add_parser("status", help="Kiểm tra trạng thái Profile Chrome Trạm Muse, Tiện ích & hàng đợi Radar")
    p_stat.add_argument("--account-id", default=DEFAULT_ROOM1_ACCOUNT_ID)

    p_setup = sub.add_parser("setup-browser", help="Mở cửa sổ Chrome riêng Trạm Muse với 3 tab đăng nhập (Muse, Tiện ích, Facebook)")
    p_setup.add_argument("--account-id", default=DEFAULT_ROOM1_ACCOUNT_ID)

    p_prompt = sub.add_parser("build-prompt", help="Sinh câu lệnh Radar Kép (Page + Hội Nhóm) chuẩn cho Muse Meta")
    p_prompt.add_argument("--market", default="vn", choices=["vn", "us"])
    p_prompt.add_argument("--mode", default="both", choices=["both", "pages", "groups"])
    p_prompt.add_argument("--out", default="", help="Đường dẫn file lưu prompt (tùy chọn)")

    p_ingest = sub.add_parser("ingest", help="Nạp & chấm điểm phản hồi Muse (.json hoặc .md) vào Phòng 1")
    p_ingest.add_argument("--market", default="vn", choices=["vn", "us"])
    p_ingest.add_argument("--input", required=True, help="File chứa phản hồi từ Muse Meta (.md hoặc .json)")
    p_ingest.add_argument("--min-grade", default="A", choices=["S", "A", "B"])
    p_ingest.add_argument("--auto-push", action="store_true", help="Tự tạo Key stage 0 trên Văn phòng ảo localhost:8787")
    p_ingest.add_argument("--run-staff", action="store_true", help="Chạy luôn Minh/Vân đẩy stage 0 -> 1 sau khi nạp")

    p_push = sub.add_parser("push-queue", help="Đẩy các tín hiệu đạt chuẩn trong nhap-dang-lam.json lên localhost:8787")
    p_push.add_argument("--market", default="vn", choices=["vn", "us"])
    p_push.add_argument("--min-grade", default="A", choices=["S", "A", "B"])
    p_push.add_argument("--run-staff", action="store_true", help="Chạy luôn Minh/Vân đẩy stage 0 -> 1 sau khi đẩy")

    p_live = sub.add_parser("run-muse", help="Chạy quét tự động trực tiếp trên Trạm Muse Meta (Playwright + Chrome)")
    p_live.add_argument("--market", default="vn", choices=["vn", "us"])
    p_live.add_argument("--mode", default="both", choices=["both", "pages", "groups"])
    p_live.add_argument("--account-id", default="", help="Mã profile Chrome Muse riêng (mặc định: dept_room1_minh/van)")
    p_live.add_argument("--no-install-skill", action="store_true")
    p_live.add_argument("--min-grade", default="A", choices=["S", "A", "B"])
    p_live.add_argument("--auto-push", action="store_true")
    p_live.add_argument("--run-staff", action="store_true")

    args = parser.parse_args()

    if args.cmd == "pack-skill":
        zpath = pack_dual_radar_skill()
        print(json.dumps({"ok": True, "zip_path": str(zpath), "size_bytes": zpath.stat().st_size}, ensure_ascii=False, indent=2))
        return

    if args.cmd == "status":
        print(json.dumps(inspect_radar_status(args.account_id), ensure_ascii=False, indent=2))
        return

    if args.cmd == "setup-browser":
        print(json.dumps(launch_setup_browser(args.account_id), ensure_ascii=False, indent=2))
        return

    if args.cmd == "build-prompt":
        prompt = build_radar_prompt(args.market, args.mode)
        if args.out:
            out_p = Path(args.out)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(prompt, encoding="utf-8")
            print(f"[OK] Đã xuất prompt Radar Kép ra: {out_p}")
        else:
            print(prompt)
        return

    if args.cmd == "ingest":
        in_p = Path(args.input)
        if not in_p.is_file():
            raise FileNotFoundError(f"Không tìm thấy file đầu vào: {in_p}")
        raw = in_p.read_text(encoding="utf-8")
        res = ingest_raw_response(
            raw_text=raw,
            market=args.market,
            auto_push=args.auto_push,
            run_dispatcher=args.run_staff,
            min_grade=args.min_grade,
            source_file=str(in_p),
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return

    if args.cmd == "push-queue":
        pushed = push_qualified_signals_to_office(
            market=args.market,
            min_grade=args.min_grade,
            run_dispatcher=args.run_staff,
        )
        print(json.dumps({"ok": True, "market": args.market, "pushed_count": len(pushed), "pushed": pushed}, ensure_ascii=False, indent=2))
        return

    if args.cmd == "run-muse":
        res = asyncio.run(
            run_live_muse_scan(
                market=args.market,
                mode=args.mode,
                account_id=args.account_id,
                install_skill=not args.no_install_skill,
                auto_push=args.auto_push,
                run_dispatcher=args.run_staff,
                min_grade=args.min_grade,
            )
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
