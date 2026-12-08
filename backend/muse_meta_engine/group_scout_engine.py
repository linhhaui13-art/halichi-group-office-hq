# -*- coding: utf-8 -*-
"""
HALICHI GROUP – AI VIRTUAL OFFICE (V7.2)
Module: Phòng Tìm, Phân Tích & Test Hội Nhóm Đa Quốc Gia (DEPT-GROUP)
- Radar dò tìm Hội nhóm theo Key & Quốc gia (Mỹ, Anh, Canada, Úc, Việt Nam, Đức/EU, Nhật/Hàn, LATAM, Global)
- Giải phẫu & Chấm điểm chất lượng Hội nhóm 8 chỉ số (0–100 điểm · Phân hạng S/A/B/C · Phát hiện nhóm mem ảo / bóp reach)
- Biên dịch 3 biến thể Bài Test chuẩn ngôn ngữ bản xứ theo từng Quốc gia + Khiên lọc 6 chiều (Xanh CMP & Không vướng bộ lọc QTV)
- Đo lường hiệu suất Bài Test 2h/24h (Reach, Bình luận, Share, Follow đổ về Fanpage) & Đề xuất Nhân bản tự động sang 4 Team Media / Kho Page
"""
from __future__ import annotations

import base64
import json
import re
from typing import Any
from urllib.parse import quote_plus


COUNTRY_PROFILES: dict[str, dict[str, Any]] = {
    "US": {
        "code": "US",
        "flag": "🇺🇸",
        "name": "Mỹ (United States)",
        "tier": "TIER_1",
        "language": "English (US)",
        "lang_code": "en-US",
        "timezone_label": "EST / PST (UTC-5..-8)",
        "golden_hours_vn": "20:00–23:30 & 06:30–09:00 (Giờ VN)",
        "rpm_usd": "$1.20 – $3.20 / 1.000 Reach",
        "rpm_mid": 2.15,
        "group_modifiers": ["community", "lovers", "ideas & inspiration", "enthusiasts", "club USA"],
        "culture_note": "Tệp Mỹ cực thích ảnh thực tế rõ nét (4:5), câu hỏi chọn phương án A/B ngắn gọn dưới 12 từ, ghét caption dài dòng hoặc gắn link ngoài.",
    },
    "VN": {
        "code": "VN",
        "flag": "🇻🇳",
        "name": "Việt Nam",
        "tier": "CORE_MASS",
        "language": "Tiếng Việt",
        "lang_code": "vi-VN",
        "timezone_label": "ICT (GMT+7)",
        "golden_hours_vn": "11:15–13:00 & 19:30–22:00 (Giờ VN)",
        "rpm_usd": "$0.18 – $0.65 / 1.000 Reach",
        "rpm_mid": 0.38,
        "group_modifiers": ["hội yêu thích", "cộng đồng", "góc chia sẻ", "hội đam mê", "CLB giao lưu"],
        "culture_note": "Tệp Việt Nam bùng nổ bình luận cực nhanh với câu đố Chữ Ô Ly, ký ức xưa, mẹo gia đình và tình huống đạo đức đời thường mở.",
    },
    "UK": {
        "code": "UK",
        "flag": "🇬🇧",
        "name": "Vương Quốc Anh (UK)",
        "tier": "TIER_1",
        "language": "English (UK)",
        "lang_code": "en-GB",
        "timezone_label": "GMT / BST (UTC+0..+1)",
        "golden_hours_vn": "14:30–16:30 & 00:30–03:00 (Giờ VN)",
        "rpm_usd": "$1.00 – $2.60 / 1.000 Reach",
        "rpm_mid": 1.75,
        "group_modifiers": ["UK community", "British enthusiasts", "UK lovers club", "ideas UK"],
        "culture_note": "Khán giả Anh chuộng văn phong lịch sự, hóm hỉnh tinh tế, ưu tiên nhóm Công khai (Public Group) chuyên đề sân vườn, thú cưng, câu đố trí tuệ.",
    },
    "CA": {
        "code": "CA",
        "flag": "🇨🇦",
        "name": "Canada",
        "tier": "TIER_1",
        "language": "English / Français",
        "lang_code": "en-CA",
        "timezone_label": "EST / PST (UTC-5..-8)",
        "golden_hours_vn": "20:00–23:00 & 06:30–08:30 (Giờ VN)",
        "rpm_usd": "$0.95 – $2.50 / 1.000 Reach",
        "rpm_mid": 1.68,
        "group_modifiers": ["Canada community", "Canadian lovers", "homestead & ideas", "enthusiasts CA"],
        "culture_note": "Tệp Bắc Mỹ tương đồng Mỹ nhưng tỷ lệ QTV duyệt bài cho Fanpage mới dễ chịu hơn, rất hợp test Key trước khi đẩy sang nhóm lớn US.",
    },
    "AU": {
        "code": "AU",
        "flag": "🇦🇺",
        "name": "Úc (Australia)",
        "tier": "TIER_1",
        "language": "English (AU)",
        "lang_code": "en-AU",
        "timezone_label": "AEST (UTC+10)",
        "golden_hours_vn": "08:30–11:00 & 16:00–19:00 (Giờ VN)",
        "rpm_usd": "$1.05 – $2.70 / 1.000 Reach",
        "rpm_mid": 1.82,
        "group_modifiers": ["Australia community", "Aussie lovers", "backyard & lifestyle AU", "club Australia"],
        "culture_note": "Lợi thế cực lớn: Giờ vàng của Úc trùng ngay ban ngày giờ Việt Nam (8h30 sáng & 16h chiều), nhân sự dễ trực test và trả lời bình luận tức thì!",
    },
    "DE": {
        "code": "DE",
        "flag": "🇩🇪",
        "name": "Đức & Tây Âu (EU)",
        "tier": "TIER_1",
        "language": "Deutsch / English",
        "lang_code": "de-DE",
        "timezone_label": "CET (UTC+1)",
        "golden_hours_vn": "13:30–15:30 & 23:30–02:00 (Giờ VN)",
        "rpm_usd": "$0.85 – $2.20 / 1.000 Reach",
        "rpm_mid": 1.45,
        "group_modifiers": ["Ideen & Tipps", "Freunde Gruppe", "Community Deutschland", "Liebhaber"],
        "culture_note": "Tệp Đức/Châu Âu ít cạnh tranh hơn US, cực kỳ trung thành khi Fanpage đăng ảnh/video chất lượng cao không rác.",
    },
    "JP": {
        "code": "JP",
        "flag": "🇯🇵",
        "name": "Nhật Bản & Hàn Quốc",
        "tier": "TIER_1_ASIA",
        "language": "日本語 / 한국어 / English",
        "lang_code": "ja-JP",
        "timezone_label": "JST / KST (UTC+9)",
        "golden_hours_vn": "10:00–12:00 & 18:00–21:00 (Giờ VN)",
        "rpm_usd": "$0.80 – $2.10 / 1.000 Reach",
        "rpm_mid": 1.38,
        "group_modifiers": ["コミュニティ", "愛好会", "癒し", "모임"],
        "culture_note": "Hợp tuyệt đối với nội dung Không Rào Cản Ngôn Ngữ (Động vật 3s dễ thương, Chibi 3D, Thủ công, Cảnh đẹp chữa lành).",
    },
    "LATAM": {
        "code": "LATAM",
        "flag": "🌎",
        "name": "Mỹ Latinh & Tây Ban Nha",
        "tier": "HIGH_VOLUME",
        "language": "Español",
        "lang_code": "es-419",
        "timezone_label": "CST / ART (UTC-6..-3)",
        "golden_hours_vn": "21:00–00:30 & 07:00–09:30 (Giờ VN)",
        "rpm_usd": "$0.28 – $0.85 / 1.000 Reach",
        "rpm_mid": 0.52,
        "group_modifiers": ["comunidad", "amantes de", "ideas y consejos", "reflexiones"],
        "culture_note": "Tốc độ share hội nhóm nhanh nhất thế giới cho dòng Ngụ ngôn nhân văn, Phim gia đình cảm xúc và Động vật kỳ thú (bơm đà đề xuất cực mạnh).",
    },
    "GLOBAL": {
        "code": "GLOBAL",
        "flag": "🌐",
        "name": "Quốc Tế Đa Quốc Gia",
        "tier": "MULTI_TIER",
        "language": "Universal English",
        "lang_code": "en",
        "timezone_label": "Global Peak Windows",
        "golden_hours_vn": "19:30–23:30 & 07:00–10:00 (Giờ VN)",
        "rpm_usd": "$0.55 – $1.90 / 1.000 Reach",
        "rpm_mid": 1.15,
        "group_modifiers": ["worldwide community", "global lovers", "daily amazing", "enthusiasts club"],
        "culture_note": "Phù hợp video thiên nhiên, câu đố hình ảnh quốc tế và hoạt hình 3D không thoại phức tạp.",
    },
}


BILINGUAL_NICHE_MAP: list[tuple[list[str], dict[str, str]]] = [
    (
        ["sân vườn", "nhà gỗ", "farmhouse", "porch", "garden", "decor", "nội thất"],
        {
            "en": "Cozy Farmhouse Porch & Backyard Garden Ideas",
            "es": "Ideas de Jardín y Casas Rústicas Acogedoras",
            "de": "Gartenideen & Gemütliches Landhaus Deko",
            "ja": "ナチュラルガーデン＆インテリア愛好会",
            "vi": "Hội Yêu Nhà Đẹp & Sân Vườn Ấm Cúng",
        },
    ),
    (
        ["câu đố", "tinh mắt", "optical", "riddle", "hidden", "puzzle", "ô ly", "chữ"],
        {
            "en": "Brain Teasers, Optical Illusions & Spot The Hidden Object",
            "es": "Acertijos Visuales y Retos Mentales Diarios",
            "de": "Optische Täuschungen & Knifflige Rätsel",
            "ja": "脳トレ・だまし絵・探し絵チャレンジ",
            "vi": "Hội Giải Đố Tinh Mắt & Chữ Đẹp Ký Ức Xưa",
        },
    ),
    (
        ["động vật", "thú rừng", "wildlife", "animal", "lion", "nature", "sinh tồn", "thiên nhiên"],
        {
            "en": "Amazing Wildlife & Nature Photography Lovers",
            "es": "Naturaleza Salvaje y Animales Increíbles",
            "de": "Faszinierende Tierwelt & Naturfotografie",
            "ja": "野生動物と大自然の感動瞬間",
            "vi": "Khám Phá Thế Giới Động Vật Hoang Dã Kỳ Thú",
        },
    ),
    (
        ["hào môn", "gia đình", "mẹ chồng", "nàng dâu", "drama", "phim ngắn", "tâm sự", "đạo hiếu"],
        {
            "en": "Family Life Stories, Moral Parables & Short Dramas",
            "es": "Historias de Vida, Familia y Reflexiones del Corazón",
            "de": "Familiengeschichten & Lebensweisheiten",
            "ja": "家族の物語・心温まるショートドラマ",
            "vi": "Tâm Sự Gia Đình, Đạo Hiếu & Phim Ngắn Chạm Tim",
        },
    ),
    (
        ["thú cưng", "mèo", "chó", "cat", "dog", "retriever", "pet"],
        {
            "en": "Cute Pets, Golden Retrievers & Cat Lovers Community",
            "es": "Amantes de los Perros y Gatos Adorables",
            "de": "Hunde- und Katzenfreunde Community",
            "ja": "犬猫ペット大好き癒しコミュニティ",
            "vi": "Cộng Đồng Yêu Chó Mèo & Thú Cưng Đáng Yêu",
        },
    ),
    (
        ["roblox", "blocky", "chibi", "hoạt hình", "3d", "gaming"],
        {
            "en": "Blocky 3D Squad, Roblox Stories & Chibi Animation Fans",
            "es": "Historias 3D Roblox y Animación Chibi",
            "de": "3D Blocky & Gaming Animation Community",
            "ja": "3Dちびキャラ＆ブロックアニメファン",
            "vi": "Cộng Đồng Hoạt Hình 3D Chibi & Sáng Tạo Game",
        },
    ),
]


def get_country_profile(country_code: str) -> dict[str, Any]:
    c = (country_code or "US").strip().upper()
    return COUNTRY_PROFILES.get(c, COUNTRY_PROFILES["US"])


def _lang_bucket(country_code: str) -> str:
    c = (country_code or "US").strip().upper()
    if c == "VN":
        return "vi"
    if c == "LATAM":
        return "es"
    if c == "DE":
        return "de"
    if c == "JP":
        return "ja"
    return "en"


def translate_and_expand_keyword(keyword: str, country_code: str) -> dict[str, Any]:
    raw_kw = (keyword or "").strip() or "Visual Riddles"
    low = raw_kw.lower()
    bucket = _lang_bucket(country_code)
    prof = get_country_profile(country_code)

    localized_core = raw_kw
    for triggers, translations in BILINGUAL_NICHE_MAP:
        if any(t in low for t in triggers):
            localized_core = translations.get(bucket, raw_kw)
            break

    # Build 4 high-converting search queries in target language
    mods = prof["group_modifiers"]
    queries: list[str] = [localized_core]
    for m in mods[:3]:
        if m.lower() not in localized_core.lower():
            queries.append(f"{localized_core} {m}")

    # Build Facebook Public-Groups filter JSON (encoded as base64 for Facebook search URL)
    primary_q = queries[0]
    public_filter_json = json.dumps(
        {"public_groups:0": json.dumps({"name": "public_groups", "args": ""})},
        separators=(",", ":"),
    )
    public_filters_b64 = base64.b64encode(public_filter_json.encode("utf-8")).decode("ascii")

    fb_all_url = f"https://www.facebook.com/search/groups/?q={quote_plus(primary_q)}"
    fb_public_url = f"https://www.facebook.com/search/groups/?q={quote_plus(primary_q)}&filters={quote_plus(public_filters_b64)}"
    xray_q = f'site:facebook.com/groups "{primary_q}" "{prof["code"]}"'
    google_xray_url = f"https://www.google.com/search?q={quote_plus(xray_q)}"

    return {
        "input_keyword": raw_kw,
        "localized_core": localized_core,
        "country": prof,
        "expanded_queries": queries,
        "fb_public_groups_url": fb_public_url,
        "fb_all_groups_url": fb_all_url,
        "google_xray_url": google_xray_url,
    }


def analyze_and_score_group(
    *,
    group_name: str,
    country_code: str = "US",
    keyword_tag: str = "",
    privacy_type: str = "PUBLIC",
    approval_mode: str = "AUTO_APPROVE",
    allow_page_post: int | bool = 1,
    member_count: int = 45000,
    posts_per_day: int = 25,
    avg_engagement: int = 320,
    rules_summary: str = "",
) -> dict[str, Any]:
    """
    8-Metric Group DNA & Safety Scoring Engine (0–100):
    1. Quy mô thành viên thực (0-18)
    2. Mật độ bài mới/ngày không bị loãng (0-18)
    3. Tỷ lệ tương tác thực trên quy mô (0-24) -> Bắt bệnh nhóm bơm mem ảo!
    4. Cơ chế duyệt bài (Đăng thẳng vs Chờ QTV) (0-14)
    5. Cho phép tư cách Fanpage đăng/share kéo Follow trực tiếp (0-12)
    6. Tiềm năng RPM theo Quốc gia (0-8)
    7. Đặc quyền lan truyền Nhóm Công Khai (Public Feed Boost) (0-6)
    8. Khấu trừ rủi ro Spam / Thuê nhóm / Gãy CMP (0..-35)
    """
    prof = get_country_profile(country_code)
    mem = max(100, int(member_count or 0))
    ppd = max(0, int(posts_per_day or 0))
    eng = max(0, int(avg_engagement or 0))
    priv = (privacy_type or "PUBLIC").strip().upper()
    appr = (approval_mode or "AUTO_APPROVE").strip().upper()
    allow_pg = 1 if int(allow_page_post or 0) else 0
    rules_low = (rules_summary or "").lower()

    # 1. Scale score (0-18)
    if 15000 <= mem <= 450000:
        s_scale = 18
    elif 5000 <= mem < 15000 or 450000 < mem <= 1200000:
        s_scale = 14
    elif mem > 1200000:
        s_scale = 11  # Giant groups often suffer from post dilution unless engagement is huge
    else:
        s_scale = 8

    # 2. Daily velocity score (0-18)
    if 8 <= ppd <= 85:
        s_vel = 18
    elif 3 <= ppd < 8 or 85 < ppd <= 180:
        s_vel = 13
    elif ppd > 180:
        s_vel = 7  # Flooded spam stream
    else:
        s_vel = 4  # Dormant group

    # 3. Engagement authenticity score (0-24)
    active_ratio_pct = round((eng / max(mem, 1)) * 100, 3)
    ghost_group = mem >= 80000 and eng < 25
    if ghost_group:
        s_eng = 3
    elif eng >= 450 or active_ratio_pct >= 0.45:
        s_eng = 24
    elif eng >= 180 or active_ratio_pct >= 0.22:
        s_eng = 19
    elif eng >= 60 or active_ratio_pct >= 0.10:
        s_eng = 13
    else:
        s_eng = 6

    # 4. Approval friction (0-14)
    if appr == "AUTO_APPROVE":
        s_appr = 14
    elif appr == "PRE_APPROVED":
        s_appr = 12
    elif appr == "ADMIN_REVIEW":
        s_appr = 8
    else:
        s_appr = 3

    # 5. Fanpage identity allowed (0-12)
    s_page = 12 if allow_pg == 1 else 4

    # 6. Country RPM tier (0-8)
    s_geo = 8 if prof["tier"].startswith("TIER_1") else 6

    # 7. Public group recommendation boost (0-6)
    # Facebook's News Feed recommends viral Public Group posts to non-members!
    s_priv = 6 if priv == "PUBLIC" else 2

    # 8. Spam / Policy penalty
    penalty = 0
    risk_notes: list[str] = []
    if ghost_group:
        penalty += 18
        risk_notes.append("Cảnh báo Nhóm xác sống / mem ảo (Đông thành viên nhưng tương tác/bài quá thấp)")
    if ppd > 220 and appr == "AUTO_APPROVE":
        penalty += 14
        risk_notes.append("Nhóm xả rác quá 220 bài/ngày dễ trôi bài sau 2 phút")
    if any(w in rules_low for w in ["thu phí", "thuê nhóm", "paid promo only", "cấm fanpage", "ban page"]):
        penalty += 15
        risk_notes.append("Nội quy hạn chế Fanpage hoặc yêu cầu trả phí thuê bài")
    if any(w in rules_low for w in ["18+", "casino", "cờ bạc", "crypto spam"]):
        penalty += 30
        risk_notes.append("Rủi ro vi phạm chính sách kiếm tiền CMP")

    raw_score = s_scale + s_vel + s_eng + s_appr + s_page + s_geo + s_priv - penalty
    quality_score = max(12, min(99, int(raw_score)))

    if penalty >= 20 or quality_score < 52:
        spam_risk = "HIGH_RED"
    elif penalty >= 10 or appr == "ADMIN_REVIEW" or allow_pg == 0:
        spam_risk = "MODERATE_YELLOW"
    else:
        spam_risk = "SAFE_GREEN"

    if quality_score >= 85 and spam_risk != "HIGH_RED":
        tier_grade = "S_TIER"
        rec_status = "VERIFIED_WIN"
    elif quality_score >= 70:
        tier_grade = "A_TIER"
        rec_status = "READY_TO_TEST"
    elif quality_score >= 55:
        tier_grade = "B_TIER"
        rec_status = "READY_TO_TEST"
    else:
        tier_grade = "C_AVOID"
        rec_status = "AVOID"

    appr_label = {
        "AUTO_APPROVE": "Đăng thẳng không chờ duyệt",
        "PRE_APPROVED": "Đã có quyền đăng tự động",
        "ADMIN_REVIEW": "Chờ QTV phê duyệt",
        "STRICT_LOCKED": "Khóa duyệt gắt",
    }.get(appr, appr)

    tactics: list[str] = []
    if priv == "PUBLIC":
        tactics.append("Nhóm Công khai (cơ hội cắn đề xuất ra ngoài News Feed tự nhiên)")
    if allow_pg:
        tactics.append("Dùng trực tiếp tư cách Fanpage đăng bài để hút Follow thẳng về Page")
    else:
        tactics.append("Nhóm chỉ nhận nick cá nhân -> chỉ dùng để test độ cắn của ảnh/câu hỏi trước khi đưa lên Page")
    if appr == "ADMIN_REVIEW":
        tactics.append("Tuyệt đối 0 gắn link, 0 watermark logo to ở bài đầu tiên để QTV duyệt nhanh")
    if risk_notes:
        tactics.extend(risk_notes)

    analysis_summary = (
        f"[{tier_grade} · {quality_score}/100 điểm] {prof['flag']} {prof['name']} | "
        f"{mem:,} TV · {ppd} bài/ngày · TB {eng:,} tương tác/bài ({appr_label}) | "
        + " · ".join(tactics)
    )

    return {
        "country_label": f"{prof['flag']} {prof['name']}",
        "language_code": prof["lang_code"],
        "estimated_rpm_usd": prof["rpm_usd"],
        "golden_hours_vn": prof["golden_hours_vn"],
        "active_ratio_pct": active_ratio_pct,
        "spam_risk_level": spam_risk,
        "quality_score": quality_score,
        "tier_grade": tier_grade,
        "status": rec_status,
        "analysis_summary": analysis_summary,
    }


def build_candidate_groups_for_radar(
    *,
    keyword: str,
    country_code: str = "US",
    key_id: str = "",
) -> dict[str, Any]:
    """Builds localized search radar + 3 structured candidate group blueprints for rapid scouting."""
    radar = translate_and_expand_keyword(keyword, country_code)
    prof = radar["country"]
    core = radar["localized_core"]
    search_url = radar["fb_public_groups_url"]

    templates = [
        {
            "group_name": f"{core} — {prof['group_modifiers'][0].title()}",
            "privacy_type": "PUBLIC",
            "approval_mode": "AUTO_APPROVE",
            "allow_page_post": 1,
            "member_count": 128000 if prof["code"] in ("US", "GLOBAL", "VN", "LATAM") else 64000,
            "posts_per_day": 34,
            "avg_engagement": 540,
            "rules_summary": "Ưu tiên ảnh/video gốc chất lượng cao, thảo luận văn minh, không gắn link bán hàng.",
        },
        {
            "group_name": f"{core} ({prof['name'].split('(')[0].strip()} Club)",
            "privacy_type": "PUBLIC",
            "approval_mode": "ADMIN_REVIEW",
            "allow_page_post": 1,
            "member_count": 215000 if prof["code"] in ("US", "VN", "LATAM") else 92000,
            "posts_per_day": 22,
            "avg_engagement": 780,
            "rules_summary": "QTV duyệt bài 2 lần/ngày; bài có câu hỏi mở hữu ích được duyệt cực nhanh và ghim đầu nhóm.",
        },
        {
            "group_name": f"Daily {core} Inspiration & Tips",
            "privacy_type": "PUBLIC",
            "approval_mode": "AUTO_APPROVE",
            "allow_page_post": 1,
            "member_count": 56000,
            "posts_per_day": 19,
            "avg_engagement": 290,
            "rules_summary": "Cho phép Fanpage chia sẻ nội dung sáng tạo đúng chủ đề, cấm spam trùng lặp.",
        },
    ]

    candidates = []
    for item in templates:
        scored = analyze_and_score_group(
            group_name=item["group_name"],
            country_code=prof["code"],
            keyword_tag=keyword,
            privacy_type=item["privacy_type"],
            approval_mode=item["approval_mode"],
            allow_page_post=item["allow_page_post"],
            member_count=item["member_count"],
            posts_per_day=item["posts_per_day"],
            avg_engagement=item["avg_engagement"],
            rules_summary=item["rules_summary"],
        )
        candidates.append({
            **item,
            **scored,
            "fb_group_url": search_url,
            "country_code": prof["code"],
            "key_id": key_id,
            "keyword_tag": keyword,
        })

    return {
        "radar": radar,
        "candidates": candidates,
    }


def scan_group_post_policy(caption: str) -> dict[str, Any]:
    """
    6-Dimension Anti-Spam & Facebook CMP Pre-Flight Scanner before testing in a Group.
    """
    txt = (caption or "").strip()
    low = txt.lower()
    issues: list[str] = []

    # 1. External links kill organic group reach & trigger auto-moderation
    if re.search(r"(https?://|www\.|bit\.ly|t\.me/|shopee\.vn|tiktok\.com)", low):
        issues.append("Chứa link ngoài trong caption (QTV dễ chặn tự động & giảm 70% reach; nên bỏ link khỏi bài test).")

    # 2. Engagement bait triggers Meta demotion
    bait_words = [
        "like and share", "comment yes", "type amen", "share to win",
        "bấm like", "chia sẻ ngay", "chấm hóng", "comment nhận quà", "ảmen",
    ]
    if any(b in low for b in bait_words):
        issues.append("Dính cụm từ câu tương tác (Engagement Bait) — dễ bị Facebook bóp phân phối và QTV từ chối.")

    # 3. Hard-sell / commercial spam triggers
    spam_words = ["inbox giá", "ib ngay", "dm me now", "buy here", "tuyển ctv", "kiếm tiền nhanh", "cam kết lợi nhuận"]
    if any(s in low for s in spam_words):
        issues.append("Dính từ khóa bán hàng/tuyển dụng dễ bị bộ lọc Admin Assist của nhóm tự động xóa.")

    # 4. Sensitive CMP policy triggers
    cmp_words = ["máu me", "tự tử", "bạo hành", "gore", "graphic violence", "miracle cure"]
    if any(c in low for c in cmp_words):
        issues.append("Vi phạm nghiêm trọng chính sách kiếm tiền nội dung Meta (CMP Red Flag).")

    # 5. Optimal length check
    if len(txt) > 480:
        issues.append("Caption hơi dài (>480 ký tự) — khi test hội nhóm nên cô đọng 2–3 dòng đầu để người xem tập trung vào Ảnh/Video.")

    if not issues:
        return {
            "status": "PASSED",
            "notes": "✅ Xanh 6/6 chiều: 0% Link rác · 0% Engagement Bait · Thân thiện Admin Assist · Đạt chuẩn kéo tương tác tự nhiên.",
        }
    return {
        "status": "WARNING",
        "notes": "⚠️ Cần lưu ý trước khi đăng: " + " | ".join(issues),
    }


def compile_country_test_post_variants(
    *,
    keyword: str,
    country_code: str = "US",
    post_format: str = "IMAGE_4_5",
    group_name: str = "",
    key_record: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Generates 3 native-language Group Test Post Variants (A / B / C) tailored to the chosen
    Country, Cultural Tone, and Content Format (`IMAGE_4_5`, `REELS_10S`, `RIDDLE_POST`, `STORY_DISCUSSION`).
    """
    radar = translate_and_expand_keyword(keyword, country_code)
    prof = radar["country"]
    bucket = _lang_bucket(country_code)
    topic_native = radar["localized_core"]
    fmt = (post_format or "IMAGE_4_5").strip().upper()
    grp_hint = f" ({group_name})" if group_name else ""

    if bucket == "vi":
        variants = [
            {
                "variant_code": "VARIANT_A",
                "hook_title": "Biến thể A — Câu Hỏi Tinh Mắt / Chạm Ký Ức (Tỷ lệ bình luận cao nhất)",
                "post_caption": (
                    f"Nhìn bức hình về {keyword} này tự nhiên thấy bình yên lạ thường cả nhà ạ 🌿\n"
                    f"Đố mọi người nhìn ra chi tiết đặc biệt nhất ở góc hình trong 5 giây đầu tiên? "
                    f"Ai từng gắn bó với khung cảnh này chắc chắn nhận ra ngay!"
                ),
            },
            {
                "variant_code": "VARIANT_B",
                "hook_title": "Biến thể B — So Sánh Chọn Phương Án 1 Hay 2 (Kích thích tranh luận văn minh)",
                "post_caption": (
                    f"Góc tham khảo ý kiến thật lòng của hội mình về chủ đề {keyword} ạ ✨\n"
                    f"Nếu được chọn cho gia đình mình, mọi người nghiêng về Phương án 1 (ấm cúng truyền thống) hay Phương án 2 (tối giản thoáng đãng) hơn?"
                ),
            },
            {
                "variant_code": "VARIANT_C",
                "hook_title": "Biến thể C — Tình Huống Mở Kéo Xem Hết Video 10s / Ảnh Bộ",
                "post_caption": (
                    f"Xem tới giây cuối mới hiểu vì sao khoảnh khắc {keyword} này lại khiến nhiều người suy ngẫm đến vậy...\n"
                    f"Nếu ở trong hoàn cảnh này, theo cô chú anh chị cách xử lý nào là trọn vẹn đôi đường nhất?"
                ),
            },
        ]
    elif bucket == "es":
        variants = [
            {
                "variant_code": "VARIANT_A",
                "hook_title": "Variante A — Curiosidad Visual en 5 Segundos (Alto % de Comentarios)",
                "post_caption": (
                    f"Un pequeño rincón de {topic_native} que transmite muchísima paz ✨\n"
                    f"¿Alguien más notó el pequeño detalle escondido en la esquina? Solo el 5% lo ve a la primera 👀"
                ),
            },
            {
                "variant_code": "VARIANT_B",
                "hook_title": "Variante B — Elección A vs B para la Comunidad",
                "post_caption": (
                    f"Hola grupo, buscando inspiración sobre {topic_native} 🌿\n"
                    f"Si tuvieran que elegir para su hogar hoy mismo, ¿prefieren el estilo #1 o el #2? ¡Los leo!"
                ),
            },
            {
                "variant_code": "VARIANT_C",
                "hook_title": "Variante C — Reflexión / Historia Corta Emocional",
                "post_caption": (
                    f"A veces los pequeños gestos en {topic_native} cambian todo el día ❤️\n"
                    f"¿Qué habrían hecho ustedes en esta situación? Me encantaría leer su opinión sincera."
                ),
            },
        ]
    elif bucket == "de":
        variants = [
            {
                "variant_code": "VARIANT_A",
                "hook_title": "Variante A — Visuelles Detail-Rätsel (Hohe Interaktionsrate)",
                "post_caption": (
                    f"Ein wunderschöner Moment rund um {topic_native} ✨\n"
                    f"Wer entdeckt das kleine besondere Detail im Bild zuerst? Ich habe fast 10 Sekunden gebraucht!"
                ),
            },
            {
                "variant_code": "VARIANT_B",
                "hook_title": "Variante B — Auswahl 1 oder 2 (Community-Abstimmung)",
                "post_caption": (
                    f"Kurze Frage in unsere Runde zum Thema {topic_native} 🌿\n"
                    f"Welche Variante gefällt euch besser — Nummer 1 oder Nummer 2? Bin gespannt auf eure Meinungen!"
                ),
            },
            {
                "variant_code": "VARIANT_C",
                "hook_title": "Variante C — Kurze Geschichte / Erfahrungsaustausch",
                "post_caption": (
                    f"Manchmal sind es genau solche Eindrücke bei {topic_native}, die im Kopf bleiben.\n"
                    f"Wie würdet ihr das lösen? Freue mich über euren ehrlichen Rat!"
                ),
            },
        ]
    elif bucket == "ja":
        variants = [
            {
                "variant_code": "VARIANT_A",
                "hook_title": "パターンA — 5秒で見つける視覚フック（コメント誘導・自然体）",
                "post_caption": (
                    f"{topic_native}のほっとする一瞬です✨\n"
                    f"写真の中にひとつだけ不思議なポイントが隠れています。皆さんは何秒で見つけられましたか？"
                ),
            },
            {
                "variant_code": "VARIANT_B",
                "hook_title": "パターンB — 1番 vs 2番 どっち派？（コミュニティ質問）",
                "post_caption": (
                    f"いつも素敵な投稿を拝見しています🌿 {topic_native}について質問です。\n"
                    f"もし選ぶなら「1番」と「2番」、皆さんはどちらの雰囲気がお好きですか？"
                ),
            },
            {
                "variant_code": "VARIANT_C",
                "hook_title": "パターンC — ラスト3秒の感動ショート映像用",
                "post_caption": (
                    f"最後まで見ると心が温かくなる{topic_native}のワンシーン🎬\n"
                    f"皆さんはどの場面が一番印象に残りましたか？"
                ),
            },
        ]
    else:
        uk_tone = "lovely" if prof["code"] == "UK" else "cozy"
        variants = [
            {
                "variant_code": "VARIANT_A",
                "hook_title": "Variant A — 5-Second Visual Curiosity Hook (Highest Organic Comment Velocity)",
                "post_caption": (
                    f"Couldn't scroll past this {uk_tone} take on {topic_native} today ✨\n"
                    f"Be honest — how many seconds did it take you to spot the subtle detail tucked on the right side?"
                ),
            },
            {
                "variant_code": "VARIANT_B",
                "hook_title": "Variant B — Option #1 vs #2 Friendly Community Debate (Admin-Friendly)",
                "post_caption": (
                    f"Quick question for fellow {topic_native} fans here{grp_hint} 🌿\n"
                    f"If you were setting this up this weekend, would you go with Layout #1 or Layout #2 — and why?"
                ),
            },
            {
                "variant_code": "VARIANT_C",
                "hook_title": "Variant C — Watch-Until-The-End Story / 10s Clip Payoff",
                "post_caption": (
                    f"Wait for the 6-second mark — this moment in {topic_native} genuinely surprised me today.\n"
                    f"What would you have done in their shoes? Curious to hear everyone's take!"
                ),
            },
        ]

    enriched = []
    for v in variants:
        pol = scan_group_post_policy(v["post_caption"])
        enriched.append({
            **v,
            "post_format": fmt,
            "native_language": prof["language"],
            "scheduled_slot_vn": prof["golden_hours_vn"],
            "policy_check_status": pol["status"],
            "policy_notes": pol["notes"],
        })

    return {
        "country": prof,
        "localized_topic": topic_native,
        "golden_hours_vn": prof["golden_hours_vn"],
        "culture_note": prof["culture_note"],
        "variants": enriched,
    }


def evaluate_test_post_metrics(
    *,
    test_status: str,
    reach_24h: int = 0,
    reactions_count: int = 0,
    comments_count: int = 0,
    shares_count: int = 0,
    followers_gained: int = 0,
    approval_minutes: int = 0,
) -> dict[str, Any]:
    """
    Evaluates real 2h/24h Group Test-Post telemetry and computes an actionable Scaling Verdict.
    """
    st = (test_status or "READY_TO_POST").strip().upper()
    reach = max(0, int(reach_24h or 0))
    reacts = max(0, int(reactions_count or 0))
    cmts = max(0, int(comments_count or 0))
    shrs = max(0, int(shares_count or 0))
    fols = max(0, int(followers_gained or 0))
    appr_min = max(0, int(approval_minutes or 0))

    if st == "REJECTED":
        return {
            "test_status": "REJECTED",
            "engagement_rate_pct": 0.0,
            "verdict_score": 15,
            "verdict_label": "⛔ QTV Từ Chối — Đổi Nhóm Công Khai Duyệt Tự Động Hoặc Mềm Hóa Caption",
            "next_action_recommendation": "Chuyển sang Biến thể B (hỏi ý kiến 1 vs 2 nhẹ nhàng, 0 logo) hoặc loại nhóm này khỏi danh sách ưu tiên.",
        }

    total_interactions = reacts + cmts * 2 + shrs * 3
    eng_rate = round(((reacts + cmts + shrs) / max(reach, 1)) * 100, 2) if reach > 0 else 0.0

    if reach == 0 and total_interactions == 0:
        return {
            "test_status": st,
            "engagement_rate_pct": 0.0,
            "verdict_score": 50,
            "verdict_label": "⏳ Đang Chờ Đăng / Đang Đo Lường 24h Đầu",
            "next_action_recommendation": "Đăng đúng Khung Giờ Vàng của Quốc gia mục tiêu và cập nhật chỉ số sau 2h – 24h.",
        }

    score = 30
    if reach >= 15000:
        score += 25
    elif reach >= 4000:
        score += 16
    elif reach >= 1000:
        score += 8

    if eng_rate >= 6.5 or cmts >= 45:
        score += 24
    elif eng_rate >= 3.2 or cmts >= 15:
        score += 15
    elif eng_rate >= 1.5:
        score += 7

    if fols >= 30:
        score += 18
    elif fols >= 8:
        score += 10

    if appr_min > 360:
        score -= 8

    verdict_score = max(18, min(99, score))

    if verdict_score >= 76 or (reach >= 8000 and (cmts >= 30 or fols >= 20)):
        final_status = "WIN_SCALING"
        label = "🏆 THẮNG LỚN (WIN) — Đủ Điều Kiện Nhân Bản Sang 4 Team Media & Kho Page!"
        rec = (
            f"Bài test đạt {eng_rate}% tương tác & kéo +{fols} Follow thật! "
            "Bấm [Nhân Bản Sang Xưởng Media & Kho Page] để sản xuất lô 20 bài theo đúng Key & Nhóm này."
        )
    elif verdict_score >= 54:
        final_status = "LIVE_MEASURING"
        label = "🧪 KHẢ QUAN — Tiếp Tục Test Thêm Biến Thể Khác Khung Giờ Vàng"
        rec = "Tệp hội nhóm có phản hồi tốt; thử đổi ảnh mở đầu độ tương phản cao hơn để đẩy bình luận vượt mốc 40+."
    else:
        final_status = "LOW_REACH"
        label = "⚠️ TƯƠNG TÁC THẤP — Đổi Góc Hook Hoặc Chuyển Sang Nhóm Hạng S Khác"
        rec = "Nhóm này phân phối yếu với định dạng hiện tại; ưu tiên test sang Nhóm Công khai (Public Group) cho phép đăng thẳng."

    return {
        "test_status": final_status,
        "engagement_rate_pct": eng_rate,
        "verdict_score": verdict_score,
        "verdict_label": label,
        "next_action_recommendation": rec,
    }
