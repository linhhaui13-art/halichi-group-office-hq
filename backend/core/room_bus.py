# language: Python 3.11, file: backend/core/room_bus.py, target: Windows 11
"""Intra-room & inter-staff @mention dialogue bus with hard 2-turn circuit breaker."""
from __future__ import annotations

import os
import re
from typing import Callable, Awaitable

from .rules import STAFF_KEYS, STAFF_LABELS, normalize_actor_key, normalize_vi_slug

MAX_DIALOGUE_TURNS = 2

ROOM_STAFF_MAP: dict[int, tuple[str, ...]] = {
    0: ("linh",),
    1: ("minh", "van"),
    2: ("hanh", "khoi", "vu", "nhi", "tuan", "chi"),
    3: ("an", "linhcute"),
    4: ("thuy", "lan"),
    5: ("thao",),
    6: ("khang",),
}

STAFF_HOME_ROOM: dict[str, int] = {
    sk: rm for rm, keys in ROOM_STAFF_MAP.items() for sk in keys
}

STAFF_SEAT_ID: dict[str, str] = {
    "linh": "s-ceo-linh",
    "minh": "s-nc-minh",
    "van": "s-nc-van",
    "hanh": "s-sx-hanh",
    "khoi": "s-sx-khoi",
    "vu": "s-sx-vu",
    "nhi": "s-sx-nhi",
    "tuan": "s-sx-tuan",
    "chi": "s-sx-chi",
    "an": "s-kd-an",
    "linhcute": "s-kd-linhcute",
    "thuy": "s-vh-thuy",
    "lan": "s-vh-lan",
    "thao": "s-dl-thao",
    "khang": "s-kt-khang",
}

STAFF_PROFILE_FILES: dict[str, str] = {
    "linh": "linh-ceo-showrunner.md",
    "minh": "minh-xu-huong-viet.md",
    "van": "van-xu-huong-ngoai.md",
    "hanh": "hanh-bien-kich-viet.md",
    "khoi": "khoi-bien-kich-my.md",
    "vu": "vu-dao-dien-phan-canh.md",
    "nhi": "nhi-my-thuat-dna.md",
    "tuan": "tuan-quay-ai-muse.md",
    "chi": "chi-hau-ky-am-thanh.md",
    "an": "an-kiem-duyet-ky-thuat.md",
    "linhcute": "linh-cute-kiem-duyet-bkt.md",
    "thuy": "thuy-page-viet.md",
    "lan": "lan-page-ngoai.md",
    "thao": "thao-so-lieu.md",
    "khang": "khang-ky-thuat-he-thong.md",
}

STAFF_ROLE_HINTS: dict[str, str] = {
    "linh": "phản biện Hard Hook 0–3s, phân tuyến VN/US và chốt Series 72h",
    "minh": "giải phẫu 14 yếu tố phim Việt, đạo cụ mỏ neo 0.0s và lên Concept gốc",
    "van": "bản địa hoá xung đột Mỹ (Prenup, Trust Fund, HOA) và lên Concept US",
    "hanh": "dựng kịch bản văn học 5 nhịp Nhân–Quả và gọt 20 câu thoại 10–18 từ",
    "khoi": "viết kịch bản 5 nhịp tiếng Anh Mỹ tự nhiên 10–16 words/cảnh",
    "vu": "chia cảnh quay hợp lý, đổi góc máy mượt mà để không bị loạn hướng nhìn",
    "nhi": "tạo hình nhân vật thống nhất, ánh sáng đẹp mắt và khung hình gọn gàng",
    "tuan": "quay dựng hình ảnh chuyển động tự nhiên và giữ giọng nói nhân vật đồng nhất",
    "chi": "dựng phim nhịp nhanh gọn, cân bằng âm thanh dễ nghe và xếp phụ đề rõ nét",
    "an": "kiểm tra kỹ hình ảnh dọc, bố cục chữ, khớp miệng và âm thanh rõ ràng",
    "linhcute": "kiểm duyệt chính sách xanh Bật Kiếm Tiền Facebook Reels và sức giữ chân 3s đầu",
    "thuy": "tối ưu Caption kéo bình luận và xếp lịch Giờ vàng chuỗi Page Việt",
    "lan": "tối ưu Caption tiếng Anh và xếp lịch Giờ vàng EST/PST chuỗi Page Ngoại",
    "thao": "đo kiểm 3s Hook Rate, 15s Drop-off, Completion Rate mốc 24h/72h",
    "khang": "kiểm tra sự cố kỹ thuật, tự sửa lỗi nhanh và báo cáo ngắn gọn dễ hiểu cho Sếp",
}

ALL_GROUP_TOKENS = frozenset({"all", "caphong", "ca-phong", "hop", "hopphong", "team", "moinguoi"})


def extract_mentioned_staff(text: str, room_idx: int) -> list[str]:
    """Extracts ordered unique staff keys mentioned via @tag (or @all / @cả-phòng for room broadcast)."""
    if not text or "@" not in text:
        return []
    room_members = list(ROOM_STAFF_MAP.get(room_idx, ("linh",)))
    mentioned: list[str] = []

    # Match @token including Vietnamese letters and optional hyphen/underscore
    for match in re.finditer(r"@([A-Za-zÀ-ỹ0-9_-]{2,32})(?:\s+([A-Za-zÀ-ỹ0-9]{2,16}))?", text):
        first = match.group(1) or ""
        second = match.group(2) or ""
        slug1 = normalize_vi_slug(first).replace("-", "")
        if slug1 in ALL_GROUP_TOKENS or (slug1 == "ca" and normalize_vi_slug(second) == "phong"):
            for rk in room_members:
                if rk not in mentioned:
                    mentioned.append(rk)
            continue

        # Special disambiguation: "@Linh Cute" vs "@Linh"
        combined = f"{first} {second}".strip()
        if normalize_vi_slug(combined).startswith("linh-cute"):
            if "linhcute" not in mentioned:
                mentioned.append("linhcute")
            continue

        cand = normalize_actor_key(first)
        if cand in STAFF_KEYS and cand not in mentioned:
            mentioned.append(cand)
            continue
        cand2 = normalize_actor_key(combined)
        if cand2 in STAFF_KEYS and cand2 not in mentioned:
            mentioned.append(cand2)

    return mentioned


def should_auto_reply_without_mention(text: str) -> bool:
    """Triggers room lead response when a human posts a direct question or operational command."""
    raw = (text or "").strip().lower()
    if not raw or len(raw) < 4:
        return False
    if "?" in raw:
        return True
    triggers = (
        "hãy ",
        "giúp ",
        "kiểm tra",
        "báo cáo",
        "sửa ",
        "đổi ",
        "lên ý tưởng",
        "thế nào",
        "ra sao",
        "tiến độ",
        "họp ",
        "bàn giao",
        "phối hợp",
    )
    return any(t in raw for t in triggers)


def select_dialogue_participants(text: str, room_idx: int, sender_key: str) -> list[str]:
    """Determines up to MAX_DIALOGUE_TURNS (2) staff keys to participate in this chat exchange."""
    tagged = [k for k in extract_mentioned_staff(text, room_idx) if k != sender_key]
    if tagged:
        return tagged[:MAX_DIALOGUE_TURNS]

    if should_auto_reply_without_mention(text):
        room_members = [k for k in ROOM_STAFF_MAP.get(room_idx, ("linh",)) if k != sender_key]
        if len(room_members) >= 2 and any(w in text.lower() for w in ("phối hợp", "cùng", "bàn", "họp")):
            return room_members[:MAX_DIALOGUE_TURNS]
        return room_members[:1]

    return []


def _fallback_dialogue_reply(
    staff_key: str,
    room_idx: int,
    user_text: str,
    peer_next_key: str | None,
    prev_reply: tuple[str, str] | None,
    active_cards: list[dict],
    top_rule: str,
) -> str:
    label = STAFF_LABELS.get(staff_key, staff_key)
    role_hint = STAFF_ROLE_HINTS.get(staff_key, "xử lý đúng chuyên môn trạm")
    card_clause = ""
    if active_cards:
        c0 = active_cards[0]
        card_clause = f" Với tập phim \"{str(c0.get('title') or 'mới')[:60]}\","
    mem_clause = f" Đã đối chiếu sổ tay: {top_rule[:95]}." if top_rule else ""

    if prev_reply is not None:
        prev_who, _ = prev_reply
        return (
            f"Đã nhận bàn giao từ @{prev_who}.{card_clause} {label} chốt phương án {role_hint} "
            f"khớp yêu cầu \"{user_text[:70]}\".{mem_clause}"
        )

    if peer_next_key:
        peer_label = STAFF_LABELS.get(peer_next_key, peer_next_key)
        return (
            f"Đã rõ yêu cầu \"{user_text[:70]}\".{card_clause} {label} phụ trách {role_hint}, "
            f"mời @{peer_label} khớp luôn đầu mục kế tiếp để khoá luồng.{mem_clause}"
        )

    return (
        f"Đã tiếp nhận chỉ đạo \"{user_text[:75]}\".{card_clause} {label} triển khai ngay phần {role_hint}.{mem_clause}"
    )


async def run_bounded_room_dialogue(
    *,
    room_idx: int,
    sender_name: str,
    sender_key: str,
    user_text: str,
    participants: list[str],
    nhan_su_dir: str,
    agy_engine,
    memory_manager,
    load_state_fn: Callable[[], dict],
    append_ai_chat_fn: Callable[[int, str, str, str, str | None], Awaitable[None]],
) -> list[dict]:
    """
    Executes at most MAX_DIALOGUE_TURNS (2) sequential AI staff turns inside a room chat.
    Guaranteed loop-free: AI messages are marked aiGenerated=True and capped strictly at 2 turns.
    """
    queue = [sk for sk in participants if sk in STAFF_KEYS][:MAX_DIALOGUE_TURNS]
    if not queue:
        return []

    replies: list[dict] = []
    turn_idx = 0

    while queue and turn_idx < MAX_DIALOGUE_TURNS:
        sk = queue.pop(0)
        turn_idx += 1
        state = load_state_fn()
        records = [r for r in (state.get("records") or []) if r.get("kind") == "key"]
        stage_by_room = {0: (1, 6), 1: (0,), 2: (2,), 3: (3,), 4: (4,), 5: (5,)}
        allowed_stages = stage_by_room.get(room_idx, ())
        active_cards = [r for r in records if int(r.get("stage", -1)) in allowed_stages][:3]

        recent_msgs = list((state.get("roomChats") or {}).get(str(room_idx)) or [])[-6:]
        chat_transcript = "\n".join(f"- {m.get('by')}: {m.get('text')}" for m in recent_msgs)
        cards_summary = (
            "\n".join(
                f"- Tập phim \"{c.get('title')}\" (phụ trách: {c.get('producer') or 'tổ sản xuất'})"
                for c in active_cards
            )
            or "Hiện phòng chưa có thẻ hồ sơ đang neo."
        )

        page_hint = str(active_cards[0].get("page") or "") if active_cards else ""
        mkt_hint = str(active_cards[0].get("market") or "Việt Nam") if active_cards else "Việt Nam"
        mem_bundle = memory_manager.build_agent_memory_prompt(
            staff_key=sk,
            page_slug_or_name=page_hint,
            market=mkt_hint,
            topic_query=user_text,
            top_private=3,
        )

        prof_fp = os.path.join(nhan_su_dir, STAFF_PROFILE_FILES.get(sk, ""))
        prof_md = open(prof_fp, "r", encoding="utf-8").read() if os.path.isfile(prof_fp) else ""

        peer_next = queue[0] if (queue and turn_idx < MAX_DIALOGUE_TURNS) else None
        peer_instruction = ""
        if peer_next:
            peer_instruction = (
                f"Sau khi nêu phương án của bạn, hãy gọi ngắn gọn '@{STAFF_LABELS.get(peer_next, peer_next)}' "
                f"để đồng nghiệp chốt tiếp khâu liên quan."
            )
        elif turn_idx == 1 and len(ROOM_STAFF_MAP.get(room_idx, ())) > 1:
            mates = [STAFF_LABELS[m] for m in ROOM_STAFF_MAP.get(room_idx, ()) if m != sk]
            peer_instruction = (
                f"Nếu cần đồng nghiệp cùng phòng ({', '.join(mates[:3])}) phối hợp ngay, "
                f"hãy tag '@Tên' ở cuối câu; nếu tự xử lý trọn vẹn thì chốt gọn không cần tag."
            )

        task_prompt = (
            f"Bối cảnh trao đổi trực tiếp tại Phòng {room_idx} (người vừa nhắn: {sender_name}).\n"
            f"Hồ sơ đang nằm tại phòng:\n{cards_summary}\n\n"
            f"Lịch sử hội thoại gần nhất trong phòng:\n{chat_transcript}\n\n"
            f"Yêu cầu phản hồi với tư cách {STAFF_LABELS.get(sk, sk)}:\n"
            f"- Nói chuyện bằng văn nói tiếng Việt đời thường, tự nhiên, dễ hiểu; TUYỆT ĐỐI KHÔNG viết mã nội bộ ([HL-...], [M-...]) hay thông số kỹ thuật khô khan (PASS, RMS, LUFS, 720x1280, substep). Luôn gọi phim bằng tên tiếng Việt.\n"
            f"- {peer_instruction}\n"
        )

        ai_res = await agy_engine.ask_staff(
            staff_key=sk,
            staff_profile_md=prof_md,
            memory_bundle=mem_bundle,
            task_prompt=task_prompt,
            ai_config=state.get("aiConfig"),
            timeout_sec=28,
        )

        if ai_res.get("ok") and ai_res.get("text") and ai_res.get("engine") == "agy_cli":
            reply_txt = " ".join(str(ai_res["text"]).strip().split())
            if len(reply_txt) > 360:
                reply_txt = reply_txt[:357].rstrip() + "..."
        else:
            top_priv = (mem_bundle.get("privateRules") or [""])[0]
            prev_pair = (replies[-1]["author"], replies[-1]["text"]) if replies else None
            reply_txt = _fallback_dialogue_reply(
                staff_key=sk,
                room_idx=room_idx,
                user_text=user_text,
                peer_next_key=peer_next,
                prev_reply=prev_pair,
                active_cards=active_cards,
                top_rule=top_priv,
            )

        # If Turn 1 organically tagged a colleague and queue was empty, wake that colleague for Turn 2 (still <= 2!)
        handoff_target: str | None = peer_next
        if turn_idx < MAX_DIALOGUE_TURNS and not queue:
            organic_tags = [k for k in extract_mentioned_staff(reply_txt, room_idx) if k != sk and k != sender_key]
            if organic_tags:
                queue.append(organic_tags[0])
                handoff_target = organic_tags[0]

        author_label = STAFF_LABELS.get(sk, sk)
        await append_ai_chat_fn(room_idx, sk, author_label, reply_txt, handoff_target)
        replies.append(
            {
                "turn": turn_idx,
                "staffKey": sk,
                "author": author_label,
                "text": reply_txt,
                "handoffTo": handoff_target,
            }
        )

    return replies
