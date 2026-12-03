import os
import sys
import json
import time
import shutil
import sqlite3
import subprocess
from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"C:\Users\ADMIN\.gemini\antigravity\brain\41be8f08-1ea8-4b2a-89d2-146877eef0f5\scratch")
import run_ep1_literary_v4_production as p
import fix_master_ensemble_and_ending_ep1 as f
import fix_hook_fall_and_transition_ep1 as hook_mod
import run_ep2_literary_v4_production as ep2

FFMPEG = r"C:\ffmpeg\bin\ffmpeg.exe"

STORYBOARD_EP3_DIR = os.path.join(p.FINAL_OUT_DIR, "Storyboard_Tap_03_40_Keyframes")
LIT_CLIPS_EP3_DIR  = os.path.join(p.FINAL_OUT_DIR, "Video_Clips_Tap_03_Literary_V4")
EP3_DIR = r"C:\Users\ADMIN\AppData\Local\XuongPhim\output\family_drama_batches\batch_20261124_124536_827071\series_001_BATCH_20261124_124536_827071\ep_003"
EP3_KF_DIR = os.path.join(EP3_DIR, "keyframes")
EP3_SHOTS_DIR = os.path.join(EP3_DIR, "shots")

os.makedirs(STORYBOARD_EP3_DIR, exist_ok=True)
os.makedirs(LIT_CLIPS_EP3_DIR, exist_ok=True)
os.makedirs(EP3_KF_DIR, exist_ok=True)
os.makedirs(EP3_SHOTS_DIR, exist_ok=True)

# Exact 20 Approved Interlocking Literary Beats of Episode 3:
EP3_LITERARY_20_BEATS = [
    (1,  "Chủ tịch Vượng",
         "Dám lấy gỗ tạp ép keo phủ sơn bóng giả làm gỗ lim xanh loại một, công ty Hoàng Lan coi Hội đồng thẩm định Hoàng Gia là trò đùa sao?",
         "inclip_punchin", (0.24, 0.03, 0.98, 0.76),
         "Immediately at 0.2s, Chủ tịch Vượng on the right violently sweeps his hand across the boardroom table edge, knocking the two sawn-open fake wooden timber halves completely off the front edge of the table so they plummet straight down to the floor below (leaving the table edge bare) while glaring directly across at Ngọc Lan, Gia Huy, and Bà Tuyền and speaking furiously; every other character keeps their lips 100% sealed shut."),
    (2,  "Gia Huy",
         "Khúc gỗ mẫu đó chỉ là bản trưng bày tạm, miễn bộ bản vẽ quy hoạch của chúng tôi đạt chuẩn thì ngài vẫn phải duyệt gói thầu năm mươi tỷ!",
         "single_cama",    (0.24, 0.03, 0.98, 0.76),
         "Gia Huy on the right presses his hand onto the white architectural blueprint folder on the table and turns his head and shoulders 45 degrees toward Chủ tịch Vượng on the left, locking a direct defiant eye-to-eye gaze into Chủ tịch Vượng's eyes while speaking; Chủ tịch Vượng on the left keeps his lips 100% sealed shut."),
    (3,  "Chủ tịch Vượng",
         "Người duy nhất có quyền chấm duyệt bộ bản vẽ quy hoạch này, chính là Trưởng ban thẩm định kỹ thuật Hoàng Gia kiến trúc sư Vũ Minh Khang!",
         "inclip_punchin", (0.0, 0.03, 0.74, 0.76),
         "Chủ tịch Vượng on the left gestures respectfully toward Minh Khang and turns 45 degrees toward Gia Huy on the right, locking a direct commanding eye-to-eye gaze into Gia Huy's eyes while speaking; Gia Huy on the right freezes in shock with his lips 100% sealed shut."),
    (4,  "Ngọc Lan",
         "Anh Khang là Trưởng ban thẩm định của Tập đoàn Hoàng Gia, sao ba năm qua anh cam chịu làm người vẽ thuê đứng sau lưng em?",
         "single_cama",    (0.24, 0.03, 0.98, 0.76),
         "Ngọc Lan on the right turns her head and shoulders 45 degrees toward Minh Khang on the left, locking a direct stunned eye-to-eye gaze into Minh Khang's eyes while speaking with a trembling voice; Minh Khang on the left keeps his lips 100% sealed shut."),
    (5,  "Minh Khang",
         "Tôi lùi về sau nâng đỡ em suốt ba năm vì nghĩa vợ chồng, nhưng chính em và mẹ đã đạp đổ lòng tốt cuối cùng trong giỏ quà tối qua!",
         "inclip_punchin", (0.0, 0.03, 0.74, 0.76),
         "Minh Khang on the left turns 45 degrees toward Ngọc Lan on the right, locking a direct resolute eye-to-eye gaze straight into Ngọc Lan's eyes while speaking coldly; Ngọc Lan on the right keeps her lips 100% sealed shut."),
    (6,  "Bà Mai",
         "Thứ bà Tuyền hất văng xuống sàn tối qua không chỉ có hộp trà sen quê, mà còn có bộ hồ sơ gốc cứu mạng cả gia đình bà!",
         "inclip_punchin", (0.0, 0.03, 0.72, 0.76),
         "Bà Mai on the left opens the slightly dented brown kraft-paper lotus tea box at chest/waist height to reveal a thick brown document envelope and turns 45 degrees toward Bà Tuyền on the right, locking a direct calm eye-to-eye gaze into Bà Tuyền's eyes while speaking; Bà Tuyền on the right keeps her lips 100% sealed shut."),
    (7,  "Bà Tuyền",
         "Giỏ quà quê rẻ tiền ấy thì lấy đâu ra hồ sơ cứu mạng, bà đừng bày trò giấy tờ giả để dọa nạt thông gia giữa phòng họp!",
         "single_cama",    (0.0, 0.03, 0.74, 0.76),
         "In this 45mm Chest-Level 6-Character Master shot of the corporate boardroom, ONLY Bà Tuyền on the left points dismissively toward the brown document envelope on the lower table edge while glaring directly across into the eyes of Ông Hòa, Bà Mai, and Minh Khang on the right and speaking scornfully; every other character keeps their lips 100% sealed shut."),
    (8,  "Ông Hòa",
         "Tập giấy bà gọi là đồ giả này chính là chứng từ mười tỷ đồng, mà tôi đã âm thầm bơm vốn cứu công ty Hoàng Lan khỏi vỡ nợ ba năm trước!",
         "inclip_punchin", (0.0, 0.03, 0.74, 0.76),
         "Ông Hòa on the left holds up the official bank transfer certificate dossier at chest height and turns 45 degrees toward Bà Tuyền on the right, locking a direct authoritative eye-to-eye gaze into Bà Tuyền's eyes while speaking; Bà Tuyền on the right keeps her lips 100% sealed shut."),
    (9,  "Ngọc Lan",
         "Khoản vốn mười tỷ không lãi suất cứu công ty con ba năm trước, hóa ra lại là tiền mồ hôi nước mắt của bố chồng sao?",
         "single_cama",    (0.24, 0.03, 0.98, 0.76),
         "Ngọc Lan on the right holds the 10-billion capital document at chest height with trembling hands, turning her head and shoulders 45 degrees toward Ông Hòa on the left and locking a direct heartbroken eye-to-eye gaze into Ông Hòa's eyes while speaking; Ông Hòa on the left keeps his lips 100% sealed shut."),
    (10, "Ông Hòa",
         "Không chỉ cho vay mười tỷ không lãi, tối qua tôi còn mang theo bản gia hạn gỗ lim xanh giá gốc mà chính tay bà Tuyền đã hất xuống đất!",
         "single_cama",    (0.0, 0.03, 0.74, 0.76),
         "Ông Hòa on the left holds up the slightly creased timber supply renewal contract at chest height and turns 45 degrees toward Bà Tuyền on the right, locking a direct solemn eye-to-eye gaze into Bà Tuyền's eyes while speaking; Bà Tuyền on the right keeps her lips 100% sealed shut."),
    (11, "Bà Tuyền",
         "Tôi đâu biết dưới đáy hộp trà sen có bản gia hạn gỗ giá gốc ấy, tất cả là tại thằng Gia Huy xúi tôi đổi sang gỗ tạp!",
         "inclip_punchin", (0.0, 0.03, 0.74, 0.76),
         "Bà Tuyền on the left panics and turns 45 degrees toward Gia Huy on the right, pointing her finger at him to shift the blame while locking a frantic eye-to-eye gaze into Gia Huy's eyes and speaking; Gia Huy on the right keeps his lips 100% sealed shut."),
    (12, "Gia Huy",
         "Sao mẹ lại đổ hết tội gỗ tạp lên đầu con, người ký tên Giám đốc trên hồ sơ dự thầu giả mạo này là chị Ngọc Lan cơ mà!",
         "single_cama",    (0.0, 0.03, 0.74, 0.76),
         "In this 45mm Chest-Level 6-Character Master shot of the corporate boardroom, ONLY Gia Huy on the left points frantically at Ngọc Lan and Bà Tuyền beside him while speaking in cowardly panic as Ông Hòa, Bà Mai, and Minh Khang on the right watch in silence; every other character keeps their lips 100% sealed shut."),
    (13, "Ngọc Lan",
         "Chính em tự ý gạch tên anh Khang rồi tráo gỗ giả để ăn chặn tiền chênh lệch, sao giờ gặp họa lại đẩy chị ruột ra chịu tội?",
         "inclip_punchin", (0.24, 0.03, 0.98, 0.76),
         "Ngọc Lan on the right turns 45 degrees toward Gia Huy on the left, locking a furious betrayed eye-to-eye glare straight into Gia Huy's eyes while shouting; Gia Huy on the left keeps his lips 100% sealed shut."),
    (14, "Chủ tịch Vượng",
         "Đã rõ hành vi tráo gỗ giả và cướp bản quyền thiết kế, Tập đoàn Hoàng Gia chính thức hủy tư cách Hoàng Lan và phạt vi phạm mười lăm tỷ!",
         "inclip_punchin", (0.0, 0.03, 0.74, 0.76),
         "Chủ tịch Vượng on the left slams the dark leather bid binder shut on the table and turns 45 degrees toward Ngọc Lan on the right, locking a stern decisive eye-to-eye gaze into Ngọc Lan's eyes while pronouncing the penalty; Ngọc Lan on the right keeps her lips 100% sealed shut."),
    (15, "Ông Hòa",
         "Cùng với khoản phạt mười lăm tỷ của Hoàng Gia, hôm nay tôi chính thức thu hồi khoản vốn mười tỷ và căn biệt thự thế chấp của họ Đặng!",
         "single_cama",    (0.0, 0.03, 0.74, 0.76),
         "Ông Hòa on the left closes the 10-billion capital folder at chest height and turns 45 degrees toward Bà Tuyền on the right, locking a direct calm final eye-to-eye gaze into Bà Tuyền's eyes while speaking; Bà Tuyền on the right keeps her lips 100% sealed shut."),
    (16, "Bà Tuyền",
         "Nếu anh chị thu hồi cả mười tỷ lẫn căn biệt thự lúc này thì mẹ con tôi ra đường ở mất, xin anh chị thông gia nể tình tha cho một lần!",
         "inclip_punchin", (0.24, 0.03, 0.98, 0.76),
         "Bà Tuyền on the right clasps her hands together at chest height in desperate pleading and turns 45 degrees toward Bà Mai on the left, locking a begging eye-to-eye gaze into Bà Mai's eyes while speaking; Bà Mai on the left keeps her lips 100% sealed shut."),
    (17, "Bà Mai",
         "Lúc vợ chồng tôi vượt trăm cây số mang quà quê tới thì bà đuổi xuống góc bếp, bát nước đã hất xuống đất làm sao vét lại được nữa!",
         "single_cama",    (0.0, 0.03, 0.72, 0.76),
         "Bà Mai on the left holds the dented brown kraft-paper lotus tea box at chest height and turns 45 degrees toward Bà Tuyền on the right, locking a calm dignified eye-to-eye gaze into Bà Tuyền's eyes while speaking; Bà Tuyền on the right lowers her head in shame with her lips 100% sealed shut."),
    (18, "Ngọc Lan",
         "Anh Khang ơi em biết lỗi vì đã phụ công anh suốt ba năm qua rồi, liệu anh có thể cho em một cơ hội làm lại từ đầu không?",
         "single_cama",    (0.24, 0.03, 0.98, 0.76),
         "Ngọc Lan on the right turns her head and shoulders 45 degrees toward Minh Khang on the left with tearful remorse, locking a pleading eye-to-eye gaze directly into Minh Khang's eyes while speaking; Minh Khang on the left looks at her calmly with his lips 100% sealed shut."),
    (19, "Chủ tịch Vượng",
         "Cơ hội năm mươi tỷ này Tập đoàn Hoàng Gia chỉ trao cho người có tâm và có tài, là kiến trúc sư Vũ Minh Khang cùng Lâm trường Hòa Phát!",
         "single_cama",    (0.18, 0.03, 0.94, 0.76),
         "In this 45mm Chest-Level Full-Cast Master shot of the corporate boardroom, ONLY Chủ tịch Vượng on the right presents the dark leather project contract folder to Minh Khang and Ông Hòa while looking across at the defeated wife's family on the left and speaking with grand authority; every other character keeps their lips 100% sealed shut."),
    (20, "Minh Khang",
         "Một người chỉ biết cúi đầu hối hận khi thấy tiền bạc và quyền lực của bố mẹ chồng, thì không bao giờ xứng đáng bước tiếp cùng gia đình tôi!",
         "single_cama",    (0.0, 0.03, 0.74, 0.76),
         "Minh Khang on the left holds the architectural blueprint tube and project dossier at chest height, turning 45 degrees toward Ngọc Lan on the right and locking an unshakeable resolute eye-to-eye gaze straight into her tearful eyes while speaking the final verdict of the series; Ngọc Lan on the right stands frozen in regret with her lips 100% sealed shut.")
]

def build_ep3_keyframe_specs():
    H_45MM_BOARD = (
        "Photorealistic 9:16 vertical High-Key Commercial Short-Drama 45mm CHEST-LEVEL 3/4 DIAGONAL THREE-QUARTER 6-CHARACTER MASTER SHOT "
        "(camera positioned strictly at 1m40 human chest/eye height with 0-DEGREE HORIZONTAL TILT across the bright executive corporate boardroom — "
        "ABSOLUTE BAN ON HIGH-ANGLE OR TOP-DOWN CEILING CAMERA). "
        "FRAMING & TABLE RATIO LOCK: Frame ALL 6 CHARACTERS from MID-THIGH / KNEE UP (Three-Quarter Master Shot filling 75% of the vertical 9:16 frame height). "
        "The polished executive boardroom table edge sits ONLY in the lower 20% foreground of the frame. "
        "STRICT ZERO-TEXT RULE: 0% text, 0% letters, 0% subtitles, 0% logos anywhere. "
    )
    H_60MM_EYE = (
        "Photorealistic 9:16 vertical High-Key Commercial Short-Drama 60mm f/2.0 EYE-LEVEL (0-degree tilt) WAIST-UP CONFRONTATION TWO-SHOT "
        "(ReelShort / Douyin commercial drama visual style). "
        "FRAMING & SCALE LOCK: Frame both characters strictly from WAIST / HIP BELT UP filling 78% of the vertical frame height at 1:1 human proportions. "
        "CRITICAL MUTUAL EYELINE LOCK (100% EYE-TO-EYE CONTACT): The character on the LEFT turns their head and shoulders 45 degrees toward the right looking directly into the Right character's eyes, AND the character on the RIGHT turns their head and shoulders 45 degrees toward the left looking directly into the Left character's eyes (0% looking forward at the camera, 0% staring into empty air). "
        "Bright high-key studio softbox commercial lighting with f/2.0 creamy bokeh corporate boardroom background. All mouths naturally closed at 0.0s. STRICT ZERO-TEXT RULE: 0% text, 0% letters, 0% subtitles anywhere. "
    )
    H_60MM_LOW = (
        "Photorealistic 9:16 vertical High-Key Commercial Short-Drama 60mm f/2.0 SUBTLE LOW-ANGLE (+10 degrees upward power tilt from chest height) WAIST-UP CONFRONTATION TWO-SHOT. "
        "FRAMING & SCALE LOCK: Frame both characters strictly from WAIST / HIP BELT UP filling 78% of the vertical frame height. "
        "CRITICAL MUTUAL EYELINE LOCK (100% EYE-TO-EYE CONTACT): Both characters turn 45 degrees toward each other and lock a direct, piercing eye-to-eye gaze straight into each other's eyes (0% looking at the camera lens). "
        "Bright high-key commercial lighting with f/2.0 creamy bokeh corporate boardroom background. All mouths naturally closed at 0.0s. STRICT ZERO-TEXT RULE: 0% text, 0% letters, 0% subtitles anywhere. "
    )

    specs = [
        # Scene 01: 45mm Chest-Level Master in Boardroom + Pre-Strike 0.0s Prop Position (Two sawn-open fake wooden block halves at table edge, Chủ tịch Vượng's hand poised to knock them off onto the floor!)
        (1, 1,
         [("rpng_3q_wife_trio.png", "Reference Image #1 — Phe Nhà Vợ Bên Trái Bàn Họp (Gia Huy, Bà Tuyền, Ngọc Lan - Khung 3/4 Đùi Lên)"),
          ("rpng_3q_vuong_hoa_khang.png", "Reference Image #2 — Chủ Tịch Vượng, Ông Hòa, Minh Khang Bên Phải Bàn Họp"),
          ("rpng_loc_ep3_board_chestlevel.png", "Reference Image #3 — Phòng Họp Hội Đồng Tập Đoàn Hoàng Gia Ngang Tầm Mắt 0 Độ")],
         H_45MM_BOARD +
         f"SCENE 01 PRE-STRIKE HOOK AT 0.0s: Behind the lower foreground boardroom table edge stand {f.DESC_WIFE_TRIO} on the LEFT framed from mid-thigh up, looking in shock across the table at Chủ tịch Vượng, Ông Hòa, and Minh Khang (Reference Image #2) standing on the RIGHT framed from mid-thigh up. Right on the front corner edge of the boardroom table sit two sawn-open halves of a fake wooden timber block exposing pale sawdust-glue core inside. Chủ tịch Vượng on the right has his hand raised in mid-swing touching the side of the sawn wooden block halves, poised at the exact split-second to knock them flying off the table edge onto the floor! All characters lock eyes across the table.",
         (0.24, 0.03, 0.98, 0.76)),

        # Scene 02: Chủ tịch Vượng (Left) vs Gia Huy (Right) — 60mm Eye-Level Two-Shot + Mutual Eyeline Lock
        (2, 2,
         [("rpng_duo_vuong_huy_eyelock.png", "Reference Image #1 — Chủ Tịch Trần Quốc Vượng (Trái) & Đặng Gia Huy (Phải)"),
          ("rpng_loc_ep3_board_chestlevel.png", "Reference Image #2 — Phòng Họp Hội Đồng Tập Đoàn Hoàng Gia")],
         H_60MM_EYE +
         "SCENE 02: On the LEFT stands Chủ tịch Vượng (LEFT of Reference Image #1, charcoal three-piece suit) turned 45 degrees right glaring sternly at Gia Huy. On the RIGHT stands Gia Huy (RIGHT of Reference Image #1, navy double-breasted suit) pressing his hand onto a white architectural blueprint folder on the lower table edge and turning 45 degrees left to lock a defiant eye-to-eye gaze directly into Chủ tịch Vượng's eyes.",
         (0.24, 0.03, 0.98, 0.76)),

        # Scene 03: Chủ tịch Vượng (Left) vs Gia Huy (Right) — 60mm Subtle Low-Angle +10° + Mutual Eyeline Lock
        (3, 3,
         [("rpng_duo_vuong_huy_eyelock.png", "Reference Image #1 — Chủ Tịch Trần Quốc Vượng (Trái) & Đặng Gia Huy (Phải)"),
          ("rpng_loc_ep3_board_chestlevel.png", "Reference Image #2 — Phòng Họp Hội Đồng Tập Đoàn Hoàng Gia")],
         H_60MM_LOW +
         "SCENE 03: On the LEFT stands Chủ tịch Vượng (LEFT of Reference Image #1, charcoal three-piece suit) gesturing his open hand with supreme authority and turning 45 degrees right to lock a commanding eye-to-eye gaze directly into the stunned face of Gia Huy on the RIGHT (RIGHT of Reference Image #1), who turns 45 degrees left staring back at him.",
         (0.0, 0.03, 0.74, 0.76)),

        # Scene 04: Minh Khang (Left) vs Ngọc Lan (Right) — 60mm Eye-Level Two-Shot + Mutual Eyeline Lock
        (4, 10,
         [("rpng_duo_s09_eyelock.png", "Reference Image #1 — Vũ Minh Khang (Trái) & Đặng Ngọc Lan (Phải - Quay mặt 45 độ sang trái nhìn thẳng vào mắt Minh Khang)"),
          ("rpng_loc_ep3_board_chestlevel.png", "Reference Image #2 — Phòng Họp Hội Đồng Tập Đoàn Hoàng Gia")],
         H_60MM_EYE +
         "SCENE 04: On the LEFT stands Minh Khang (LEFT of Reference Image #1, dark navy suit with emerald satin lapels) turned 45 degrees right looking calmly into his wife's eyes. On the RIGHT stands Ngọc Lan (RIGHT of Reference Image #1, dark navy silk blouse) turning her head and shoulders 45 degrees left to lock a stunned regretful eye-to-eye gaze directly into Minh Khang's eyes.",
         (0.24, 0.03, 0.98, 0.76)),

        # Scene 05: Minh Khang (Left) vs Ngọc Lan (Right) — 60mm Subtle Low-Angle +10° + Mutual Eyeline Lock
        (5, 11,
         [("rpng_duo_s09_eyelock.png", "Reference Image #1 — Vũ Minh Khang (Trái) & Đặng Ngọc Lan (Phải)"),
          ("rpng_loc_ep3_board_chestlevel.png", "Reference Image #2 — Phòng Họp Hội Đồng Tập Đoàn Hoàng Gia")],
         H_60MM_LOW +
         "SCENE 05: On the LEFT stands Minh Khang (LEFT of Reference Image #1, dark navy suit with emerald satin lapels) turned 45 degrees right locking an unshakeable resolute eye-to-eye gaze directly into the eyes of Ngọc Lan on the RIGHT (RIGHT of Reference Image #1), who turns 45 degrees left looking back into his eyes.",
         (0.0, 0.03, 0.74, 0.76)),

        # Scene 06: Bà Mai (Left) vs Bà Tuyền (Right) with dented lotus tea box & brown document envelope — 60mm Eye-Level + Mutual Eyeline Lock
        (6, 1,
         [("rpng_duo_mai_tuyen_eyelock.png", "Reference Image #1 — Bà Lê Thị Mai (Trái) & Bà Đặng Bích Tuyền (Phải)"),
          ("rpng_loc_ep3_board_chestlevel.png", "Reference Image #2 — Phòng Họp Hội Đồng Tập Đoàn Hoàng Gia")],
         H_60MM_EYE +
         "SCENE 06: On the LEFT stands Bà Mai (LEFT of Reference Image #1, plain grey short-sleeve collared blouse, ZERO jewelry) holding the slightly dented brown kraft-paper lotus tea box and pulling out a thick unbranded brown paper document envelope (0% text) at chest height, turning 45 degrees right to lock a calm dignified eye-to-eye gaze directly into the eyes of Bà Tuyền on the RIGHT (RIGHT of Reference Image #1, burgundy lace áo dài), who turns 45 degrees left looking at the envelope.",
         (0.0, 0.03, 0.72, 0.76)),

        # Scene 07: 45mm Chest-Level 6-Character Master Shot Opening Act 2 in Boardroom
        (7, 2,
         [("rpng_3q_wife_trio.png", "Reference Image #1 — Phe Nhà Vợ Bên Trái Bàn Họp (Gia Huy, Bà Tuyền, Ngọc Lan - Khung 3/4 Đùi Lên)"),
          ("rpng_3q_husband_trio.png", "Reference Image #2 — Phe Nhà Chồng Bên Phải Bàn Họp (Minh Khang, Ông Hòa, Bà Mai - Khung 3/4 Đùi Lên)"),
          ("rpng_loc_ep3_board_chestlevel.png", "Reference Image #3 — Phòng Họp Hội Đồng Tập Đoàn Hoàng Gia Ngang Tầm Mắt 0 Độ")],
         H_45MM_BOARD +
         f"SCENE 07 ACT 2 BOARDROOM 6-CHARACTER MASTER: Around the lower foreground boardroom table edge (occupying only the bottom 20% of the frame, where the brown kraft-paper lotus tea box and a blank white document folder rest), on the LEFT stand {f.DESC_WIFE_TRIO} framed from mid-thigh up, with Bà Tuyền pointing dismissively at the document folder while glaring directly across at Ông Hòa and Bà Mai. Directly opposite on the RIGHT stand {f.DESC_HUSBAND_TRIO} framed from mid-thigh up looking calmly back at her.",
         (0.0, 0.03, 0.74, 0.76)),

        # Scene 08: Ông Hòa (Left) vs Bà Tuyền (Right) with 10-billion capital certificate — 60mm Subtle Low-Angle +10° + Mutual Eyeline Lock
        (8, 3,
         [("rpng_duo_hoa_tuyen_eyelock.png", "Reference Image #1 — Ông Vũ Văn Hòa (Trái) & Bà Đặng Bích Tuyền (Phải)"),
          ("rpng_loc_ep3_board_chestlevel.png", "Reference Image #2 — Phòng Họp Hội Đồng Tập Đoàn Hoàng Gia")],
         H_60MM_LOW +
         "SCENE 08: On the LEFT stands Ông Hòa (LEFT of Reference Image #1, simple worn grey short-sleeve cotton shirt) holding open an official white financial document folder (pure geometric lines and a red circular stamp seal only, 0% text) at chest height, turning 45 degrees right to lock a commanding chairman eye-to-eye gaze directly into the eyes of Bà Tuyền on the RIGHT (RIGHT of Reference Image #1), who turns 45 degrees left staring in shock.",
         (0.0, 0.03, 0.74, 0.76)),

        # Scene 09: Ông Hòa (Left) vs Ngọc Lan (Right) — 60mm Eye-Level Two-Shot + Mutual Eyeline Lock
        (9, 10,
         [("rpng_duo_hoa_lan_eyelock.png", "Reference Image #1 — Ông Vũ Văn Hòa (Trái) & Đặng Ngọc Lan (Phải)"),
          ("rpng_loc_ep3_board_chestlevel.png", "Reference Image #2 — Phòng Họp Hội Đồng Tập Đoàn Hoàng Gia")],
         H_60MM_EYE +
         "SCENE 09: On the LEFT stands Ông Hòa (LEFT of Reference Image #1, simple worn grey cotton shirt) turned 45 degrees right looking solemnly at his daughter-in-law. On the RIGHT stands Ngọc Lan (RIGHT of Reference Image #1, dark navy silk blouse) holding the white financial document sheet at chest height with trembling hands, turning her head and shoulders 45 degrees left to lock a shocked tearful eye-to-eye gaze directly into Ông Hòa's eyes.",
         (0.24, 0.03, 0.98, 0.76)),

        # Scene 10: Ông Hòa (Left) vs Bà Tuyền (Right) with creased timber renewal contract — 60mm Eye-Level + Mutual Eyeline Lock
        (10, 11,
         [("rpng_duo_hoa_tuyen_eyelock.png", "Reference Image #1 — Ông Vũ Văn Hòa (Trái) & Bà Đặng Bích Tuyền (Phải)"),
          ("rpng_loc_ep3_board_chestlevel.png", "Reference Image #2 — Phòng Họp Hội Đồng Tập Đoàn Hoàng Gia")],
         H_60MM_EYE +
         "SCENE 10: On the LEFT stands Ông Hòa (LEFT of Reference Image #1, simple grey cotton shirt) holding up a slightly creased white contract document sheet (0% text) next to the dented brown lotus tea packet at chest height, turning 45 degrees right to lock a piercing reproachful eye-to-eye gaze directly into the eyes of Bà Tuyền on the RIGHT (RIGHT of Reference Image #1), who turns 45 degrees left looking pale with regret.",
         (0.0, 0.03, 0.74, 0.76)),

        # Scene 11: Bà Tuyền (Left) blaming Gia Huy (Right) — 60mm Eye-Level Two-Shot + Mutual Eyeline Lock
        (11, 1,
         [("rpng_duo_tuyen_huy_eyelock.png", "Reference Image #1 — Bà Đặng Bích Tuyền (Trái) & Đặng Gia Huy (Phải)"),
          ("rpng_loc_ep3_board_chestlevel.png", "Reference Image #2 — Phòng Họp Hội Đồng Tập Đoàn Hoàng Gia")],
         H_60MM_EYE +
         "SCENE 11: On the LEFT stands Bà Tuyền (LEFT of Reference Image #1, burgundy lace áo dài) pointing her finger accusingly at her son and turning 45 degrees right to lock a frantic blaming eye-to-eye gaze directly into the eyes of Gia Huy on the RIGHT (RIGHT of Reference Image #1, navy double-breasted suit), who turns 45 degrees left staring back at his mother in disbelief.",
         (0.0, 0.03, 0.74, 0.76)),

        # Scene 12: 45mm Chest-Level 6-Character Master Shot Opening Act 3 (Internal Collapse of Wife's Faction in Boardroom)
        (12, 2,
         [("rpng_3q_wife_trio.png", "Reference Image #1 — Phe Nhà Vợ Bên Trái Đang Cãi Nhau Đổ Tội (Gia Huy, Bà Tuyền, Ngọc Lan)"),
          ("rpng_3q_husband_trio.png", "Reference Image #2 — Phe Nhà Chồng Đứng Chứng Kiến Bên Phải (Minh Khang, Ông Hòa, Bà Mai)"),
          ("rpng_loc_ep3_board_chestlevel.png", "Reference Image #3 — Phòng Họp Hội Đồng Tập Đoàn Hoàng Gia Ngang Tầm Mắt 0 Độ")],
         H_45MM_BOARD +
         f"SCENE 12 ACT 3 INTERNAL COLLAPSE 6-CHARACTER MASTER: At 0-degree chest level in the boardroom, on the LEFT stand {f.DESC_WIFE_TRIO} framed from mid-thigh up, where Gia Huy holds up the dark bid folder and points frantically at Ngọc Lan and Bà Tuyền to shift the blame onto his sister. Directly opposite on the RIGHT stand {f.DESC_HUSBAND_TRIO} framed from mid-thigh up watching the wife's family turn on each other.",
         (0.0, 0.03, 0.74, 0.76)),

        # Scene 13: Gia Huy (Left) vs Ngọc Lan (Right) — 60mm Eye-Level Two-Shot + Mutual Eyeline Lock
        (13, 3,
         [("rpng_duo_huy_lan_eyelock.png", "Reference Image #1 — Đặng Gia Huy (Trái) & Đặng Ngọc Lan (Phải)"),
          ("rpng_loc_ep3_board_chestlevel.png", "Reference Image #2 — Phòng Họp Hội Đồng Tập Đoàn Hoàng Gia")],
         H_60MM_EYE +
         "SCENE 13: On the LEFT stands Gia Huy (LEFT of Reference Image #1, navy double-breasted suit) cringing defensively while looking right at his sister. On the RIGHT stands Ngọc Lan (RIGHT of Reference Image #1, dark navy silk blouse) turning her head and shoulders 45 degrees left to lock a furious betrayed eye-to-eye glare directly into Gia Huy's eyes.",
         (0.24, 0.03, 0.98, 0.76)),

        # Scene 14: Chủ tịch Vượng (Left) vs Ngọc Lan (Right) — 60mm Subtle Low-Angle +10° + Mutual Eyeline Lock
        (14, 10,
         [("rpng_duo_vuong_lan_eyelock.png", "Reference Image #1 — Chủ Tịch Trần Quốc Vượng (Trái) & Đặng Ngọc Lan (Phải)"),
          ("rpng_loc_ep3_board_chestlevel.png", "Reference Image #2 — Phòng Họp Hội Đồng Tập Đoàn Hoàng Gia")],
         H_60MM_LOW +
         "SCENE 14: On the LEFT stands Chủ tịch Vượng (LEFT of Reference Image #1, charcoal three-piece suit) pressing his palm firmly down onto a closed dark brown leather binder on the lower counter edge and turning 45 degrees right to lock a stern decisive eye-to-eye gaze directly into the eyes of Ngọc Lan on the RIGHT (RIGHT of Reference Image #1), who turns 45 degrees left looking pale with dread.",
         (0.0, 0.03, 0.74, 0.76)),

        # Scene 15: Ông Hòa (Left) vs Bà Tuyền (Right) — 60mm Subtle Low-Angle +10° + Mutual Eyeline Lock
        (15, 11,
         [("rpng_duo_hoa_tuyen_eyelock.png", "Reference Image #1 — Chủ Tịch Vũ Văn Hòa (Trái) & Bà Đặng Bích Tuyền (Phải)"),
          ("rpng_loc_ep3_board_chestlevel.png", "Reference Image #2 — Phòng Họp Hội Đồng Tập Đoàn Hoàng Gia")],
         H_60MM_LOW +
         "SCENE 15: On the LEFT stands Ông Hòa (LEFT of Reference Image #1, simple worn grey short-sleeve cotton shirt) holding the closed financial dossier at chest height and turning 45 degrees right to lock a calm unstoppable chairman eye-to-eye gaze directly into the eyes of Bà Tuyền on the RIGHT (RIGHT of Reference Image #1), who turns 45 degrees left staring in horror.",
         (0.0, 0.03, 0.74, 0.76)),

        # Scene 16: Bà Mai (Left) vs Bà Tuyền (Right) pleading — 60mm Eye-Level Two-Shot + Mutual Eyeline Lock
        (16, 1,
         [("rpng_duo_mai_tuyen_eyelock.png", "Reference Image #1 — Bà Lê Thị Mai (Trái) & Bà Đặng Bích Tuyền (Phải)"),
          ("rpng_loc_ep3_board_chestlevel.png", "Reference Image #2 — Phòng Họp Hội Đồng Tập Đoàn Hoàng Gia")],
         H_60MM_EYE +
         "SCENE 16: On the LEFT stands Bà Mai (LEFT of Reference Image #1, plain grey short-sleeve blouse) turned 45 degrees right looking calmly at Bà Tuyền. On the RIGHT stands Bà Tuyền (RIGHT of Reference Image #1, burgundy lace áo dài) clasping both hands together at chest height in desperate pleading and turning 45 degrees left to lock a begging eye-to-eye gaze directly into Bà Mai's eyes.",
         (0.24, 0.03, 0.98, 0.76)),

        # Scene 17: Bà Mai (Left) vs Bà Tuyền (Right) — 60mm Eye-Level Two-Shot + Mutual Eyeline Lock
        (17, 2,
         [("rpng_duo_mai_tuyen_eyelock.png", "Reference Image #1 — Bà Lê Thị Mai (Trái) & Bà Đặng Bích Tuyền (Phải)"),
          ("rpng_loc_ep3_board_chestlevel.png", "Reference Image #2 — Phòng Họp Hội Đồng Tập Đoàn Hoàng Gia")],
         H_60MM_EYE +
         "SCENE 17: On the LEFT stands Bà Mai (LEFT of Reference Image #1, plain grey short-sleeve blouse) cradling the dented brown kraft-paper lotus tea box at chest height and turning 45 degrees right to lock a calm dignified eye-to-eye gaze directly into the eyes of Bà Tuyền on the RIGHT (RIGHT of Reference Image #1), who turns 45 degrees left with a humbled remorseful expression.",
         (0.0, 0.03, 0.72, 0.76)),

        # Scene 18: Minh Khang (Left) vs Ngọc Lan (Right) tearful pleading — 60mm Eye-Level Two-Shot + Mutual Eyeline Lock
        (18, 3,
         [("rpng_duo_s09_eyelock.png", "Reference Image #1 — Vũ Minh Khang (Trái) & Đặng Ngọc Lan (Phải)"),
          ("rpng_loc_ep3_board_chestlevel.png", "Reference Image #2 — Phòng Họp Hội Đồng Tập Đoàn Hoàng Gia")],
         H_60MM_EYE +
         "SCENE 18: On the LEFT stands Minh Khang (LEFT of Reference Image #1, dark navy suit with emerald satin lapels) turned 45 degrees right looking calmly at Ngọc Lan. On the RIGHT stands Ngọc Lan (RIGHT of Reference Image #1, dark navy silk blouse) turning her head and shoulders 45 degrees left to lock a tearful remorseful pleading eye-to-eye gaze directly into Minh Khang's eyes.",
         (0.24, 0.03, 0.98, 0.76)),

        # Scene 19: 45mm Chest-Level Full-Cast Master Shot (Chủ tịch Vượng awarding the 50-billion contract folder to Minh Khang & Ông Hòa on Right while Wife Faction stands defeated on Left)
        (19, 10,
         [("rpng_3q_wife_trio.png", "Reference Image #1 — Phe Nhà Vợ Đứng Thất Bại Ê Chề Bên Trái (Gia Huy, Bà Tuyền, Ngọc Lan)"),
          ("rpng_3q_vuong_hoa_khang.png", "Reference Image #2 — Chủ Tịch Vượng Trao Hợp Đồng 50 Tỷ Cho Ông Hòa & Minh Khang Bên Phải"),
          ("rpng_loc_ep3_board_chestlevel.png", "Reference Image #3 — Phòng Họp Hội Đồng Tập Đoàn Hoàng Gia Ngang Tầm Mắt 0 Độ")],
         H_45MM_BOARD +
         "SCENE 19 GRAND FINALE AWARD MASTER SHOT: At 0-degree chest level in the corporate boardroom, on the LEFT stand Gia Huy, Bà Tuyền, and Ngọc Lan (Reference Image #1, framed from mid-thigh up) in total defeat. Directly opposite on the RIGHT stand Chủ tịch Vượng, Ông Hòa, and Minh Khang (Reference Image #2, framed from mid-thigh up), where Chủ tịch Vượng formally hands a blank dark emerald-leather project contract binder (0% text) to Minh Khang and Ông Hòa.",
         (0.18, 0.03, 0.94, 0.76)),

        # Scene 20: Minh Khang (Left) vs Ngọc Lan (Right) — 60mm Subtle Low-Angle +12° Series Finale Resolution + Mutual Eyeline Lock
        (20, 11,
         [("rpng_duo_s09_eyelock.png", "Reference Image #1 — Kiến Trúc Sư Vũ Minh Khang (Trái) & Đặng Ngọc Lan Hối Hận (Phải)"),
          ("rpng_loc_ep3_board_chestlevel.png", "Reference Image #2 — Phòng Họp Hội Đồng Tập Đoàn Hoàng Gia")],
         H_60MM_LOW +
         "SCENE 20 SERIES FINALE CONFRONTATION: Shot from a subtle +12-degree low-angle power perspective, on the LEFT stands Minh Khang (LEFT of Reference Image #1, dark navy suit with emerald satin lapels and bow tie) holding the rolled white architectural blueprint tube and project binder at chest height, turning 45 degrees right and locking an unshakeable resolute eye-to-eye gaze directly into the tearful remorseful eyes of Ngọc Lan on the RIGHT (RIGHT of Reference Image #1, dark navy silk blouse), who turns 45 degrees left looking back at him in silent heartbreak.",
         (0.0, 0.03, 0.74, 0.76)),
    ]
    return specs

def run_ep3_pipeline():
    ep2.build_ep2_references()
    p.configure_5_workers()

    specs = build_ep3_keyframe_specs()
    p.log("=== STEP 1: GENERATING 20 EPISODE 3 KEYFRAMES ACROSS 5 WORKERS (CHEST-LEVEL 45MM 0° MASTERS + STRICT MUTUAL EYELINE LOCK) ===")
    conn = sqlite3.connect(p.DB_PATH, timeout=30)
    cur = conn.cursor()
    cur.execute("UPDATE tasks SET account_id=NULL WHERE name LIKE 'T02-LITV4-VID-S%' AND status='queued'")
    cur.execute("DELETE FROM tasks WHERE name LIKE 'T03-LITV4-VID-%'")
    now = time.time()

    for sc_idx, acc_id, refs_list, kf_prompt, _ in specs:
        t_name = f"T03-LITV4-KF-S{sc_idx:02d}"
        existing = cur.execute("SELECT id, status FROM tasks WHERE name=? ORDER BY id DESC LIMIT 1", (t_name,)).fetchone()
        if existing and existing[1] == "done":
            continue
        cur.execute("DELETE FROM tasks WHERE name=?", (t_name,))
        refs_json = json.dumps([{"file": fn, "name": lbl} for fn, lbl in refs_list], ensure_ascii=False)
        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'image', ?, '9:16', 1, ?, 'queued', 0, 'Đang tạo Keyframe Tập 3 chuẩn Góc máy & Ánh mắt...', ?, 0, ?, ?)
        """, (200 + sc_idx, t_name, kf_prompt, refs_json, acc_id, now, now))
    conn.commit()
    conn.close()

    kf_rows = p.wait_for_db_tasks("T03-LITV4-KF-S%")
    crop_lookup = {s[0]: s[4] for s in specs}

    for tid, name, status, outputs_json in kf_rows:
        outs = json.loads(outputs_json or "[]")
        if outs and os.path.exists(outs[0].get("path", "")):
            sc_idx = int(name.split("-S")[1])
            out_a = os.path.join(STORYBOARD_EP3_DIR, f"Canh_{sc_idx:02d}_CamA_KhongGian.png")
            shutil.copy2(outs[0]["path"], out_a)
            shutil.copy2(outs[0]["path"], os.path.join(EP3_KF_DIR, f"SHOT_{sc_idx:02d}_muse.png"))
            shutil.copy2(outs[0]["path"], os.path.join(EP3_KF_DIR, f"SHOT_{sc_idx:02d}_9x16_preview.png"))

            lp, tp, rp, bp = crop_lookup[sc_idx]
            im_a = Image.open(out_a).convert("RGB")
            wa, ha = im_a.size
            crop_b = im_a.crop((int(wa * lp), int(ha * tp), int(wa * rp), int(ha * bp))).resize((540, 960), Image.Resampling.LANCZOS)
            crop_b.save(os.path.join(STORYBOARD_EP3_DIR, f"Canh_{sc_idx:02d}_CamB_CanCanh_OTS.png"), "PNG")

    p.log("✅ Saved all 40 Episode 3 Keyframes (20 Cam A + 20 Cam B Axial Punch-In)!")

    w_s, h_s = 270, 480
    pairs = [(i, os.path.join(STORYBOARD_EP3_DIR, f"Canh_{i:02d}_CamA_KhongGian.png"), os.path.join(STORYBOARD_EP3_DIR, f"Canh_{i:02d}_CamB_CanCanh_OTS.png")) for i in range(1, 21)]
    for part_no, chunk in [(1, pairs[:10]), (2, pairs[10:])]:
        sheet = Image.new("RGB", (4 * w_s, 5 * (h_s + 36)), (18, 18, 22))
        draw = ImageDraw.Draw(sheet)
        for idx, (sc_idx, pa, pb) in enumerate(chunk):
            r, pair_col = divmod(idx, 2)
            x_a = (pair_col * 2) * w_s
            x_b = (pair_col * 2 + 1) * w_s
            y_top = r * (h_s + 36)
            ima = Image.open(pa).convert("RGB").resize((w_s - 6, h_s), Image.Resampling.LANCZOS)
            imb = Image.open(pb).convert("RGB").resize((w_s - 6, h_s), Image.Resampling.LANCZOS)
            sheet.paste(ima, (x_a + 3, y_top + 32))
            sheet.paste(imb, (x_b + 3, y_top + 32))
            lbl_a = "45mm CANH TOAN NGANG NGUC" if sc_idx in (1, 7, 12, 19) else "60mm Trung Canh Khoa Mat"
            draw.text((x_a + 8, y_top + 8), f"T3 CANH {sc_idx:02d} - {lbl_a}", fill=(100, 255, 160) if sc_idx in (1, 7, 12, 19) else (100, 230, 255))
            draw.text((x_b + 8, y_top + 8), f"T3 CANH {sc_idx:02d} - CAM B (85mm Day Can)", fill=(255, 220, 100))
        for dst_dir in [STORYBOARD_EP3_DIR, p.ARTIFACT_DIR]:
            sheet.save(os.path.join(dst_dir, f"Bang_Storyboard_Tap03_RPNG_Phan{part_no}.jpg"), quality=88)

    p.log("=== STEP 2: RENDERING 20 EPISODE 3 SINGLE-TAKE VIDEOS ACROSS 5 WORKERS ===")
    conn = sqlite3.connect(p.DB_PATH, timeout=30)
    cur = conn.cursor()
    cur.execute("DELETE FROM tasks WHERE name LIKE 'T03-LITV4-VID-%'")
    now = time.time()

    for sc_idx, spk_key, lit_line, edit_mode, _, vid_motion in EP3_LITERARY_20_BEATS:
        acc_id, spk_desc, voice_desc = ep2.VOICE_PROFILES_EP2[spk_key]
        kf_src = os.path.join(STORYBOARD_EP3_DIR, f"Canh_{sc_idx:02d}_CamA_KhongGian.png")
        ref_fn = f"rpng_ep3_litv4_s{sc_idx:02d}_kf.png"
        shutil.copy2(kf_src, os.path.join(p.REFS_DIR, ref_fn))

        r_th = cur.execute("SELECT thread_url FROM tasks WHERE name=? ORDER BY id DESC LIMIT 1", (f"T03-LITV4-KF-S{sc_idx:02d}",)).fetchone()
        t_url = r_th[0] if (r_th and r_th[0]) else None

        vid_prompt = (
            "Photorealistic live-action 9:16 vertical High-Key Commercial Short-Drama video (ReelShort / Douyin commercial drama style). "
            "CRITICAL NO-SUBTITLES & NO-TEXT LOCK: NEVER draw, render, or overlay ANY subtitles, captions, text, letters, or words anywhere on screen (100% clean cinema picture, 0% burned-in subtitles). "
            "STATIC LOCKED TRIPOD CAMERA & STRICT EYELINE LOCK: Keep the camera 100% stationary at the exact chest/eye-level framing of the opening image (NEVER zoom out, NEVER tilt down, NEVER add extra people at the edges). "
            "The speaker MUST keep their eyes locked directly onto the person they are speaking to across the frame (0% looking into the camera lens, 0% staring into empty air). "
            f"Subtle natural acting movement: {vid_motion} "
            f"MANDATORY AUDIBLE VIETNAMESE SPEECH & IMMEDIATE LIP-SYNC ONSET AT 0.08s: Starting immediately at 0.08s at a natural Vietnamese drama speaking pace (1.0x natural tempo), ONLY {spk_desc} MUST visibly open their mouth and speak out loud with exact 1-to-1 Vietnamese lip-sync in a {voice_desc}: \"{lit_line}\" "
            "Immediately after the final syllable, the speaker closes their mouth cleanly. "
            "STRICT SILENT-LISTENER MOUTH LOCK: Every other person visible in the frame MUST keep their lips 100% FIRMLY SEALED SHUT and motionless from 0.0s to the end of the clip. "
            "Clear loud spoken dialogue voice and quiet room tone only; no background music."
        )
        refs_json = json.dumps([{"file": ref_fn, "name": f"Khung mở Tập 3 Cảnh {sc_idx:02d} (0.0s Exact First Frame)"}], ensure_ascii=False)
        t_name = f"T03-LITV4-VID-S{sc_idx:02d}"
        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, thread_url, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'video', ?, '9:16', 1, ?, 'queued', 0, 'Đang quay Video Tập 3 chuẩn Góc máy & Ánh mắt...', ?, ?, 0, ?, ?)
        """, (200 + sc_idx, t_name, vid_prompt, refs_json, acc_id, t_url, now, now))

    conn.commit()
    conn.close()

    vid_rows = p.wait_for_db_tasks("T03-LITV4-VID-S%")
    for tid, name, status, outputs_json in vid_rows:
        outs = json.loads(outputs_json or "[]")
        if outs and os.path.exists(outs[0].get("path", "")):
            sc_idx = int(name.split("-S")[1])
            shutil.copy2(outs[0]["path"], os.path.join(LIT_CLIPS_EP3_DIR, f"Canh_{sc_idx:02d}_LitV4_Raw.mp4"))

    p.log("✅ Saved all 20 Episode 3 Raw Single-Take Videos!")
    assemble_ep3_master()

def assemble_ep3_master():
    p.log("=== STEP 3: ASSEMBLING EPISODE 3 MASTER WITH HOOK PROP-FALL SFX, 0.65S FADEBLACK + WHOOSH-BOOM HOOK TRANSITION & +1.75S FINALE HOLD ===")
    thud_wav = os.path.join(LIT_CLIPS_EP3_DIR, "sfx_basket_thud.wav")
    p.generate_basket_thud_sfx(thud_wav)
    whoosh_wav = os.path.join(LIT_CLIPS_EP3_DIR, "sfx_hook_whoosh_boom.wav")
    hook_mod.generate_hook_transition_sfx(whoosh_wav)

    scene_clips = []
    scene_durations = []

    for sc_idx, spk_key, lit_line, edit_mode, (lp, tp, rp, bp), _ in EP3_LITERARY_20_BEATS:
        src_clip = os.path.join(LIT_CLIPS_EP3_DIR, f"Canh_{sc_idx:02d}_LitV4_Raw.mp4")
        is_final = (sc_idx == 20)
        mx, t_s, t_c, t_e = f.find_clean_speech_bounds(src_clip, is_final_scene=is_final)

        if sc_idx == 1:
            t_s = max(0.0, min(0.20, t_s))
            t_e = min(9.90, t_e + 0.35)

        scene_dur = round(t_e - t_s, 3)
        scene_out = os.path.join(LIT_CLIPS_EP3_DIR, f"Canh_{sc_idx:02d}_LitV4_Merged.mp4")

        if edit_mode in ("single_cama", "single_camb"):
            v_tail = f",fade=t=out:st={max(1.0, scene_dur-0.75):.3f}:d=0.75" if is_final else ""
            a_tail = f",afade=t=out:st={max(1.0, scene_dur-0.55):.3f}:d=0.55" if is_final else f",afade=t=out:st={max(0.1, scene_dur-0.08):.3f}:d=0.08"
            fc = (
                f"[0:v]trim=start={t_s:.3f}:duration={scene_dur:.3f},setpts=PTS-STARTPTS,"
                f"scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30{v_tail},format=yuv420p[vout];"
                f"[0:a]atrim=start={t_s:.3f}:duration={scene_dur:.3f},asetpts=PTS-STARTPTS,aresample=24000,"
                f"afade=t=in:st=0:d=0.05{a_tail}[aout]"
            )
            inputs = ["-i", src_clip]
            mode_desc = f"100% Single-Take ({'45mm Chest-Level Master' if sc_idx in (7,12,19) else '60mm Eye-Lock'})"
        else:
            xf_in = 0.14
            dur_1 = round((t_c - t_s) + xf_in * 0.5, 3)
            start_2 = round(t_c - xf_in * 0.5, 3)
            dur_2 = round(t_e - start_2, 3)
            xf_offset = round(max(0.4, dur_1 - xf_in), 3)

            cw = int(round((rp - lp) * 720)) // 2 * 2
            ch = int(round(cw * 1280 / 720.0)) // 2 * 2
            if ch > 1280:
                ch = 1280
                cw = int(round(ch * 720 / 1280.0)) // 2 * 2
            cx = min(720 - cw, max(0, int(round(lp * 720))))
            cy = min(1280 - ch, max(0, int(round(tp * 1280))))

            if sc_idx == 1:
                fc = (
                    f"[0:v]scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,split=2[vsrc1][vsrc2];"
                    f"[vsrc1]trim=start={t_s:.3f}:duration={dur_1:.3f},setpts=PTS-STARTPTS,format=yuv420p[v1];"
                    f"[vsrc2]trim=start={start_2:.3f}:duration={dur_2:.3f},setpts=PTS-STARTPTS,"
                    f"crop={cw}:{ch}:{cx}:{cy},scale=720:1280:flags=lanczos,setsar=1,fps=30,format=yuv420p[v2];"
                    f"[v1][v2]xfade=transition=fade:duration={xf_in}:offset={xf_offset},format=yuv420p[vout];"
                    f"[0:a]atrim=start={t_s:.3f}:duration={scene_dur:.3f},asetpts=PTS-STARTPTS,aresample=24000,"
                    f"afade=t=in:st=0:d=0.05,afade=t=out:st={max(0.1, scene_dur-0.10):.3f}:d=0.10[voice];"
                    f"[1:a]aresample=24000,volume=1.18[thud];"
                    f"[voice][thud]amix=inputs=2:duration=first:dropout_transition=0:weights='1.0 0.85'[aout]"
                )
                inputs = ["-i", src_clip, "-i", thud_wav]
                mode_desc = f"45mm Chest-Level Hook Fall ('Bịch!') -> 85mm Punch-In at comma {t_c:.2f}s"
            else:
                fc = (
                    f"[0:v]scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,split=2[vsrc1][vsrc2];"
                    f"[vsrc1]trim=start={t_s:.3f}:duration={dur_1:.3f},setpts=PTS-STARTPTS,format=yuv420p[v1];"
                    f"[vsrc2]trim=start={start_2:.3f}:duration={dur_2:.3f},setpts=PTS-STARTPTS,"
                    f"crop={cw}:{ch}:{cx}:{cy},scale=720:1280:flags=lanczos,setsar=1,fps=30,format=yuv420p[v2];"
                    f"[v1][v2]xfade=transition=fade:duration={xf_in}:offset={xf_offset},format=yuv420p[vout];"
                    f"[0:a]atrim=start={t_s:.3f}:duration={scene_dur:.3f},asetpts=PTS-STARTPTS,aresample=24000,"
                    f"afade=t=in:st=0:d=0.05,afade=t=out:st={max(0.1, scene_dur-0.08):.3f}:d=0.08[aout]"
                )
                inputs = ["-i", src_clip]
                mode_desc = f"In-Clip Optical Punch-In (60mm -> 85mm at comma {t_c:.2f}s)"

        subprocess.run([
            FFMPEG, "-y", *inputs, "-filter_complex", fc,
            "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "24000", "-ac", "1",
            scene_out
        ], check=True, capture_output=True)
        shutil.copy2(scene_out, os.path.join(EP3_SHOTS_DIR, f"SHOT_{sc_idx:02d}_voice.mp4"))
        scene_clips.append(scene_out)
        scene_durations.append(scene_dur)
        p.log(f"EP3 Scene {sc_idx:02d} ({scene_dur:.2f}s, rms={mx}) | {mode_desc}")

    p.log("Chaining Episode 3 20 scenes in single-pass FFmpeg xfade + Hook-to-Story Transition...")
    ff_inputs = []
    for c_path in scene_clips:
        ff_inputs.extend(["-i", c_path])
    ff_inputs.extend(["-i", whoosh_wav])

    v_filters = []
    a_filters = []
    curr_v = "[0:v]"
    curr_a = "[0:a]"
    curr_dur = scene_durations[0]
    hook_whoosh_ms = 0
    srt_entries = [(1, p.format_srt_time(0.0), p.format_srt_time(max(0.5, curr_dur - 0.55)), f"{EP3_LITERARY_20_BEATS[0][1]}: {EP3_LITERARY_20_BEATS[0][2]}")]

    for idx in range(1, len(scene_clips)):
        sc_no = idx + 1
        next_dur = scene_durations[idx]
        if sc_no == 2:
            trans_type = "fadeblack"
            xf_d = 0.65
        else:
            trans_type = "fade"
            xf_d = 0.18

        offset = round(max(0.5, curr_dur - xf_d), 3)
        if sc_no == 2:
            hook_whoosh_ms = int(round(max(0.0, offset - 0.08) * 1000))

        v_out = "[vchain]" if idx == len(scene_clips) - 1 else f"[vx{idx}]"
        a_out = "[achain]" if idx == len(scene_clips) - 1 else f"[ax{idx}]"

        v_filters.append(f"{curr_v}[{idx}:v]xfade=transition={trans_type}:duration={xf_d}:offset={offset}{v_out}")
        a_filters.append(f"{curr_a}[{idx}:a]acrossfade=d={xf_d}:c1=tri:c2=tri{a_out}")

        curr_v = v_out
        curr_a = a_out

        sub_start = round(offset + (0.38 if sc_no == 2 else 0.12), 3)
        sub_end = round(offset + next_dur - (1.20 if sc_no == 20 else 0.20), 3)
        srt_entries.append((sc_no, p.format_srt_time(sub_start), p.format_srt_time(sub_end), f"{EP3_LITERARY_20_BEATS[idx][1]}: {EP3_LITERARY_20_BEATS[idx][2]}"))
        curr_dur = round(curr_dur + next_dur - xf_d, 3)

    full_fc = (
        ";".join(v_filters) + ";" +
        ";".join(a_filters) + ";" +
        f"[vchain]format=yuv420p[vout];"
        f"[20:a]aresample=24000,volume=0.92,adelay={hook_whoosh_ms}|{hook_whoosh_ms}[wsfx];"
        f"[achain][wsfx]amix=inputs=2:duration=first:dropout_transition=0:weights='1.0 0.85'[aout]"
    )

    voice_master_mp4 = os.path.join(LIT_CLIPS_EP3_DIR, "Tap_03_Ensemble_V4_VoiceOnly.mp4")
    subprocess.run([
        FFMPEG, "-y", *ff_inputs,
        "-filter_complex", full_fc,
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "24000", "-ac", "1",
        voice_master_mp4
    ], check=True, capture_output=True)

    srt_path = os.path.join(p.FINAL_OUT_DIR, "Tap_03_Dung_Khinh_Cha_Me_Chong.srt")
    with open(srt_path, "w", encoding="utf-8") as f_srt:
        for idx, st, et, txt in srt_entries:
            f_srt.write(f"{idx}\n{st} --> {et}\n{txt}\n\n")
    shutil.copy2(srt_path, os.path.join(EP3_DIR, "subtitles.srt"))

    final_master_mp4 = os.path.join(p.FINAL_OUT_DIR, "Tap_03_Dung_Khinh_Cha_Me_Chong_Full_HD.mp4")
    cmd_bgm = [
        FFMPEG, "-y", "-i", voice_master_mp4, "-stream_loop", "-1", "-i", p.BGM_PATH,
        "-filter_complex",
        f"[0:a]asplit=2[voice][sc];"
        f"[1:a]volume=0.26,afade=t=in:st=0:d=1.5,afade=t=out:st={max(1.0, curr_dur-1.0):.3f}:d=1.0[bgm_raw];"
        f"[bgm_raw][sc]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=350[bgm_ducked];"
        f"[voice][bgm_ducked]amix=inputs=2:duration=first:dropout_transition=2:weights='1.0 0.85'[aout]",
        "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
        final_master_mp4
    ]
    res = subprocess.run(cmd_bgm, capture_output=True, text=True)
    if res.returncode != 0:
        subprocess.run([
            FFMPEG, "-y", "-i", voice_master_mp4, "-stream_loop", "-1", "-i", p.BGM_PATH,
            "-filter_complex", f"[1:a]volume=0.16,afade=t=out:st={max(1.0, curr_dur-1.0):.3f}:d=1.0[bgm];[0:a][bgm]amix=inputs=2:duration=first[aout]",
            "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
            final_master_mp4
        ], check=True)

    shutil.copy2(final_master_mp4, os.path.join(EP3_DIR, "video.mp4"))
    p.log(f"🎉 EPISODE 3 FULL HD MASTER COMPLETED: {final_master_mp4} ({os.path.getsize(final_master_mp4)} bytes, duration={curr_dur:.2f}s)")

    pw, ph = 200, 355
    grid = Image.new("RGB", (5 * pw, 4 * (ph + 28)), (18, 18, 24))
    draw = ImageDraw.Draw(grid)
    for idx in range(20):
        sc_no = idx + 1
        r, c = divmod(idx, 5)
        v_path = os.path.join(LIT_CLIPS_EP3_DIR, f"Canh_{sc_no:02d}_LitV4_Merged.mp4")
        jpg_tmp = os.path.join(LIT_CLIPS_EP3_DIR, f"tmp_ep3_mid_{sc_no:02d}.jpg")
        subprocess.run([FFMPEG, "-y", "-ss", "1.8", "-i", v_path, "-frames:v", "1", "-q:v", "3", jpg_tmp], capture_output=True)
        if os.path.exists(jpg_tmp):
            im = Image.open(jpg_tmp).convert("RGB").resize((pw - 4, ph), Image.Resampling.LANCZOS)
            grid.paste(im, (c * pw + 2, r * (ph + 28) + 26))
            draw.text((c * pw + 6, r * (ph + 28) + 5), f"T3 CANH {sc_no:02d}", fill=(100, 255, 160) if sc_no in (1, 7, 12, 19) else (255, 220, 100))
    audit_path = os.path.join(p.ARTIFACT_DIR, "audit_ep3_20_merged_midframes.jpg")
    grid.save(audit_path, quality=82)
    p.log(f"✅ Saved Episode 3 20-Scene Mid-Frame Audit Grid: {audit_path}")

if __name__ == "__main__":
    run_ep3_pipeline()
