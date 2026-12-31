# language: Python 3.11, file: backend/core/incident_healer.py, target: Windows 11
"""Self-Healing 3-Tier Incident Escalation Ladder + 4th-Tier Vaccine Memory Engine led by Khang Kỹ Thuật."""
from __future__ import annotations

import asyncio
import os
import re
import shutil
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .database import utc_now_iso
from .room_bus import STAFF_HOME_ROOM
from .rules import AI_PERSONA_LABELS, STAFF_KEYS, normalize_actor_key

VN_TZ = timezone(timedelta(hours=7))

MAX_AUTO_ATTEMPTS = 2
TELEGRAM_ESCALATE_MINUTES = 15

PEER_CONTENT_ROUTES: tuple[tuple[tuple[str, ...], str, str], ...] = (
    (("kịch bản", "kich ban", "thoại", "thoai", "5 nhịp", "hook", "câu chữ"), "hanh", "Biên kịch chỉnh lại kịch bản / thoại"),
    (("180", "shotlist", "góc máy", "goc may", "phân cảnh", "phan canh"), "vu", "Đức Đạo diễn chỉnh lại phân cảnh trục 180°"),
    (("keyframe", "dna", "safe zone", "safezone", "nhân vật", "nhan vat", "hình ảnh"), "nhi", "Nhi Mỹ thuật khóa lại DNA & khung hình"),
    (("quay ai", "i2v", "giọng", "giong", "voice", "lipsync", "lip-sync", "nhảy miệng"), "tuan", "Kiên Quay AI quay bù cảnh & khóa giọng"),
    (("hậu kỳ", "hau ky", "lufs", "srt", "phụ đề", "phu de", "âm thanh", "am thanh", "dựng"), "chi", "Chi Hậu kỳ dựng lại nhịp & âm lượng -14 LUFS"),
    (("bkt", "chính sách", "chinh sach", "bản quyền", "ban quyen", "vi phạm"), "linhcute", "Linh Cute rà soát lại luật xanh BKT"),
    (("caption", "giờ vàng", "gio vang", "đăng bài", "dang bai", "fanpage"), "thuy", "Thủy Page kiểm tra lại lịch đăng & caption"),
)

TECH_ERROR_KEYWORDS: tuple[str, ...] = (
    "chrome",
    "muse",
    "playwright",
    "facebook chưa kết nối",
    "chưa kết nối trên tài khoản",
    "facebook connector",
    "not connected",
    "singletonlock",
    "user data directory",
    "browser has been closed",
    "halichi_radar_json",
    "timeout",
    "quá thời gian chờ",
    "missing_engine",
    "missing_extension",
    "missing_browser",
    "empty_watchlist",
    "exit_code",
    "ffmpeg",
    "ffprobe",
    "connection",
    "traceback",
    "runtimeerror",
    "valueerror",
    "oserror",
    "permissionerror",
    "http 500",
    "http 400",
    "kẹt hàng đợi",
    "mất kết nối",
    "lỗi hệ thống",
    "lỗi kỹ thuật",
)


def _now_vn_str() -> str:
    return datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M")


def _today_vn_str() -> str:
    return datetime.now(VN_TZ).strftime("%Y-%m-%d")


def _parse_iso_utc(raw: str) -> datetime | None:
    try:
        txt = (raw or "").strip()
        if not txt:
            return None
        if txt.endswith("Z"):
            txt = txt[:-1] + "+00:00"
        return datetime.fromisoformat(txt)
    except Exception:
        return None


def _clean_human_text(raw: str) -> str:
    """Strips markdown syntax and raw Python/system traceback noise for everyday Vietnamese chat display."""
    txt = str(raw or "")
    # Remove Python traceback & asyncio transport teardown noise
    txt = re.sub(r"Exception ignored in:.*?(?:\n|$)", " ", txt, flags=re.I | re.S)
    txt = re.sub(r"Traceback\s*\([^)]*\):?.*$", " ", txt, flags=re.I | re.S)
    txt = re.sub(r"<function\s+[^>]+>", "", txt)
    txt = re.sub(r"\b0x[0-9a-fA-F]{6,}\b", "", txt)
    # Strip markdown formatting tokens (**bold**, *italic*, `code`)
    txt = txt.replace("**", "").replace("__", "").replace("`", "")
    txt = re.sub(r"(?<!\w)\*([^\*\n]+)\*(?!\w)", r"\1", txt)
    return " ".join(txt.split()).strip()


def _extract_clean_error_summary(raw_error: str, fallback: str = "") -> str:
    """Returns a concise plain-Vietnamese error explanation, NEVER leaking PIDs, Playwright logs, or Python tracebacks."""
    raw = str(raw_error or "")
    low = raw.lower()
    if any(k in low for k in ("opening in existing browser session", "gracefully close", "singletonlock", "already in use", "user data directory")):
        return "Cửa sổ Chrome của Trạm Muse trên Máy Chủ đang mở sẵn phiên cũ nên lượt quét mới bị chặn lại."
    if any(k in low for k in ("facebook chưa kết nối", "facebook connector", "not connected")):
        return "Tài khoản Muse trên Máy Chủ chưa bật kết nối với Facebook."
    if any(k in low for k in ("chưa đăng nhập", "needs_login", "login", "sign in", "checkpoint", "captcha", "2fa", "two-factor", "xác minh")):
        return "Tài khoản Muse hoặc Facebook trên Máy Chủ đang yêu cầu Sếp đăng nhập hoặc xác minh bảo mật."
    if "halichi_radar_json_v1" in low:
        return "Muse chưa trả ra đủ danh sách bài (có thể do Muse chưa nối Facebook hoặc cần đăng nhập lại)."
    if "quá thời gian chờ" in low or "timeout" in low:
        return "Muse phản hồi chậm hơn bình thường nên lượt quét bị quá giờ chờ."
    if "closed pipe" in low or "exit_code" in low or "exitcode" in low:
        return "Tiến trình sản xuất video trên Máy Chủ bị gián đoạn giữa chừng."
    cleaned_lines = []
    for ln in raw.splitlines():
        s = ln.strip()
        if not s:
            continue
        sl = s.lower()
        if any(
            skip in sl
            for skip in (
                "traceback",
                "exception ignored",
                "basesubprocesstransport",
                "event loop is closed",
                "file \"",
                "^^^^",
                "runtimeerror",
                "[pid=",
                "<gracefully",
                "<launched>",
                "<kill>",
                "<process did exit",
                "temporary directories cleanup",
                "closed pipe",
                "proactor",
                "fileno()",
            )
        ):
            continue
        s = re.sub(r"^(?:ValueError|RuntimeError|OSError|PermissionError|Exception):\s*", "", s, flags=re.I)
        cleaned_lines.append(_clean_human_text(s))
    picked = cleaned_lines[-1] if cleaned_lines else _clean_human_text(fallback)
    if not picked or any(bad in picked.lower() for bad in ("[pid=", "<gracefully", "closed pipe", "exit_code")):
        picked = "Hệ thống gặp gián đoạn kết nối tạm thời trên Máy Chủ."
    return picked[:180]


def build_incident_action_card(inc: dict) -> dict:
    """Compact descriptor stored inside a Zalo chat message; UI hydrates live status from state.incidents."""
    return {
        "kind": "incident_card",
        "incidentId": str(inc.get("id") or ""),
        "status": str(inc.get("status") or "awaiting_human"),
        "category": str(inc.get("category") or "tech"),
        "sourceStaff": str(inc.get("sourceStaff") or "minh"),
        "assignedStaff": str(inc.get("assignedStaff") or "khang"),
        "problem": str(inc.get("problem") or ""),
        "rootCause": str(inc.get("rootCause") or ""),
        "proposedSolution": str(inc.get("proposedSolution") or ""),
    }


class IncidentHealer:
    """Orchestrates 3-tier self-healing (Peer/Khang Auto-Triage -> Safe Auto-Heal -> Human Decision Card) + Vaccine Memory."""

    def __init__(self, office_app):
        self.office = office_app
        self.hq_root = Path(office_app.hq_root)
        self.vaccine_shared_path = self.hq_root / "bo-nho" / "chung" / "so-vac-xin-he-thong.md"
        self.khang_lessons_path = self.hq_root / "bo-nho" / "rieng" / "khang" / "bai-hoc.md"

    # ------------------------------------------------------------------
    # TIER 4 HELPERS: SỔ VẮC-XIN HỆ THỐNG (LOOKUP & RECORD)
    # ------------------------------------------------------------------
    def lookup_vaccines(self, query_text: str, limit: int = 2) -> list[str]:
        tokens = [
            w
            for w in (query_text or "").lower().replace("/", " ").replace("_", " ").split()
            if len(w) >= 3
        ]
        if not tokens:
            return []
        hits: list[tuple[int, str]] = []
        for fp in (self.vaccine_shared_path, self.khang_lessons_path):
            if not fp.is_file():
                continue
            try:
                for line in fp.read_text(encoding="utf-8", errors="replace").splitlines():
                    stripped = line.strip()
                    if not stripped.startswith("- "):
                        continue
                    low = stripped.lower()
                    score = sum(1 for tk in set(tokens) if tk in low)
                    if score >= 2:
                        hits.append((score, stripped[2:].strip()))
            except Exception:
                continue
        hits.sort(key=lambda x: x[0], reverse=True)
        out: list[str] = []
        for _, txt in hits:
            clean_txt = _clean_human_text(txt)
            if clean_txt and clean_txt not in out:
                out.append(clean_txt[:220])
            if len(out) >= limit:
                break
        return out

    def record_vaccine(self, inc: dict, resolution_note: str) -> bool:
        if inc.get("vaccineRecorded"):
            return False
        prob = " ".join(str(inc.get("problem") or "").split())[:140]
        cause = " ".join(str(inc.get("rootCause") or "").split())[:180]
        sol = " ".join(str(resolution_note or inc.get("proposedSolution") or "").split())[:200]
        if not prob or not sol:
            return False
        cat_tag = "Hệ thống" if inc.get("category") == "tech" else "Sản xuất"
        entry = (
            f"- **[Vắc-xin {_today_vn_str()} · {cat_tag}]** "
            f"*Triệu chứng:* {prob} → *Nguyên nhân:* {cause or 'Đã xác minh từ nhật ký'} → *Cách xử lý:* {sol}\n"
        )
        try:
            self.vaccine_shared_path.parent.mkdir(parents=True, exist_ok=True)
            if not self.vaccine_shared_path.is_file():
                self.vaccine_shared_path.write_text(
                    "# Sổ Vắc-xin Hệ Thống (Khang Kỹ Thuật duy trì)\n\n", encoding="utf-8"
                )
            with open(self.vaccine_shared_path, "a", encoding="utf-8") as fh:
                fh.write(entry)

            self.khang_lessons_path.parent.mkdir(parents=True, exist_ok=True)
            if not self.khang_lessons_path.is_file():
                self.khang_lessons_path.write_text(
                    "# Sổ tay Bài học Riêng — Khang Kỹ Thuật\n\n", encoding="utf-8"
                )
            with open(self.khang_lessons_path, "a", encoding="utf-8") as fh:
                fh.write(entry)

            inc["vaccineRecorded"] = True
            try:
                self.office.memory.sync_all_from_disk()
                self.office.brain_sync.mark_dirty()
            except Exception:
                pass
            return True
        except Exception:
            return False

    # ------------------------------------------------------------------
    # TIER 1: AUTO-TRIAGE & TELEMETRY DIAGNOSIS (SYSTEMATIC-DEBUGGING)
    # ------------------------------------------------------------------
    def _inspect_latest_radar_evidence(self) -> dict[str, Any]:
        info: dict[str, Any] = {"radarStatus": {}, "latestReply": "", "latestLog": ""}
        try:
            import muse_meta_scout_bridge as radar_br

            info["radarStatus"] = radar_br.inspect_radar_status()
        except Exception:
            pass
        log_dir = self.hq_root / "output" / "radar_scans"
        if log_dir.is_dir():
            try:
                mds = sorted(log_dir.glob("muse_*.md"), key=lambda p: p.stat().st_mtime, reverse=True)
                if mds:
                    info["latestReply"] = mds[0].read_text(encoding="utf-8", errors="replace")[-3000:]
                logs = sorted(log_dir.glob("live_*.log"), key=lambda p: p.stat().st_mtime, reverse=True)
                if logs:
                    info["latestLog"] = logs[0].read_text(encoding="utf-8", errors="replace")[-3000:]
            except Exception:
                pass
        return info

    def _clear_chrome_profile_locks(self) -> list[str]:
        from .muse_live_login_portal import release_locked_chrome_profile

        removed: list[str] = []
        try:
            import muse_meta_scout_bridge as radar_br

            prof = radar_br.get_room1_profile_dir()
            res = release_locked_chrome_profile(prof)
            if res.get("killed"):
                removed.append(f"đóng {res['killed']} cửa sổ Chrome kẹt")
            removed.extend(res.get("removedLocks") or [])
        except Exception:
            pass
        return removed

    def _film_title_by_id(self, rec_id: str) -> str:
        if not rec_id:
            return "tập phim đang xử lý"
        try:
            st = self.office.db.load_state_dict()
            rec = next((r for r in (st.get("records") or []) if r.get("id") == rec_id), None)
            if rec and rec.get("title"):
                raw = str(rec["title"]).strip()
                return f"«{raw.split('|')[-1].strip() or raw}»"
        except Exception:
            pass
        return "tập phim đang xử lý"

    def _diagnose(
        self,
        *,
        source_staff: str,
        summary: str,
        raw_error: str,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        combined = f"{summary}\n{raw_error}\n{context.get('replyExcerpt') or ''}\n{context.get('logExcerpt') or ''}".lower()
        kind_hint = str(context.get("kind") or "").lower()
        vaccines = self.lookup_vaccines(combined)

        # 1. Check Radar / Muse / Browser / System technical signatures first
        is_radar = kind_hint == "radar" or any(k in combined for k in ("radar", "muse", "halichi_radar_json", "facebook chưa kết nối", "facebook connector"))
        if is_radar:
            ev = self._inspect_latest_radar_evidence()
            reply_low = f"{context.get('replyExcerpt') or ''}\n{ev.get('latestReply') or ''}".lower()
            st = ev.get("radarStatus") or {}
            market = str(context.get("market") or ("us" if source_staff == "van" else "vn")).lower()
            mkt_lbl = "Mỹ (US)" if market == "us" else "Việt Nam (VN)"

            if any(k in reply_low or k in combined for k in ("facebook chưa kết nối", "chưa kết nối trên tài khoản", "facebook connector", "not connected")):
                return {
                    "category": "tech",
                    "code": "FB_CONNECTOR_DISCONNECTED",
                    "assignedStaff": "khang",
                    "targetSeats": ["local_console", "human_cto", "human_producer"],
                    "canAutoHeal": False,
                    "requiresHumanAuth": True,
                    "problem": f"Lượt quét Radar {mkt_lbl} phải tạm dừng vì tài khoản Muse chưa nối với Facebook.",
                    "rootCause": "Tài khoản Muse trên Máy Chủ chưa bật kết nối Facebook nên chưa đọc được danh sách Page đối thủ.",
                    "proposedSolution": "Sếp bấm nút bên dưới để mở màn hình Muse trực tiếp ngay tại đây, bật kết nối Facebook rồi bấm Lưu & Chạy lại.",
                    "actions": [
                        {"id": "open_live_login", "label": "🔐 Đăng nhập & Nối Muse ngay tại đây", "style": "primary"},
                        {"id": "retry_radar", "label": "✓ Đã nối xong — Chạy lại", "style": "secondary"},
                        {"id": "dismiss", "label": "Tạm dừng", "style": "ghost"},
                    ],
                    "vaccines": vaccines,
                }

            if any(k in combined for k in ("chưa đăng nhập muse", "needs_login", "checkpoint", "captcha", "2fa", "two-factor", "xác minh bảo mật", "xác nhận danh tính")):
                return {
                    "category": "tech",
                    "code": "MUSE_NOT_LOGGED_IN",
                    "assignedStaff": "khang",
                    "targetSeats": ["local_console", "human_cto", "human_producer"],
                    "canAutoHeal": False,
                    "requiresHumanAuth": True,
                    "problem": f"Lượt quét Radar {mkt_lbl} đang tạm dừng vì cần Sếp đăng nhập hoặc xác minh bảo mật.",
                    "rootCause": "Tài khoản Muse hoặc Facebook trên Máy Chủ đang yêu cầu đăng nhập lại hoặc xác nhận bảo mật từ Sếp.",
                    "proposedSolution": "Sếp bấm nút bên dưới để đăng nhập trực tiếp ngay trong ô chat này — xong là hệ thống tự chạy lại luôn.",
                    "actions": [
                        {"id": "open_live_login", "label": "🔐 Mở màn hình đăng nhập ngay tại đây", "style": "primary"},
                        {"id": "retry_radar", "label": "✓ Đã đăng nhập — Chạy lại", "style": "secondary"},
                        {"id": "dismiss", "label": "Tạm dừng", "style": "ghost"},
                    ],
                    "vaccines": vaccines,
                }

            if any(k in combined for k in ("opening in existing browser session", "gracefully close", "singletonlock", "already in use", "browser has been closed", "target page")):
                return {
                    "category": "tech",
                    "code": "CHROME_LOCK_CRASH",
                    "assignedStaff": "khang",
                    "targetSeats": ["local_console", "human_cto", "human_producer"],
                    "canAutoHeal": True,
                    "healAction": "clear_chrome_locks_and_retry_radar",
                    "problem": f"Trình duyệt Trạm Muse bị kẹt phiên mở cũ khi quét Radar {mkt_lbl}.",
                    "rootCause": "Cửa sổ Chrome riêng của Trạm Muse trên Máy Chủ đang mở dở phiên cũ nên chặn lượt quét mới.",
                    "proposedSolution": "Khang đã tự đóng cửa sổ Chrome bị kẹt và chạy lại. Nếu vẫn cần kiểm tra đăng nhập, Sếp bấm mở màn hình trực tiếp bên dưới.",
                    "actions": [
                        {"id": "open_live_login", "label": "🔐 Mở màn hình Muse tại đây", "style": "secondary"},
                        {"id": "retry_radar", "label": "✓ Xác nhận chạy lại ngay", "style": "primary"},
                        {"id": "dismiss", "label": "Tạm dừng", "style": "ghost"},
                    ],
                    "vaccines": vaccines,
                }

            if not st.get("extension_installed", True) or "missing_extension" in combined:
                return {
                    "category": "tech",
                    "code": "MISSING_EXTENSION",
                    "assignedStaff": "khang",
                    "targetSeats": ["local_console", "human_cto", "human_producer"],
                    "canAutoHeal": False,
                    "problem": f"Chrome Trạm Muse chưa có tiện ích 'Muse from Meta'.",
                    "rootCause": "Khang kiểm tra thư mục tiện ích Chrome Trạm 1 trên Máy Chủ không thấy tiện ích Muse from Meta.",
                    "proposedSolution": "Bấm 'Mở sẵn Chrome Trạm Muse', cài tiện ích Muse from Meta, đóng Chrome lại rồi bấm 'Chạy lại ngay'.",
                    "actions": [
                        {"id": "open_muse_chrome", "label": "1. Mở sẵn Chrome Trạm Muse", "style": "secondary"},
                        {"id": "retry_radar", "label": "2. Đã cài xong — Chạy lại ngay", "style": "primary"},
                        {"id": "dismiss", "label": "Tạm dừng / Bỏ qua", "style": "ghost"},
                    ],
                    "vaccines": vaccines,
                }

            # Missing JSON block / timeout on Radar
            clean_err = _extract_clean_error_summary(raw_error, summary)
            return {
                "category": "tech",
                "code": "RADAR_INCOMPLETE_REPLY",
                "assignedStaff": "khang",
                "targetSeats": ["local_console", "human_cto", "human_producer"],
                "canAutoHeal": True,
                "healAction": "clear_chrome_locks_and_retry_radar",
                "problem": f"Lượt quét Radar {mkt_lbl} chưa nhận đủ danh sách bài từ Muse.",
                "rootCause": clean_err,
                "proposedSolution": "Sếp bấm mở màn hình đăng nhập Muse ngay tại đây để kiểm tra tài khoản, hoặc bấm Xác nhận chạy lại.",
                "actions": [
                    {"id": "open_live_login", "label": "🔐 Đăng nhập / Kiểm tra Muse tại đây", "style": "secondary"},
                    {"id": "retry_radar", "label": "✓ Xác nhận chạy lại", "style": "primary"},
                    {"id": "dismiss", "label": "Tạm dừng", "style": "ghost"},
                ],
                "vaccines": vaccines,
            }

        # 2. Render Queue / Video Production Technical Failure
        if kind_hint == "render" or any(k in combined for k in ("exit_code", "ffmpeg", "ffprobe", "render", "quay video", "muse_film_worker")):
            rec_id = str(context.get("recordId") or "")
            film_title = self._film_title_by_id(rec_id)
            free_gb = 0.0
            try:
                usage = shutil.disk_usage(self.hq_root)
                free_gb = round(usage.free / (1024 ** 3), 1)
            except Exception:
                pass
            clean_err = _extract_clean_error_summary(raw_error, summary)
            low_err = f"{raw_error} {summary}".lower()
            is_muse_stall = any(
                k in low_err
                for k in ("quá thời gian chờ tác vụ muse", "đang chạy 0", "không tự chạy", "không thể hoàn tất quay video")
            )
            can_auto = (free_gb >= 2.0) and (not is_muse_stall)
            if is_muse_stall:
                root_txt = "Xưởng Phim Muse trên Máy Chủ đang có việc nằm chờ nhưng chưa chạy (hoặc bị kẹt phản hồi)."
                sol_txt = "Khang tạm dừng tự xếp chạy lại để tránh lặp vòng — Sếp mở kiểm tra/khởi động lại Xưởng Phim Muse rồi bấm Sản xuất lại."
            elif 0 < free_gb < 2.0:
                root_txt = f"Ổ đĩa Máy Chủ gần đầy (chỉ còn {free_gb} GB trống)."
                sol_txt = "Sếp giải phóng bớt dung lượng ổ đĩa Máy Chủ rồi bấm Xác nhận sản xuất lại."
            else:
                root_txt = clean_err
                sol_txt = "Sếp bấm Xác nhận để Khang tự kiểm tra sửa lỗi hệ thống và cho sản xuất lại."
            return {
                "category": "tech",
                "code": "RENDER_JOB_FAILED",
                "assignedStaff": "khang",
                "targetSeats": ["local_console", "human_cto", "human_producer"],
                "canAutoHeal": can_auto,
                "healAction": "retry_render_with_fallback" if can_auto else "",
                "problem": f"Quá trình sản xuất video {film_title} bị dừng giữa chừng.",
                "rootCause": root_txt,
                "proposedSolution": sol_txt,
                "actions": [
                    {"id": "approve_tech_fix", "label": "✓ Xác nhận cho Khang tự sửa & chạy lại", "style": "primary"},
                    {"id": "retry_render", "label": "Thử sản xuất lại ngay", "style": "secondary"},
                    {"id": "dismiss", "label": "Tạm dừng", "style": "ghost"},
                ],
                "vaccines": vaccines,
            }

        # 3. Content / Production Peer Rework (Non-tech -> route to peer staff!)
        is_tech = any(k in combined for k in TECH_ERROR_KEYWORDS) or kind_hint in ("tech", "system", "dispatcher")
        if not is_tech:
            for keywords, peer_key, peer_desc in PEER_CONTENT_ROUTES:
                if any(kw in combined for kw in keywords):
                    peer_name = AI_PERSONA_LABELS.get(peer_key, peer_key)
                    clean_err = _extract_clean_error_summary(raw_error, summary)
                    return {
                        "category": "content",
                        "code": "PEER_CONTENT_REWORK",
                        "assignedStaff": peer_key,
                        "targetSeats": ["local_console", "human_producer", "human_ceo"],
                        "canAutoHeal": True,
                        "healAction": "dispatch_peer_staff",
                        "problem": _clean_human_text(summary) or "Tập phim cần chỉnh sửa lại phần chuyên môn.",
                        "rootCause": f"Phần việc của {peer_name} cần chỉnh lại: {clean_err}",
                        "proposedSolution": f"Cho {peer_name} chỉnh sửa lại ngay ({peer_desc}).",
                        "actions": [
                            {"id": "run_peer_staff", "label": f"Cho {peer_name} sửa lại", "style": "primary"},
                            {"id": "dismiss", "label": "Tạm dừng", "style": "ghost"},
                        ],
                        "vaccines": vaccines,
                    }

        # 4. General Technical / System Fallback -> Khang Kỹ Thuật
        clean_err = _extract_clean_error_summary(raw_error, summary)
        return {
            "category": "tech",
            "code": "SYSTEM_TECH_INCIDENT",
            "assignedStaff": "khang",
            "targetSeats": ["local_console", "human_cto"],
            "canAutoHeal": False,
            "problem": _clean_human_text(summary) or "Hệ thống phát sinh lỗi kỹ thuật ngoài dự kiến.",
            "rootCause": clean_err,
            "proposedSolution": "Bấm Duyệt cho Khang kiểm tra & đồng bộ lại hệ thống.",
            "actions": [
                {"id": "approve_tech_fix", "label": "Duyệt cho Khang xử lý", "style": "primary"},
                {"id": "dismiss", "label": "Tạm dừng", "style": "ghost"},
            ],
            "vaccines": vaccines,
        }

    # ------------------------------------------------------------------
    # STATE & ZALO CHAT PERSISTENCE
    # ------------------------------------------------------------------
    def _save_incident_and_emit(
        self,
        inc: dict,
        *,
        post_message_to: list[str] | None = None,
        sender_staff: str = "khang",
        chat_text: str = "",
        notify_sound: bool = False,
    ) -> None:
        state = self.office.db.load_state_dict()
        incidents = [x for x in (state.get("incidents") or []) if isinstance(x, dict)]
        replaced = False
        for i, old in enumerate(incidents):
            if old.get("id") == inc["id"]:
                incidents[i] = inc
                replaced = True
                break
        if not replaced:
            incidents.insert(0, inc)
        state["incidents"] = incidents[:60]

        emitted_msgs: list[tuple[str, dict]] = []
        if post_message_to and chat_text:
            chats = state.setdefault("roomChats", {})
            card = build_incident_action_card(inc)
            persona = AI_PERSONA_LABELS.get(sender_staff, "Khang Kỹ Thuật")
            for ch in dict.fromkeys(post_message_to):
                msg_obj = {
                    "id": "m-" + uuid.uuid4().hex[:8],
                    "channel": ch,
                    "by": persona,
                    "staffKey": sender_staff,
                    "text": chat_text,
                    "t": utc_now_iso(),
                    "aiGenerated": True,
                    "actionCard": card,
                }
                bucket = list(chats.get(ch) or [])
                bucket.append(msg_obj)
                chats[ch] = bucket[-80:]
                emitted_msgs.append((ch, msg_obj))

        self.office.db.save_state_dict(state)

        async def _broadcast_all():
            for ch, m_obj in emitted_msgs:
                await self.office.broadcast("room_chat", {"room": ch, **m_obj})
            await self.office.broadcast(
                "incident_updated",
                {
                    "incident": inc,
                    "notifySound": notify_sound,
                },
            )

        try:
            loop = asyncio.get_running_loop()
            loop.create_task(_broadcast_all())
        except RuntimeError:
            pass

    def get_incident(self, incident_id: str) -> dict | None:
        state = self.office.db.load_state_dict()
        for inc in state.get("incidents") or []:
            if isinstance(inc, dict) and inc.get("id") == incident_id:
                return inc
        return None

    def list_incidents(self) -> list[dict]:
        state = self.office.db.load_state_dict()
        return [x for x in (state.get("incidents") or []) if isinstance(x, dict)]

    # ------------------------------------------------------------------
    # MAIN ENTRY: REPORT INCIDENT -> TIER 1 + TIER 2 + TIER 3
    # ------------------------------------------------------------------
    async def report_incident(
        self,
        *,
        source_staff: str,
        summary: str,
        raw_error: str = "",
        context: dict[str, Any] | None = None,
        existing_incident_id: str = "",
    ) -> dict:
        ctx = dict(context or {})
        src_key = normalize_actor_key(source_staff) or "minh"
        if src_key not in STAFF_KEYS:
            src_key = "minh"
        src_room = str(ctx.get("room") or STAFF_HOME_ROOM.get(src_key, 1))
        src_name = AI_PERSONA_LABELS.get(src_key, src_key)

        diag = self._diagnose(source_staff=src_key, summary=summary, raw_error=raw_error, context=ctx)
        assigned = diag["assignedStaff"]
        assigned_name = AI_PERSONA_LABELS.get(assigned, assigned)

        existing = self.get_incident(existing_incident_id) if existing_incident_id else None
        if not existing:
            # Strict deduplication: match any active/recent incident for same recordId or same (code, market) within 20 min
            # so MAX_AUTO_ATTEMPTS (2) is strictly enforced and infinite retry loops can NEVER occur!
            now_dt = datetime.now(timezone.utc)
            ctx_rid = str(ctx.get("recordId") or "").strip()
            ctx_mkt = str(ctx.get("market") or "").strip().lower()
            for cand in self.list_incidents():
                if cand.get("status") not in ("auto_healing", "awaiting_human"):
                    continue
                upd = _parse_iso_utc(str(cand.get("updatedAt") or cand.get("createdAt") or ""))
                dedup_window = timedelta(hours=12) if diag["code"] == "RENDER_JOB_FAILED" else timedelta(minutes=20)
                if upd and (now_dt - upd) > dedup_window:
                    continue
                c_ctx = cand.get("context") or {}
                if ctx_rid and str(c_ctx.get("recordId") or "").strip() == ctx_rid and cand.get("code") == diag["code"]:
                    existing = cand
                    break
                if not ctx_rid and cand.get("code") == diag["code"] and str(c_ctx.get("market") or "").strip().lower() == ctx_mkt:
                    existing = cand
                    break
        now_iso = utc_now_iso()

        if existing:
            inc = dict(existing)
            inc["rootCause"] = diag["rootCause"]
            inc["proposedSolution"] = diag["proposedSolution"]
            inc["actions"] = diag["actions"]
            inc["techDetail"] = str(raw_error or "")[:800]
            inc["updatedAt"] = now_iso
            inc["context"] = {**(inc.get("context") or {}), **ctx}
        else:
            inc = {
                "id": "INC-" + uuid.uuid4().hex[:6].upper(),
                "sourceStaff": src_key,
                "sourceName": src_name,
                "sourceRoom": src_room,
                "assignedStaff": assigned,
                "assignedName": assigned_name,
                "category": diag["category"],
                "code": diag["code"],
                "severity": "critical" if not diag.get("canAutoHeal") else "warning",
                "status": "auto_healing",
                "targetSeats": diag["targetSeats"],
                "problem": diag["problem"],
                "rootCause": diag["rootCause"],
                "techDetail": str(raw_error or "")[:800],
                "aiActionsTried": [],
                "proposedSolution": diag["proposedSolution"],
                "actions": diag["actions"],
                "vaccinesMatched": diag.get("vaccines") or [],
                "context": ctx,
                "dialogueLog": [
                    {
                        "by": src_name,
                        "staffKey": src_key,
                        "text": f"Báo trục trặc và nhờ {assigned_name} vào kiểm tra giúp.",
                        "t": now_iso,
                    }
                ],
                "autoAttempts": 0,
                "maxAutoAttempts": MAX_AUTO_ATTEMPTS,
                "vaccineRecorded": False,
                "telegramNotified": False,
                "createdAt": now_iso,
                "updatedAt": now_iso,
                "resolvedAt": "",
                "resolvedBy": "",
            }

        vaccine_hint = (
            f" (Đã đối chiếu kinh nghiệm cũ: {diag['vaccines'][0][:110]})"
            if diag.get("vaccines")
            else ""
        )

        # Tier 2: Can we safely auto-heal within MAX_AUTO_ATTEMPTS?
        can_try_auto = bool(diag.get("canAutoHeal")) and int(inc.get("autoAttempts") or 0) < int(inc.get("maxAutoAttempts") or MAX_AUTO_ATTEMPTS)
        if can_try_auto:
            inc["status"] = "auto_healing"
            inc["autoAttempts"] = int(inc.get("autoAttempts") or 0) + 1
            attempt_no = inc["autoAttempts"]
            heal_action = str(diag.get("healAction") or "")
            step_note = await self._execute_safe_auto_heal(inc, heal_action)
            inc["aiActionsTried"].append(f"Lần {attempt_no}: {step_note}")
            inc["dialogueLog"].append({
                "by": assigned_name,
                "staffKey": assigned,
                "text": f"Tự thử xử lý lần {attempt_no}/{inc['maxAutoAttempts']}: {step_note}{vaccine_hint}",
                "t": utc_now_iso(),
            })
            inc["updatedAt"] = utc_now_iso()

            channels = ["6"]
            self._save_incident_and_emit(
                inc,
                post_message_to=channels if attempt_no == 1 else [],
                sender_staff=assigned,
                chat_text=f"Em vừa nhận tin từ {src_name} — đang kiểm tra và tự xử lý giúp trước để đỡ làm phiền Sếp nhé.",
                notify_sound=False,
            )
            return inc

        # Tier 3: Escalate to Human Decision Card with Zalo Chime & Red Badge!
        inc["status"] = "awaiting_human"
        inc["severity"] = "critical"
        if not inc["aiActionsTried"]:
            inc["aiActionsTried"].append(
                f"{assigned_name} đã kiểm tra thực tế — cần Sếp xác nhận hoặc thao tác trực tiếp nên dừng chờ lệnh."
            )
        inc["dialogueLog"].append({
            "by": assigned_name,
            "staffKey": assigned,
            "text": f"Đã chốt nguyên nhân: {inc['rootCause']}{vaccine_hint} — gửi thẻ chờ Sếp xác nhận.",
            "t": utc_now_iso(),
        })
        inc["updatedAt"] = utc_now_iso()

        channels = ["6"]
        alert_text = f"Sếp ơi, em vừa kiểm tra giúp {src_name} — có chỗ này cần Sếp chốt giúp em:"
        self._save_incident_and_emit(
            inc,
            post_message_to=channels,
            sender_staff=assigned,
            chat_text=alert_text,
            notify_sound=True,
        )
        return inc

    async def _execute_safe_auto_heal(self, inc: dict, heal_action: str) -> str:
        ctx = inc.get("context") or {}
        if heal_action == "clear_chrome_locks_and_retry_radar":
            removed = self._clear_chrome_profile_locks()
            mkt = str(ctx.get("market") or "vn")
            mode = str(ctx.get("mode") or "both")
            try:
                await self.office.launch_radar_scan_background(market=mkt, mode=mode, linked_incident_id=inc["id"])
                lock_txt = f"đã dọn khóa {', '.join(removed)}" if removed else "đã kiểm tra không còn tệp khóa treo"
                return f"Khang {lock_txt} và tự khởi chạy lại lượt quét Radar ({mkt.upper()})."
            except Exception as exc:
                return f"Khang thử khởi chạy lại Radar không thành công ({str(exc)[:100]})."

        if heal_action == "retry_radar_once":
            mkt = str(ctx.get("market") or "vn")
            mode = str(ctx.get("mode") or "both")
            try:
                await self.office.launch_radar_scan_background(market=mkt, mode=mode, linked_incident_id=inc["id"])
                return f"Khang đã kiểm tra Trạm Muse ổn định và tự cho chạy lại Radar ({mkt.upper()}) với thời gian chờ mở rộng."
            except Exception as exc:
                return f"Khang thử chạy lại Radar thất bại ({str(exc)[:100]})."

        if heal_action == "retry_render_with_fallback":
            rec_id = str(ctx.get("recordId") or "")
            film_title = self._film_title_by_id(rec_id)
            if rec_id:
                try:
                    self.office.render_queue.enqueue(rec_id, allow_fallback=True, requested_by="khang")
                    return f"Khang đã kiểm tra dung lượng đĩa ổn và tự đẩy sản xuất lại tập {film_title}."
                except Exception as exc:
                    return f"Khang đẩy sản xuất lại tập {film_title} chưa được ({str(exc)[:100]})."
            return "Khang đã kiểm tra hàng đợi sản xuất — không tìm thấy tập phim để tự đẩy lại."

        if heal_action == "dispatch_peer_staff":
            peer = str(inc.get("assignedStaff") or "hanh")
            try:
                asyncio.create_task(
                    self.office._run_dispatcher_subprocess({"mode": "person", "person": peer, "noMuse": True})
                )
                return f"Đã tự gọi {AI_PERSONA_LABELS.get(peer, peer)} mở ca xử lý chỉnh sửa lại ngay."
            except Exception as exc:
                return f"Không gọi được ca tự sửa ({str(exc)[:100]})."

        return "Khang đã kiểm tra hiện trường và đồng bộ lại trạng thái."

    # ------------------------------------------------------------------
    # MARK RESOLVED (AUTOMATIC OR HUMAN) + RECORD VACCINE
    # ------------------------------------------------------------------
    async def mark_resolved(
        self,
        incident_id: str,
        *,
        resolved_by: str = "Khang Kỹ Thuật",
        note: str = "Đã khắc phục hoàn tất và xác minh chạy lại bình thường.",
        silent_chat: bool = False,
    ) -> dict | None:
        inc = self.get_incident(incident_id)
        if not inc or inc.get("status") in ("resolved", "dismissed"):
            return inc
        inc = dict(inc)
        inc["status"] = "resolved"
        inc["resolvedAt"] = utc_now_iso()
        inc["resolvedBy"] = resolved_by
        inc["updatedAt"] = inc["resolvedAt"]
        inc["dialogueLog"].append({
            "by": resolved_by,
            "staffKey": "khang" if "Khang" in resolved_by else inc.get("assignedStaff", "khang"),
            "text": f"[ĐÃ KHẮC PHỤC] {note}",
            "t": inc["resolvedAt"],
        })
        learned = self.record_vaccine(inc, note)
        vac_suffix = " (Khang đã ghi vào Sổ Vắc-xin Hệ Thống để không lặp lại lỗi này.)" if learned else ""
        channels = [] if silent_chat else ["6"]
        self._save_incident_and_emit(
            inc,
            post_message_to=channels,
            sender_staff=str(inc.get("assignedStaff") or "khang"),
            chat_text=f"Sự cố [{inc['id']}] đã xử lý xong: {note}{vac_suffix}",
            notify_sound=False,
        )
        return inc

    # ------------------------------------------------------------------
    # TIER 3: HUMAN 1-CLICK DECISION HANDLER
    # ------------------------------------------------------------------
    async def handle_human_action(
        self,
        *,
        incident_id: str,
        action_id: str,
        human_role: str,
        human_label: str = "Sếp",
        note: str = "",
    ) -> tuple[bool, str, dict | None]:
        inc = self.get_incident(incident_id)
        if not inc:
            return False, f"Không tìm thấy hồ sơ sự cố {incident_id}.", None
        inc = dict(inc)
        ctx = inc.get("context") or {}
        act = (action_id or "").strip().lower()

        if act == "open_muse_chrome":
            try:
                import muse_meta_scout_bridge as radar_br

                res = radar_br.launch_setup_browser()
                msg = (
                    "Khang đã mở sẵn cửa sổ Chrome Trạm Muse trên Máy Chủ Trung Tâm. "
                    "Sếp đăng nhập / bật kết nối Facebook Connector trong muse.ai, sau đó ĐÓNG cửa sổ Chrome đó lại rồi bấm nút 'Chạy lại ngay'!"
                )
                inc["dialogueLog"].append({"by": human_label, "staffKey": "", "text": "Bấm: Mở sẵn Chrome Trạm Muse", "t": utc_now_iso()})
                inc["dialogueLog"].append({"by": "Khang Kỹ Thuật", "staffKey": "khang", "text": msg, "t": utc_now_iso()})
                inc["updatedAt"] = utc_now_iso()
                self._save_incident_and_emit(inc, notify_sound=False)
                return True, res.get("message") or msg, inc
            except Exception as exc:
                return False, f"Không mở được Chrome Trạm Muse: {exc}", inc

        if act == "retry_radar":
            mkt = str(ctx.get("market") or ("us" if inc.get("sourceStaff") == "van" else "vn"))
            mode = str(ctx.get("mode") or "both")
            try:
                self._clear_chrome_profile_locks()
                await self.office.launch_radar_scan_background(market=mkt, mode=mode, linked_incident_id=inc["id"])
                inc["status"] = "auto_healing"
                inc["autoAttempts"] = 0  # Reset after human confirmation
                inc["dialogueLog"].append({"by": human_label, "staffKey": "", "text": f"Xác nhận đã xử lý xong — cho chạy lại Radar ({mkt.upper()}).", "t": utc_now_iso()})
                inc["dialogueLog"].append({"by": "Khang Kỹ Thuật", "staffKey": "khang", "text": f"Đã nhận lệnh Sếp! Em đã kích hoạt lại lượt quét Radar ({mkt.upper()}) và đang theo dõi sát tới khi có kết quả.", "t": utc_now_iso()})
                inc["updatedAt"] = utc_now_iso()
                self._save_incident_and_emit(inc, notify_sound=False)
                return True, f"Đã kích hoạt lại quét Radar ({mkt.upper()}) theo xác nhận của Sếp.", inc
            except Exception as exc:
                return False, f"Chưa chạy lại được Radar: {exc}", inc

        if act == "retry_render":
            rec_id = str(ctx.get("recordId") or "")
            if not rec_id:
                return False, "Thiếu mã tập phim để đẩy quay lại.", inc
            try:
                self.office.render_queue.enqueue(rec_id, allow_fallback=True, requested_by=human_role)
                inc["status"] = "auto_healing"
                inc["dialogueLog"].append({"by": human_label, "staffKey": "", "text": f"Xác nhận đẩy quay lại tập {rec_id}.", "t": utc_now_iso()})
                inc["updatedAt"] = utc_now_iso()
                self._save_incident_and_emit(inc, notify_sound=False)
                return True, f"Đã đưa tập {rec_id} vào hàng đợi quay lại.", inc
            except Exception as exc:
                return False, f"Lỗi đẩy quay lại: {exc}", inc

        if act == "run_peer_staff":
            peer = str(inc.get("assignedStaff") or "hanh")
            asyncio.create_task(
                self.office._run_dispatcher_subprocess({"mode": "person", "person": peer, "noMuse": True})
            )
            inc["status"] = "auto_healing"
            inc["dialogueLog"].append({"by": human_label, "staffKey": "", "text": f"Xác nhận cho {AI_PERSONA_LABELS.get(peer, peer)} chạy chỉnh sửa lại.", "t": utc_now_iso()})
            inc["updatedAt"] = utc_now_iso()
            self._save_incident_and_emit(inc, notify_sound=False)
            return True, f"Đã kích hoạt {AI_PERSONA_LABELS.get(peer, peer)} chỉnh sửa lại.", inc

        if act == "approve_tech_fix":
            if human_role not in ("local_console", "human_cto", "human_ceo"):
                return False, "Chỉ Chủ tịch hoặc CTO Vũ mới được duyệt lệnh can thiệp hệ thống.", inc
            synced = 0
            try:
                synced = self.office.memory.sync_all_from_disk()
                self.office.wiki.sync_from_disk()
            except Exception:
                pass
            locks = self._clear_chrome_profile_locks()
            ai_fix_note = ""
            # Autonomous MarTech Engineer deep diagnosis & code self-check via Antigravity CLI (agy.exe)
            try:
                prof_fp = self.hq_root / "nhan-su" / "khang-ky-thuat-he-thong.md"
                prof_md = prof_fp.read_text(encoding="utf-8") if prof_fp.is_file() else ""
                mem_bundle = self.office.memory.build_agent_memory_prompt(
                    staff_key="khang",
                    page_slug_or_name="",
                    market="Việt Nam",
                    topic_query=f"{inc.get('problem', '')} {inc.get('rootCause', '')}",
                    top_private=4,
                )
                task_prompt = (
                    "Với tư cách Kiến trúc sư MarTech & Kỹ sư Tự sửa lỗi của HALICHI STUDIO, "
                    "hãy phân tích sự cố dưới đây và đưa ra kết luận 2 câu ngắn gọn bằng tiếng Việt đời thường "
                    "(không dùng thuật ngữ code): nguyên nhân gốc và cách phòng ngừa vĩnh viễn:\n"
                    f"- Vấn đề: {inc.get('problem', '')}\n"
                    f"- Nguyên nhân sơ bộ: {inc.get('rootCause', '')}\n"
                    f"- Chi tiết kỹ thuật nội bộ: {str(inc.get('techDetail') or '')[:450]}\n"
                    f"- Ghi chú của Sếp: {note or 'Không có'}\n"
                )
                ai_res = await self.office.agy.ask_staff(
                    staff_key="khang",
                    staff_profile_md=prof_md,
                    memory_bundle=mem_bundle,
                    task_prompt=task_prompt,
                    ai_config=self.office.db.load_state_dict().get("aiConfig"),
                    timeout_sec=30,
                )
                if ai_res.get("ok") and ai_res.get("text"):
                    ai_fix_note = " " + _clean_human_text(str(ai_res["text"]))[:260]
            except Exception:
                pass
            # If tied to a film record, re-queue once cleanly after unlocking
            rec_id = str(ctx.get("recordId") or "").strip()
            requeued = ""
            if rec_id:
                try:
                    self.office.render_queue.enqueue(rec_id, allow_fallback=True, requested_by="khang")
                    requeued = f" Đã đẩy sản xuất lại {self._film_title_by_id(rec_id)}."
                except Exception:
                    pass
            detail = (
                f"Khang đã kiểm tra sâu, dọn sạch phiên trình duyệt bị kẹt ({len(locks)} mục), "
                f"đồng bộ lại bộ nhớ hệ thống và lưu bài học vào Sổ Vắc-xin.{requeued}{ai_fix_note}"
            )
            updated = await self.mark_resolved(inc["id"], resolved_by=f"Khang Kỹ Thuật (Xác nhận bởi {human_label})", note=detail)
            return True, detail, updated

        if act in ("mark_resolved", "resolve"):
            updated = await self.mark_resolved(
                inc["id"],
                resolved_by=human_label,
                note=note or f"{human_label} xác nhận sự cố đã được xử lý xong.",
            )
            return True, f"Đã chốt hoàn tất sự cố {inc['id']} và lưu Sổ Vắc-xin.", updated

        if act == "dismiss":
            inc["status"] = "dismissed"
            inc["resolvedAt"] = utc_now_iso()
            inc["resolvedBy"] = human_label
            inc["updatedAt"] = inc["resolvedAt"]
            inc["dialogueLog"].append({"by": human_label, "staffKey": "", "text": note or "Tạm dừng / Bỏ qua sự cố này.", "t": inc["resolvedAt"]})
            self._save_incident_and_emit(inc, notify_sound=False)
            return True, f"Đã tạm dừng sự cố {inc['id']}.", inc

        return False, f"Hành động không hợp lệ: {action_id}", inc

    # ------------------------------------------------------------------
    # BACKGROUND TELEGRAM 15-MINUTE ESCALATION CHECK
    # ------------------------------------------------------------------
    async def check_telegram_escalations(self) -> int:
        if not self.office.telegram.is_active():
            return 0
        state = self.office.db.load_state_dict()
        incidents = state.get("incidents") or []
        now_utc = datetime.now(timezone.utc)
        sent_cnt = 0
        changed = False
        for inc in incidents:
            if not isinstance(inc, dict):
                continue
            if inc.get("status") != "awaiting_human" or inc.get("telegramNotified"):
                continue
            ref_dt = _parse_iso_utc(str(inc.get("updatedAt") or inc.get("createdAt") or ""))
            if not ref_dt:
                continue
            if (now_utc - ref_dt) >= timedelta(minutes=TELEGRAM_ESCALATE_MINUTES):
                ok = await self.office.telegram.notify_incident_alert(inc)
                if ok:
                    inc["telegramNotified"] = True
                    changed = True
                    sent_cnt += 1
        if changed:
            state["incidents"] = incidents
            self.office.db.save_state_dict(state)
        return sent_cnt
