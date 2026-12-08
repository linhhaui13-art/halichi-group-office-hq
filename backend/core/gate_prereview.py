# language: Python 3.11, file: backend/core/gate_prereview.py, target: Windows 11
"""Automatic Round-1 AI Pre-Review for all 3 Human Gates (Stage 1 Concept, Stage 3 QA, Stage 6 72h Series)."""
from __future__ import annotations

import re
from typing import Any

from .database import utc_now_iso
from .rules import is_excluded_news_page

BKT_RISKY_TERMS = (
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
)


def _pick_team_and_page(rec: dict) -> tuple[str, str]:
    mkt = str(rec.get("market") or "Việt Nam").strip()
    title = str(rec.get("title") or "")
    notes = str(rec.get("notes") or "")
    page = str(rec.get("page") or "").strip()
    blob = f"{title} {notes} {page}".lower()

    if mkt == "Nước ngoài" or "us-" in blob or "us family" in blob:
        best_page = page or "US Family Drama Shorts"
        return "Khôi Biên kịch Mỹ", best_page

    if not page:
        hao_mon_kw = ("hào môn", "chủ tịch", "tổng tài", "tập đoàn", "biệt thự", "hợp đồng", "thừa kế", "tỷ phú")
        page = "VN Rạp Phim Hào Môn" if any(k in blob for k in hao_mon_kw) else "VN Phim Gia Đình"
    return "Hạnh Biên kịch Việt", page


def build_gate1_ai_review(rec: dict, memory_mgr: Any | None = None) -> dict:
    """Round-1 AI Pre-Review at Gate 1 (Stage 1 — Trợ lý Điều phối AI). Never auto-advances past Stage 1."""
    title = str(rec.get("title") or "").strip()
    notes = str(rec.get("notes") or "").strip()
    page = str(rec.get("page") or "").strip()
    mkt = str(rec.get("market") or "Việt Nam").strip()
    blob = f"{title} {notes} {page}".lower()

    producer, best_page = _pick_team_and_page(rec)
    hit_banned = [w for w in BKT_RISKY_TERMS if w in blob]
    is_news = is_excluded_news_page(page) or is_excluded_news_page(str(rec.get("pageSlug") or ""))

    bkt_ok = (not hit_banned) and (not is_news)
    if is_news:
        bkt_note = "Cảnh báo: Kênh tin tức bị loại khỏi dây chuyền Phim AI."
    elif hit_banned:
        bkt_note = f"Cảnh báo từ khóa rủi ro chính sách Facebook: {', '.join(hit_banned)}."
    else:
        bkt_note = "Chủ đề sạch chính sách bật kiếm tiền Facebook (xanh BKT)."

    hook_ok = len(title) >= 8 and (len(notes) >= 18 or "|" in title)
    hook_note = (
        "Đã có rõ tình huống mâu thuẫn / gợi ý mở màn 3 giây đầu."
        if hook_ok
        else "Ghi chú mở màn 3 giây đầu hơi ngắn — Sếp có thể dặn thêm cú va chạm mở cảnh."
    )

    team_label = "Đội Mỹ (Khôi → Đức 180° → Nhi → Kiên → Chi)" if producer.startswith("Khôi") else "Đội Việt (Hạnh → Đức 180° → Nhi → Kiên → Chi)"
    team_note = f"Gợi ý giao {team_label} · Page đích: {best_page}."

    memory_tip = ""
    if memory_mgr is not None:
        try:
            sk = "khoi" if producer.startswith("Khôi") else "hanh"
            bundle = memory_mgr.build_agent_memory_prompt(
                staff_key=sk,
                page_slug_or_name=best_page,
                market=mkt,
                topic_query=f"{title} {notes}",
                max_rules_per_tier=2,
            )
            hits = bundle.get("privateRules") or bundle.get("companyRules") or []
            if hits:
                first_rule = hits[-1]
                memory_tip = str(first_rule.get("text") if isinstance(first_rule, dict) else first_rule)[:160]
        except Exception:
            memory_tip = ""

    overall_pass = bkt_ok and hook_ok
    status = "PASS" if overall_pass else "WARN"
    recommendation = (
        f"Đạt vòng 1 — Đề xuất Sếp DUYỆT giao {producer} quay cho {best_page}."
        if overall_pass
        else ("Cần chỉnh lại chủ đề do dính cảnh báo chính sách Facebook." if not bkt_ok else "Ý tưởng ổn — Sếp nên bổ sung thêm 1 câu mở màn 3 giây đầu trước khi bấm duyệt.")
    )

    return {
        "gate": 1,
        "reviewer": "Trợ lý Điều phối AI",
        "status": status,
        "recommendation": recommendation,
        "suggestedProducer": producer,
        "suggestedPage": best_page,
        "checks": [
            {"label": "Luật xanh Facebook (BKT)", "ok": bkt_ok, "note": bkt_note},
            {"label": "Sức hút mở màn 3 giây đầu", "ok": hook_ok, "note": hook_note},
            {"label": "Phân công xưởng & Page đích", "ok": True, "note": team_note},
        ],
        "memoryTip": memory_tip,
        "reviewedAt": utc_now_iso(),
    }


def build_gate2_ai_review(
    *,
    passed: bool,
    metrics: dict | None = None,
    cue_count: int = 0,
    issues: list[str] | None = None,
) -> dict:
    """Builds structured Round-1 QA verdict for Gate 2 (Stage 3 — An QA & Linh Cute BKT)."""
    m = metrics or {}
    iss = issues or []
    w = int(m.get("width") or 0)
    h = int(m.get("height") or 0)
    dur = float(m.get("duration") or 0.0)
    rms = int(m.get("peak_rms") or 0)

    vid_ok = passed or not any("tỉ lệ" in x.lower() or "video" in x.lower() or "thời lượng" in x.lower() for x in iss)
    aud_ok = passed or not any("âm" in x.lower() or "rms" in x.lower() for x in iss)
    sub_ok = passed or not any("phụ đề" in x.lower() or "srt" in x.lower() or "ngôn ngữ" in x.lower() for x in iss)
    bkt_ok = passed or not any("bkt" in x.lower() or "tin tức" in x.lower() or "caption" in x.lower() for x in iss)

    return {
        "gate": 2,
        "reviewer": "An QA & Linh Cute BKT",
        "status": "PASS" if passed else "WARN",
        "recommendation": (
            "Đạt chuẩn vòng 1 (kỹ thuật + luật xanh Facebook) — Mời Sếp xem video phía trên rồi bấm Duyệt."
            if passed
            else f"Phát hiện {len(iss)} lỗi cần chỉnh sửa: {iss[0] if iss else 'Kiểm tra lại bản dựng.'}"
        ),
        "checks": [
            {
                "label": "Khung dọc 9:16 & thời lượng",
                "ok": vid_ok,
                "note": f"Khung {w}x{h} · dài {dur:.1f} giây" if (w and h) else ("Đạt chuẩn khung dọc" if vid_ok else "Sai kích thước hoặc thiếu file video"),
            },
            {
                "label": "Giọng nói rõ ràng",
                "ok": aud_ok,
                "note": f"Sóng tiếng rõ (độ to {rms})" if rms else ("Đạt chuẩn âm lượng" if aud_ok else "Âm thanh quá nhỏ hoặc bị mất tiếng"),
            },
            {
                "label": "Phụ đề & ảnh bìa",
                "ok": sub_ok,
                "note": f"Khớp {cue_count} câu phụ đề & đủ ảnh bìa" if cue_count else ("Đủ phụ đề & ảnh bìa" if sub_ok else "Thiếu phụ đề hoặc sai định dạng"),
            },
            {
                "label": "Luật xanh bật kiếm tiền (BKT)",
                "ok": bkt_ok,
                "note": "Sạch từ cấm & tư liệu nguyên gốc 100%" if bkt_ok else "Chạm cảnh báo chính sách bật kiếm tiền",
            },
        ],
        "memoryTip": "",
        "reviewedAt": utc_now_iso(),
    }


def build_gate3_ai_review(rec: dict, all_records: list[dict]) -> dict:
    """Round-1 AI Pre-Review at Gate 3 (Stage 6 — Thảo Số liệu & Trợ lý Điều phối AI). Never auto-closes Stage 6."""
    rid = str(rec.get("id") or "")
    page_name = str(rec.get("page") or "VN Phim Gia Đình")
    v24 = rec.get("v24")
    v72 = rec.get("v72")
    e72 = rec.get("e72")
    e24 = rec.get("e24")

    peers = [
        float(x["v72"])
        for x in (all_records or [])
        if isinstance(x, dict) and x.get("id") != rid and x.get("page") == page_name and x.get("v72") is not None
    ]
    avg_v72 = (sum(peers) / len(peers)) if peers else 5000.0

    # Derive decision from actual 72h (or 24h fallback if 72h not filled yet)
    if v72 is not None and str(v72).strip() != "":
        v_num = float(v72)
        e_num = float(e72 or 0)
        er = round((e_num / max(1.0, v_num)) * 100.0, 2)
        ratio = round(v_num / max(1.0, avg_v72), 2)
        if v_num == 0:
            dec = "Dừng"
            status = "WARN"
            perf_note = "0 lượt xem sau 72h — cần kiểm tra lại sức khỏe Page."
        elif v_num >= avg_v72 * 1.2:
            dec = "Làm tiếp"
            status = "PASS"
            perf_note = f"{int(v_num):,} lượt xem (gấp {ratio} lần mức trung bình Page, tương tác {er}%)."
        elif v_num >= avg_v72 * 0.5:
            dec = "Đổi góc"
            status = "PASS"
            perf_note = f"{int(v_num):,} lượt xem ({ratio} lần chuẩn Page, tương tác {er}%) — nên giữ chủ đề nhưng đổi mở màn mạnh hơn."
        else:
            dec = "Dừng"
            status = "WARN"
            perf_note = f"{int(v_num):,} lượt xem (thấp hơn 50% chuẩn Page {int(avg_v72):,}) — nên dừng dồn sức cho series khác."
        has_metrics = True
    elif v24 is not None and str(v24).strip() != "":
        v_num = float(v24)
        e_num = float(e24 or 0)
        er = round((e_num / max(1.0, v_num)) * 100.0, 2)
        dec = "Làm tiếp" if v_num >= 3000 else "Đổi góc"
        status = "PASS"
        perf_note = f"Mới có số liệu 24h: {int(v_num):,} lượt xem (tương tác {er}%). Chờ thêm mốc 72h để chắc chắn hơn."
        has_metrics = True
    else:
        dec = "Đổi góc"
        status = "WARN"
        perf_note = "Chưa nhập số liệu lượt xem thực tế 24h/72h từ Facebook."
        has_metrics = False

    title = str(rec.get("title") or "Tập phim").strip()
    base_title = re.sub(r"\s*\|\s*(Tập|Bài)\s*\d+$", "", title, flags=re.I)
    ep_m = re.search(r"\|\s*(?:Tập|Bài)\s*(\d+)$", title, flags=re.I)
    next_ep = (int(ep_m.group(1)) + 1) if ep_m else 2
    next_title = f"{base_title} | Tập {next_ep:02d}"

    direction_map = {
        "Làm tiếp": "Giữ nguyên dàn nhân vật & mạch xung đột đang hút người xem, đẩy mạnh cú lật ở tập kế tiếp.",
        "Đổi góc": "Giữ chủ đề gia đình đang quan tâm nhưng đổi cú mở màn 3 giây đầu gay cấn hơn.",
        "Dừng": "Tạm khép series này để chuyển nguồn lực sang chủ đề khác có sức bật tốt hơn.",
    }
    rec_text = (
        f"Đề xuất vòng 1: Chọn '{dec}'" + (f" → Mở tiếp '{next_title}'." if dec != "Dừng" else " — Khép series.")
    )

    return {
        "gate": 3,
        "reviewer": "Thảo Số liệu & Trợ lý Điều phối AI",
        "status": status,
        "recommendedDecision": dec,
        "suggestedNextTitle": next_title,
        "suggestedDirection": direction_map[dec],
        "recommendation": rec_text,
        "checks": [
            {"label": "Đo hiệu quả lượt xem", "ok": has_metrics and status == "PASS", "note": perf_note},
            {
                "label": "Phương án tập kế tiếp",
                "ok": True,
                "note": f"Sẵn sàng mở '{next_title}'" if dec != "Dừng" else "Đề xuất dừng chuỗi này",
            },
        ],
        "memoryTip": "",
        "reviewedAt": utc_now_iso(),
    }
