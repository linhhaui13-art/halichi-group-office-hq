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
import run_ep2_literary_v4_production as ep2
import fix_master_ensemble_and_ending_ep1 as f

FFMPEG = r"C:\ffmpeg\bin\ffmpeg.exe"

def build_34ots_single_mouth_refs():
    """Builds 540x960 (9:16 Single-Column!) Over-the-Shoulder (3/4 OTS) Reference Plates
    where 82% of the frame is ONLY the Speaker's 3/4 Frontal Portrait (both eyes clearly visible)
    and the extreme lower corner (16% width) is a softly blurred back-of-shoulder/hair silhouette of the Listener (0% listener face/mouth!).
    Because the reference plate is a single 540x960 9:16 image with ONLY ONE FACE, Muse renders a true 3/4 Frontal OTS shot like D#03/D#24 of [DNJd4DkhttQ] and NEVER draws a 90-degree side profile with 2 mouths!"""
    p.log("Building 9:16 Single-Face 3/4 Over-the-Shoulder (3/4 OTS) Reference Plates (0% listener mouth)...")

    wu = {}
    for k in ["tuyen", "lan", "huy", "khang", "hoa", "mai", "vuong", "quanly"]:
        wu[k] = Image.open(os.path.join(p.REFS_DIR, f"rpng_actor_{k}.png")).convert("RGB").resize((540, 960), Image.Resampling.LANCZOS)

    # Shoulder color palettes for blurred foreground listener OTS shoulder edge (15% corner silhouette, NO face/mouth!)
    shoulder_colors = {
        "tuyen":  ((95, 22, 32), (35, 25, 25)),   # Burgundy lace shoulder + dark bun hair back
        "lan":    ((24, 38, 68), (22, 22, 26)),   # Dark navy silk shoulder + dark hair back
        "huy":    ((25, 42, 75), (25, 22, 22)),   # Navy suit shoulder + dark hair back
        "khang":  ((20, 32, 48), (20, 20, 24)),   # Dark tuxedo/emerald lapel shoulder
        "hoa":    ((118, 122, 118), (95, 95, 98)),# Simple grey cotton shoulder + grey hair back
        "vuong":  ((38, 40, 45), (70, 72, 76)),   # Charcoal suit shoulder + silver-grey hair back
        "quanly": ((28, 30, 35), (22, 22, 25)),   # Black vest shoulder
    }

    def make_ots_ref(out_fn, speaker_key, listener_key, listener_on_left=True):
        base = wu[speaker_key].copy()
        # Shift speaker slightly away from the foreground shoulder edge so speaker occupies 80% in 3/4 frontal view
        canvas = Image.new("RGB", (540, 960), (240, 234, 224))
        x_shift = 42 if listener_on_left else -42
        if not listener_on_left:
            # Flip speaker so their 3/4 frontal gaze angles toward the right foreground shoulder
            sp_img = base.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        else:
            sp_img = base
        canvas.paste(sp_img, (x_shift, 0))

        # Draw a softly blurred out-of-focus foreground OTS back-of-shoulder & back-of-head edge (16% of frame edge, ZERO mouth/face)
        ov = Image.new("RGBA", (540, 960), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        sh_col, hair_col = shoulder_colors[listener_key]
        if listener_on_left:
            # Back of head ear-level (left edge x=0..78, y=180..420) + shoulder slope (x=0..125, y=460..960)
            d.ellipse([-60, 170, 72, 430], fill=hair_col + (235,))
            d.polygon([(0, 440), (118, 520), (135, 960), (0, 960)], fill=sh_col + (245,))
        else:
            d.ellipse([540 - 72, 170, 540 + 60, 430], fill=hair_col + (235,))
            d.polygon([(540, 440), (540 - 118, 520), (540 - 135, 960), (540, 960)], fill=sh_col + (245,))
        ov_blur = ov.filter(ImageFilter.GaussianBlur(radius=14.0))
        canvas.paste(ov_blur, (0, 0), ov_blur)
        canvas.save(os.path.join(p.REFS_DIR, out_fn), "PNG")

    # Build 3/4 OTS Reference Plates for Episode 2 Dialogue Scenes:
    # Scene 03 & 05: Ngọc Lan speaking (Right, 3/4 frontal) over Bà Tuyền's blurred left foreground shoulder
    make_ots_ref("rpng_ots_lan_over_tuyenL.png", "lan", "tuyen", listener_on_left=True)
    # Scene 04 & 09: Bà Tuyền speaking (Left, 3/4 frontal) over Ngọc Lan's blurred right foreground shoulder
    make_ots_ref("rpng_ots_tuyen_over_lanR.png", "tuyen", "lan", listener_on_left=False)
    # Scene 10: Ngọc Lan speaking (Right, 3/4 frontal) over Gia Huy's blurred left foreground shoulder
    make_ots_ref("rpng_ots_lan_over_huyL.png", "lan", "huy", listener_on_left=True)
    # Scene 14: Ngọc Lan speaking (Left, 3/4 frontal) over Minh Khang's blurred right foreground shoulder
    make_ots_ref("rpng_ots_lan_over_khangR.png", "lan", "khang", listener_on_left=False)
    # Scene 17: Bà Tuyền speaking (Left, 3/4 frontal) over Ông Vượng's blurred right foreground shoulder
    make_ots_ref("rpng_ots_tuyen_over_vuongR.png", "tuyen", "vuong", listener_on_left=False)
    # Scene 18: Ông Vượng speaking (Left, 3/4 frontal) over Ông Hòa's blurred right foreground shoulder
    make_ots_ref("rpng_ots_vuong_over_hoaR.png", "vuong", "hoa", listener_on_left=False)

    p.log("✅ Saved all 6 Single-Face 3/4 Over-the-Shoulder (3/4 OTS) Reference Plates!")

OTS_HEADER = (
    "Photorealistic 9:16 vertical High-Key Commercial Short-Drama 75mm f/1.8 THREE-QUARTER OVER-THE-SHOULDER (3/4 OTS) MEDIUM CLOSE-UP SHOT "
    "(exact camera grammar of top-tier Douyin / ReelShort vertical dramas). "
    "CRITICAL SINGLE-FACE & 3/4 FRONTAL EXPRESSION RULE: "
    "In the extreme foreground edge (occupying only 15% of the frame edge, softly blurred f/1.8 shallow depth-of-field bokeh) is ONLY the back of the listener's shoulder and back of head facing away from the camera — "
    "ABSOLUTE BAN ON SHOWING THE LISTENER'S FACE OR MOUTH (0% profile two-shot, strictly 1 visible face and 1 visible mouth in the entire image). "
    "Filling 80% of the frame in tack-sharp focus from chest/waist up is the SPEAKER facing at a THREE-QUARTER FRONTAL ANGLE (3/4 frontal face toward the camera so BOTH EYES, crisp eye catchlights, eyebrows, nose, and mouth are 100% clearly visible with rich emotional micro-expressions, looking slightly past the camera toward the foreground listener's shoulder). "
    "Bright high-key commercial softbox lighting with creamy f/1.8 bokeh background. Mouth naturally closed at 0.0s. STRICT ZERO-TEXT RULE: 0% text, 0% letters, 0% subtitles, 0% logos anywhere. "
)

EP2_OTS_KEYFRAME_JOBS = [
    # 0. Scene 01 Cam C Insert Shot: The black wireless POS card terminal & red slip crashing onto the polished marble floor at the base of the VIP counter!
    (101, 1, "T02-V5OTS-KF-S01-INSERT",
     [("rpng_loc_ep2_vip_chestlevel.png", "Reference Image #1 — Sàn Đá Cẩm Thạch Quầy Lễ Tân VIP")],
     "Photorealistic 9:16 vertical High-Key Commercial Short-Drama 60mm DYNAMIC PROP IMPACT INSERT SHOT. "
     "On the polished cream-white marble floor at the base of the white marble VIP reception counter, a sleek black wireless POS credit card terminal, a black corporate credit card, and a red paper receipt slip have just crashed down onto the marble floor after being knocked off the counter above! "
     "In the upper background, the lower legs/trousers of the shocked characters standing by the counter are softly blurred. "
     "STRICT ZERO-TEXT RULE: 0% readable text, 0% letters, 0% subtitles, 0% logos anywhere."),

    # 1. Scene 03: Ngọc Lan (Speaker, 3/4 Frontal) over Bà Tuyền's blurred left foreground shoulder
    (3, 3, "T02-V5OTS-KF-S03",
     [("rpng_ots_lan_over_tuyenL.png", "Reference Image #1 — Đặng Ngọc Lan Chính Diện 3/4 Qua Vai Mờ Bà Tuyền Bên Trái"),
      ("rpng_loc_ep2_vip_chestlevel.png", "Reference Image #2 — Sảnh Lễ Tân VIP Kem Sáng Bokeh")],
     OTS_HEADER +
     "SCENE 03 3/4 OTS (NGỌC LAN SPEAKING): In the extreme lower-left foreground edge (15% width, softly blurred bokeh) is the back of Bà Tuyền's burgundy-red lace shoulder facing away (0% of Bà Tuyền's face or mouth visible). "
     "In tack-sharp center-right focus (filling 80% of the frame from waist up) is Đặng Ngọc Lan (32-year-old wealthy wife with long straight dark hair in dark navy silk blouse, exact face from Reference Image #1) turned at a 3/4 FRONTAL angle toward the camera (BOTH EYES clearly visible with alarmed shock), holding her black credit card and smartphone at chest height as she looks toward her mother's foreground shoulder."),

    # 2. Scene 04: Bà Tuyền (Speaker, 3/4 Frontal) over Ngọc Lan's blurred right foreground shoulder
    (4, 1, "T02-V5OTS-KF-S04",
     [("rpng_ots_tuyen_over_lanR.png", "Reference Image #1 — Bà Đặng Bích Tuyền Chính Diện 3/4 Qua Vai Mờ Ngọc Lan Bên Phải"),
      ("rpng_loc_ep2_vip_chestlevel.png", "Reference Image #2 — Sảnh Lễ Tân VIP Kem Sáng Bokeh")],
     OTS_HEADER +
     "SCENE 04 3/4 OTS LOW-ANGLE (+8 degrees, BÀ TUYỀN SPEAKING): In the extreme lower-right foreground edge (15% width, softly blurred bokeh) is the back of Ngọc Lan's dark navy silk shoulder facing away (0% of Ngọc Lan's face or mouth visible). "
     "In tack-sharp center-left focus (filling 80% of the frame from waist up) is Bà Đặng Bích Tuyền (58-year-old haughty matriarch in burgundy-red lace áo dài and white pearl necklace, exact face from Reference Image #1) turned at a 3/4 FRONTAL angle toward the camera (BOTH EYES blazing with fierce commanding anger clearly visible) looking toward her daughter's foreground shoulder."),

    # 3. Scene 05: Ngọc Lan (Speaker, 3/4 Frontal) over Bà Tuyền's blurred left foreground shoulder
    (5, 3, "T02-V5OTS-KF-S05",
     [("rpng_ots_lan_over_tuyenL.png", "Reference Image #1 — Đặng Ngọc Lan Chính Diện 3/4 Qua Vai Mờ Bà Tuyền Bên Trái"),
      ("rpng_loc_ep2_vip_chestlevel.png", "Reference Image #2 — Sảnh Lễ Tân VIP Kem Sáng Bokeh")],
     OTS_HEADER +
     "SCENE 05 3/4 OTS (NGỌC LAN SPEAKING): In the extreme lower-left foreground edge (15% width, softly blurred bokeh) is the back of Bà Tuyền's burgundy lace shoulder facing away (0% of Bà Tuyền's face or mouth visible). "
     "In tack-sharp center-right focus (filling 80% of the frame from waist up) is Đặng Ngọc Lan (exact face and dark navy silk blouse from Reference Image #1) turned at a 3/4 FRONTAL angle toward the camera (BOTH EYES clearly visible with anxious helpless distress), holding up her smartphone at chest height."),

    # 4. Scene 09: Bà Tuyền (Speaker, 3/4 Frontal) over Ngọc Lan's blurred right foreground shoulder
    (9, 1, "T02-V5OTS-KF-S09",
     [("rpng_ots_tuyen_over_lanR.png", "Reference Image #1 — Bà Đặng Bích Tuyền Chính Diện 3/4 Qua Vai Mờ Ngọc Lan Bên Phải"),
      ("rpng_loc_ep2_vip_chestlevel.png", "Reference Image #2 — Sảnh Trưng Bày VIP Kem Sáng Bokeh")],
     OTS_HEADER +
     "SCENE 09 3/4 OTS (BÀ TUYỀN SPEAKING): In the extreme lower-right foreground edge (15% width, softly blurred bokeh) is the back of Ngọc Lan's dark navy shoulder facing away (0% of Ngọc Lan's face or mouth visible). "
     "In tack-sharp center-left focus (filling 80% of the frame from waist up) is Bà Đặng Bích Tuyền (exact face and burgundy-red lace áo dài with white pearl necklace from Reference Image #1) turned at a 3/4 FRONTAL angle toward the camera (BOTH EYES clearly visible with greedy scheming persuasion), resting one hand on a glossy wooden timber sample block at chest/waist height."),

    # 5. Scene 10: Ngọc Lan (Speaker, 3/4 Frontal) over Gia Huy's blurred left foreground shoulder
    (10, 3, "T02-V5OTS-KF-S10",
     [("rpng_ots_lan_over_huyL.png", "Reference Image #1 — Đặng Ngọc Lan Chính Diện 3/4 Qua Vai Mờ Gia Huy Bên Trái"),
      ("rpng_loc_ep2_vip_chestlevel.png", "Reference Image #2 — Sảnh Trưng Bày VIP Kem Sáng Bokeh")],
     OTS_HEADER +
     "SCENE 10 3/4 OTS (NGỌC LAN SPEAKING): In the extreme lower-left foreground edge (15% width, softly blurred bokeh) is the back of Gia Huy's navy suit shoulder facing away (0% of Gia Huy's face or mouth visible). "
     "In tack-sharp center-right focus (filling 80% of the frame from waist up) is Đặng Ngọc Lan (exact face and dark navy silk blouse from Reference Image #1) turned at a 3/4 FRONTAL angle toward the camera (BOTH EYES clearly visible with fearful hesitation), holding a glossy wooden timber sample block at chest height."),

    # 6. Scene 14: Ngọc Lan (Speaker, 3/4 Frontal) over Minh Khang's blurred right foreground shoulder
    (14, 10, "T02-V5OTS-KF-S14",
     [("rpng_ots_lan_over_khangR.png", "Reference Image #1 — Đặng Ngọc Lan Chính Diện 3/4 Qua Vai Mờ Minh Khang Bên Phải"),
      ("rpng_loc_ep2_lobby_chestlevel.png", "Reference Image #2 — Đại Sảnh Tập Đoàn Kem Sáng Bokeh")],
     OTS_HEADER +
     "SCENE 14 3/4 OTS (NGỌC LAN SPEAKING): In the extreme lower-right foreground edge (15% width, softly blurred bokeh) is the back of Minh Khang's dark suit shoulder facing away (0% of Minh Khang's face or mouth visible). "
     "In tack-sharp center-left focus (filling 80% of the frame from waist up) is Đặng Ngọc Lan (exact face and dark navy silk blouse from Reference Image #1) turned at a 3/4 FRONTAL angle toward the camera (BOTH EYES clearly visible with haughty commanding arrogance), holding a blank dark leather folder against her chest."),

    # 7. Scene 17: Bà Tuyền (Speaker, 3/4 Frontal) over Ông Vượng's blurred right foreground shoulder
    (17, 2, "T02-V5OTS-KF-S17",
     [("rpng_ots_tuyen_over_vuongR.png", "Reference Image #1 — Bà Đặng Bích Tuyền Chính Diện 3/4 Qua Vai Mờ Ông Vượng Bên Phải"),
      ("rpng_loc_ep2_lobby_chestlevel.png", "Reference Image #2 — Đại Sảnh Tập Đoàn Kem Sáng Bokeh")],
     OTS_HEADER +
     "SCENE 17 3/4 OTS (BÀ TUYỀN SPEAKING): In the extreme lower-right foreground edge (15% width, softly blurred bokeh) is the back of a dark charcoal suit shoulder facing away (0% of the listener's face or mouth visible). "
     "In tack-sharp center-left focus (filling 80% of the frame from waist up) is Bà Đặng Bích Tuyền (exact face and burgundy-red lace áo dài with white pearl necklace from Reference Image #1) turned at a 3/4 FRONTAL angle toward the camera (BOTH EYES clearly visible with an eager flattering smile) as she bows slightly to greet the executive."),

    # 8. Scene 18: Ông Vượng (Speaker, 3/4 Frontal) over Ông Hòa's blurred right foreground shoulder
    (18, 11, "T02-V5OTS-KF-S18",
     [("rpng_ots_vuong_over_hoaR.png", "Reference Image #1 — Ông Trần Quốc Vượng Chính Diện 3/4 Qua Vai Mờ Ông Hòa Bên Phải"),
      ("rpng_loc_ep2_lobby_chestlevel.png", "Reference Image #2 — Đại Sảnh Tập Đoàn Kem Sáng Bokeh")],
     OTS_HEADER +
     "SCENE 18 3/4 OTS SUBTLE LOW-ANGLE (+8 degrees, ÔNG VƯỢNG SPEAKING): In the extreme lower-right foreground edge (15% width, softly blurred bokeh) is the back of Ông Hòa's simple grey cotton shirt shoulder facing away (0% of Ông Hòa's face or mouth visible). "
     "In tack-sharp center-left focus (filling 80% of the frame from waist up) is the 55-year-old corporate executive Ông Trần Quốc Vượng (clean bare face with ZERO glasses, plain charcoal-black tailored suit with ZERO lapel pins and dark grey tie, exact face from Reference Image #1) turned at a 3/4 FRONTAL angle toward the camera (BOTH EYES clearly visible with deep respectful gravitas) extending both hands respectfully toward Ông Hòa.")
]

def generate_ots_keyframes_and_run_skill3_qa():
    build_34ots_single_mouth_refs()
    p.configure_5_workers()

    p.log("=== SKILL 2 & SKILL 3: GENERATING 9 NEW 3/4 OTS & INSERT KEYFRAMES FOR EPISODE 2 ===")
    conn = sqlite3.connect(p.DB_PATH, timeout=30)
    cur = conn.cursor()
    cur.execute("DELETE FROM tasks WHERE name LIKE 'T02-V5OTS-%'")
    now = time.time()

    for sc_idx, acc_id, t_name, refs_list, kf_prompt in EP2_OTS_KEYFRAME_JOBS:
        refs_json = json.dumps([{"file": fn, "name": lbl} for fn, lbl in refs_list], ensure_ascii=False)
        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'image', ?, '9:16', 1, ?, 'queued', 0, 'Đang tạo Keyframe 3/4 OTS chuẩn Phim Mẫu...', ?, 0, ?, ?)
        """, (sc_idx, t_name, kf_prompt, refs_json, acc_id, now, now))
    conn.commit()
    conn.close()

    rows = p.wait_for_db_tasks("T02-V5OTS-KF-%")
    for tid, name, status, outputs_json in rows:
        outs = json.loads(outputs_json or "[]")
        if outs and os.path.exists(outs[0].get("path", "")):
            if "INSERT" in name:
                dst_ins = os.path.join(ep2.STORYBOARD_EP2_DIR, "Canh_01_CamC_Insert_POS_Floor.png")
                shutil.copy2(outs[0]["path"], dst_ins)
                p.log("✅ Saved Scene 01 Cam C Prop Crash Insert Keyframe!")
            else:
                sc_idx = int(name.split("-S")[1])
                out_a = os.path.join(ep2.STORYBOARD_EP2_DIR, f"Canh_{sc_idx:02d}_CamA_KhongGian.png")
                shutil.copy2(outs[0]["path"], out_a)
                shutil.copy2(outs[0]["path"], os.path.join(ep2.EP2_KF_DIR, f"SHOT_{sc_idx:02d}_muse.png"))
                shutil.copy2(outs[0]["path"], os.path.join(ep2.EP2_KF_DIR, f"SHOT_{sc_idx:02d}_9x16_preview.png"))
                shutil.copy2(out_a, os.path.join(p.REFS_DIR, f"rpng_ep2_v5ots_s{sc_idx:02d}_kf.png"))

                # Also update Cam B (85mm Single MCU Frontal 3/4 Close-Up crop of the speaker alone!)
                im_a = Image.open(out_a).convert("RGB")
                wa, ha = im_a.size
                if sc_idx in (3, 5, 10):
                    # Speaker is on center-right (0.18..0.98)
                    cb = (int(wa * 0.18), int(ha * 0.03), int(wa * 0.96), int(ha * 0.78))
                else:
                    # Speaker is on center-left (0.02..0.82)
                    cb = (int(wa * 0.04), int(ha * 0.03), int(wa * 0.82), int(ha * 0.78))
                crop_b = im_a.crop(cb).resize((540, 960), Image.Resampling.LANCZOS)
                crop_b.save(os.path.join(ep2.STORYBOARD_EP2_DIR, f"Canh_{sc_idx:02d}_CamB_CanCanh_OTS.png"), "PNG")
                p.log(f"✅ Saved 3/4 OTS Cam A & 85mm Single MCU Cam B for Episode 2 Scene {sc_idx:02d}")

    # Build Skill 3 Keyframe QA Sheet for the 9 newly generated 3/4 OTS + Insert keyframes
    pw, ph = 200, 355
    qa_sheet = Image.new("RGB", (5 * pw, 2 * (ph + 28)), (18, 18, 24))
    draw = ImageDraw.Draw(qa_sheet)
    items = [
        ("S01 CamC: POS Roi San", os.path.join(ep2.STORYBOARD_EP2_DIR, "Canh_01_CamC_Insert_POS_Floor.png")),
        ("S03 3/4 OTS: Ngoc Lan", os.path.join(ep2.STORYBOARD_EP2_DIR, "Canh_03_CamA_KhongGian.png")),
        ("S04 3/4 OTS: Ba Tuyen", os.path.join(ep2.STORYBOARD_EP2_DIR, "Canh_04_CamA_KhongGian.png")),
        ("S05 3/4 OTS: Ngoc Lan", os.path.join(ep2.STORYBOARD_EP2_DIR, "Canh_05_CamA_KhongGian.png")),
        ("S09 3/4 OTS: Ba Tuyen", os.path.join(ep2.STORYBOARD_EP2_DIR, "Canh_09_CamA_KhongGian.png")),
        ("S10 3/4 OTS: Ngoc Lan", os.path.join(ep2.STORYBOARD_EP2_DIR, "Canh_10_CamA_KhongGian.png")),
        ("S14 3/4 OTS: Ngoc Lan", os.path.join(ep2.STORYBOARD_EP2_DIR, "Canh_14_CamA_KhongGian.png")),
        ("S17 3/4 OTS: Ba Tuyen", os.path.join(ep2.STORYBOARD_EP2_DIR, "Canh_17_CamA_KhongGian.png")),
        ("S18 3/4 OTS: Ong Vuong", os.path.join(ep2.STORYBOARD_EP2_DIR, "Canh_18_CamA_KhongGian.png")),
        ("S18 CamB: 85mm Single", os.path.join(ep2.STORYBOARD_EP2_DIR, "Canh_18_CamB_CanCanh_OTS.png")),
    ]
    for idx, (lbl, img_p) in enumerate(items):
        r, c = divmod(idx, 5)
        if os.path.exists(img_p):
            im = Image.open(img_p).convert("RGB").resize((pw - 4, ph), Image.Resampling.LANCZOS)
            qa_sheet.paste(im, (c * pw + 2, r * (ph + 28) + 26))
            draw.text((c * pw + 6, r * (ph + 28) + 5), lbl, fill=(100, 255, 160))

    qa_path = os.path.join(p.ARTIFACT_DIR, "audit_skill3_ep2_34ots_keyframes.jpg")
    qa_sheet.save(qa_path, quality=84)
    p.log(f"✅ Skill 3 Keyframe QA Sheet saved: {qa_path}")

if __name__ == "__main__":
    generate_ots_keyframes_and_run_skill3_qa()
