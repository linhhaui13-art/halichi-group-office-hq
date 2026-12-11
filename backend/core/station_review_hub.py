# language: Python 3.11, file: backend/core/station_review_hub.py, target: Windows 11
"""Posts real AI-authored critique & 1-click approval cards directly into the exact Team Zalo Room for every station."""
from __future__ import annotations

import os
import uuid
from typing import Any

from .database import utc_now_iso
from .gate_prereview import build_gate1_ai_review, build_gate2_ai_review, build_gate3_ai_review
from .javis_chat_hub import build_record_action_card
from .room_bus import STAFF_PROFILE_FILES
from .rules import AI_PERSONA_LABELS


def resolve_station_chat_room(record: dict) -> str:
    """Maps a film record's current stage to its exact Team Zalo Room key."""
    stg = int(record.get("stage") or 0)
    if stg <= 1:
        return "1"
    if stg == 2:
        return "2"
    if stg == 3:
        return "3"
    if stg == 4:
        return "4"
    return "5"


def _pick_reviewer_for_stage(record: dict, stage: int) -> str:
    is_us = str(record.get("market") or "").strip().lower() in ("nước ngoài", "nuoc ngoai", "us", "en")
    if stage <= 1:
        return "van" if is_us else "minh"
    if stage == 2:
        return "khoi" if is_us else "hanh"
    if stage == 3:
        return "linhcute"
    if stage == 4:
        return "lan" if is_us else "thuy"
    return "thao"


def _clean_idea_title(raw_title: str) -> str:
    txt = str(raw_title or "").strip()
    if "|" in txt:
        parts = [p.strip() for p in txt.split("|") if p.strip()]
        if parts:
            txt = parts[-1]
    return txt or "Ý tưởng phim mới"


def _strip_md(txt: str) -> str:
    s = str(txt or "").replace("**", "").replace("__", "").replace("`", "")
    return " ".join(s.split()).strip()


async def publish_station_review_to_chat(office_app, record_id: str, force: bool = False) -> dict[str, Any]:
    """Runs the responsible AI staff (via real Antigravity CLI when available) to critique a record and post an interactive approval card into its exact Team Chat Room."""
    state = office_app.db.load_state_dict()
    records = state.get("records") or []
    rec_idx = next((i for i, r in enumerate(records) if str(r.get("id") or "") == record_id), -1)
    if rec_idx < 0:
        return {"ok": False, "error": f"Không tìm thấy hồ sơ {record_id}"}

    rec = dict(records[rec_idx])
    stg = int(rec.get("stage") or 0)
    room_key = resolve_station_chat_room(rec)
    reviewer_key = _pick_reviewer_for_stage(rec, stg)
    reviewer_name = AI_PERSONA_LABELS.get(reviewer_key, reviewer_key)

    # Deduplicate: skip if we already posted a review card for this record at this exact stage (unless forced)
    if not force:
        existing_msgs = (state.get("roomChats") or {}).get(room_key) or []
        for m in existing_msgs[-30:]:
            ac = m.get("actionCard") if isinstance(m, dict) else None
            if (
                isinstance(ac, dict)
                and ac.get("kind") == "record_card"
                and ac.get("recordId") == record_id
                and int(ac.get("stage", -1)) == stg
                and m.get("reviewGateStage") == stg
            ):
                return {"ok": True, "skipped": True, "room": room_key, "recordId": record_id}

    # Baseline structured review (always fast & grounded in 3-tier memory)
    if stg <= 1:
        base_rev = build_gate1_ai_review(rec, office_app.memory)
    elif stg == 3:
        base_rev = build_gate2_ai_review(rec, office_app.memory)
    elif stg >= 5:
        base_rev = build_gate3_ai_review(rec, office_app.memory)
    else:
        base_rev = {
            "gate": 0,
            "reviewer": reviewer_name,
            "score": 80,
            "verdict": "PASS",
            "strengths": [],
            "risks": [],
            "recommendation": "Sẵn sàng bàn giao bước tiếp theo.",
        }

    # Ask real Antigravity AI brain (agy.exe) as Minh/Vân / Linh Cute / Thảo to write a genuine, natural Zalo critique
    prof_fp = os.path.join(office_app.nhan_su_dir, STAFF_PROFILE_FILES.get(reviewer_key, ""))
    prof_md = open(prof_fp, "r", encoding="utf-8").read() if os.path.isfile(prof_fp) else ""
    mem_bundle = office_app.memory.build_agent_memory_prompt(
        staff_key=reviewer_key,
        page_slug_or_name=str(rec.get("page") or ""),
        market=str(rec.get("market") or "Việt Nam"),
        topic_query=f"{rec.get('title') or ''} {rec.get('notes') or ''}"[:240],
        top_private=3,
    )

    notes_snippet = str(rec.get("notes") or rec.get("feedback") or rec.get("caption") or "")[:900]
    if stg <= 1:
        task_prompt = (
            f"AI Muse vừa quét ra ý tưởng phim dọc 9:16 sau đây:\n"
            f"- Tiêu đề: {rec.get('title')}\n"
            f"- Page dự kiến: {rec.get('page')}\n"
            f"- Nội dung & Hook Muse đề xuất:\n{notes_snippet}\n\n"
            f"Với vai trò {reviewer_name}, hãy đọc kỹ, lọc và nhận xét thật ngắn gọn bằng tiếng Việt đời thường như nhắn Zalo cho Sếp (KHÔNG dùng dấu ** hay ký hiệu lập trình), đúng 3 dòng:\n"
            f"• Điểm mạnh: (1 câu về sức hút 3 giây đầu / xung đột)\n"
            f"• Rủi ro / Lưu ý: (1 câu thật thà xem có điểm nào yếu, trùng hoặc cần cẩn thận không)\n"
            f"• Đề xuất của em: (Nên duyệt vào xưởng hay Bỏ qua / chỉnh nhẹ gì, chốt rõ 1 câu)"
        )
    elif stg == 3:
        task_prompt = (
            f"Tập phim [{record_id}] '{rec.get('title')}' vừa hoàn tất dựng và vào Kiểm duyệt QA.\n"
            f"Thông tin/Ghi chú: {notes_snippet}\n"
            f"Với vai trò {reviewer_name}, hãy nhận xét ngắn gọn như nhắn Zalo cho Sếp (KHÔNG dùng dấu **), đúng 3 dòng:\n"
            f"• Kỹ thuật & Hình/Tiếng: (1 câu)\n"
            f"• Chính sách BKT & Giữ chân 3s: (1 câu)\n"
            f"• Đề xuất của em: (Nên duyệt cho đăng hay trả sửa khâu nào)"
        )
    elif stg == 4:
        task_prompt = (
            f"Tập phim [{record_id}] '{rec.get('title')}' đã qua Kiểm duyệt và sẵn sàng đăng lên Page {rec.get('page')}.\n"
            f"Với vai trò {reviewer_name}, hãy báo cáo ngắn gọn 2 câu tiếng Việt đời thường về khung giờ vàng & caption đề xuất để Sếp nắm."
        )
    elif stg >= 5:
        task_prompt = (
            f"Tập phim [{record_id}] '{rec.get('title')}' có số liệu: 24h={rec.get('v24', 'chưa đo')}, 72h={rec.get('v72', 'chưa đo')}.\n"
            f"Với vai trò {reviewer_name}, hãy phân tích ngắn 3 dòng như nhắn Zalo (KHÔNG dùng dấu **): Hiệu quả, Điểm rơi người xem, và Đề xuất (Làm tiếp Tập sau / Đổi góc / Dừng)."
        )
    else:
        task_prompt = (
            f"Tập phim [{record_id}] '{rec.get('title')}' đang ở Xưởng Sản Xuất.\n"
            f"Với vai trò {reviewer_name}, báo tiến độ ngắn gọn 2 câu đời thường cho Sếp."
        )

    ai_comment = ""
    ai_engine_used = "fallback"
    try:
        ai_res = await office_app.agy.ask_staff(
            staff_key=reviewer_key,
            staff_profile_md=prof_md,
            memory_bundle=mem_bundle,
            task_prompt=task_prompt,
            ai_config=state.get("aiConfig"),
            timeout_sec=32,
        )
        if ai_res.get("ok") and ai_res.get("text") and ai_res.get("engine") == "agy_cli":
            raw_lines = [ln.strip().replace("**", "").replace("`", "") for ln in str(ai_res["text"]).splitlines() if ln.strip()]
            ai_comment = "\n".join(raw_lines[:6])[:560]
            ai_engine_used = "agy_cli"
    except Exception:
        ai_comment = ""

    if not ai_comment:
        s_txt = _strip_md((base_rev.get("strengths") or ["Đúng tệp khán giả & cấu trúc phim dọc 9:16."])[0])
        r_txt = _strip_md((base_rev.get("risks") or ["Chưa thấy lỗi chính sách nghiêm trọng, Sếp xem lại tiêu đề & Hook trước khi chốt."])[0])
        rec_txt = _strip_md(base_rev.get("recommendation") or "Đề xuất Sếp xem và duyệt cho chạy tiếp.")
        if stg <= 1:
            ai_comment = (
                f"• Điểm mạnh: {s_txt}\n"
                f"• Lưu ý: {r_txt}\n"
                f"• Đề xuất của em: {rec_txt}"
            )
        elif stg == 3:
            ai_comment = (
                f"• Kiểm tra kỹ thuật & BKT: {s_txt}\n"
                f"• Lưu ý: {r_txt}\n"
                f"• Đề xuất của em: {rec_txt}"
            )
        elif stg >= 5:
            ai_comment = (
                f"• Kết quả đo kiểm: {s_txt}\n"
                f"• Điểm cần chú ý: {r_txt}\n"
                f"• Đề xuất của em: {rec_txt}"
            )
        else:
            ai_comment = f"Em đã tiếp nhận hồ sơ này và cập nhật vào nhóm để Sếp tiện theo dõi: {rec_txt}"

    # Save enriched aiGateReview back onto record
    base_rev["reviewer"] = reviewer_name
    base_rev["chatSummary"] = ai_comment
    base_rev["engine"] = ai_engine_used
    base_rev["roomKey"] = room_key
    rec["aiGateReview"] = base_rev

    # Reload latest state before writing to avoid clobbering concurrent changes
    fresh_state = office_app.db.load_state_dict()
    f_recs = fresh_state.get("records") or []
    f_idx = next((i for i, r in enumerate(f_recs) if str(r.get("id") or "") == record_id), -1)
    if f_idx >= 0:
        f_recs[f_idx]["aiGateReview"] = base_rev
        rec = f_recs[f_idx]

    idea_name = _clean_idea_title(str(rec.get("title") or ""))
    if stg <= 1:
        opener = f"Sếp ơi, em vừa đọc và lọc lại ý tưởng \"{idea_name}\" — gửi Sếp nhận xét để chốt nhanh nhé:\n{ai_comment}"
    elif stg == 3:
        opener = f"Sếp ơi, em và An vừa kiểm duyệt xong tập \"{idea_name}\" — gửi Sếp xem video và chốt cho đăng nhé:\n{ai_comment}"
    elif stg == 4:
        opener = f"Sếp ơi, tập \"{idea_name}\" đã sang khâu lên sóng — em báo lịch dự kiến để Sếp nắm:\n{ai_comment}"
    elif stg >= 5:
        opener = f"Sếp ơi, tập \"{idea_name}\" đã có kết quả đo 72h — em gửi phân tích để Sếp chốt hướng làm tập tiếp nhé:\n{ai_comment}"
    else:
        opener = f"Sếp ơi, em cập nhật tiến độ tập \"{idea_name}\" ngay tại nhóm xưởng:\n{ai_comment}"

    card = build_record_action_card(rec)
    card["aiReviewText"] = ai_comment
    card["reviewRoom"] = room_key

    msg_obj = {
        "id": "m-" + uuid.uuid4().hex[:8],
        "channel": room_key,
        "by": reviewer_name,
        "staffKey": reviewer_key,
        "text": opener,
        "t": utc_now_iso(),
        "aiGenerated": True,
        "reviewGateStage": stg,
        "actionCard": card,
    }
    chats = fresh_state.setdefault("roomChats", {})
    bucket = list(chats.get(room_key) or [])
    bucket.append(msg_obj)
    chats[room_key] = bucket[-80:]
    office_app.db.save_state_dict(fresh_state)

    await office_app.broadcast("room_chat", {"room": room_key, **msg_obj})
    await office_app.broadcast("state_updated", {"id": record_id, "stage": stg, "event": "station_review_posted", "room": room_key})
    return {"ok": True, "room": room_key, "recordId": record_id, "reviewer": reviewer_key, "engine": ai_engine_used}
