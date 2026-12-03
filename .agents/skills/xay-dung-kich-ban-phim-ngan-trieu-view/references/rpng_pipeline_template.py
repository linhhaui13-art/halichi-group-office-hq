# Mẫu chuẩn cấu trúc Prompt & Pipeline 2 Chặng (40 Keyframes/Tập) chuẩn "Rạp Phim Ngôn Tình"
# Tương thích 100% với HaHanhNhi-XuongSanXuatFilmViet (Muse Studio SQLite + 5 Parallel Workers)

RPNG_STYLE_HEADER = (
    "Photorealistic 9:16 vertical High-Key Commercial Short-Drama Waist-Up Medium Shot (60mm f/2.0 portrait lens, ReelShort / Douyin commercial drama visual style). "
    "FRAMING & SCALE LOCK: Frame characters strictly from WAIST / HIP BELT UP (0% floor visible, 0% lower legs or shoes visible; characters fill 75% of the vertical frame height with 1:1 realistic human head and eye-level proportions — NEVER draw any person oversized or miniature). "
    "LIGHTING & BOKEH: Bright high-key studio softbox commercial lighting with luminous porcelain-peach skin tones, crisp eye catchlights, zero dark shadows on faces, and a softly blurred f/2.0 creamy bokeh luxury champagne-cream wall background matching Reference Image #3. "
)

RPNG_NIGHT_HEADER = (
    "Photorealistic 9:16 vertical High-Key Commercial Short-Drama Waist-Up Nighttime Medium Shot (60mm f/2.0 portrait lens, ReelShort / Douyin commercial drama visual style). "
    "FRAMING & SCALE LOCK: Frame characters strictly from WAIST / HIP BELT UP (characters fill 75% of the vertical frame height with 1:1 realistic human head and eye-level proportions). "
    "LIGHTING & BOKEH: Bright commercial softbox key light illuminating clear porcelain-peach facial skin tones with crisp eye catchlights against a softly blurred f/2.0 warm glowing villa courtyard bokeh background matching Reference Image #3. "
)

AXIAL_LOCK_PREFIX = (
    "Photorealistic 9:16 vertical High-Key Commercial Short-Drama 85mm f/1.8 Axial Cut-In Close-Up (exact optical zoom-in from Reference Image #1, ReelShort / Douyin commercial drama style). "
    "STRICT 100% CAMERA AXIS, POSE, POSITION, LIGHTING & BACKGROUND LOCK TO REFERENCE IMAGE #1: "
    "Keep 100% the exact same camera axis, character left/right placement, head orientation, hand gesture, prop, bright high-key softbox porcelain skin lighting, and creamy f/1.8 champagne bokeh background from Reference Image #1 — "
    "do NOT rotate the camera into an angled OTS shot, do NOT move any adjacent person in front of the lens, do NOT change standing/sitting posture. "
)

ZERO_TEXT_TAIL = " All mouths naturally closed at 0.0s ready for speech. STRICT ZERO-TEXT RULE: 0% text, 0% letters, 0% subtitles, 0% logos or watermarks anywhere."

# Khuôn mẫu mỗi phần tử trong EP_RPNG_SPECS:
# (
#     scene_index,
#     [
#         (ref_actor_1_or_duo, "Reference Image #1 — Tên nhân vật 1"),
#         (ref_actor_2_or_duo, "Reference Image #2 — Tên nhân vật 2 / Cặp ghép đôi khóa tỉ lệ chiều cao"),
#         (ref_high_key_bokeh_loc, "Reference Image #3 — Phông nền tường kem sáng xóa phông ngang tầm mắt")
#     ],
#     RPNG_STYLE_HEADER + "HERO ACTION AT CHEST/WAIST LEVEL: <Mô tả hành động, vị trí Trái/Phải, đạo cụ ngang ngực/eo, khóa chiều cao 1:1>" + ZERO_TEXT_TAIL,
#     camb_primary_actor_ref,
#     (left_pct, top_pct, right_pct, bottom_pct),  # Khung cắt dẫn hướng đồng trục từ Cam A: VD (0.0, 0.03, 0.72, 0.76) cho NV bên trái, (0.28, 0.03, 1.0, 0.75) cho NV bên phải, (0.14, 0.03, 0.86, 0.75) cho NV ở giữa
#     "Chest-up 85mm f/1.8 Axial Cut-In on <Mô tả nhân vật chính ở Cam B, giữ nguyên vị trí Trái/Phải, đạo cụ và mớm nhẹ bờ vai mờ của nhân vật đứng cạnh ở mép khung>"
# )
