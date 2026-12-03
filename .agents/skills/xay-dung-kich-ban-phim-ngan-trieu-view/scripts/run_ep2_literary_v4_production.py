import os
import sys
import json
import time
import shutil
import struct
import math
import sqlite3
import subprocess
from PIL import Image, ImageEnhance, ImageDraw, ImageFilter

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"C:\Users\ADMIN\.gemini\antigravity\brain\41be8f08-1ea8-4b2a-89d2-146877eef0f5\scratch")
import run_ep1_literary_v4_production as p
import fix_master_ensemble_and_ending_ep1 as f
import fix_hook_fall_and_transition_ep1 as hook_mod

FFMPEG = r"C:\ffmpeg\bin\ffmpeg.exe"

STORYBOARD_EP2_DIR = os.path.join(p.FINAL_OUT_DIR, "Storyboard_Tap_02_40_Keyframes")
LIT_CLIPS_EP2_DIR  = os.path.join(p.FINAL_OUT_DIR, "Video_Clips_Tap_02_Literary_V4")
EP2_DIR = r"C:\Users\ADMIN\AppData\Local\XuongPhim\output\family_drama_batches\batch_20261124_124536_827071\series_001_BATCH_20261124_124536_827071\ep_002"
EP2_KF_DIR = os.path.join(EP2_DIR, "keyframes")
EP2_SHOTS_DIR = os.path.join(EP2_DIR, "shots")

os.makedirs(STORYBOARD_EP2_DIR, exist_ok=True)
os.makedirs(LIT_CLIPS_EP2_DIR, exist_ok=True)
os.makedirs(EP2_KF_DIR, exist_ok=True)
os.makedirs(EP2_SHOTS_DIR, exist_ok=True)

VOICE_PROFILES_EP2 = dict(p.VOICE_PROFILES)
VOICE_PROFILES_EP2["Chủ tịch Vượng"] = (
    2,
    "the 55-year-old dignified corporate chairman (Ông Trần Quốc Vượng) in his charcoal-black tailored three-piece suit and dark silk tie",
    "locked consistent authoritative mature Vietnamese male baritone voice, 116Hz, commanding executive gravitas, native Northern Vietnamese Hanoi accent (Giọng nam trung niên Chủ tịch Tập đoàn trầm ấm uy quyền, đĩnh đạc chuẩn mực, phát âm tiếng Việt giọng Miền Bắc Hà Nội chuẩn 100%, rõ từng chữ, TUYỆT ĐỐI KHÔNG nói giọng miền Nam)"
)
VOICE_PROFILES_EP2["Quản lý sảnh VIP"] = (
    11,
    "the 30-year-old professional Vietnamese male VIP reception manager in his crisp black reception suit vest and white dress shirt",
    "locked consistent polite clear young Vietnamese male tenor voice, 138Hz, crisp professional hotel/corporate reception diction, native Northern Vietnamese Hanoi accent (Giọng nam quản lý lễ tân VIP lịch sự, rõ ràng đanh gọn, phát âm tiếng Việt giọng Miền Bắc Hà Nội chuẩn 100%, rõ từng chữ, TUYỆT ĐỐI KHÔNG nói giọng miền Nam)"
)

def build_ep2_references():
    """Builds Waist-Up, Three-Quarter (Mid-Thigh-Up), Eyeline-Locked Duo, and Chest-Level (0° tilt) Background References for Episode 2 & 3."""
    p.log("Building Episode 2 & 3 Actor, Mutual-Eyeline Duo, 3-vs-3 Three-Quarter Faction, and 0° Chest-Level Background References...")

    extra_chars = {
        "vuong":  ("BATCH_20_A599_CHAR_11_ONG_TRAN_QUOC_VUON_muse_fullbody_v2.png", 1.14),
        "quanly": ("BATCH_20_A599_CHAR_12_QUAN_LY_SANH_VIP_muse_fullbody_v2.png",   1.14),
    }
    for k, (fn, br) in extra_chars.items():
        src = os.path.join(p.REFS_DIR, fn)
        im = Image.open(src).convert("RGB")
        w, h = im.size
        wu = im.crop((int(w * 0.14), int(h * 0.01), int(w * 0.86), int(h * 0.54))).resize((540, 960), Image.Resampling.LANCZOS)
        wu = ImageEnhance.Brightness(wu).enhance(br)
        wu.save(os.path.join(p.REFS_DIR, f"rpng_actor_{k}.png"), "PNG")

    FB_ALL = {
        "tuyen":  ("actor_wardrobe_clean_2e66e04dab230b23dbd7.png", 1.14, 34),
        "lan":    ("actor_wardrobe_clean_2227faa8f8bf1fd44725.png", 1.15, 18),
        "huy":    ("actor_wardrobe_clean_d1c101ee51c76cde5b0d.png", 1.15,  0),
        "khang":  ("actor_wardrobe_clean_07ae48a1d3bee90ea4de.png", 1.15,  6),
        "hoa":    ("actor_wardrobe_clean_ong_hoa_que.png",          1.12, 18),
        "mai":    ("actor_wardrobe_clean_ba_mai_que.png",           1.10, 46),
        "vuong":  ("BATCH_20_A599_CHAR_11_ONG_TRAN_QUOC_VUON_muse_fullbody_v2.png", 1.14, 12),
        "quanly": ("BATCH_20_A599_CHAR_12_QUAN_LY_SANH_VIP_muse_fullbody_v2.png",   1.14, 16),
    }
    actors_3q = {}
    for k, (fn, br, y_off) in FB_ALL.items():
        im = Image.open(os.path.join(p.REFS_DIR, fn)).convert("RGB")
        w, h = im.size
        c = im.crop((int(w * 0.14), int(h * 0.01), int(w * 0.86), int(h * 0.70))).resize((360, 910), Image.Resampling.LANCZOS)
        c = ImageEnhance.Brightness(c).enhance(br)
        actors_3q[k] = (c, y_off)

    trio_vuong_hoa_khang = Image.new("RGB", (1080, 960), (242, 236, 226))
    for idx, k in enumerate(["vuong", "hoa", "khang"]):
        im_c, y_off = actors_3q[k]
        trio_vuong_hoa_khang.paste(im_c, (idx * 360, y_off))
    trio_vuong_hoa_khang.save(os.path.join(p.REFS_DIR, "rpng_3q_vuong_hoa_khang.png"), "PNG")

    im_ql_3q, y_ql = actors_3q["quanly"]
    ql_plate = Image.new("RGB", (540, 960), (242, 236, 226))
    ql_plate.paste(im_ql_3q.resize((540, 910), Image.Resampling.LANCZOS), (0, y_ql))
    ql_plate.save(os.path.join(p.REFS_DIR, "rpng_3q_quanly.png"), "PNG")

    wu_imgs = {}
    for k in ["tuyen", "lan", "huy", "khang", "hoa", "mai", "vuong", "quanly"]:
        wu_imgs[k] = Image.open(os.path.join(p.REFS_DIR, f"rpng_actor_{k}.png")).convert("RGB").resize((540, 960), Image.Resampling.LANCZOS)

    duos_to_build = [
        ("rpng_duo_quanly_huy_eyelock.png", "quanly", "huy"),
        ("rpng_duo_tuyen_quanly.png", "tuyen", "quanly"),
        ("rpng_duo_tuyen_lan_eyelock.png", "tuyen", "lan"),
        ("rpng_duo_huy_lan_eyelock.png", "huy", "lan"),
        ("rpng_duo_vuong_hoa_eyelock.png", "vuong", "hoa"),
        ("rpng_duo_khang_vuong_eyelock.png", "khang", "vuong"),
        ("rpng_duo_tuyen_hoa_eyelock.png", "tuyen", "hoa"),
        ("rpng_duo_khang_lan_eyelock.png", "khang", "lan"),
        ("rpng_duo_lan_khang_eyelock.png", "lan", "khang"),
        ("rpng_duo_tuyen_vuong_eyelock.png", "tuyen", "vuong"),
        ("rpng_duo_hoa_tuyen_eyelock.png", "hoa", "tuyen"),
        ("rpng_duo_vuong_lan_eyelock.png", "vuong", "lan"),
        ("rpng_duo_vuong_huy_eyelock.png", "vuong", "huy"),
        ("rpng_duo_hoa_lan_eyelock.png", "hoa", "lan"),
        ("rpng_duo_khang_huy_eyelock.png", "khang", "huy"),
        ("rpng_duo_mai_tuyen_eyelock.png", "mai", "tuyen"),
        ("rpng_duo_tuyen_huy_eyelock.png", "tuyen", "huy"),
    ]
    for out_fn, k_left, k_right in duos_to_build:
        canvas = Image.new("RGB", (1080, 960), (242, 236, 226))
        canvas.paste(wu_imgs[k_left], (0, 0))
        canvas.paste(wu_imgs[k_right].transpose(Image.Transpose.FLIP_LEFT_RIGHT), (540, 0))
        canvas.save(os.path.join(p.REFS_DIR, out_fn), "PNG")

    loc_sources = {
        "rpng_loc_ep2_vip_chestlevel.png":    ("BATCH_20_A599_LOC_05_QUAY_LE_TAN_SANH_VIP_K_muse_loc_v3.png", True),
        "rpng_loc_ep2_office_chestlevel.png": ("BATCH_20_A599_LOC_07_PHONG_LAM_VIEC_CHU_TIC_muse_loc_v3.png", True),
        "rpng_loc_ep2_lobby_chestlevel.png":  ("BATCH_20_A599_LOC_09_SANH_CHINH_TAP_DOAN_TH_muse_loc_v3.png", False),
        "rpng_loc_ep3_board_chestlevel.png":  ("BATCH_20_A599_LOC_08_PHONG_HOP_HOI_DONG_TAP_muse_loc_v3.png", True),
    }
    for out_fn, (src_fn, add_lower_counter) in loc_sources.items():
        im = Image.open(os.path.join(p.REFS_DIR, src_fn)).convert("RGB")
        w, h = im.size
        wall = im.crop((int(w * 0.12), int(h * 0.08), int(w * 0.88), int(h * 0.54))).resize((540, 960), Image.Resampling.LANCZOS)
        wall = ImageEnhance.Brightness(wall).enhance(1.18)
        wall = wall.filter(ImageFilter.GaussianBlur(radius=4.5))
        if add_lower_counter:
            draw = ImageDraw.Draw(wall)
            draw.rectangle([0, 795, 540, 805], fill=(215, 206, 194))
            draw.rectangle([0, 805, 540, 960], fill=(242, 238, 232))
        wall.save(os.path.join(p.REFS_DIR, out_fn), "PNG")

    p.log("✅ Built all Episode 2 & 3 Actor, Mutual-Eyeline Duo, 3-vs-3 Three-Quarter, and 0° Chest-Level Background References!")

# Exact 20 Approved Interlocking Literary Beats of Episode 2:
EP2_LITERARY_20_BEATS = [
    (1,  "Gia Huy",
         "Chiếc thẻ doanh nghiệp hạn mức một tỷ này vừa quẹt hôm qua, sao hôm nay máy báo từ chối năm trăm triệu tiền cọc sảnh?",
         "inclip_punchin", (0.0, 0.03, 0.72, 0.76),
         "Immediately at 0.2s, Đặng Gia Huy on the left violently swings his right hand across the white marble VIP reception counter, knocking the black POS card terminal and red declined slip completely off the front edge of the marble counter so they plummet straight down to the floor below (leaving the counter bare) while glaring directly across at Quản lý sảnh VIP and speaking angrily; Bà Tuyền, Ngọc Lan, and Quản lý sảnh VIP keep their lips 100% sealed shut."),
    (2,  "Quản lý sảnh VIP",
         "Hệ thống từ chối năm trăm triệu tiền cọc sảnh, vì chủ sổ tiết kiệm bảo lãnh chính đã rút lệnh bảo chứng từ đêm qua!",
         "single_cama",    (0.0, 0.03, 0.72, 0.76),
         "Quản lý sảnh VIP on the left turns his head and shoulders 45 degrees toward Gia Huy on the right, locking a direct calm professional eye-to-eye gaze into Gia Huy's eyes while speaking clearly; Gia Huy on the right keeps his lips 100% sealed shut."),
    (3,  "Ngọc Lan",
         "Chủ sổ tiết kiệm bảo lãnh hạn mức một tỷ đó chính là anh Minh Khang, chẳng lẽ đêm qua anh ấy đã khóa thẻ thật rồi?",
         "inclip_punchin", (0.24, 0.03, 0.98, 0.76),
         "Ngọc Lan on the right holds the black corporate card and smartphone at chest height, turning her head and shoulders 45 degrees toward Bà Tuyền on the left and locking a direct alarmed eye-to-eye gaze into Bà Tuyền's eyes while speaking; Bà Tuyền on the left keeps her lips 100% sealed shut."),
    (4,  "Bà Tuyền",
         "Nó dám khóa thẻ bảo lãnh để dằn mặt nhà mình, thì con lấy ngay tiền mặt quỹ công ty ra đập vào mặt họ đi!",
         "single_cama",    (0.0, 0.03, 0.72, 0.76),
         "Bà Tuyền on the left turns 45 degrees toward Ngọc Lan on the right, locking a fierce commanding eye-to-eye glare into Ngọc Lan's eyes while speaking; Ngọc Lan on the right keeps her lips 100% sealed shut."),
    (5,  "Ngọc Lan",
         "Tiền mặt quỹ công ty tuần trước mẹ bắt con dồn hết mua xe sang cho Gia Huy rồi, giờ trong tài khoản chỉ còn ba mươi nghìn!",
         "inclip_punchin", (0.24, 0.03, 0.98, 0.76),
         "Ngọc Lan on the right turns her head and shoulders 45 degrees toward Bà Tuyền on the left, locking a direct distressed eye-to-eye gaze into Bà Tuyền's eyes while showing her phone screen at chest height and speaking; Bà Tuyền on the left keeps her lips 100% sealed shut."),
    (6,  "Gia Huy",
         "Tài khoản còn ba mươi nghìn chưa phải họa lớn nhất đâu, Lâm trường Hòa Phát vừa nhắn tin hủy toàn bộ lô gỗ lim xanh của mình rồi!",
         "inclip_punchin", (0.0, 0.03, 0.74, 0.76),
         "Gia Huy on the left lowers his smartphone in panic and turns 45 degrees toward Ngọc Lan on the right, locking a direct panicked eye-to-eye gaze into Ngọc Lan's eyes while speaking urgently; Ngọc Lan on the right keeps her lips 100% sealed shut."),
    (7,  "Ngọc Lan",
         "Họ hủy lô gỗ lim xanh đúng theo lời bố chồng nói tối qua, không có gỗ mẫu thì lát nữa trình hội đồng năm mươi tỷ kiểu gì?",
         "single_cama",    (0.20, 0.03, 0.94, 0.76),
         "In this 45mm Chest-Level Master shot around the lower project preparation counter, ONLY Ngọc Lan in the center-left looks directly across at Gia Huy and Bà Tuyền while speaking in deep anxiety; Gia Huy, Bà Tuyền, and Quản lý sảnh VIP keep their lips 100% sealed shut."),
    (8,  "Gia Huy",
         "Không có gỗ lim xanh thật thì em đã chuẩn bị sẵn khúc gỗ tạp phủ sơn bóng này, nhìn bề ngoài giống hệt gỗ lim loại một!",
         "inclip_punchin", (0.0, 0.03, 0.74, 0.76),
         "Gia Huy on the left places a glossy varnished fake timber sample block onto the counter at chest/waist height and turns 45 degrees toward Ngọc Lan on the right, locking a direct scheming eye-to-eye gaze into her eyes while speaking; Ngọc Lan on the right keeps her lips 100% sealed shut."),
    (9,  "Bà Tuyền",
         "Khúc gỗ tạp phủ sơn bóng này nhìn mắt thường ai mà biết được, miễn sao lọt qua buổi thẩm định ký xong năm mươi tỷ là xong!",
         "single_cama",    (0.0, 0.03, 0.72, 0.76),
         "Bà Tuyền on the left touches the glossy timber sample block on the counter and turns 45 degrees toward Ngọc Lan on the right, locking a direct greedy eye-to-eye gaze into Ngọc Lan's eyes while speaking; Ngọc Lan on the right keeps her lips 100% sealed shut."),
    (10, "Ngọc Lan",
         "Nhưng người chấm thẩm định là Chủ tịch Vượng của Hoàng Gia, nhỡ ông ấy kiểm tra lõi gỗ bên trong thì cả nhà mình ngồi tù đấy!",
         "single_cama",    (0.24, 0.03, 0.98, 0.76),
         "Ngọc Lan on the right holds the glossy timber block at chest height and turns 45 degrees toward Gia Huy on the left, locking a direct fearful eye-to-eye gaze into Gia Huy's eyes while speaking; Gia Huy on the left keeps his lips 100% sealed shut."),
    (11, "Gia Huy",
         "Chủ tịch Vượng chỉ nhìn bộ bản vẽ quy hoạch hoàn hảo em vừa đứng tên thôi, ai rảnh mà đi cưa khúc gỗ mẫu trên bàn!",
         "inclip_punchin", (0.0, 0.03, 0.74, 0.76),
         "Gia Huy on the left taps his hand smugly onto the rolled white architectural blueprint tube at chest height and turns 45 degrees toward Ngọc Lan on the right, locking a direct arrogant eye-to-eye gaze into her eyes while speaking; Ngọc Lan on the right keeps her lips 100% sealed shut."),
    (12, "Bà Tuyền",
         "Bộ bản vẽ chưa kịp nộp mà ông bà nhà quê đã mò tới tận sảnh Tập đoàn Hoàng Gia, định bám đuôi mẹ con tôi ăn vạ đấy à?",
         "single_cama",    (0.0, 0.03, 0.74, 0.76),
         "In this 45mm Chest-Level 6-Character Master shot of the grand corporate lobby, ONLY Bà Tuyền on the left glares directly across into the eyes of Ông Hòa, Bà Mai, and Minh Khang on the right while pointing her finger accusingly and speaking scornfully; Gia Huy, Ngọc Lan, Minh Khang, Ông Hòa, and Bà Mai keep their lips 100% sealed shut."),
    (13, "Ông Hòa",
         "Chúng tôi không rảnh đi bám đuôi ăn vạ người nhà họ Đặng, hôm nay tôi đến sảnh tập đoàn này là theo lời mời của Chủ tịch Hoàng Gia!",
         "inclip_punchin", (0.0, 0.03, 0.74, 0.76),
         "Ông Hòa on the left stands upright in his simple worn grey short-sleeve cotton shirt and turns 45 degrees toward Bà Tuyền on the right, locking a direct calm dignified eye-to-eye gaze into Bà Tuyền's eyes while speaking; Bà Tuyền on the right keeps her lips 100% sealed shut."),
    (14, "Ngọc Lan",
         "Chủ tịch Hoàng Gia nào thèm mời bố mẹ quê của anh, anh Khang mở lại thẻ bảo lãnh một tỷ rồi đưa ông bà về ngay cho tôi!",
         "inclip_punchin", (0.0, 0.03, 0.74, 0.76),
         "Ngọc Lan on the left turns her head and shoulders 45 degrees toward Minh Khang on the right, locking a direct haughty eye-to-eye glare straight into Minh Khang's eyes while gesturing commandingly and speaking; Minh Khang on the right keeps his lips 100% sealed shut."),
    (15, "Minh Khang",
         "Khoản bảo lãnh một tỷ tôi đã rút vĩnh viễn cùng bản vẽ gốc, người sắp bị đuổi khỏi tòa nhà này hôm nay chính là mẹ con cô!",
         "single_cama",    (0.0, 0.03, 0.74, 0.76),
         "Minh Khang on the left turns 45 degrees toward Ngọc Lan on the right, locking a direct piercing eye-to-eye gaze straight into Ngọc Lan's eyes while speaking with cold authority; Ngọc Lan on the right keeps her lips 100% sealed shut."),
    (16, "Gia Huy",
         "Anh rể ăn bám mà dám dọa đuổi Tổng công trình sư như tôi, Chủ tịch Vượng đang bước ra kìa để xem ai bị bảo vệ tống cổ trước!",
         "inclip_punchin", (0.24, 0.03, 0.98, 0.76),
         "Gia Huy on the right turns 45 degrees toward Minh Khang on the left, locking a direct mocking eye-to-eye glare into Minh Khang's eyes while pointing toward the lobby entrance and speaking; Minh Khang on the left keeps his lips 100% sealed shut."),
    (17, "Bà Tuyền",
         "Kính chào Chủ tịch Vượng, tôi là mẹ ruột giám đốc Ngọc Lan và Tổng công trình sư Gia Huy đến ký dự án năm mươi tỷ!",
         "single_cama",    (0.0, 0.03, 0.74, 0.76),
         "Bà Tuyền on the left turns 45 degrees toward Chủ tịch Vượng on the right with an eager flattering smile, bowing slightly and speaking; Chủ tịch Vượng on the right looks at her sternly with his lips 100% sealed shut."),
    (18, "Chủ tịch Vượng",
         "Chuyện dự án năm mươi tỷ để sau, tôi phải ra tận sảnh đón Chủ tịch Vũ Văn Hòa của Lâm trường Hòa Phát vào ghế chủ tọa trước!",
         "single_cama",    (0.0, 0.03, 0.74, 0.76),
         "Chủ tịch Vượng on the left turns 45 degrees toward Ông Hòa on the right, bowing his head respectfully and clasping Ông Hòa's hand while speaking in a booming authoritative voice; Ông Hòa on the right nods calmly with his lips 100% sealed shut."),
    (19, "Ngọc Lan",
         "Sao ngài lại gọi bố chồng mặc áo sơ mi cũ ở quê của tôi, là Chủ tịch Lâm trường Hòa Phát nắm độc quyền gỗ lim xanh?",
         "single_cama",    (0.0, 0.03, 0.74, 0.76),
         "In this 45mm Chest-Level Full-Cast Master shot of the grand corporate lobby, ONLY Ngọc Lan on the left stares in stunned disbelief across at Chủ tịch Vượng and Ông Hòa on the right and speaks with a trembling voice; Bà Tuyền, Gia Huy, Chủ tịch Vượng, Ông Hòa, and Minh Khang keep their lips 100% sealed shut."),
    (20, "Ông Hòa",
         "Nếu tôi không mặc chiếc áo sơ mi cũ xách giỏ trà quê ấy, làm sao tôi thấy rõ bộ mặt thật của nhà thông gia trước giờ mở thầu?",
         "single_cama",    (0.0, 0.03, 0.74, 0.76),
         "Ông Hòa on the left stands tall in his simple worn grey short-sleeve cotton shirt with supreme hidden-chairman authority, turning 45 degrees toward Bà Tuyền on the right and locking a razor-sharp eye-to-eye gaze into her stunned face while speaking the final cliffhanger question; Bà Tuyền on the right trembles in shock with her lips 100% sealed shut.")
]

def build_ep2_keyframe_specs():
    H_45MM_VIP = (
        "Photorealistic 9:16 vertical High-Key Commercial Short-Drama 45mm CHEST-LEVEL 3/4 DIAGONAL THREE-QUARTER MASTER SHOT "
        "(camera positioned strictly at 1m40 human chest/eye height with 0-DEGREE HORIZONTAL TILT looking straight across the bright cream-marble VIP reception hall — "
        "ABSOLUTE BAN ON HIGH-ANGLE OR TOP-DOWN CEILING CAMERA). "
        "FRAMING & COUNTER RATIO LOCK: Frame ALL characters from MID-THIGH / KNEE UP (Three-Quarter Master Shot filling 75% of the vertical 9:16 frame height). "
        "The white marble VIP counter edge sits ONLY in the lower 20% foreground of the frame. "
        "STRICT ZERO-TEXT RULE: 0% text, 0% letters, 0% subtitles, 0% logos anywhere. "
    )
    H_45MM_LOBBY = (
        "Photorealistic 9:16 vertical High-Key Commercial Short-Drama 45mm CHEST-LEVEL 3/4 DIAGONAL THREE-QUARTER 6-CHARACTER MASTER SHOT "
        "(camera positioned strictly at 1m40 human chest/eye height with 0-DEGREE HORIZONTAL TILT across the grand bright champagne-marble corporate lobby — "
        "NEVER shoot from a high-angle ceiling view). "
        "FRAMING LOCK: Frame ALL 6 MAIN CHARACTERS from MID-THIGH / KNEE UP standing tall (filling 75% of the vertical frame height) facing each other Left-vs-Right across the grand lobby with 100% mutual eye-to-eye confrontation gaze. "
        "STRICT ZERO-TEXT RULE: 0% text, 0% letters, 0% subtitles, 0% logos anywhere. "
    )
    H_60MM_EYE = (
        "Photorealistic 9:16 vertical High-Key Commercial Short-Drama 60mm f/2.0 EYE-LEVEL (0-degree tilt) WAIST-UP CONFRONTATION TWO-SHOT "
        "(ReelShort / Douyin commercial drama visual style). "
        "FRAMING & SCALE LOCK: Frame both characters strictly from WAIST / HIP BELT UP filling 78% of the vertical frame height at 1:1 human proportions. "
        "CRITICAL MUTUAL EYELINE LOCK (100% EYE-TO-EYE CONTACT): The character on the LEFT turns their head and shoulders 45 degrees toward the right looking directly into the Right character's eyes, AND the character on the RIGHT turns their head and shoulders 45 degrees toward the left looking directly into the Left character's eyes (0% looking forward at the camera, 0% staring into empty air). "
        "Bright high-key studio softbox commercial lighting with f/2.0 creamy bokeh background. All mouths naturally closed at 0.0s. STRICT ZERO-TEXT RULE: 0% text, 0% letters, 0% subtitles anywhere. "
    )
    H_60MM_LOW = (
        "Photorealistic 9:16 vertical High-Key Commercial Short-Drama 60mm f/2.0 SUBTLE LOW-ANGLE (+10 degrees upward power tilt from chest height) WAIST-UP CONFRONTATION TWO-SHOT. "
        "FRAMING & SCALE LOCK: Frame both characters strictly from WAIST / HIP BELT UP filling 78% of the vertical frame height. "
        "CRITICAL MUTUAL EYELINE LOCK (100% EYE-TO-EYE CONTACT): Both characters turn 45 degrees toward each other and lock a direct, piercing eye-to-eye gaze straight into each other's eyes (0% looking at the camera lens). "
        "Bright high-key commercial lighting with f/2.0 creamy bokeh background. All mouths naturally closed at 0.0s. STRICT ZERO-TEXT RULE: 0% text, 0% letters, 0% subtitles anywhere. "
    )

    specs = [
        # Scene 01: 45mm Chest-Level Master at VIP Reception Counter + Pre-Strike 0.0s Prop Position (Black POS Terminal & Red Slip at counter edge, Gia Huy's hand poised to knock them off!)
        (1, 1,
         [("rpng_3q_wife_trio.png", "Reference Image #1 — Phe Nhà Vợ Bên Trái Quầy VIP (Gia Huy, Bà Tuyền, Ngọc Lan - Khung 3/4 Đùi Lên)"),
          ("rpng_3q_quanly.png", "Reference Image #2 — Quản Lý Sảnh VIP Đứng Bên Phải Quầy"),
          ("rpng_loc_ep2_vip_chestlevel.png", "Reference Image #3 — Sảnh Lễ Tân VIP Đá Cẩm Thạch Kem Sáng Ngang Tầm Mắt 0 Độ")],
         H_45MM_VIP +
         f"SCENE 01 PRE-STRIKE HOOK AT 0.0s: Behind the lower foreground white marble VIP reception counter edge stand {f.DESC_WIFE_TRIO} on the LEFT framed from mid-thigh up, facing the 30-year-old male VIP Reception Manager (Reference Image #2, in crisp black suit vest and white shirt) standing on the RIGHT side of the counter. Right on the front corner edge of the white marble counter sit a black wireless POS card terminal, a black credit card, and a red paper slip. Đặng Gia Huy on the left has his right hand raised in mid-swing touching the side of the black POS card terminal, poised at the exact split-second to knock the terminal and slip flying off the counter edge onto the floor! All characters look directly at each other across the counter.",
         (0.0, 0.03, 0.72, 0.76)),

        # Scene 02: Quản lý sảnh VIP (Left) vs Gia Huy (Right) — 60mm Eye-Level Two-Shot + Mutual Eyeline Lock
        (2, 2,
         [("rpng_duo_quanly_huy_eyelock.png", "Reference Image #1 — Quản Lý Sảnh VIP (Trái) & Đặng Gia Huy (Phải)"),
          ("rpng_loc_ep2_vip_chestlevel.png", "Reference Image #2 — Quầy Lễ Tân Sảnh VIP Kem Sáng")],
         H_60MM_EYE +
         "SCENE 02: On the LEFT stands the male VIP Reception Manager (LEFT of Reference Image #1, black reception suit vest and white dress shirt) turned 45 degrees right looking calmly and directly into the eyes of Đặng Gia Huy on the RIGHT (RIGHT of Reference Image #1, navy double-breasted suit over burgundy shirt), who turns 45 degrees left glaring back into his eyes.",
         (0.0, 0.03, 0.72, 0.76)),

        # Scene 03: Bà Tuyền (Left) vs Ngọc Lan (Right) — 60mm Eye-Level Two-Shot + Mutual Eyeline Lock
        (3, 3,
         [("rpng_duo_tuyen_lan_eyelock.png", "Reference Image #1 — Bà Đặng Bích Tuyền (Trái) & Đặng Ngọc Lan (Phải - Quay mặt 45 độ sang trái nhìn thẳng vào mắt mẹ)"),
          ("rpng_loc_ep2_vip_chestlevel.png", "Reference Image #2 — Sảnh Lễ Tân VIP Kem Sáng")],
         H_60MM_EYE +
         "SCENE 03: On the LEFT stands Bà Tuyền (LEFT of Reference Image #1, burgundy lace áo dài) turned 45 degrees right looking straight into her daughter's eyes. On the RIGHT stands Ngọc Lan (RIGHT of Reference Image #1, dark navy silk blouse) holding a black credit card and smartphone at chest height, turning her head and shoulders 45 degrees left to lock a shocked eye-to-eye gaze directly into Bà Tuyền's eyes.",
         (0.24, 0.03, 0.98, 0.76)),

        # Scene 04: Bà Tuyền (Left) vs Ngọc Lan (Right) — 60mm Subtle Low-Angle +10° Two-Shot + Mutual Eyeline Lock
        (4, 10,
         [("rpng_duo_tuyen_lan_eyelock.png", "Reference Image #1 — Bà Đặng Bích Tuyền (Trái) & Đặng Ngọc Lan (Phải)"),
          ("rpng_loc_ep2_vip_chestlevel.png", "Reference Image #2 — Sảnh Lễ Tân VIP Kem Sáng")],
         H_60MM_LOW +
         "SCENE 04: On the LEFT stands Bà Tuyền (LEFT of Reference Image #1, burgundy lace áo dài and pearl necklace) with one hand on her waist, turned 45 degrees right locking a fierce commanding eye-to-eye glare directly into the eyes of Ngọc Lan on the RIGHT (RIGHT of Reference Image #1), who turns 45 degrees left looking directly at her mother.",
         (0.0, 0.03, 0.72, 0.76)),

        # Scene 05: Bà Tuyền (Left) vs Ngọc Lan (Right) — 60mm Eye-Level Two-Shot + Mutual Eyeline Lock
        (5, 11,
         [("rpng_duo_tuyen_lan_eyelock.png", "Reference Image #1 — Bà Đặng Bích Tuyền (Trái) & Đặng Ngọc Lan (Phải)"),
          ("rpng_loc_ep2_vip_chestlevel.png", "Reference Image #2 — Sảnh Lễ Tân VIP Kem Sáng")],
         H_60MM_EYE +
         "SCENE 05: On the LEFT stands Bà Tuyền (LEFT of Reference Image #1) looking directly at her daughter. On the RIGHT stands Ngọc Lan (RIGHT of Reference Image #1, dark navy silk blouse) holding up her smartphone at chest height and turning her head and torso 45 degrees left to lock a distressed eye-to-eye gaze directly into Bà Tuyền's eyes.",
         (0.24, 0.03, 0.98, 0.76)),

        # Scene 06: Gia Huy (Left) vs Ngọc Lan (Right) — 60mm Eye-Level Two-Shot + Mutual Eyeline Lock
        (6, 1,
         [("rpng_duo_huy_lan_eyelock.png", "Reference Image #1 — Đặng Gia Huy (Trái) & Đặng Ngọc Lan (Phải)"),
          ("rpng_loc_ep2_vip_chestlevel.png", "Reference Image #2 — Sảnh Lễ Tân VIP Kem Sáng")],
         H_60MM_EYE +
         "SCENE 06: On the LEFT stands Gia Huy (LEFT of Reference Image #1, navy double-breasted suit) holding his smartphone at chest height and turning 45 degrees right to lock an urgent panicked eye-to-eye gaze directly into the eyes of Ngọc Lan on the RIGHT (RIGHT of Reference Image #1), who turns 45 degrees left looking straight back into his eyes.",
         (0.0, 0.03, 0.74, 0.76)),

        # Scene 07: 45mm Chest-Level Master Shot Opening Act 2 (Gia Huy, Bà Tuyền, Ngọc Lan around the lower exhibition table)
        (7, 2,
         [("rpng_3q_wife_trio.png", "Reference Image #1 — Gia Huy, Bà Tuyền, Ngọc Lan (Khung 3/4 Đùi Lên)"),
          ("rpng_3q_quanly.png", "Reference Image #2 — Quản Lý Sảnh VIP Phía Bên Phải"),
          ("rpng_loc_ep2_vip_chestlevel.png", "Reference Image #3 — Sảnh Trưng Bày Dự Án VIP Ngang Tầm Mắt 0 Độ")],
         H_45MM_VIP +
         f"SCENE 07 ACT 2 CHEST-LEVEL MASTER: Behind the lower foreground exhibition counter (occupying only the bottom 20% of the frame, holding a white rolled architectural blueprint and a blank dark brown leather folder) stand {f.DESC_WIFE_TRIO} framed from mid-thigh up, with Quản lý sảnh VIP (Reference Image #2) standing on the RIGHT. Ngọc Lan rests her hands on the counter looking directly across at Gia Huy and Bà Tuyền in deep anxiety.",
         (0.20, 0.03, 0.94, 0.76)),

        # Scene 08: Gia Huy (Left) vs Ngọc Lan (Right) with glossy fake timber block — 60mm Subtle Low-Angle +10° + Mutual Eyeline Lock
        (8, 3,
         [("rpng_duo_huy_lan_eyelock.png", "Reference Image #1 — Đặng Gia Huy (Trái) & Đặng Ngọc Lan (Phải)"),
          ("rpng_loc_ep2_vip_chestlevel.png", "Reference Image #2 — Sảnh Trưng Bày VIP Kem Sáng")],
         H_60MM_LOW +
         "SCENE 08: At the lower counter edge, Gia Huy on the LEFT (LEFT of Reference Image #1, navy double-breasted suit) places his hand on a glossy varnished rectangular wooden timber sample block and turns 45 degrees right, locking a scheming eye-to-eye gaze directly into the eyes of Ngọc Lan on the RIGHT (RIGHT of Reference Image #1), who turns 45 degrees left looking straight back into his eyes.",
         (0.0, 0.03, 0.74, 0.76)),

        # Scene 09: Bà Tuyền (Left) vs Ngọc Lan (Right) — 60mm Eye-Level Two-Shot + Mutual Eyeline Lock
        (9, 10,
         [("rpng_duo_tuyen_lan_eyelock.png", "Reference Image #1 — Bà Đặng Bích Tuyền (Trái) & Đặng Ngọc Lan (Phải)"),
          ("rpng_loc_ep2_vip_chestlevel.png", "Reference Image #2 — Sảnh Trưng Bày VIP Kem Sáng")],
         H_60MM_EYE +
         "SCENE 09: On the LEFT stands Bà Tuyền (LEFT of Reference Image #1, burgundy lace áo dài) touching the glossy wooden timber sample block on the lower counter and turning 45 degrees right to lock a greedy persuasive eye-to-eye gaze directly into the eyes of Ngọc Lan on the RIGHT (RIGHT of Reference Image #1), who turns 45 degrees left looking directly at her mother.",
         (0.0, 0.03, 0.72, 0.76)),

        # Scene 10: Gia Huy (Left) vs Ngọc Lan (Right) — 60mm Eye-Level Two-Shot + Mutual Eyeline Lock
        (10, 11,
         [("rpng_duo_huy_lan_eyelock.png", "Reference Image #1 — Đặng Gia Huy (Trái) & Đặng Ngọc Lan (Phải)"),
          ("rpng_loc_ep2_vip_chestlevel.png", "Reference Image #2 — Sảnh Trưng Bày VIP Kem Sáng")],
         H_60MM_EYE +
         "SCENE 10: On the LEFT stands Gia Huy (LEFT of Reference Image #1) turned 45 degrees right looking straight into his sister's eyes. On the RIGHT stands Ngọc Lan (RIGHT of Reference Image #1, dark navy silk blouse) holding the glossy wooden timber block at chest height and turning 45 degrees left to lock a fearful hesitant eye-to-eye gaze directly into Gia Huy's eyes.",
         (0.24, 0.03, 0.98, 0.76)),

        # Scene 11: Gia Huy (Left) vs Ngọc Lan (Right) with rolled white blueprint — 60mm Subtle Low-Angle +10° + Mutual Eyeline Lock
        (11, 1,
         [("rpng_duo_huy_lan_eyelock.png", "Reference Image #1 — Đặng Gia Huy (Trái) & Đặng Ngọc Lan (Phải)"),
          ("rpng_loc_ep2_vip_chestlevel.png", "Reference Image #2 — Sảnh Trưng Bày VIP Kem Sáng")],
         H_60MM_LOW +
         "SCENE 11: On the LEFT stands Gia Huy (LEFT of Reference Image #1, navy double-breasted suit) tapping his hand smugly onto a rolled white architectural blueprint tube at chest height and turning 45 degrees right to lock an arrogant confident eye-to-eye gaze directly into the eyes of Ngọc Lan on the RIGHT (RIGHT of Reference Image #1), who turns 45 degrees left looking directly at him.",
         (0.0, 0.03, 0.74, 0.76)),

        # Scene 12: 45mm Chest-Level 6-Character Master Shot in Grand Corporate Lobby (3 Wife Faction on Left vs 3 Husband Faction on Right)
        (12, 2,
         [("rpng_3q_wife_trio.png", "Reference Image #1 — 3 Nhân Vật Phe Nhà Vợ Bên Trái (Gia Huy, Bà Tuyền, Ngọc Lan - Khung 3/4 Đùi Lên)"),
          ("rpng_3q_husband_trio.png", "Reference Image #2 — 3 Nhân Vật Phe Nhà Chồng Bên Phải (Minh Khang, Ông Hòa, Bà Mai - Khung 3/4 Đùi Lên)"),
          ("rpng_loc_ep2_lobby_chestlevel.png", "Reference Image #3 — Đại Sảnh Tập Đoàn Hoàng Gia Ngang Tầm Mắt 0 Độ")],
         H_45MM_LOBBY +
         f"SCENE 12 ACT 3 GRAND LOBBY 6-CHARACTER MASTER: Inside the bright champagne-marble grand corporate lobby at 0-degree chest height, on the LEFT stand {f.DESC_WIFE_TRIO} framed from mid-thigh up, with Bà Tuyền in the lead pointing her finger accusingly across the hall and glaring directly into the eyes of Ông Hòa and Bà Mai. Directly opposite on the RIGHT stand {f.DESC_HUSBAND_TRIO} framed from mid-thigh up looking calmly and directly back into Bà Tuyền's eyes.",
         (0.0, 0.03, 0.74, 0.76)),

        # Scene 13: Ông Hòa (Left) vs Bà Tuyền (Right) — 60mm Subtle Low-Angle +10° + Mutual Eyeline Lock
        (13, 3,
         [("rpng_duo_hoa_tuyen_eyelock.png", "Reference Image #1 — Ông Vũ Văn Hòa (Trái) & Bà Đặng Bích Tuyền (Phải)"),
          ("rpng_loc_ep2_lobby_chestlevel.png", "Reference Image #2 — Đại Sảnh Tập Đoàn Hoàng Gia Kem Sáng")],
         H_60MM_LOW +
         "SCENE 13: On the LEFT stands Ông Hòa (LEFT of Reference Image #1, simple worn grey short-sleeve cotton shirt, NO jacket) standing tall with hidden-chairman dignity and turning 45 degrees right to lock a calm commanding eye-to-eye gaze directly into the eyes of Bà Tuyền on the RIGHT (RIGHT of Reference Image #1, burgundy lace áo dài), who turns 45 degrees left glaring back at him.",
         (0.0, 0.03, 0.74, 0.76)),

        # Scene 14: Ngọc Lan (Left) vs Minh Khang (Right) — 60mm Eye-Level Two-Shot + Mutual Eyeline Lock
        (14, 10,
         [("rpng_duo_lan_khang_eyelock.png", "Reference Image #1 — Đặng Ngọc Lan (Trái) & Vũ Minh Khang (Phải)"),
          ("rpng_loc_ep2_lobby_chestlevel.png", "Reference Image #2 — Đại Sảnh Tập Đoàn Hoàng Gia Kem Sáng")],
         H_60MM_EYE +
         "SCENE 14: On the LEFT stands Ngọc Lan (LEFT of Reference Image #1, dark navy silk blouse) holding a blank dark leather folder at chest height, turning her head and shoulders 45 degrees right to lock a haughty demanding eye-to-eye glare directly into the eyes of Minh Khang on the RIGHT (RIGHT of Reference Image #1, dark navy suit with emerald satin lapels), who turns 45 degrees left looking calmly back into her eyes.",
         (0.0, 0.03, 0.74, 0.76)),

        # Scene 15: Minh Khang (Left) vs Ngọc Lan (Right) — 60mm Eye-Level Two-Shot + Mutual Eyeline Lock
        (15, 11,
         [("rpng_duo_s09_eyelock.png", "Reference Image #1 — Vũ Minh Khang (Trái) & Đặng Ngọc Lan (Phải)"),
          ("rpng_loc_ep2_lobby_chestlevel.png", "Reference Image #2 — Đại Sảnh Tập Đoàn Hoàng Gia Kem Sáng")],
         H_60MM_EYE +
         "SCENE 15: On the LEFT stands Minh Khang (LEFT of Reference Image #1, dark navy suit with emerald satin lapels) turned 45 degrees right locking an ice-cold resolute eye-to-eye gaze directly into the eyes of Ngọc Lan on the RIGHT (RIGHT of Reference Image #1), who turns 45 degrees left looking back into his eyes.",
         (0.0, 0.03, 0.74, 0.76)),

        # Scene 16: Minh Khang (Left) vs Gia Huy (Right) — 60mm Subtle Low-Angle +10° + Mutual Eyeline Lock
        (16, 1,
         [("rpng_duo_khang_huy_eyelock.png", "Reference Image #1 — Vũ Minh Khang (Trái) & Đặng Gia Huy (Phải)"),
          ("rpng_loc_ep2_lobby_chestlevel.png", "Reference Image #2 — Đại Sảnh Tập Đoàn Hoàng Gia Kem Sáng")],
         H_60MM_LOW +
         "SCENE 16: On the LEFT stands Minh Khang (LEFT of Reference Image #1) turned 45 degrees right looking straight at Gia Huy. On the RIGHT stands Gia Huy (RIGHT of Reference Image #1, navy double-breasted suit) turning 45 degrees left to lock a smug mocking eye-to-eye glare directly into Minh Khang's eyes while pointing toward the grand lobby entrance.",
         (0.24, 0.03, 0.98, 0.76)),

        # Scene 17: Bà Tuyền (Left) vs Chủ tịch Vượng (Right) — 60mm Eye-Level Two-Shot + Mutual Eyeline Lock
        (17, 2,
         [("rpng_duo_tuyen_vuong_eyelock.png", "Reference Image #1 — Bà Đặng Bích Tuyền (Trái) & Chủ Tịch Trần Quốc Vượng (Phải)"),
          ("rpng_loc_ep2_lobby_chestlevel.png", "Reference Image #2 — Đại Sảnh Tập Đoàn Hoàng Gia Kem Sáng")],
         H_60MM_EYE +
         "SCENE 17: On the LEFT stands Bà Tuyền (LEFT of Reference Image #1, burgundy lace áo dài) bowing slightly with an eager flattering smile, turned 45 degrees right locking her gaze directly onto Chủ tịch Vượng on the RIGHT (RIGHT of Reference Image #1, charcoal three-piece suit), who turns 45 degrees left looking sternly back at her.",
         (0.0, 0.03, 0.74, 0.76)),

        # Scene 18: Chủ tịch Vượng (Left) bowing respectfully & shaking hands with Ông Hòa (Right) — 60mm Subtle Low-Angle +10° + Mutual Eyeline Lock
        (18, 3,
         [("rpng_duo_vuong_hoa_eyelock.png", "Reference Image #1 — Chủ Tịch Trần Quốc Vượng (Trái) & Chủ Tịch Vũ Văn Hòa Áo Sơ Mi Cũ (Phải)"),
          ("rpng_loc_ep2_lobby_chestlevel.png", "Reference Image #2 — Đại Sảnh Tập Đoàn Hoàng Gia Kem Sáng")],
         H_60MM_LOW +
         "SCENE 18: On the LEFT stands Chủ tịch Trần Quốc Vượng (LEFT of Reference Image #1, charcoal three-piece suit) bowing his head and torso respectfully while clasping the hand of Ông Vũ Văn Hòa on the RIGHT (RIGHT of Reference Image #1, in his simple worn grey short-sleeve cotton shirt) with both hands, locking a deeply respectful eye-to-eye gaze directly into Ông Hòa's eyes.",
         (0.0, 0.03, 0.74, 0.76)),

        # Scene 19: 45mm Chest-Level Full-Cast Master Shot (Wife Faction on Left stunned as Chủ tịch Vượng & Minh Khang flank Ông Hòa on Right!)
        (19, 10,
         [("rpng_3q_wife_trio.png", "Reference Image #1 — Phe Nhà Vợ Đứng Sững Sờ Bên Trái (Gia Huy, Bà Tuyền, Ngọc Lan)"),
          ("rpng_3q_vuong_hoa_khang.png", "Reference Image #2 — Chủ Tịch Vượng Tháp Tùng Ông Hòa Cùng Minh Khang Bên Phải"),
          ("rpng_loc_ep2_lobby_chestlevel.png", "Reference Image #3 — Đại Sảnh Tập Đoàn Hoàng Gia Ngang Tầm Mắt 0 Độ")],
         H_45MM_LOBBY +
         "SCENE 19 IDENTITY REVEAL MASTER SHOT: At 0-degree chest level in the grand corporate lobby, on the LEFT stand Gia Huy, Bà Tuyền, and Ngọc Lan (Reference Image #1, framed from mid-thigh up) frozen in pale disbelief, with Ngọc Lan looking directly across at Ông Hòa. Directly opposite on the RIGHT stand Chủ tịch Vượng, Ông Hòa (in his simple grey short-sleeve cotton shirt), and Minh Khang (Reference Image #2, framed from mid-thigh up) facing them in supreme triumph.",
         (0.0, 0.03, 0.74, 0.76)),

        # Scene 20: Ông Hòa (Left) vs Bà Tuyền (Right) — 60mm Subtle Low-Angle +12° Cliffhanger Confrontation + Mutual Eyeline Lock
        (20, 11,
         [("rpng_duo_hoa_tuyen_eyelock.png", "Reference Image #1 — Chủ Tịch Vũ Văn Hòa Áo Sơ Mi Cũ (Trái) & Bà Đặng Bích Tuyền Sững Sờ (Phải)"),
          ("rpng_loc_ep2_lobby_chestlevel.png", "Reference Image #2 — Đại Sảnh Tập Đoàn Hoàng Gia Kem Sáng")],
         H_60MM_LOW +
         "SCENE 20 FINAL CLIFFHANGER CONFRONTATION: Shot from a subtle +12-degree low-angle power perspective, on the LEFT stands Ông Hòa (LEFT of Reference Image #1, in his simple worn grey short-sleeve cotton shirt) radiating supreme hidden-chairman majesty, turned 45 degrees right locking a razor-sharp eye-to-eye gaze directly into the stunned face of Bà Tuyền on the RIGHT (RIGHT of Reference Image #1, burgundy lace áo dài), who turns 45 degrees left staring back at him in pale shock.",
         (0.0, 0.03, 0.74, 0.76)),
    ]
    return specs

def run_ep2_pipeline():
    build_ep2_references()
    p.configure_5_workers()

    specs = build_ep2_keyframe_specs()
    p.log("=== STEP 1: GENERATING 20 EPISODE 2 KEYFRAMES ACROSS 5 WORKERS (CHEST-LEVEL 45MM 0° MASTERS + STRICT MUTUAL EYELINE LOCK) ===")
    conn = sqlite3.connect(p.DB_PATH)
    cur = conn.cursor()
    # Keep already-done T02-LITV4-KF tasks so we resume seamlessly without re-doing finished keyframes!
    cur.execute("UPDATE tasks SET status='draft' WHERE status IN ('queued', 'running', 'error') AND name NOT LIKE 'T02-LITV4-KF-%'")
    cur.execute("DELETE FROM tasks WHERE name LIKE 'T02-LITV4-VID-%'")
    now = time.time()

    for sc_idx, acc_id, refs_list, kf_prompt, _ in specs:
        t_name = f"T02-LITV4-KF-S{sc_idx:02d}"
        existing = cur.execute("SELECT id, status FROM tasks WHERE name=? ORDER BY id DESC LIMIT 1", (t_name,)).fetchone()
        if existing and existing[1] == "done":
            continue
        cur.execute("DELETE FROM tasks WHERE name=?", (t_name,))
        refs_json = json.dumps([{"file": fn, "name": lbl} for fn, lbl in refs_list], ensure_ascii=False)
        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'image', ?, '9:16', 1, ?, 'queued', 0, 'Đang tạo Keyframe Tập 2 chuẩn Góc máy & Ánh mắt...', ?, 0, ?, ?)
        """, (100 + sc_idx, t_name, kf_prompt, refs_json, acc_id, now, now))
    conn.commit()
    conn.close()

    kf_rows = p.wait_for_db_tasks("T02-LITV4-KF-S%")
    crop_lookup = {s[0]: s[4] for s in specs}

    for tid, name, status, outputs_json in kf_rows:
        outs = json.loads(outputs_json or "[]")
        if outs and os.path.exists(outs[0].get("path", "")):
            sc_idx = int(name.split("-S")[1])
            out_a = os.path.join(STORYBOARD_EP2_DIR, f"Canh_{sc_idx:02d}_CamA_KhongGian.png")
            shutil.copy2(outs[0]["path"], out_a)
            shutil.copy2(outs[0]["path"], os.path.join(EP2_KF_DIR, f"SHOT_{sc_idx:02d}_muse.png"))
            shutil.copy2(outs[0]["path"], os.path.join(EP2_KF_DIR, f"SHOT_{sc_idx:02d}_9x16_preview.png"))

            lp, tp, rp, bp = crop_lookup[sc_idx]
            im_a = Image.open(out_a).convert("RGB")
            wa, ha = im_a.size
            crop_b = im_a.crop((int(wa * lp), int(ha * tp), int(wa * rp), int(ha * bp))).resize((540, 960), Image.Resampling.LANCZOS)
            crop_b.save(os.path.join(STORYBOARD_EP2_DIR, f"Canh_{sc_idx:02d}_CamB_CanCanh_OTS.png"), "PNG")

    p.log("✅ Saved all 40 Episode 2 Keyframes (20 Cam A + 20 Cam B Axial Punch-In)!")

    w_s, h_s = 270, 480
    pairs = [(i, os.path.join(STORYBOARD_EP2_DIR, f"Canh_{i:02d}_CamA_KhongGian.png"), os.path.join(STORYBOARD_EP2_DIR, f"Canh_{i:02d}_CamB_CanCanh_OTS.png")) for i in range(1, 21)]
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
            draw.text((x_a + 8, y_top + 8), f"T2 CANH {sc_idx:02d} - {lbl_a}", fill=(100, 255, 160) if sc_idx in (1, 7, 12, 19) else (100, 230, 255))
            draw.text((x_b + 8, y_top + 8), f"T2 CANH {sc_idx:02d} - CAM B (85mm Day Can)", fill=(255, 220, 100))
        for dst_dir in [STORYBOARD_EP2_DIR, p.ARTIFACT_DIR]:
            sheet.save(os.path.join(dst_dir, f"Bang_Storyboard_Tap02_RPNG_Phan{part_no}.jpg"), quality=88)

    p.log("=== STEP 2: RENDERING 20 EPISODE 2 SINGLE-TAKE VIDEOS ACROSS 5 WORKERS ===")
    conn = sqlite3.connect(p.DB_PATH)
    cur = conn.cursor()
    now = time.time()

    for sc_idx, spk_key, lit_line, edit_mode, _, vid_motion in EP2_LITERARY_20_BEATS:
        acc_id, spk_desc, voice_desc = VOICE_PROFILES_EP2[spk_key]
        kf_src = os.path.join(STORYBOARD_EP2_DIR, f"Canh_{sc_idx:02d}_CamA_KhongGian.png")
        ref_fn = f"rpng_ep2_litv4_s{sc_idx:02d}_kf.png"
        shutil.copy2(kf_src, os.path.join(p.REFS_DIR, ref_fn))

        r_th = cur.execute("SELECT thread_url FROM tasks WHERE name=? ORDER BY id DESC LIMIT 1", (f"T02-LITV4-KF-S{sc_idx:02d}",)).fetchone()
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
        refs_json = json.dumps([{"file": ref_fn, "name": f"Khung mở Tập 2 Cảnh {sc_idx:02d} (0.0s Exact First Frame)"}], ensure_ascii=False)
        t_name = f"T02-LITV4-VID-S{sc_idx:02d}"
        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, thread_url, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'video', ?, '9:16', 1, ?, 'queued', 0, 'Đang quay Video Tập 2 chuẩn Góc máy & Ánh mắt...', ?, ?, 0, ?, ?)
        """, (100 + sc_idx, t_name, vid_prompt, refs_json, acc_id, t_url, now, now))

    conn.commit()
    conn.close()

    vid_rows = p.wait_for_db_tasks("T02-LITV4-VID-S%")
    for tid, name, status, outputs_json in vid_rows:
        outs = json.loads(outputs_json or "[]")
        if outs and os.path.exists(outs[0].get("path", "")):
            sc_idx = int(name.split("-S")[1])
            shutil.copy2(outs[0]["path"], os.path.join(LIT_CLIPS_EP2_DIR, f"Canh_{sc_idx:02d}_LitV4_Raw.mp4"))

    p.log("✅ Saved all 20 Episode 2 Raw Single-Take Videos!")
    assemble_ep2_master()

def assemble_ep2_master():
    p.log("=== STEP 3: ASSEMBLING EPISODE 2 MASTER WITH HOOK PROP-FALL SFX, 0.65S FADEBLACK + WHOOSH-BOOM HOOK TRANSITION & +1.75S CLIFFHANGER HOLD ===")
    thud_wav = os.path.join(LIT_CLIPS_EP2_DIR, "sfx_basket_thud.wav")
    p.generate_basket_thud_sfx(thud_wav)
    whoosh_wav = os.path.join(LIT_CLIPS_EP2_DIR, "sfx_hook_whoosh_boom.wav")
    hook_mod.generate_hook_transition_sfx(whoosh_wav)

    scene_clips = []
    scene_durations = []

    for sc_idx, spk_key, lit_line, edit_mode, (lp, tp, rp, bp), _ in EP2_LITERARY_20_BEATS:
        src_clip = os.path.join(LIT_CLIPS_EP2_DIR, f"Canh_{sc_idx:02d}_LitV4_Raw.mp4")
        is_final = (sc_idx == 20)
        mx, t_s, t_c, t_e = f.find_clean_speech_bounds(src_clip, is_final_scene=is_final)

        if sc_idx == 1:
            t_s = max(0.0, min(0.20, t_s))
            t_e = min(9.90, t_e + 0.35)

        scene_dur = round(t_e - t_s, 3)
        scene_out = os.path.join(LIT_CLIPS_EP2_DIR, f"Canh_{sc_idx:02d}_LitV4_Merged.mp4")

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
        shutil.copy2(scene_out, os.path.join(EP2_SHOTS_DIR, f"SHOT_{sc_idx:02d}_voice.mp4"))
        scene_clips.append(scene_out)
        scene_durations.append(scene_dur)
        p.log(f"EP2 Scene {sc_idx:02d} ({scene_dur:.2f}s, rms={mx}) | {mode_desc}")

    p.log("Chaining Episode 2 20 scenes in single-pass FFmpeg xfade + Hook-to-Story Transition...")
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
    srt_entries = [(1, p.format_srt_time(0.0), p.format_srt_time(max(0.5, curr_dur - 0.55)), f"{EP2_LITERARY_20_BEATS[0][1]}: {EP2_LITERARY_20_BEATS[0][2]}")]

    for idx in range(1, len(scene_clips)):
        sc_no = idx + 1
        next_dur = scene_durations[idx]
        if sc_no == 2:
            trans_type = "fadeblack"
            xf_d = 0.65
        elif sc_no == 12:
            trans_type = "fadeblack"
            xf_d = 0.30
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
        srt_entries.append((sc_no, p.format_srt_time(sub_start), p.format_srt_time(sub_end), f"{EP2_LITERARY_20_BEATS[idx][1]}: {EP2_LITERARY_20_BEATS[idx][2]}"))
        curr_dur = round(curr_dur + next_dur - xf_d, 3)

    full_fc = (
        ";".join(v_filters) + ";" +
        ";".join(a_filters) + ";" +
        f"[vchain]format=yuv420p[vout];"
        f"[20:a]aresample=24000,volume=0.92,adelay={hook_whoosh_ms}|{hook_whoosh_ms}[wsfx];"
        f"[achain][wsfx]amix=inputs=2:duration=first:dropout_transition=0:weights='1.0 0.85'[aout]"
    )

    voice_master_mp4 = os.path.join(LIT_CLIPS_EP2_DIR, "Tap_02_Ensemble_V4_VoiceOnly.mp4")
    subprocess.run([
        FFMPEG, "-y", *ff_inputs,
        "-filter_complex", full_fc,
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "24000", "-ac", "1",
        voice_master_mp4
    ], check=True, capture_output=True)

    srt_path = os.path.join(p.FINAL_OUT_DIR, "Tap_02_Dung_Khinh_Cha_Me_Chong.srt")
    with open(srt_path, "w", encoding="utf-8") as f_srt:
        for idx, st, et, txt in srt_entries:
            f_srt.write(f"{idx}\n{st} --> {et}\n{txt}\n\n")
    shutil.copy2(srt_path, os.path.join(EP2_DIR, "subtitles.srt"))

    final_master_mp4 = os.path.join(p.FINAL_OUT_DIR, "Tap_02_Dung_Khinh_Cha_Me_Chong_Full_HD.mp4")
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

    shutil.copy2(final_master_mp4, os.path.join(EP2_DIR, "video.mp4"))
    p.log(f"🎉 EPISODE 2 FULL HD MASTER COMPLETED: {final_master_mp4} ({os.path.getsize(final_master_mp4)} bytes, duration={curr_dur:.2f}s)")

    pw, ph = 200, 355
    grid = Image.new("RGB", (5 * pw, 4 * (ph + 28)), (18, 18, 24))
    draw = ImageDraw.Draw(grid)
    for idx in range(20):
        sc_no = idx + 1
        r, c = divmod(idx, 5)
        v_path = os.path.join(LIT_CLIPS_EP2_DIR, f"Canh_{sc_no:02d}_LitV4_Merged.mp4")
        jpg_tmp = os.path.join(LIT_CLIPS_EP2_DIR, f"tmp_ep2_mid_{sc_no:02d}.jpg")
        subprocess.run([FFMPEG, "-y", "-ss", "1.8", "-i", v_path, "-frames:v", "1", "-q:v", "3", jpg_tmp], capture_output=True)
        if os.path.exists(jpg_tmp):
            im = Image.open(jpg_tmp).convert("RGB").resize((pw - 4, ph), Image.Resampling.LANCZOS)
            grid.paste(im, (c * pw + 2, r * (ph + 28) + 26))
            draw.text((c * pw + 6, r * (ph + 28) + 5), f"T2 CANH {sc_no:02d}", fill=(100, 255, 160) if sc_no in (1, 7, 12, 19) else (255, 220, 100))
    audit_path = os.path.join(p.ARTIFACT_DIR, "audit_ep2_20_merged_midframes.jpg")
    grid.save(audit_path, quality=82)
    p.log(f"✅ Saved Episode 2 20-Scene Mid-Frame Audit Grid: {audit_path}")

if __name__ == "__main__":
    run_ep2_pipeline()
