# language: Python 3.11, file: backend/core/memory_manager.py, target: Windows 11
"""3-Tier Markdown + SQLite FTS5 Memory Engine (Chung, Theo Page, Riêng từng Nhân sự)."""
from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import threading
from datetime import datetime, timedelta, timezone

from .rules import (
    CHUNG_WRITERS,
    PAGES_WRITERS,
    STAFF_KEYS,
    apply_memory_write,
    can_write_memory,
    compact_rules_list,
    normalize_actor_key,
    normalize_vi_slug,
    resolve_film_page_slug,
)

VN_TZ = timezone(timedelta(hours=7))

STAFF_DISPLAY_NAMES: dict[str, str] = {
    "linh": "Linh CEO",
    "minh": "Minh Xu hướng Việt",
    "van": "Vân Xu hướng Ngoại",
    "hanh": "Hạnh Biên kịch Việt",
    "khoi": "Khôi Biên kịch Mỹ",
    "vu": "Vũ Đạo diễn",
    "nhi": "Nhi Mỹ thuật",
    "tuan": "Tuân Quay AI",
    "chi": "Chi Hậu kỳ",
    "an": "An Kiểm duyệt Kỹ thuật",
    "linhcute": "Linh Cute Kiểm duyệt BKT",
    "thuy": "Thủy Page Việt",
    "lan": "Lan Page Ngoại",
    "thao": "Thảo Số liệu",
}

DEFAULT_CHUNG_DOCS: dict[str, tuple[str, list[str]]] = {
    "chi-dao-chu-du-an": (
        "Chỉ đạo Chiến lược Dài hạn (Chủ dự án)",
        [
            "[2026-12-02] Tập trung 100% nguồn lực cho chuỗi Page Phim AI (vn-* và us-*); loại trừ cứng kênh tin tức tin-nay-nghia-la-gi.",
            "[2026-12-02] Ưu tiên vận hành toàn bộ 9 nhân sự AI qua gói thuê bao Antigravity CLI (agy.exe) để giữ chi phí API lẻ bằng 0 đồng.",
            "[2026-12-02] Ở cổng CEO stage 1 và vòng lặp 72h stage 6, chuẩn bị sẵn đầy đủ phương án tối ưu (Co-Pilot) trước khi trình duyệt chốt cuối.",
        ],
    ),
    "luat-an-toan-bkt": (
        "Luật An toàn Bật Kiếm Tiền (Page BKT & QA 4 Cổng)",
        [
            "[2026-12-02] Tuyệt đối 0% chữ rác, phụ đề cứng hoặc logo đè lên khung hình video gốc xuất từ AI.",
            "[2026-12-02] Mỗi phân cảnh chỉ đúng 1 nhân vật mở miệng nói 1 câu thoại (14–22 chữ), người nghe khép chặt môi 100%.",
            "[2026-12-02] Video thành phẩm bắt buộc đạt tỉ lệ dọc 9:16, thời lượng >= 6s, âm lượng thoại Peak RMS >= 900 và phụ đề .srt khớp ngôn ngữ.",
            "[2026-12-02] Cấm sao chép nguyên xi lời thoại kênh đối thủ; bắt buộc tái cấu trúc tên nhân vật, bối cảnh và đạo cụ đạt chuẩn Original Content 100%.",
        ],
    ),
    "cong-thuc-thang-lon": (
        "Công thức Hook & Kịch bản Đã Kiểm Chứng Nổ View",
        [
            "[2026-12-02] Cảnh 01 phải nổ va chạm vật lý trên Đạo cụ Mỏ neo (Hero Prop) ngay tại 0.1s và câu thoại đối kháng tại 0.08s.",
            "[2026-12-02] Kết nối các cảnh bằng quy luật Nhân-Quả ('Vì... Cho nên...') và kỹ thuật 'Móc Đuôi Câu Trước - Đốp Đầu Câu Sau'.",
            "[2026-12-02] Cuối caption luôn đặt 1 câu hỏi mở chạm vào tranh cãi đạo đức gia đình để kéo bình luận tự nhiên trong 2 giờ đầu.",
        ],
    ),
}

DEFAULT_PAGE_DOCS: dict[str, tuple[str, list[str]]] = {
    "vn-rap-phim-hao-mon": (
        "Bộ nhớ Page — VN Rạp Phim Hào Môn",
        [
            "[2026-12-02] Tệp khán giả chính: Nữ 25–48 tuổi tại Việt Nam, thích nhịp lật mặt nhanh, bối cảnh biệt thự/tập đoàn sáng rõ (High-Key).",
            "[2026-12-02] Đạo diễn ưu tiên: Hành (chuyên tập chuẩn 10–20 cảnh, cao trào thương trường & thân phận ẩn danh).",
            "[2026-12-02] Khung giờ vàng đăng Reels hiệu quả nhất: 11:30, 19:30 và 21:00 (GMT+7).",
        ],
    ),
    "vn-phim-gia-dinh": (
        "Bộ nhớ Page — VN Phim Gia Đình",
        [
            "[2026-12-02] Tệp khán giả chính: Khán giả gia đình Việt 30–55 tuổi, giữ chân cao với chủ đề hiếu thảo, làng nghề truyền thống, bữa cơm đoàn viên.",
            "[2026-12-02] Đạo diễn ưu tiên: Tuân (giữ DNA gương mặt mộc mạc, giọng Bắc ấm rõ chữ).",
            "[2026-12-02] Khung giờ vàng đăng Reels: 11:30 và 19:30 (GMT+7); tránh giật tít phản cảm.",
        ],
    ),
    "us-family-drama-shorts": (
        "Bộ nhớ Page — US Family Drama Shorts",
        [
            "[2026-12-02] Target audience: US viewers 28–55, natural American English spoken idioms, crisp 12–18 word lines for mobile .srt readability.",
            "[2026-12-02] Lead Director: Vũ; Researcher: Vân; Page Ops: Lan.",
            "[2026-12-02] Prime US posting windows converted to VN time: 07:30, 09:30, and 23:00 (GMT+7).",
        ],
    ),
}

DEFAULT_RIENG_SEED: dict[str, list[str]] = {
    "linh": ["[2026-12-03] Phản biện độc lập Brief từ Minh/Vân ở stage 1; chỉ mở Series 5-10 tập khi 3s Hook Rate >= 65% và vượt Baseline."],
    "minh": ["[2026-12-03] Mọi Brief kênh Việt phải đính kèm 3 phương án Hard Hook 0-3s và đạo cụ mỏ neo vùng ngực-bụng Y: 850-1200px."],
    "van": ["[2026-12-03] Khi săn Key ReelShort Mỹ, luôn chuyển sang mỏ neo pháp lý chuẩn Mỹ (Prenup, Trust Fund, HOA) thay vì mô-típ Á Đông."],
    "hanh": ["[2026-12-03] Giữ mỗi câu thoại tiếng Việt gói gọn trong 10-18 từ (3-4.8 giây) theo luật Móc Đuôi Câu Trước - Đốp Đầu Câu Sau."],
    "khoi": ["[2026-12-03] Viết thoại tiếng Anh Mỹ bản xứ 10-16 words/cảnh để vừa khít 2 dòng phụ đề trong khung dọc 9:16."],
    "vu": ["[2026-12-03] Khóa cứng trục sân khấu 180° (frame-left vs frame-right), mắt ở Y: 350-850px và tách bạch Prompt Keyframe T2I khỏi Prompt I2V 6 lớp."],
    "nhi": ["[2026-12-03] Luôn chạy 02-tools/safe-zone-9x16/generate_safe_zones.py --qa kiểm 20 Keyframe 9:16 và loại bỏ áo in chữ/kẻ caro trước khi giao quay."],
    "tuan": ["[2026-12-03] Gán cố định 1 account_id Muse cho 1 nhân vật, ép thread_url = NULL cho cảnh Trio và khóa tần số giọng Hz + khởi thoại 0.08s."],
    "chi": ["[2026-12-03] Cắt mở cảnh tại w_first.start - 0.10s, mix chuẩn loa điện thoại -14 LUFS / -1.0 dBTP (cấm dùng asetrate) và giữ phụ đề Y <= 1200px."],
    "an": ["[2026-12-03] Kiểm định độc lập FFprobe 1080x1920, lưới Safe Zone, faster-whisper và -14 LUFS; sai khâu nào bắn trả thẳng về đúng substep 1..4."],
    "linhcute": ["[2026-12-03] Luôn chạy bài test tắt tiếng 5 giây đầu và rà quét Luật Xanh Kiếm tiền Facebook Reels trước khi đóng dấu sang Phòng 4."],
    "thuy": ["[2026-12-03] Giãn cách tối thiểu 3 tiếng giữa 2 bài cùng Page Việt và ghim bình luận mồi dẫn link Tập tiếp theo ngay khi lên sóng."],
    "lan": ["[2026-12-03] Quy đổi chính xác giờ EST/PST sang GMT+7 và kiểm tra 0% sót chữ tiếng Việt trong Caption/SRT của US Family Drama Shorts."],
    "thao": ["[2026-12-03] Đo đủ 3s Hook Rate, 15s Drop-off và Completion Rate ở mốc 24h/72h; chưa đủ giờ giữ nguyên null, tuyệt đối không điền số giả."],
}


def _now_vn_date() -> str:
    return datetime.now(VN_TZ).strftime("%Y-%m-%d")


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _render_markdown(title: str, subtitle: str, rules: list[str]) -> str:
    bullet_lines = "\n".join(
        f"- {' '.join(r.lstrip('-*• ').split())}" for r in rules if " ".join((r or "").split())
    )
    if not bullet_lines:
        bullet_lines = "- (Chưa có ghi chú nào)"
    return f"# {title}\n\n> {subtitle}\n\n## Quy tắc & Bài học Đang Áp Dụng\n\n{bullet_lines}\n"


def _extract_rules_from_markdown(md_text: str) -> tuple[str, list[str]]:
    title = "Sổ tay Bộ nhớ"
    rules: list[str] = []
    for raw_line in (md_text or "").splitlines():
        line = raw_line.strip()
        if line.startswith("# ") and title == "Sổ tay Bộ nhớ":
            title = line[2:].strip()
        elif re.match(r"^[-*•]\s+", line):
            item = re.sub(r"^[-*•]\s+", "", line).strip()
            if item and item != "(Chưa có ghi chú nào)":
                rules.append(item)
    return title, rules


class MemoryManager:
    """Manages 3-tier Markdown files on disk (seeded from bo-nho-mau/) and mirrors them into SQLite FTS5."""

    def __init__(self, memory_root: str, db_path: str, template_root: str | None = None, wiki_vault=None):
        self.memory_root = os.path.abspath(memory_root)
        self.db_path = os.path.abspath(db_path)
        default_tpl = os.path.join(os.path.dirname(self.memory_root), "bo-nho-mau")
        self.template_root = os.path.abspath(template_root) if template_root else default_tpl
        self.wiki_vault = wiki_vault
        self._lock = threading.RLock()
        self._ensure_layout_and_seed()
        self._init_fts_tables()
        self.sync_all_from_disk()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        return conn

    def _copy_seed_or_write(self, rel_path: str, abs_dest: str, fallback_md: str) -> None:
        if os.path.isfile(abs_dest):
            return
        os.makedirs(os.path.dirname(abs_dest), exist_ok=True)
        tpl_cand = os.path.join(self.template_root, rel_path)
        if os.path.isfile(tpl_cand):
            shutil.copy2(tpl_cand, abs_dest)
        else:
            with open(abs_dest, "w", encoding="utf-8") as f:
                f.write(fallback_md)

    def _ensure_layout_and_seed(self) -> None:
        chung_dir = os.path.join(self.memory_root, "chung")
        pages_dir = os.path.join(self.memory_root, "pages")
        rieng_dir = os.path.join(self.memory_root, "rieng")
        os.makedirs(chung_dir, exist_ok=True)
        os.makedirs(pages_dir, exist_ok=True)
        os.makedirs(rieng_dir, exist_ok=True)

        for slug, (title, rules) in DEFAULT_CHUNG_DOCS.items():
            fp = os.path.join(chung_dir, f"{slug}.md")
            sub = "Tầng 1 (Bộ nhớ Chung Công ty) — Cả 9 nhân sự AI bắt buộc đọc; chỉ Chủ dự án, CEO Linh và Linh Cute được quyền ghi."
            self._copy_seed_or_write(os.path.join("chung", f"{slug}.md"), fp, _render_markdown(title, sub, rules))

        for slug, (title, rules) in DEFAULT_PAGE_DOCS.items():
            fp = os.path.join(pages_dir, f"{slug}.md")
            sub = f"Tầng 2 (Bộ nhớ Theo Page `{slug}`) — Áp dụng khi xử lý hồ sơ thuộc Page này."
            self._copy_seed_or_write(os.path.join("pages", f"{slug}.md"), fp, _render_markdown(title, sub, rules))

        for sk in STAFF_KEYS:
            s_dir = os.path.join(rieng_dir, sk)
            os.makedirs(s_dir, exist_ok=True)
            md_fp = os.path.join(s_dir, "bai-hoc.md")
            disp = STAFF_DISPLAY_NAMES.get(sk, sk)
            sub = f"Tầng 3 (Bộ nhớ Riêng của {disp}) — Sổ tay rút kinh nghiệm cá nhân, không làm loãng ngữ cảnh người khác."
            self._copy_seed_or_write(
                os.path.join("rieng", sk, "bai-hoc.md"),
                md_fp,
                _render_markdown(f"Sổ tay Bài học Cá nhân — {disp}", sub, DEFAULT_RIENG_SEED.get(sk, [])),
            )
            draft_fp = os.path.join(s_dir, "nhap-dang-lam.json")
            if not os.path.isfile(draft_fp):
                with open(draft_fp, "w", encoding="utf-8") as f:
                    json.dump(
                        {"staff": sk, "activeRecordId": None, "status": "idle", "note": "", "updatedAt": _now_iso()},
                        f,
                        ensure_ascii=False,
                        indent=2,
                    )

    def _init_fts_tables(self) -> None:
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memory_docs (
                    doc_key TEXT PRIMARY KEY,
                    tier TEXT NOT NULL,
                    target TEXT NOT NULL,
                    title TEXT NOT NULL,
                    rel_path TEXT NOT NULL,
                    mtime REAL NOT NULL,
                    rule_count INTEGER NOT NULL,
                    raw_markdown TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5(
                    doc_key UNINDEXED,
                    tier UNINDEXED,
                    target UNINDEXED,
                    title,
                    rule_text,
                    tokenize='unicode61'
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memory_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    t TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    tier TEXT NOT NULL,
                    target TEXT NOT NULL,
                    event_kind TEXT NOT NULL,
                    detail TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def _iter_markdown_targets(self) -> list[tuple[str, str, str, str]]:
        items: list[tuple[str, str, str, str]] = []
        chung_dir = os.path.join(self.memory_root, "chung")
        if os.path.isdir(chung_dir):
            for fn in sorted(os.listdir(chung_dir)):
                if fn.endswith(".md"):
                    target = fn[:-3]
                    items.append((f"chung:{target}", "chung", target, os.path.join(chung_dir, fn)))

        pages_dir = os.path.join(self.memory_root, "pages")
        if os.path.isdir(pages_dir):
            for fn in sorted(os.listdir(pages_dir)):
                if fn.endswith(".md"):
                    slug = fn[:-3]
                    if resolve_film_page_slug(slug) is None:
                        continue
                    items.append((f"pages:{slug}", "pages", slug, os.path.join(pages_dir, fn)))

        rieng_dir = os.path.join(self.memory_root, "rieng")
        if os.path.isdir(rieng_dir):
            for sk in STAFF_KEYS:
                fp = os.path.join(rieng_dir, sk, "bai-hoc.md")
                if os.path.isfile(fp):
                    items.append((f"rieng:{sk}", "rieng", sk, fp))
        return items

    def sync_all_from_disk(self) -> int:
        """Re-indexes any .md file whose mtime changed on disk."""
        synced = 0
        with self._lock, self._connect() as conn:
            existing = {
                row["doc_key"]: float(row["mtime"])
                for row in conn.execute("SELECT doc_key, mtime FROM memory_docs").fetchall()
            }
            seen_keys: set[str] = set()
            for doc_key, tier, target, abs_path in self._iter_markdown_targets():
                seen_keys.add(doc_key)
                try:
                    mtime = os.path.getmtime(abs_path)
                except OSError:
                    continue
                if doc_key in existing and abs(existing[doc_key] - mtime) < 1e-4:
                    continue
                with open(abs_path, "r", encoding="utf-8") as f:
                    raw_md = f.read()
                title, rules = _extract_rules_from_markdown(raw_md)
                rel_path = os.path.relpath(abs_path, os.path.dirname(self.memory_root)).replace("\\", "/")
                conn.execute(
                    """
                    INSERT INTO memory_docs (doc_key, tier, target, title, rel_path, mtime, rule_count, raw_markdown, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(doc_key) DO UPDATE SET
                        title=excluded.title,
                        rel_path=excluded.rel_path,
                        mtime=excluded.mtime,
                        rule_count=excluded.rule_count,
                        raw_markdown=excluded.raw_markdown,
                        updated_at=excluded.updated_at
                    """,
                    (doc_key, tier, target, title, rel_path, mtime, len(rules), raw_md, _now_iso()),
                )
                conn.execute("DELETE FROM memory_fts WHERE doc_key = ?", (doc_key,))
                for rule in rules:
                    conn.execute(
                        "INSERT INTO memory_fts (doc_key, tier, target, title, rule_text) VALUES (?, ?, ?, ?, ?)",
                        (doc_key, tier, target, title, rule),
                    )
                synced += 1

            for stale_key in set(existing.keys()) - seen_keys:
                conn.execute("DELETE FROM memory_docs WHERE doc_key = ?", (stale_key,))
                conn.execute("DELETE FROM memory_fts WHERE doc_key = ?", (stale_key,))
            if synced:
                conn.commit()
        return synced

    def _resolve_doc_path(self, tier: str, target: str) -> tuple[str, str, str]:
        tier_norm = (tier or "").strip().lower()
        if tier_norm == "chung":
            slug = normalize_vi_slug(target) or "luat-an-toan-bkt"
            return "chung", slug, os.path.join(self.memory_root, "chung", f"{slug}.md")
        if tier_norm == "pages":
            slug = resolve_film_page_slug(target)
            if not slug:
                raise ValueError(f"Page '{target}' nằm ngoài phạm vi chuỗi Page Phim AI.")
            return "pages", slug, os.path.join(self.memory_root, "pages", f"{slug}.md")
        if tier_norm == "rieng":
            sk = normalize_actor_key(target)
            if sk not in STAFF_KEYS:
                raise ValueError(f"Nhân sự '{target}' không tồn tại trong danh sách 9 nhân sự AI.")
            return "rieng", sk, os.path.join(self.memory_root, "rieng", sk, "bai-hoc.md")
        raise ValueError(f"Tầng bộ nhớ không hợp lệ: {tier}")

    def _log_event(self, actor: str, tier: str, target: str, kind: str, detail: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO memory_events (t, actor, tier, target, event_kind, detail) VALUES (?, ?, ?, ?, ?, ?)",
                (_now_iso(), normalize_actor_key(actor) or actor, tier, target, kind, detail[:400]),
            )
            conn.commit()

    def ensure_page_memory(self, page_name: str, market: str = "Việt Nam") -> str | None:
        slug = resolve_film_page_slug(page_name, market)
        if not slug:
            return None
        fp = os.path.join(self.memory_root, "pages", f"{slug}.md")
        if not os.path.isfile(fp):
            title = f"Bộ nhớ Page — {page_name or slug}"
            sub = f"Tầng 2 (Bộ nhớ Theo Page `{slug}` · Thị trường: {market})"
            seed_rules = [
                f"[{_now_vn_date()}] Page đích: {page_name or slug} ({market}) — tuân thủ chuẩn Original Content 100%.",
            ]
            with open(fp, "w", encoding="utf-8") as f:
                f.write(_render_markdown(title, sub, seed_rules))
            self.sync_all_from_disk()
        return slug

    def get_overview(self) -> dict:
        self.sync_all_from_disk()
        with self._lock, self._connect() as conn:
            docs = [dict(r) for r in conn.execute("SELECT * FROM memory_docs ORDER BY tier, target").fetchall()]
            events = [
                dict(r)
                for r in conn.execute("SELECT * FROM memory_events ORDER BY id DESC LIMIT 25").fetchall()
            ]
        grouped = {"chung": [], "pages": [], "rieng": []}
        total_rules = 0
        for d in docs:
            _, rules = _extract_rules_from_markdown(d["raw_markdown"])
            total_rules += len(rules)
            item = {
                "docKey": d["doc_key"],
                "tier": d["tier"],
                "target": d["target"],
                "title": d["title"],
                "relPath": d["rel_path"],
                "ruleCount": len(rules),
                "updatedAt": d["updated_at"],
                "previewRules": rules[-4:],
            }
            if d["tier"] == "rieng":
                item["displayName"] = STAFF_DISPLAY_NAMES.get(d["target"], d["target"])
                item["workingDraft"] = self.get_working_draft(d["target"])
            grouped.setdefault(d["tier"], []).append(item)

        order_map = {k: idx for idx, k in enumerate(STAFF_KEYS)}
        grouped["rieng"].sort(key=lambda x: order_map.get(x["target"], 999))

        return {
            "ok": True,
            "totalDocs": len(docs),
            "totalRules": total_rules,
            "permissions": {
                "chungWriters": sorted(CHUNG_WRITERS),
                "pagesWriters": sorted(PAGES_WRITERS),
                "riengRule": "Chỉ chính nhân sự đó hoặc Chủ dự án (owner) được ghi.",
            },
            "tiers": grouped,
            "recentEvents": events,
        }

    def get_doc(self, tier: str, target: str) -> dict:
        self.sync_all_from_disk()
        tier_norm, norm_target, abs_path = self._resolve_doc_path(tier, target)
        if tier_norm == "pages" and not os.path.isfile(abs_path):
            self.ensure_page_memory(norm_target)
        if not os.path.isfile(abs_path):
            raise FileNotFoundError(f"Không tìm thấy sổ tay bộ nhớ: {tier_norm}/{norm_target}")
        with open(abs_path, "r", encoding="utf-8") as f:
            raw_md = f.read()
        title, rules = _extract_rules_from_markdown(raw_md)
        res = {
            "ok": True,
            "tier": tier_norm,
            "target": norm_target,
            "title": title,
            "relPath": os.path.relpath(abs_path, os.path.dirname(self.memory_root)).replace("\\", "/"),
            "rules": rules,
            "rawMarkdown": raw_md,
        }
        if tier_norm == "rieng":
            res["workingDraft"] = self.get_working_draft(norm_target)
        return res

    def append_rule(
        self,
        actor: str,
        tier: str,
        target: str,
        rule_text: str,
        event_kind: str = "append_rule",
    ) -> dict:
        # Execute the formally verified guard + state-transition rule directly (collapsing embedded newlines)
        cleaned = " ".join((rule_text or "").split())
        apply_memory_write({}, actor, tier, target, cleaned)

        with self._lock:
            tier_norm, norm_target, abs_path = self._resolve_doc_path(tier, target)
            if tier_norm == "pages" and not os.path.isfile(abs_path):
                self.ensure_page_memory(norm_target)

            if os.path.isfile(abs_path):
                with open(abs_path, "r", encoding="utf-8") as f:
                    raw_md = f.read()
                title, rules = _extract_rules_from_markdown(raw_md)
                sub_match = re.search(r"^>\s*(.+)$", raw_md, flags=re.M)
                subtitle = sub_match.group(1).strip() if sub_match else f"Sổ tay bộ nhớ ({tier_norm}/{norm_target})"
            else:
                title = f"Sổ tay Bộ nhớ — {norm_target}"
                subtitle = f"Tầng {tier_norm} ({norm_target})"
                rules = []

            if not re.match(r"^\[[0-9]{4}-[0-9]{2}-[0-9]{2}", cleaned):
                cleaned = f"[{_now_vn_date()}] {cleaned}"
            rules.append(cleaned)
            # Deduplicate normalized rules ONLY — never silently truncate oldest directives on append
            rules = compact_rules_list(rules, max_items=None)
            new_md = _render_markdown(title, subtitle, rules)
            os.makedirs(os.path.dirname(abs_path), exist_ok=True)
            with open(abs_path, "w", encoding="utf-8") as f:
                f.write(new_md)

            self.sync_all_from_disk()
            self._log_event(actor, tier_norm, norm_target, event_kind, cleaned)
            return self.get_doc(tier_norm, norm_target)

    def save_raw_markdown(self, actor: str, tier: str, target: str, raw_markdown: str) -> dict:
        if not can_write_memory(actor, tier, target):
            raise PermissionError(
                f"Nhân sự '{actor}' không có quyền chỉnh sửa sổ tay tầng '{tier}' ({target})."
            )
        if not (raw_markdown or "").strip():
            raise ValueError("Nội dung Markdown không được để trống.")
        with self._lock:
            tier_norm, norm_target, abs_path = self._resolve_doc_path(tier, target)
            os.makedirs(os.path.dirname(abs_path), exist_ok=True)
            with open(abs_path, "w", encoding="utf-8") as f:
                f.write(raw_markdown.strip() + "\n")
            self.sync_all_from_disk()
            self._log_event(actor, tier_norm, norm_target, "edit_markdown", f"Cập nhật trực tiếp file {norm_target}.md")
            return self.get_doc(tier_norm, norm_target)

    def compact_doc(self, actor: str, tier: str, target: str, max_items: int | None = None) -> dict:
        if not can_write_memory(actor, tier, target):
            raise PermissionError(
                f"Nhân sự '{actor}' không có quyền cô đọng bộ nhớ tầng '{tier}' ({target})."
            )
        with self._lock:
            tier_norm, norm_target, abs_path = self._resolve_doc_path(tier, target)
            if not os.path.isfile(abs_path):
                raise FileNotFoundError(f"Không tìm thấy sổ tay: {tier_norm}/{norm_target}")
            with open(abs_path, "r", encoding="utf-8") as f:
                raw_md = f.read()
            title, before_rules = _extract_rules_from_markdown(raw_md)
            sub_match = re.search(r"^>\s*(.+)$", raw_md, flags=re.M)
            subtitle = sub_match.group(1).strip() if sub_match else f"Sổ tay bộ nhớ ({tier_norm}/{norm_target})"
            dedup_only = compact_rules_list(before_rules, max_items=None)
            dup_removed = max(0, len(before_rules) - len(dedup_only))
            after_rules = compact_rules_list(dedup_only, max_items=max_items)
            truncated_cnt = max(0, len(dedup_only) - len(after_rules))
            with open(abs_path, "w", encoding="utf-8") as f:
                f.write(_render_markdown(title, subtitle, after_rules))
            self.sync_all_from_disk()
            detail_msg = f"Cô đọng bộ nhớ: {len(before_rules)} -> {len(after_rules)} quy tắc (dọn {dup_removed} dòng trùng"
            if truncated_cnt > 0:
                detail_msg += f", cắt {truncated_cnt} dòng cũ theo ngưỡng {max_items}"
            detail_msg += ")."
            self._log_event(actor, tier_norm, norm_target, "compact", detail_msg)
            doc = self.get_doc(tier_norm, norm_target)
            doc["removedDuplicates"] = dup_removed
            doc["truncatedOldest"] = truncated_cnt
            return doc

    def get_working_draft(self, staff_key: str) -> dict:
        sk = normalize_actor_key(staff_key)
        fp = os.path.join(self.memory_root, "rieng", sk, "nhap-dang-lam.json")
        if os.path.isfile(fp):
            try:
                with open(fp, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {"staff": sk, "activeRecordId": None, "status": "idle", "note": "", "updatedAt": _now_iso()}

    def update_working_draft(self, staff_key: str, active_record_id: str | None, status: str, note: str = "") -> dict:
        sk = normalize_actor_key(staff_key)
        if sk not in STAFF_KEYS:
            return {}
        fp = os.path.join(self.memory_root, "rieng", sk, "nhap-dang-lam.json")
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        payload = {
            "staff": sk,
            "activeRecordId": active_record_id,
            "status": status,
            "note": note[:300],
            "updatedAt": _now_iso(),
        }
        with self._lock, open(fp, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return payload

    def record_qa_return_lesson(self, record: dict, feedback: str) -> dict | None:
        note = (feedback or "").strip()
        if not note:
            return None
        producer_raw = str(record.get("producer") or "Hành").strip()
        producer_key = normalize_actor_key(producer_raw)
        if producer_key not in STAFF_KEYS:
            raise ValueError(f"Nhân sự sản xuất '{producer_raw}' không thuộc 9 nhân sự AI.")
        rec_id = str(record.get("id") or "HL")
        title_short = str(record.get("title") or "").split("|")[-1].strip()[:60]
        title_part = f" ({title_short})" if title_short else ""
        lesson = f"[{_now_vn_date()}] [QA Trả sửa · {rec_id}]{title_part} Lỗi cần tránh: {note}"
        return self.append_rule(producer_key, "rieng", producer_key, lesson, event_kind="qa_return_learned")

    def record_72h_outcome_lesson(self, record: dict, decision: str, direction: str) -> dict | None:
        page_raw = str(record.get("pageSlug") or record.get("page") or "")
        mkt = str(record.get("market") or "Việt Nam")
        slug = resolve_film_page_slug(page_raw, mkt)
        if not slug:
            return None
        rec_id = str(record.get("id") or "HL")
        v72 = record.get("v72")
        v_txt = f"{int(float(v72)):,} views" if v72 not in (None, "") else "chốt định hướng"
        title_short = str(record.get("title") or "")[:70]
        rule = f"[{_now_vn_date()}] [Vòng 72h · {rec_id} · {decision} ({v_txt})] '{title_short}' → {direction or 'Giữ nhịp Hook 0.1s'}"
        return self.append_rule("linh", "pages", slug, rule, event_kind="72h_outcome_learned")

    def search_fts(
        self,
        query: str,
        tier: str = "",
        target: str = "",
        limit: int = 12,
    ) -> list[dict]:
        self.sync_all_from_disk()
        tokens = [
            t
            for t in re.findall(r"[0-9a-zA-ZÀ-ỹ]+", (query or "").strip())
            if len(t) >= 2
        ]
        with self._lock, self._connect() as conn:
            if tokens:
                fts_expr = " OR ".join(f'"{tok}"*' for tok in tokens[:8])
                sql = """
                    SELECT doc_key, tier, target, title, rule_text, bm25(memory_fts) AS score
                    FROM memory_fts
                    WHERE memory_fts MATCH ?
                """
                params: list = [fts_expr]
                if tier:
                    sql += " AND tier = ?"
                    params.append(tier)
                if target:
                    sql += " AND target = ?"
                    params.append(target)
                sql += " ORDER BY score LIMIT ?"
                params.append(limit)
                try:
                    rows = conn.execute(sql, params).fetchall()
                    if rows:
                        return [dict(r) for r in rows]
                except sqlite3.OperationalError:
                    pass

            sql_fb = "SELECT doc_key, tier, target, title, rule_text, 0.0 AS score FROM memory_fts WHERE 1=1"
            params_fb: list = []
            if tier:
                sql_fb += " AND tier = ?"
                params_fb.append(tier)
            if target:
                sql_fb += " AND target = ?"
                params_fb.append(target)
            if query and query.strip():
                sql_fb += " AND lower(rule_text) LIKE ?"
                params_fb.append(f"%{query.strip().lower()}%")
            sql_fb += " LIMIT ?"
            params_fb.append(limit)
            return [dict(r) for r in conn.execute(sql_fb, params_fb).fetchall()]

    def build_agent_memory_prompt(
        self,
        staff_key: str,
        page_slug_or_name: str = "",
        market: str = "Việt Nam",
        topic_query: str = "",
        top_private: int = 6,
    ) -> dict:
        self.sync_all_from_disk()
        sk = normalize_actor_key(staff_key)
        if sk not in STAFF_KEYS:
            sk = "linh"

        chung_rules: list[str] = []
        for doc_slug in DEFAULT_CHUNG_DOCS:
            try:
                d = self.get_doc("chung", doc_slug)
                chung_rules.extend(d["rules"][-5:])
            except Exception:
                pass

        page_slug = resolve_film_page_slug(page_slug_or_name, market) if page_slug_or_name else None
        page_rules: list[str] = []
        if page_slug:
            try:
                self.ensure_page_memory(page_slug, market)
                if topic_query:
                    hits = self.search_fts(topic_query, tier="pages", target=page_slug, limit=5)
                    page_rules = [h["rule_text"] for h in hits]
                if len(page_rules) < 4:
                    full_p = self.get_doc("pages", page_slug)["rules"]
                    for r in reversed(full_p):
                        if r not in page_rules:
                            page_rules.append(r)
                        if len(page_rules) >= 6:
                            break
            except Exception:
                pass

        private_rules: list[str] = []
        if topic_query:
            hits = self.search_fts(topic_query, tier="rieng", target=sk, limit=top_private)
            private_rules = [h["rule_text"] for h in hits]
        try:
            all_priv = self.get_doc("rieng", sk)["rules"]
            for r in reversed(all_priv):
                if r not in private_rules:
                    private_rules.append(r)
                if len(private_rules) >= top_private:
                    break
        except Exception:
            pass

        wiki_hits: list[dict] = []
        wiki_section = ""
        if self.wiki_vault is not None:
            try:
                w_rec = self.wiki_vault.recall_with_graph_hop(
                    staff_key=sk,
                    page_slug_or_name=page_slug or page_slug_or_name,
                    topic_query=topic_query,
                )
                wiki_hits = (w_rec.get("primaryHits") or []) + (w_rec.get("hopHits") or [])
                wiki_section = w_rec.get("promptSection") or ""
            except Exception:
                wiki_hits = []
                wiki_section = ""

        draft = self.get_working_draft(sk)
        sections = [
            "=== [TẦNG 1 · BỘ NHỚ CHUNG CÔNG TY] ===",
            "\n".join(f"- {r}" for r in chung_rules) or "- Tuân thủ chuẩn Page Phim AI.",
        ]
        if page_slug:
            sections.append(f"\n=== [TẦNG 2 · BỘ NHỚ PAGE `{page_slug}`] ===")
            sections.append("\n".join(f"- {r}" for r in page_rules) or "- Chưa có ghi chú riêng.")
        if wiki_section:
            sections.append(f"\n{wiki_section}")
        sections.append(f"\n=== [TẦNG 3 · SỔ TAY RIÊNG CỦA {STAFF_DISPLAY_NAMES.get(sk, sk).upper()}] ===")
        sections.append("\n".join(f"- {r}" for r in private_rules) or "- Chưa có lỗi trả sửa cá nhân.")

        return {
            "staff": sk,
            "pageSlug": page_slug or "",
            "chungCount": len(chung_rules),
            "pageCount": len(page_rules),
            "privateCount": len(private_rules),
            "wikiCount": len(wiki_hits),
            "chungRules": chung_rules,
            "pageRules": page_rules,
            "privateRules": private_rules,
            "wikiHits": wiki_hits,
            "workingDraft": draft,
            "promptBlock": "\n".join(sections),
        }
