# language: Python 3.11+, file: backend/core/cinematic_camera.py, target: Windows 11 / FFmpeg + Muse Studio
# Ngôn ngữ Máy quay Điện ảnh 3 Tầng Cỡ Cảnh (Toàn - Trung - Cận Cảm Xúc) & 6 Chuyển động Máy mượt
# Tương thích kép cho cả Phim ngắn Khung dọc (9:16) và Phim điện ảnh Khung ngang (16:9).

from __future__ import annotations

from typing import Literal

AspectRatio = Literal["9:16", "16:9"]
ShotScale = Literal["WIDE_SPACE", "MEDIUM_STORY", "CLOSEUP_EMOTION"]
CameraMove = Literal[
    "SLOW_PUSH_IN",
    "SLOW_PULL_OUT",
    "SUBTLE_TRUCK_LEFT",
    "SUBTLE_TRUCK_RIGHT",
    "TILT_UP_REVEAL",
    "HANDHELD_BREATHING",
]

# ---------------------------------------------------------------------------
# 1. NGỮ PHÁP 3 CỠ CẢNH ĐIỆN ẢNH (PHÂN TÁCH ĐÚNG CHỨC NĂNG KỂ CHUYỆN)
# ---------------------------------------------------------------------------
SHOT_SCALE_GRAMMAR: dict[ShotScale, dict[str, str]] = {
    "WIDE_SPACE": {
        "purpose": "Miêu tả không gian, bối cảnh kiến trúc và tương quan vị trí địa lý giữa các phe (chỉ dùng mở hồi / chuyển không gian).",
        "9:16": (
            "Photorealistic 9:16 vertical High-Key Commercial Cinema Wide Establishing Master Shot "
            "(35mm-45mm f/2.2 lens, chest-level 0-degree horizontal axis). "
            "Z-AXIS SPATIAL STAGING: Clearly establish the grand architectural space, lighting depth, and 3-layer Z-axis character blocking without crowding the narrow vertical edges. "
        ),
        "16:9": (
            "Photorealistic 16:9 widescreen Anamorphic Cinema Wide Establishing Master Shot "
            "(35mm f/2.2 lens, rule-of-thirds horizontal staging). "
            "Establish full room architecture, spatial geometry, and clear left-to-right dramatic blocking across the widescreen frame. "
        ),
    },
    "MEDIUM_STORY": {
        "purpose": "Miêu tả diễn biến câu chuyện, hành động tay với đạo cụ và đối đáp trực tiếp giữa các nhân vật.",
        "9:16": (
            "Photorealistic 9:16 vertical High-Key Commercial Drama Waist-Up 3/4 OTS Medium Shot "
            "(60mm f/2.0 portrait lens). Frame from waist/hip belt up showing hand-prop interaction and body language clearly; "
            "primary speaker fills 68%-72% height in 3/4 frontal angle while listener shows only a soft 14% blurred foreground shoulder with mouth 100% hidden. "
        ),
        "16:9": (
            "Photorealistic 16:9 widescreen Cinema Waist-Up Over-the-Shoulder Medium Shot "
            "(50mm f/2.0 lens). Balanced rule-of-thirds composition showing upper torso, hand gestures on props, and clean OTS foreground anchor. "
        ),
    },
    "CLOSEUP_EMOTION": {
        "purpose": "Đặc tả chiều sâu cảm xúc nội tâm (ánh mắt rưng rưng, giọt nước mắt lăn, cơ mặt căng cứng, cái nhếch mép).",
        "9:16": (
            "Photorealistic 9:16 vertical High-Key Intimate Emotional Tight Close-Up Shot "
            "(100mm f/1.6 macro-portrait lens). STRICT COLLARBONE-TO-CROWN TIGHT FRAMING: "
            "Frame ONLY the single character from collarbone/upper-neck to top of head so the face fills 65%-72% of the vertical frame! "
            "100% SOLO CLEAN FRAME (ZERO other people or stray heads at edges), razor-sharp focus on micro-expressions, tear-glistening eyelashes, and crisp eye catchlights against pure creamy f/1.6 bokeh. "
        ),
        "16:9": (
            "Photorealistic 16:9 widescreen Intimate Cinema Choker Close-Up Shot "
            "(100mm f/1.6 telephoto portrait lens). Frame tightly from chin/collarbone to forehead filling the frame with micro-expressions, "
            "glistening eyes, and emotional breathing against creamy f/1.6 background bokeh (ZERO stray secondary figures). "
        ),
    },
}

# ---------------------------------------------------------------------------
# 2. TỪ ĐIỂN 6 CHUYỂN ĐỘNG MÁY ĐIỆN ẢNH CHO I2V (AN TOÀN KHÔNG MÉO MẶT AI)
# ---------------------------------------------------------------------------
I2V_CAMERA_MOTION_PROMPTS: dict[CameraMove, str] = {
    "SLOW_PUSH_IN": (
        "CINEMATIC CAMERA MOVEMENT — SLOW GIMBAL DOLLY PUSH-IN: The camera glides slowly and smoothly forward (subtle 8% optical push-in) "
        "toward the character's eyes to heighten emotional intimacy, keeping background geometry 100% stable."
    ),
    "SLOW_PULL_OUT": (
        "CINEMATIC CAMERA MOVEMENT — GENTLE DOLLY PULL-BACK: The camera glides slowly backward (subtle 7% pull-out) "
        "to reveal the surrounding space and emphasize emotional isolation."
    ),
    "SUBTLE_TRUCK_LEFT": (
        "CINEMATIC CAMERA MOVEMENT — SMOOTH SLIDER PARALLAX LEFT: The camera glides gently leftward on a fluid cinema slider (subtle 4% lateral parallax), "
        "creating natural 3D depth separation between foreground, subject, and blurred background sconces."
    ),
    "SUBTLE_TRUCK_RIGHT": (
        "CINEMATIC CAMERA MOVEMENT — SMOOTH SLIDER PARALLAX RIGHT: The camera glides gently rightward on a fluid cinema slider (subtle 4% lateral parallax), "
        "creating natural 3D depth separation between foreground, subject, and blurred background."
    ),
    "TILT_UP_REVEAL": (
        "CINEMATIC CAMERA MOVEMENT — GENTLE PEDESTAL & TILT UP: The camera rises smoothly upward from chest/prop height toward the speaker's piercing eyes."
    ),
    "HANDHELD_BREATHING": (
        "CINEMATIC CAMERA MOVEMENT — ORGANIC CINEMA HANDHELD BREATHING: Subtle, natural 35mm cinema camera micro-breathing sway (0.4-degree organic handheld presence), "
        "giving lifelike dramatic tension without any jarring shake."
    ),
}


def get_crop_box_tight_emotional_cu(speaker_side: Literal["left", "right", "center"] = "center") -> tuple[float, float, float, float]:
    """Return tight collarbone-to-crown guide crop box from Cam A so Cam C renders a TRUE Emotional Close-Up (68% face)."""
    if speaker_side == "left":
        return (0.08, 0.02, 0.66, 0.50)
    if speaker_side == "right":
        return (0.34, 0.02, 0.92, 0.50)
    return (0.20, 0.02, 0.80, 0.50)


def build_post_camera_motion_vf(
    move: CameraMove,
    duration_sec: float,
    ratio: AspectRatio = "9:16",
    fps: int = 30,
) -> str:
    """Build smooth sub-pixel Lanczos post-production camera motion filter (`1080x1920` or `1920x1080`)
    using 2x supersampling before `zoompan` to eliminate pixel jitter completely."""
    out_w, out_h = (1080, 1920) if ratio == "9:16" else (1920, 1080)
    pre_w, pre_h = out_w * 2, out_h * 2
    n_frames = max(30, int(round(duration_sec * fps)))

    if move == "SLOW_PUSH_IN":
        # Smooth linear-ease dolly-in from 1.00x to 1.09x centered on upper-third eye line (y=0.36)
        z_expr = f"1.0+0.09*(on/{n_frames}.0)"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih*0.36-(ih/zoom*0.36)"
    elif move == "SLOW_PULL_OUT":
        z_expr = f"1.09-0.09*(on/{n_frames}.0)"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih*0.38-(ih/zoom*0.38)"
    elif move == "SUBTLE_TRUCK_LEFT":
        # Constant 1.07x scale while sliding smoothly from right to left across 5% width
        z_expr = "1.07"
        x_expr = f"(iw-iw/zoom)*(0.75-0.50*(on/{n_frames}.0))"
        y_expr = "ih*0.38-(ih/zoom*0.38)"
    elif move == "SUBTLE_TRUCK_RIGHT":
        z_expr = "1.07"
        x_expr = f"(iw-iw/zoom)*(0.25+0.50*(on/{n_frames}.0))"
        y_expr = "ih*0.38-(ih/zoom*0.38)"
    elif move == "TILT_UP_REVEAL":
        z_expr = "1.08"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = f"(ih-ih/zoom)*(0.80-0.55*(on/{n_frames}.0))"
    else:
        # HANDHELD_BREATHING: gentle sinusoidal micro-sway at 1.04x
        z_expr = "1.04"
        x_expr = "iw/2-(iw/zoom/2)+sin(on/14.0)*10"
        y_expr = "ih*0.38-(ih/zoom*0.38)+cos(on/19.0)*8"

    return (
        f"scale={pre_w}:{pre_h}:flags=lanczos,"
        f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d=1:s={out_w}x{out_h}:fps={fps},"
        f"cas=0.65,unsharp=5:5:0.75:3:3:0.0,setsar=1"
    )
