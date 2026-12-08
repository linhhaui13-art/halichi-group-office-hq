# language: Python 3.11, file: backend/core/rules.py, target: Windows 11
"""Pure domain rules for 14-staff 4-Brain access control, page slug isolation, Smart Substep Rework, and Kanban transitions."""
from __future__ import annotations

import copy
import re
import unicodedata

EXCLUDED_SLUGS: frozenset[str] = frozenset({"tin-nay-nghia-la-gi"})
EXCLUDED_COMPACT_TOKENS: frozenset[str] = frozenset({"tinnaynghialagi"})

CHUNG_WRITERS: frozenset[str] = frozenset({"owner", "linh", "linhcute", "an", "khang"})
PAGES_WRITERS: frozenset[str] = frozenset({"owner", "linh", "thuy", "lan", "thao"})
STAFF_KEYS: tuple[str, ...] = (
    "linh",
    "minh",
    "van",
    "hanh",
    "khoi",
    "vu",
    "nhi",
    "tuan",
    "chi",
    "an",
    "linhcute",
    "thuy",
    "lan",
    "thao",
    "khang",
)

STAFF_LABELS: dict[str, str] = {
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
    "khang": "Khang Kỹ Thuật",
}

AI_PERSONA_LABELS: dict[str, str] = {
    "linh": "Trợ lý Điều phối AI",
    "minh": "Minh Xu hướng Việt",
    "van": "Vân Xu hướng Ngoại",
    "hanh": "Hạnh Biên kịch Việt",
    "khoi": "Khôi Biên kịch Mỹ",
    "vu": "Đức Đạo diễn 180°",
    "nhi": "Nhi Mỹ thuật DNA",
    "tuan": "Kiên Quay AI",
    "chi": "Chi Hậu kỳ Mix",
    "an": "An Kiểm duyệt Kỹ thuật",
    "linhcute": "Linh Cute Kiểm duyệt BKT",
    "thuy": "Thủy Page Việt",
    "lan": "Lan Page Ngoại",
    "thao": "Thảo Số liệu 72h",
    "khang": "Khang Kỹ Thuật",
}

PRODUCER_TO_KEY: dict[str, str] = {
    "trợ lý": "linh",
    "tro ly": "linh",
    "trợ lý điều phối": "linh",
    "trợ lý điều phối ai": "linh",
    "đức": "vu",
    "duc": "vu",
    "đức đạo diễn": "vu",
    "đức đạo diễn 180°": "vu",
    "kiên": "tuan",
    "kien": "tuan",
    "kiên quay ai": "tuan",
    "hạnh": "hanh",
    "hạnh biên kịch": "hanh",
    "hạnh biên kịch việt": "hanh",
    "hanh": "hanh",
    "hanh_bk": "hanh",
    "hanh-bk": "hanh",
    "hành": "hanh",
    "khôi": "khoi",
    "khôi biên kịch": "khoi",
    "khôi biên kịch mỹ": "khoi",
    "khoi": "khoi",
    "vũ": "vu",
    "vũ đạo diễn": "vu",
    "vu": "vu",
    "nhi": "nhi",
    "nhi mỹ thuật": "nhi",
    "tuân": "tuan",
    "tuân quay ai": "tuan",
    "tuân hình ảnh": "tuan",
    "tuan": "tuan",
    "chi": "chi",
    "chi hậu kỳ": "chi",
    "an": "an",
    "an kiểm duyệt": "an",
    "an kiểm duyệt kỹ thuật": "an",
    "linh": "linh",
    "linh ceo": "linh",
    "linh tổng đạo diễn": "linh",
    "minh": "minh",
    "minh xu hướng việt": "minh",
    "vân": "van",
    "vân xu hướng ngoại": "van",
    "van": "van",
    "linh cute": "linhcute",
    "linh cute kiểm duyệt bkt": "linhcute",
    "linhcute": "linhcute",
    "thủy": "thuy",
    "thủy page việt": "thuy",
    "thuy": "thuy",
    "lan": "lan",
    "lan page ngoại": "lan",
    "thảo": "thao",
    "thảo số liệu": "thao",
    "thao": "thao",
    "khang": "khang",
    "khang kỹ thuật": "khang",
    "khang ky thuat": "khang",
    "kỹ thuật": "khang",
    "ky thuat": "khang",
    "bác sĩ hệ thống": "khang",
    "bac si he thong": "khang",
    "it": "khang",
}

EDITABLE_NUM_FIELDS: frozenset[str] = frozenset({"v24", "e24", "v72", "e72", "amount", "substep"})
EDITABLE_STR_FIELDS: frozenset[str] = frozenset(
    {
        "title",
        "category",
        "source",
        "notes",
        "deadline",
        "market",
        "page",
        "filmDuration",
        "scriptMode",
        "researcher",
        "producer",
        "observed",
        "script",
        "draft",
        "subs",
        "thumb",
        "muse",
        "caption",
        "rights",
        "format",
        "slot",
        "planned",
        "link",
        "actual",
        "feedback",
        "conclusion",
    }
)
EDITABLE_OBJ_FIELDS: frozenset[str] = frozenset({"filmPlan", "aiGateReview"})
FORBIDDEN_CLIENT_FIELDS: frozenset[str] = frozenset(
    {
        "id",
        "stage",
        "rev",
        "kind",
        "history",
        "versions",
        "returned",
        "closed",
        "decision",
        "childId",
        "parentId",
    }
)


def normalize_vi_slug(text: str) -> str:
    if not text:
        return ""
    replaced = str(text).replace("\u0110", "D").replace("\u0111", "d")
    decomposed = unicodedata.normalize("NFD", replaced)
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", stripped.lower()).strip("-")


def is_excluded_news_page(text: str) -> bool:
    """Blocks tin-nay-nghia-la-gi in slug, @handle, CamelCase, URL, or Vietnamese display-name form."""
    if not text:
        return False
    slug = normalize_vi_slug(text)
    if slug in EXCLUDED_SLUGS or "tin-nay-nghia-la-gi" in slug:
        return True
    compact = slug.replace("-", "")
    return any(tok in compact for tok in EXCLUDED_COMPACT_TOKENS)


def normalize_actor_key(actor: str) -> str:
    if not actor:
        return ""
    raw = str(actor).strip().lower()
    if raw == "owner":
        return "owner"
    if raw in PRODUCER_TO_KEY:
        return PRODUCER_TO_KEY[raw]
    # Check diacritic-sensitive prefix before stripping accents so "Hạnh ..." -> hanh_bk vs "Hành ..." -> hanh
    if raw.startswith("khôi") or raw.startswith("khoi"):
        return "khoi"
    if raw.startswith("hạnh") or raw.startswith("hành"):
        return "hanh"
    slug_hyphen = normalize_vi_slug(raw)
    if slug_hyphen in ("s-sx-khoi", "khoi-bien-kich", "khoi-bien-kich-my"):
        return "khoi"
    slug = slug_hyphen.replace("-", "")
    alias_map = {
        "sceolinh": "linh",
        "snclinh": "linh",
        "sncminh": "minh",
        "minhxuhuongviet": "minh",
        "sncvan": "van",
        "vanxuhuongngoai": "van",
        "ssxhanh": "hanh",
        "ssxhanhbk": "hanh",
        "hanhbk": "hanh",
        "hanhbienkichviet": "hanh",
        "ssxkhoi": "khoi",
        "khoibienkichmy": "khoi",
        "ssxvu": "vu",
        "vudaodien": "vu",
        "ssxnhi": "nhi",
        "nhimythuat": "nhi",
        "ssxtuan": "tuan",
        "tuanquayai": "tuan",
        "tuanhinhanh": "tuan",
        "ssxchi": "chi",
        "chihauky": "chi",
        "skdan": "an",
        "ankiemduyet": "an",
        "ankiemduyetkythuat": "an",
        "skdlinhcute": "linhcute",
        "linhcutekiemduyetbkt": "linhcute",
        "svhthuy": "thuy",
        "thuypageviet": "thuy",
        "svhlan": "lan",
        "lanpagengoai": "lan",
        "sdlthao": "thao",
        "thaosolieu": "thao",
    }
    if slug in STAFF_KEYS:
        return slug
    return alias_map.get(slug, slug)


def resolve_film_page_slug(page_name: str, market: str = "Việt Nam") -> str | None:
    if is_excluded_news_page(page_name):
        return None
    raw = normalize_vi_slug(page_name)
    if not raw:
        raw = "phim-gia-dinh"
    if is_excluded_news_page(raw):
        return None
    mkt_raw = normalize_vi_slug(market)
    prefix = "us-" if mkt_raw in ("nuoc-ngoai", "us", "global", "english") else "vn-"
    if raw.startswith("vn-") or raw.startswith("us-"):
        slug = raw
    elif prefix == "vn-" and "phim" not in raw:
        slug = f"vn-phim-{raw}"
    else:
        slug = f"{prefix}{raw}"
    if is_excluded_news_page(slug):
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
        if not (target or "").strip() or is_excluded_news_page(target):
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
    cleaned = " ".join((rule_text or "").split())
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


def compact_rules_list(lines: list[str], max_items: int | None = None) -> list[str]:
    if max_items is not None and max_items < 1:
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
    if max_items is not None and len(unique_ordered) > max_items:
        unique_ordered = unique_ordered[-max_items:]
    return unique_ordered


def _parse_optional_number(val):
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


def apply_editable_fields(record: dict, data: dict) -> dict:
    """Applies only allow-listed editable fields onto a copy of record; rejects direct id or stage tampering."""
    if not isinstance(data, dict):
        return copy.deepcopy(record)
    if "id" in data and str(data["id"] or "").strip() and str(data["id"]).strip() != str(record.get("id") or ""):
        raise ValueError("Không được phép ghi đè mã định danh (id) của hồ sơ.")
    if "stage" in data and str(data["stage"]) != str(record.get("stage", 0)):
        raise ValueError("Không được phép nhảy cóc hoặc ghi đè trực tiếp trường stage.")

    updated = copy.deepcopy(record)
    for k, v in data.items():
        if k in FORBIDDEN_CLIENT_FIELDS or k == "stepName":
            continue
        if k in EDITABLE_NUM_FIELDS:
            updated[k] = _parse_optional_number(v)
        elif k in EDITABLE_OBJ_FIELDS and isinstance(v, dict):
            updated[k] = copy.deepcopy(v)
        elif k in EDITABLE_STR_FIELDS:
            updated[k] = str(v) if v is not None else ""
    return updated


def resolve_qa_rework_target(record: dict, feedback: str) -> tuple[int, str, bool]:
    """Routes explicit QA stage-tag defects to exact (substep 0..4, specialist_key, explicit_tag_used)."""
    norm_fb = normalize_vi_slug(feedback)
    mkt_norm = normalize_vi_slug(str(record.get("market") or "Việt Nam"))
    is_us = mkt_norm in ("nuoc-ngoai", "us", "global", "english") or str(record.get("pageSlug") or "").startswith("us-")

    tag_routes = (
        (("loi-hau-ky", "substep-4", "chi-hau-ky"), (4, "chi")),
        (("loi-quay-ai", "loi-quay", "substep-3", "tuan-quay-ai"), (3, "tuan")),
        (("loi-my-thuat", "loi-keyframe", "substep-2", "nhi-my-thuat"), (2, "nhi")),
        (("loi-phan-canh", "loi-dao-dien", "substep-1", "vu-dao-dien"), (1, "vu")),
        (("loi-bien-kich", "substep-0", "hanh-bien-kich", "khoi-bien-kich"), (0, "khoi" if is_us else "hanh")),
    )
    for prefixes, (step_idx, sk) in tag_routes:
        if any(norm_fb.startswith(p) or f"-{p}-" in f"-{norm_fb}-" for p in prefixes):
            return step_idx, sk, True

    producer_raw = str(record.get("producer") or ("Khôi Biên kịch Mỹ" if is_us else "Hạnh Biên kịch Việt")).strip()
    producer_key = normalize_actor_key(producer_raw)
    if producer_key not in STAFF_KEYS:
        raise ValueError(
            f"Nhân sự sản xuất '{producer_raw}' không hợp lệ (chỉ gán cho 14 nhân sự AI chuẩn)."
        )
    substep_by_key = {"hanh": 0, "khoi": 0, "vu": 1, "nhi": 2, "tuan": 3, "chi": 4}
    return substep_by_key.get(producer_key, 0), producer_key, False


def compute_stage_transition(
    record: dict,
    action: str,
    feedback: str = "",
    date_tag: str = "2026-12-03",
) -> tuple[dict, dict | None]:
    if not isinstance(record, dict):
        raise ValueError("Hồ sơ không hợp lệ.")
    for pg_field in ("page", "pageSlug"):
        pg_val = str(record.get(pg_field) or "").strip()
        if pg_val and resolve_film_page_slug(pg_val, str(record.get("market") or "Việt Nam")) is None:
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
        updated.pop("aiGateReview", None)
        if feedback.strip():
            updated["feedback"] = feedback.strip()
    elif act in ("back", "qa_return"):
        updated.pop("aiGateReview", None)
        if cur_stage == 3:
            note = " ".join((feedback or "").split())
            if not note:
                raise ValueError("Trả sửa từ Kiểm duyệt (stage 3 -> 2) bắt buộc phải có ghi chú lỗi.")
            rework_substep, target_key, explicit_tag = resolve_qa_rework_target(updated, note)
            updated["stage"] = 2
            updated["substep"] = rework_substep
            updated["returned"] = True
            updated["feedback"] = note
            updated["autoJobStatus"] = "returned"
            if explicit_tag:
                updated["producer"] = STAFF_LABELS.get(target_key, updated.get("producer") or target_key)
            rec_id = str(updated.get("id") or "HL-UNKNOWN")
            title_short = str(updated.get("title") or "").split("|")[-1].strip()[:60]
            title_part = f" ({title_short})" if title_short else ""
            lesson_text = f"[{date_tag}] [QA Trả sửa · {rec_id}]{title_part} Lỗi cần tránh: {note}"
            lesson_event = {
                "actor": target_key,
                "tier": "rieng",
                "target": target_key,
                "substep": rework_substep,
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
