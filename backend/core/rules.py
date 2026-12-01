# language: Python 3.11, file: backend/core/rules.py, target: Windows 11
"""Pure domain rules for 3-tier memory access control, page slug isolation, and Kanban stage transitions."""
from __future__ import annotations

import copy
import re
import unicodedata

EXCLUDED_SLUGS: frozenset[str] = frozenset({"tin-nay-nghia-la-gi"})
CHUNG_WRITERS: frozenset[str] = frozenset({"owner", "linh", "linhcute"})
PAGES_WRITERS: frozenset[str] = frozenset({"owner", "linh", "thuy", "lan", "thao"})
STAFF_KEYS: tuple[str, ...] = (
    "linh",
    "van",
    "hanh",
    "tuan",
    "vu",
    "linhcute",
    "thuy",
    "lan",
    "thao",
)

PRODUCER_TO_KEY: dict[str, str] = {
    "hành": "hanh",
    "hanh": "hanh",
    "tuân": "tuan",
    "tuan": "tuan",
    "vũ": "vu",
    "vu": "vu",
    "linh": "linh",
    "vân": "van",
    "van": "van",
    "linh cute": "linhcute",
    "linhcute": "linhcute",
    "thủy": "thuy",
    "thuy": "thuy",
    "lan": "lan",
    "thảo": "thao",
    "thao": "thao",
}


def normalize_vi_slug(text: str) -> str:
    if not text:
        return ""
    replaced = str(text).replace("\u0110", "D").replace("\u0111", "d")
    decomposed = unicodedata.normalize("NFD", replaced)
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", stripped.lower()).strip("-")


def normalize_actor_key(actor: str) -> str:
    if not actor:
        return ""
    raw = str(actor).strip().lower()
    if raw in ("owner", "ethan", "admin", "an0n"):
        return "owner"
    if raw in PRODUCER_TO_KEY:
        return PRODUCER_TO_KEY[raw]
    slug = normalize_vi_slug(raw).replace("-", "")
    alias_map = {
        "sceolinh": "linh",
        "snclinh": "linh",
        "sncvan": "van",
        "ssxhanh": "hanh",
        "ssxtuan": "tuan",
        "ssxvu": "vu",
        "skdlinhcute": "linhcute",
        "svhthuy": "thuy",
        "svhlan": "lan",
        "sdlthao": "thao",
    }
    if slug in STAFF_KEYS:
        return slug
    return alias_map.get(slug, slug)


def resolve_film_page_slug(page_name: str, market: str = "Việt Nam") -> str | None:
    raw = normalize_vi_slug(page_name)
    if not raw:
        raw = "phim-gia-dinh"
    if raw in EXCLUDED_SLUGS or "tin-nay-nghia-la-gi" in raw:
        return None
    mkt_raw = normalize_vi_slug(market)
    prefix = "us-" if mkt_raw in ("nuoc-ngoai", "us", "global", "english") else "vn-"
    if raw.startswith("vn-") or raw.startswith("us-"):
        slug = raw
    elif prefix == "vn-" and "phim" not in raw:
        slug = f"vn-phim-{raw}"
    else:
        slug = f"{prefix}{raw}"
    if slug in EXCLUDED_SLUGS or "tin-nay-nghia-la-gi" in slug:
        return None
    return slug


def can_write_memory(actor: str, tier: str, target: str = "") -> bool:
    actor_key = normalize_actor_key(actor)
    tier_norm = (tier or "").strip().lower()
    if tier_norm == "chung":
        return actor_key in CHUNG_WRITERS
    if tier_norm == "pages":
        if actor_key not in PAGES_WRITERS:
            return False
        slug = resolve_film_page_slug(target)
        return slug is not None
    if tier_norm == "rieng":
        target_key = normalize_actor_key(target)
        if target_key not in STAFF_KEYS:
            return False
        return actor_key == "owner" or actor_key == target_key
    return False


def normalize_rule_key(rule_text: str) -> str:
    cleaned = re.sub(r"^[-*•\s]+", "", (rule_text or "").strip())
    cleaned = re.sub(r"^\[[0-9]{4}-[0-9]{2}-[0-9]{2}[^\]]*\]\s*", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip().lower()
    return cleaned


def apply_memory_write(
    mem_state: dict,
    actor: str,
    tier: str,
    target: str,
    rule_text: str,
) -> dict:
    cleaned = (rule_text or "").strip()
    if not cleaned:
        raise ValueError("Nội dung ghi nhớ không được để trống.")
    if not can_write_memory(actor, tier, target):
        raise PermissionError(
            f"Nhân sự '{actor}' không có quyền ghi vào tầng bộ nhớ '{tier}' ({target or 'chung'})."
        )

    next_state = copy.deepcopy(mem_state)
    tier_norm = tier.strip().lower()
    actor_key = normalize_actor_key(actor)
    entry = {"by": actor_key, "text": cleaned}

    if tier_norm == "chung":
        bucket_key = normalize_vi_slug(target) or "luat-an-toan-bkt"
        chung_map = next_state.setdefault("chung", {})
        lst = list(chung_map.get(bucket_key, []))
        lst.append(entry)
        chung_map[bucket_key] = lst
    elif tier_norm == "pages":
        slug = resolve_film_page_slug(target)
        if not slug:
            raise ValueError(f"Page '{target}' nằm ngoài phạm vi chuỗi Page Phim AI.")
        pages_map = next_state.setdefault("pages", {})
        lst = list(pages_map.get(slug, []))
        lst.append(entry)
        pages_map[slug] = lst
    elif tier_norm == "rieng":
        target_key = normalize_actor_key(target)
        rieng_map = next_state.setdefault("rieng", {})
        lst = list(rieng_map.get(target_key, []))
        lst.append(entry)
        rieng_map[target_key] = lst
    return next_state


def compact_rules_list(lines: list[str], max_items: int = 50) -> list[str]:
    if max_items < 1:
        raise ValueError("max_items phải >= 1")
    seen: set[str] = set()
    unique_reversed: list[str] = []
    for raw in reversed(lines or []):
        stripped = (raw or "").strip()
        if not stripped:
            continue
        key = normalize_rule_key(stripped)
        if not key or key in seen:
            continue
        seen.add(key)
        unique_reversed.append(stripped)
    unique_ordered = list(reversed(unique_reversed))
    if len(unique_ordered) > max_items:
        unique_ordered = unique_ordered[-max_items:]
    return unique_ordered


def compute_stage_transition(
    record: dict,
    action: str,
    feedback: str = "",
    date_tag: str = "2026-12-02",
) -> tuple[dict, dict | None]:
    if not isinstance(record, dict):
        raise ValueError("Hồ sơ không hợp lệ.")
    page_val = str(record.get("page") or record.get("pageSlug") or "").strip()
    if page_val and resolve_film_page_slug(page_val, str(record.get("market") or "Việt Nam")) is None:
        raise ValueError("Page tin tức không được phép đi vào luồng sản xuất phim.")

    cur_stage = int(record.get("stage", 0))
    if cur_stage < 0 or cur_stage > 6:
        raise ValueError(f"Stage hiện tại nằm ngoài phạm vi 0..6: {cur_stage}")

    act = (action or "").strip().lower()
    updated = copy.deepcopy(record)
    lesson_event: dict | None = None

    if act == "forward":
        if cur_stage >= 6:
            raise ValueError("Hồ sơ đã ở stage 6, không thể forward thêm.")
        updated["stage"] = cur_stage + 1
        updated["substep"] = 0
        updated["returned"] = False
        if feedback.strip():
            updated["feedback"] = feedback.strip()
    elif act in ("back", "qa_return"):
        if cur_stage == 3:
            note = (feedback or updated.get("feedback") or "").strip()
            if not note:
                raise ValueError("Trả sửa từ Kiểm duyệt (stage 3 -> 2) bắt buộc phải có ghi chú lỗi.")
            producer_raw = str(updated.get("producer") or "Hành")
            producer_key = normalize_actor_key(producer_raw)
            if producer_key not in STAFF_KEYS:
                producer_key = "hanh"
            updated["stage"] = 2
            updated["substep"] = 0
            updated["returned"] = True
            updated["feedback"] = note
            updated["autoJobStatus"] = "returned"
            rec_id = str(updated.get("id") or "HL-UNKNOWN")
            lesson_text = f"[{date_tag}] [{rec_id}] Tránh lỗi QA trả sửa: {note}"
            lesson_event = {
                "actor": producer_key,
                "tier": "rieng",
                "target": producer_key,
                "lesson": lesson_text,
            }
        elif cur_stage == 1:
            updated["stage"] = 0
            updated["substep"] = 0
            updated["returned"] = True
            if feedback.strip():
                updated["feedback"] = feedback.strip()
        else:
            raise ValueError(f"Không hỗ trợ trả ngược từ stage {cur_stage}.")
    else:
        raise ValueError(f"Hành động chuyển stage không hợp lệ: {action}")

    updated["rev"] = int(updated.get("rev") or 1) + 1
    return updated, lesson_event
