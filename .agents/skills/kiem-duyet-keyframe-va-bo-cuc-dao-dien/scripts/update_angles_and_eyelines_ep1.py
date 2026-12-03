import os
import sys
import json
import time
import shutil
import sqlite3
from PIL import Image, ImageEnhance, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"C:\Users\ADMIN\.gemini\antigravity\brain\41be8f08-1ea8-4b2a-89d2-146877eef0f5\scratch")
import run_ep1_literary_v4_production as p
import fix_master_ensemble_and_ending_ep1 as f

def build_chestlevel_3q_refs():
    """Builds Three-Quarter (Mid-Thigh/Knee-Up, 0.01..0.70 height) 3-vs-3 Faction Reference Plates
    and a 0-degree Chest-Level Banquet Hall Reference Plate (ZERO high-angle top-down long table!)
    so Muse frames Cảnh 01, 07, 12 at 0-degree Chest-Level 45mm Three-Quarter 6-Character Master framing!"""
    p.log("Building Chest-Level (0-degree tilt) Three-Quarter 3-vs-3 Faction Reference Plates...")
    FB_FILES = {
        "tuyen": ("actor_wardrobe_clean_2e66e04dab230b23dbd7.png", 1.14, 34),  # 1m63
        "lan":   ("actor_wardrobe_clean_2227faa8f8bf1fd44725.png", 1.15, 18),  # 1m68
        "huy":   ("actor_wardrobe_clean_d1c101ee51c76cde5b0d.png", 1.15,  0),  # 1m82
        "khang": ("actor_wardrobe_clean_07ae48a1d3bee90ea4de.png", 1.15,  6),  # 1m78
        "hoa":   ("actor_wardrobe_clean_ong_hoa_que.png",          1.12, 18),  # 1m70
        "mai":   ("actor_wardrobe_clean_ba_mai_que.png",           1.10, 46),  # 1m58
    }
    actors_3q = {}
    for k, (fn, br, y_off) in FB_FILES.items():
        im = Image.open(os.path.join(p.REFS_DIR, fn)).convert("RGB")
        w, h = im.size
        # Crop strictly from top of head (0.01) to MID-THIGH / KNEE (0.70) — NO SHOES / NO FULL FLOOR!
        # This forces Muse to frame characters at 45mm Three-Quarter / Cowboy Shot scale (filling 75% of the frame height at 0-degree chest level)
        c = im.crop((int(w * 0.14), int(h * 0.01), int(w * 0.86), int(h * 0.70))).resize((360, 910), Image.Resampling.LANCZOS)
        c = ImageEnhance.Brightness(c).enhance(br)
        actors_3q[k] = (c, y_off)

    # Plate 1: Wife's Family Faction (LEFT SIDE: Gia Huy, Bà Tuyền, Ngọc Lan - Mid-Thigh Up)
    trio_wife_3q = Image.new("RGB", (1080, 960), (242, 236, 226))
    for idx, k in enumerate(["huy", "tuyen", "lan"]):
        im_c, y_off = actors_3q[k]
        trio_wife_3q.paste(im_c, (idx * 360, y_off))
    trio_wife_3q.save(os.path.join(p.REFS_DIR, "rpng_3q_wife_trio.png"), "PNG")

    # Plate 2: Husband's Family Faction (RIGHT SIDE: Minh Khang, Ông Hòa, Bà Mai - Mid-Thigh Up)
    trio_husband_3q = Image.new("RGB", (1080, 960), (242, 236, 226))
    for idx, k in enumerate(["khang", "hoa", "mai"]):
        im_c, y_off = actors_3q[k]
        trio_husband_3q.paste(im_c, (idx * 360, y_off))
    trio_husband_3q.save(os.path.join(p.REFS_DIR, "rpng_3q_husband_trio.png"), "PNG")

    # Plate 3: 0-Degree Chest/Eye-Level Banquet Hall Background (rpng_banquet_chestlevel.png)
    # Uses eye-level champagne-cream wainscoting wall & warm sconces from rpng_loc_banquet.png (ZERO high-angle long table!)
    bg_wall = Image.open(os.path.join(p.REFS_DIR, "rpng_loc_banquet.png")).convert("RGB").resize((540, 960), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(bg_wall)
    # Draw a subtle horizontal white-tablecloth edge ONLY at the bottom 18% (y=790..960) so the table never dominates the vertical frame!
    draw.rectangle([0, 795, 540, 804], fill=(225, 218, 206))
    draw.rectangle([0, 804, 540, 960], fill=(246, 243, 238))
    bg_wall.save(os.path.join(p.REFS_DIR, "rpng_banquet_chestlevel.png"), "PNG")

    # Plate 4: Mutual-Eyeline Duo Reference for Scene 09 (Minh Khang on LEFT + Ngọc Lan on RIGHT)
    im_khang = Image.open(os.path.join(p.REFS_DIR, "rpng_actor_khang.png")).convert("RGB").resize((540, 960), Image.Resampling.LANCZOS)
    im_lan   = Image.open(os.path.join(p.REFS_DIR, "rpng_actor_lan.png")).convert("RGB").resize((540, 960), Image.Resampling.LANCZOS)
    # Flip Ngọc Lan horizontally if needed so her slight head turn angles toward the LEFT (toward Minh Khang!)
    im_lan_facing_left = im_lan.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    duo_s09 = Image.new("RGB", (1080, 960), (242, 236, 226))
    duo_s09.paste(im_khang, (0, 0))
    duo_s09.paste(im_lan_facing_left, (540, 0))
    duo_s09.save(os.path.join(p.REFS_DIR, "rpng_duo_s09_eyelock.png"), "PNG")

    p.log("✅ Saved rpng_3q_wife_trio.png, rpng_3q_husband_trio.png, rpng_banquet_chestlevel.png, and rpng_duo_s09_eyelock.png!")

CHEST_LEVEL_45MM_MASTER_HEADER = (
    "Photorealistic 9:16 vertical High-Key Commercial Short-Drama 45mm CHEST-LEVEL 3/4 DIAGONAL THREE-QUARTER 6-CHARACTER MASTER SHOT "
    "(camera positioned strictly at 1m40 human chest/eye height with 0-DEGREE HORIZONTAL TILT looking straight across the room — "
    "ABSOLUTE BAN ON HIGH-ANGLE OR TOP-DOWN CEILING CAMERA: NEVER shoot from above looking down at the table surface). "
    "FRAMING & TABLE RATIO LOCK: Frame ALL 6 MAIN CHARACTERS from MID-THIGH / KNEE UP (Three-Quarter Cowboy Master Shot, characters stand tall filling 75% of the vertical 9:16 frame height at 1:1 human proportions). "
    "The horizontal white banquet table edge sits ONLY in the lower 20% foreground of the frame (NEVER show a long top-down trapezoidal table stretching vertically down the center of the frame). "
    "MANDATORY 6-CHARACTER SPATIAL GEOGRAPHY & MUTUAL EYE-TO-EYE LOCK: Show all 3 wealthy wife-family members from Reference Image #1 on the LEFT side facing right across the lower table edge directly into the eyes of all 3 husband-family members from Reference Image #2 on the RIGHT side facing left (all 6 people looking directly at each other across the room, 0% looking at the camera). "
    "Bright champagne-cream classical wall with warm crystal sconces at eye level matching Reference Image #3. "
    "STRICT ZERO-TEXT RULE: 0% text, 0% letters, 0% subtitles, 0% captions, 0% logos or watermarks anywhere. "
)

FIVE_SCENE_UPDATES = [
    # 1. SCENE 01: Chest-Level 3/4 Diagonal 45mm 6-Character Master Shot (0° tilt) + Bà Tuyền knocking gift basket off the lower table edge
    (1, 1,
     [("rpng_3q_wife_trio.png", "Reference Image #1 — 3 Nhân vật Phe Nhà Vợ Bên Trái (Gia Huy, Bà Tuyền, Ngọc Lan - Khung 3/4 Đùi Lên)"),
      ("rpng_3q_husband_trio.png", "Reference Image #2 — 3 Nhân vật Phe Nhà Chồng Bên Phải (Minh Khang, Ông Hòa, Bà Mai - Khung 3/4 Đùi Lên)"),
      ("rpng_banquet_chestlevel.png", "Reference Image #3 — Tường Sảnh Tiệc Kem Sáng Ngang Tầm Mắt 0 Độ")],
     CHEST_LEVEL_45MM_MASTER_HEADER +
     f"SCENE 01 CHEST-LEVEL OPENING HOOK: On the LEFT behind the lower foreground table edge stand {f.DESC_WIFE_TRIO} framed from mid-thigh up, with Bà Tuyền in the lead glaring directly across into the eyes of Ông Hòa and Bà Mai on the right while forcefully sweeping her right hand to knock a rustic woven bamboo countryside gift basket (containing oranges, green bananas, and a brown kraft-paper lotus tea packet) flying off the lower foreground table edge! Directly opposite on the RIGHT stand {f.DESC_HUSBAND_TRIO} framed from mid-thigh up, looking directly back at Bà Tuyền and reaching out in startled shock as the basket falls. Camera is 100% level at chest/eye height (0-degree tilt).",
     (0.0, 0.04, 0.72, 0.76),
     "In this 45mm Chest-Level (0-degree horizontal tilt) 6-character Three-Quarter Master shot, ONLY Bà Tuyền on the left glares directly across into the eyes of Ông Hòa and Bà Mai on the right while forcefully sweeping her hand after knocking the bamboo gift basket off the table edge and speaking coldly; Gia Huy, Ngọc Lan, Minh Khang, Ông Hòa, and Bà Mai keep their lips 100% sealed shut."),

    # 2. SCENE 07: Chest-Level 3/4 Diagonal 45mm 6-Character Master Shot (0° tilt) around the lower foreground blueprint counter
    (7, 3,
     [("rpng_3q_wife_trio.png", "Reference Image #1 — 3 Nhân vật Phe Nhà Vợ Bên Trái (Gia Huy, Bà Tuyền, Ngọc Lan - Khung 3/4 Đùi Lên)"),
      ("rpng_3q_husband_trio.png", "Reference Image #2 — 3 Nhân vật Phe Nhà Chồng Bên Phải (Minh Khang, Ông Hòa, Bà Mai - Khung 3/4 Đùi Lên)"),
      ("rpng_banquet_chestlevel.png", "Reference Image #3 — Tường Sảnh Tiệc Kem Sáng Ngang Tầm Mắt 0 Độ")],
     CHEST_LEVEL_45MM_MASTER_HEADER +
     f"SCENE 07 CHEST-LEVEL ACT 2 MASTER: Across the lower foreground table edge (occupying only the bottom 20% of the vertical frame) rest a white architectural floorplan sheet (pure geometric lines only, 0% text), a plain unbranded dark brown leather folder (100% blank cover, 0% gold letters), and a rectangular wooden timber sample block. On the LEFT stand {f.DESC_WIFE_TRIO} framed from mid-thigh up, with Ngọc Lan resting one hand on the blank leather folder, raising a champagne flute at chest height, and locking her eyes directly onto Minh Khang and Ông Hòa on the right. Directly opposite on the RIGHT stand {f.DESC_HUSBAND_TRIO} framed from mid-thigh up looking directly back at Ngọc Lan. Camera is strictly at 0-degree horizontal eye/chest level (NO high-angle top-down table view).",
     (0.04, 0.03, 0.76, 0.76),
     "In this 45mm Chest-Level (0-degree horizontal tilt) 6-character Three-Quarter Master shot, ONLY Ngọc Lan on the left locks her gaze directly across at Minh Khang and Ông Hòa on the right while raising her champagne flute and speaking boastfully (0% camera tilt, 0% subtitles or text on screen); Bà Tuyền, Gia Huy, Minh Khang, Ông Hòa, and Bà Mai keep their lips 100% sealed shut."),

    # 3. SCENE 09: 60mm Eye-Level 3/4 Confrontation Two-Shot + STRICT MUTUAL EYELINE LOCK (Ngọc Lan turns 45° left to look directly into Minh Khang's eyes!)
    (9, 11,
     [("rpng_duo_s09_eyelock.png", "Reference Image #1 — Minh Khang (Trái) & Đặng Ngọc Lan (Phải - Quay mặt 45 độ sang trái nhìn thẳng vào mắt Minh Khang)"),
      ("rpng_banquet_chestlevel.png", "Reference Image #2 — Tường Sảnh Tiệc Kem Sáng Ngang Tầm Mắt 0 Độ")],
     "Photorealistic 9:16 vertical High-Key Commercial Short-Drama 60mm f/2.0 Eye-Level Waist-Up Confrontation Two-Shot (ReelShort / Douyin commercial drama visual style). "
     "FRAMING & SCALE LOCK: Frame both characters strictly from WAIST / HIP BELT UP filling 78% of the vertical frame height at 0-degree horizontal eye level, with the white architectural blueprint counter edge visible at the bottom foreground. "
     "CRITICAL MUTUAL EYELINE LOCK (100% EYE-TO-EYE CONFRONTATION): "
     "On the LEFT stands the 35-year-old handsome architect (Minh Khang, LEFT of Reference Image #1, in dark navy suit with emerald satin lapels and bow tie) turned 45 degrees toward the right, looking intensely straight into his wife's eyes. "
     "On the RIGHT stands the 32-year-old haughty wealthy wife (Ngọc Lan, RIGHT of Reference Image #1, long straight dark hair, dark navy silk button-down blouse and charcoal tailored trousers with thin gold belt) — "
     "NGỌC LAN MUST TURN HER HEAD AND SHOULDERS 45 DEGREES TOWARD MINH KHANG ON THE LEFT AND LOCK A DIRECT, PIERCING EYE-TO-EYE GAZE STRAIGHT INTO MINH KHANG'S EYES while pointing her right hand proudly to her own chest (ABSOLUTE BAN ON LOOKING FORWARD AT THE CAMERA OR LOOKING UP INTO EMPTY AIR). "
     "Bright high-key studio softbox commercial lighting with f/2.0 creamy bokeh champagne-cream banquet wall behind them matching Reference Image #2. "
     "All mouths naturally closed at 0.0s. STRICT ZERO-TEXT RULE: 0% text, 0% letters, 0% subtitles, 0% watermarks anywhere.",
     (0.24, 0.03, 0.98, 0.76),
     "In this 60mm Eye-Level Waist-Up Confrontation Two-Shot, Ngọc Lan on the right keeps her head and eyes turned 45 degrees toward the left LOCKED DIRECTLY INTO MINH KHANG'S EYES (never looking at the camera or empty air) while pointing her hand to her chest and speaking with cold ungrateful arrogance; Minh Khang on the left looks directly back into her eyes with his lips 100% sealed shut."),

    # 4. SCENE 12: Chest-Level / Subtle Low-Angle (+8°) 3/4 Diagonal 45mm 6-Character Master Shot (Bà Tuyền pointing toward the back kitchen doorway)
    (12, 2,
     [("rpng_3q_wife_trio.png", "Reference Image #1 — 3 Nhân vật Phe Nhà Vợ Bên Trái (Gia Huy, Bà Tuyền, Ngọc Lan - Khung 3/4 Đùi Lên)"),
      ("rpng_3q_husband_trio.png", "Reference Image #2 — 3 Nhân vật Phe Nhà Chồng Bên Phải (Minh Khang, Ông Hòa, Bà Mai - Khung 3/4 Đùi Lên)"),
      ("rpng_banquet_chestlevel.png", "Reference Image #3 — Tường Sảnh Tiệc Kem Sáng & Lối Vào Hành Lang Bếp Sau")],
     CHEST_LEVEL_45MM_MASTER_HEADER +
     f"SCENE 12 CHEST-LEVEL / SUBTLE LOW-ANGLE (+8 DEGREES) BANISHMENT MASTER: Camera is positioned at chest height (NEVER high-angle top-down) showing the lower edge of the white banquet table in the bottom 18% foreground and an open doorway leading to the service kitchen corridor in the background wall. On the LEFT stand {f.DESC_WIFE_TRIO} framed from mid-thigh up, with Bà Tuyền glaring directly across into the eyes of Ông Hòa and Bà Mai on the right while extending her right arm pointing commandingly toward the back kitchen corridor. On the RIGHT stand {f.DESC_HUSBAND_TRIO} framed from mid-thigh up facing Bà Tuyền in tense confrontation. All 6 characters are tall and clearly visible from mid-thigh up.",
     (0.04, 0.03, 0.76, 0.76),
     "In this 45mm Chest-Level 6-character Three-Quarter Master shot, ONLY Bà Tuyền on the left glares directly across into the eyes of Ông Hòa and Bà Mai on the right while pointing her arm commandingly toward the back kitchen doorway and speaking cruelly; Ngọc Lan, Gia Huy, Minh Khang, Ông Hòa, and Bà Mai keep their lips 100% sealed shut."),

    # 5. SCENE 17: 60mm Subtle Low-Angle (+10°) Confrontation Two-Shot + STRICT EYELINE LOCK (Bà Tuyền & Ngọc Lan turned 45° glaring directly at Minh Khang & his parents)
    (17, 10,
     [("rpng_duo_tuyen_lan.png", "Reference Image #1 — Bà Đặng Bích Tuyền (Trái) & Đặng Ngọc Lan (Phải)"),
      ("rpng_banquet_chestlevel.png", "Reference Image #2 — Tường Sảnh Tiệc Kem Sáng Ngang Tầm Mắt")],
     "Photorealistic 9:16 vertical High-Key Commercial Short-Drama 60mm f/2.0 Subtle Low-Angle (+10 degrees upward tilt from chest height) Waist-Up Confrontation Two-Shot. "
     "FRAMING & SCALE LOCK: Frame Bà Tuyền (LEFT of Reference Image #1, in burgundy-red lace áo dài and white pearl necklace) and Ngọc Lan (RIGHT of Reference Image #1, in dark navy silk blouse with arms folded) strictly from WAIST UP filling 78% of the vertical frame height. "
     "STRICT EYELINE LOCK TOWARD CONFRONTATION TARGET: Both Bà Tuyền and Ngọc Lan turn their heads and gaze 35 degrees toward the left to glare directly into the eyes of Minh Khang and his parents across the hall (0% looking into the camera lens, 0% blank upward stare), as Bà Tuyền places one hand on her waist and points her other arm furiously toward the main villa exit door. "
     "Bright high-key commercial lighting with f/2.0 bokeh champagne-cream banquet background matching Reference Image #2. "
     "All mouths naturally closed at 0.0s. STRICT ZERO-TEXT RULE: 0% text, 0% letters, 0% subtitles anywhere.",
     (0.0, 0.03, 0.74, 0.75),
     "In this 60mm Subtle Low-Angle Waist-Up Confrontation Two-Shot, Bà Tuyền on the left keeps her fierce glare locked toward Minh Khang across the room while pointing furiously toward the exit door and shouting; Ngọc Lan on the right glares in the exact same direction with her arms folded and her lips 100% sealed shut.")
]

def run_5_scene_angle_and_eyeline_update():
    build_chestlevel_3q_refs()
    p.configure_5_workers()

    p.log("=== STEP 1: GENERATING 5 UPDATED KEYFRAMES (CẢNH 01, 07, 12 CHEST-LEVEL 45MM 3/4 MASTER + CẢNH 09, 17 EYELINE LOCK) ===")
    conn = sqlite3.connect(p.DB_PATH)
    cur = conn.cursor()
    cur.execute("UPDATE tasks SET status='draft' WHERE status IN ('queued', 'running', 'error')")
    cur.execute("DELETE FROM tasks WHERE name LIKE 'T01-EYELOCK-%'")
    now = time.time()

    for sc_idx, acc_id, refs_list, kf_prompt, _, _ in FIVE_SCENE_UPDATES:
        t_name = f"T01-EYELOCK-KF-S{sc_idx:02d}"
        refs_json = json.dumps([{"file": fn, "name": lbl} for fn, lbl in refs_list], ensure_ascii=False)
        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'image', ?, '9:16', 1, ?, 'queued', 0, 'Đang tạo Keyframe chuẩn Góc máy & Ánh mắt...', ?, 0, ?, ?)
        """, (sc_idx, t_name, kf_prompt, refs_json, acc_id, now, now))
    conn.commit()
    conn.close()

    kf_rows = p.wait_for_db_tasks("T01-EYELOCK-KF-S%")
    crop_lookup = {item[0]: item[4] for item in FIVE_SCENE_UPDATES}

    for tid, name, status, outputs_json in kf_rows:
        outs = json.loads(outputs_json or "[]")
        if outs and os.path.exists(outs[0].get("path", "")):
            sc_idx = int(name.split("-S")[1])
            out_a = os.path.join(p.STORYBOARD_DIR, f"Canh_{sc_idx:02d}_CamA_KhongGian.png")
            shutil.copy2(outs[0]["path"], out_a)
            shutil.copy2(outs[0]["path"], os.path.join(p.EP1_KF_DIR, f"SHOT_{sc_idx:02d}_muse.png"))
            shutil.copy2(outs[0]["path"], os.path.join(p.EP1_KF_DIR, f"SHOT_{sc_idx:02d}_9x16_preview.png"))

            # Also update Cam B Axial Punch-In preview keyframe from the new Cam A keyframe!
            lp, tp, rp, bp = crop_lookup[sc_idx]
            im_a = Image.open(out_a).convert("RGB")
            w_a, h_a = im_a.size
            crop_b = im_a.crop((int(w_a * lp), int(h_a * tp), int(w_a * rp), int(h_a * bp))).resize((540, 960), Image.Resampling.LANCZOS)
            crop_b.save(os.path.join(p.STORYBOARD_DIR, f"Canh_{sc_idx:02d}_CamB_CanCanh_OTS.png"), "PNG")
            p.log(f"✅ Saved Chest-Level / Eyeline-Locked Keyframes (Cam A + Cam B) for Scene {sc_idx:02d}")

    # Save a 5-panel Keyframe Preview Sheet for immediate visual audit
    w, h = 240, 426
    kf_sheet = Image.new("RGB", (5 * w, h + 32), (18, 18, 24))
    draw = ImageDraw.Draw(kf_sheet)
    for idx, sc in enumerate([1, 7, 9, 12, 17]):
        p_img = os.path.join(p.STORYBOARD_DIR, f"Canh_{sc:02d}_CamA_KhongGian.png")
        im = Image.open(p_img).convert("RGB").resize((w - 6, h), Image.Resampling.LANCZOS)
        kf_sheet.paste(im, (idx * w + 3, 28))
        lbl = f"CANH {sc:02d} (45mm 0°)" if sc in (1, 7, 12) else f"CANH {sc:02d} (Eye-Lock)"
        draw.text((idx * w + 8, 6), lbl, fill=(100, 255, 160) if sc in (1, 7, 12) else (255, 220, 100))
    kf_sheet.save(os.path.join(p.ARTIFACT_DIR, "preview_5_angle_eyeline_keyframes.jpg"), quality=82)

    # Also update preview_4_master_wides.jpg and Bang_Storyboard_Tap01_RPNG_Phan1/2.jpg
    mw_sheet = Image.new("RGB", (4 * 270, 480), (20, 20, 25))
    for idx, sc in enumerate([1, 7, 12, 19]):
        p_img = os.path.join(p.STORYBOARD_DIR, f"Canh_{sc:02d}_CamA_KhongGian.png")
        im = Image.open(p_img).convert("RGB").resize((266, 480), Image.Resampling.LANCZOS)
        mw_sheet.paste(im, (idx * 270 + 2, 0))
    mw_sheet.save(os.path.join(p.ARTIFACT_DIR, "preview_4_master_wides.jpg"), quality=82)

    w_s, h_s = 270, 480
    pairs = [(i, os.path.join(p.STORYBOARD_DIR, f"Canh_{i:02d}_CamA_KhongGian.png"), os.path.join(p.STORYBOARD_DIR, f"Canh_{i:02d}_CamB_CanCanh_OTS.png")) for i in range(1, 21)]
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
            lbl_a = "45mm CANH TOAN NGANG NGUC" if sc_idx in (1, 7, 12) else ("35mm CANH TOAN SAN DEM" if sc_idx == 19 else "60mm Trung Canh Khoa Mat")
            draw.text((x_a + 8, y_top + 8), f"CANH {sc_idx:02d} - {lbl_a}", fill=(100, 255, 160) if sc_idx in (1, 7, 12, 19) else (100, 230, 255))
            draw.text((x_b + 8, y_top + 8), f"CANH {sc_idx:02d} - CAM B (85mm Day Can)", fill=(255, 220, 100))
        for dst_dir in [p.STORYBOARD_DIR, p.ARTIFACT_DIR]:
            sheet.save(os.path.join(dst_dir, f"Bang_Storyboard_Tap01_RPNG_Phan{part_no}.jpg"), quality=92)

    p.log("=== STEP 2: RENDERING 5 UPDATED VIDEOS (CẢNH 01, 07, 09, 12, 17) IN PARALLEL ACROSS 5 WORKERS ===")
    conn = sqlite3.connect(p.DB_PATH)
    cur = conn.cursor()
    beats_lookup = {b[0]: b for b in p.EP1_LITERARY_20_BEATS}
    now = time.time()

    for sc_idx, acc_id, _, _, _, vid_motion in FIVE_SCENE_UPDATES:
        _, spk_key, lit_line, _, _, _ = beats_lookup[sc_idx]
        _, spk_desc, voice_desc = p.VOICE_PROFILES[spk_key]
        kf_src = os.path.join(p.STORYBOARD_DIR, f"Canh_{sc_idx:02d}_CamA_KhongGian.png")
        ref_fn = f"rpng_eyelock_s{sc_idx:02d}_kf.png"
        shutil.copy2(kf_src, os.path.join(p.REFS_DIR, ref_fn))

        r_th = cur.execute("SELECT thread_url FROM tasks WHERE name=? ORDER BY id DESC LIMIT 1", (f"T01-EYELOCK-KF-S{sc_idx:02d}",)).fetchone()
        t_url = r_th[0] if (r_th and r_th[0]) else None

        vid_prompt = (
            "Photorealistic live-action 9:16 vertical High-Key Commercial Short-Drama video (ReelShort / Douyin commercial drama style). "
            "CRITICAL NO-SUBTITLES & NO-TEXT LOCK: NEVER draw, render, or overlay ANY subtitles, captions, text, letters, or words at the bottom of the frame or anywhere on screen (100% clean cinema picture, 0% burned-in subtitles). "
            "STATIC LOCKED CAMERA & STRICT EYELINE LOCK: Keep the camera 100% stationary at the exact chest/eye-level framing of the opening image (do NOT tilt down to the table, do NOT zoom into objects). "
            "The speaker MUST keep their eyes locked directly onto the person they are speaking to across the frame (0% looking into the camera lens, 0% staring up into empty air). "
            f"Subtle natural acting movement: {vid_motion} "
            f"MANDATORY AUDIBLE VIETNAMESE SPEECH & IMMEDIATE LIP-SYNC ONSET AT 0.08s: Starting immediately at 0.08s at a natural Vietnamese drama speaking pace (1.0x natural tempo), ONLY {spk_desc} MUST visibly open their mouth and speak out loud with exact 1-to-1 Vietnamese lip-sync in a {voice_desc}: \"{lit_line}\" "
            "Immediately after the final syllable, the speaker closes their mouth cleanly. "
            "STRICT SILENT-LISTENER MOUTH LOCK: Every other person visible in the frame MUST keep their lips 100% FIRMLY SEALED SHUT and motionless from 0.0s to the end of the clip. "
            "Clear loud spoken dialogue voice and quiet room tone only; no background music."
        )
        refs_json = json.dumps([{"file": ref_fn, "name": f"Khung mở Chuẩn Góc Máy & Ánh Mắt Cảnh {sc_idx:02d} (0.0s Exact First Frame)"}], ensure_ascii=False)
        t_name = f"T01-EYELOCK-VID-S{sc_idx:02d}"
        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, thread_url, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'video', ?, '9:16', 1, ?, 'queued', 0, 'Đang quay Video chuẩn Góc máy & Ánh mắt...', ?, ?, 0, ?, ?)
        """, (sc_idx, t_name, vid_prompt, refs_json, acc_id, t_url, now, now))

    conn.commit()
    conn.close()

    vid_rows = p.wait_for_db_tasks("T01-EYELOCK-VID-S%")
    for tid, name, status, outputs_json in vid_rows:
        outs = json.loads(outputs_json or "[]")
        if outs and os.path.exists(outs[0].get("path", "")):
            sc_idx = int(name.split("-S")[1])
            shutil.copy2(outs[0]["path"], os.path.join(p.LIT_CLIPS_DIR, f"Canh_{sc_idx:02d}_LitV4_Raw.mp4"))
            p.log(f"✅ Saved Updated Video for Scene {sc_idx:02d}!")

    # Make sure Scene 09 uses inclip_punchin (starting with the Two-Shot showing mutual eye contact between Minh Khang and Ngọc Lan, then punching in at the comma pause!)
    for i, b in enumerate(p.EP1_LITERARY_20_BEATS):
        if b[0] == 9:
            p.EP1_LITERARY_20_BEATS[i] = (b[0], b[1], b[2], "inclip_punchin", (0.24, 0.03, 0.98, 0.76), b[5])

    # Step 3: Re-assemble full master MP4
    f.assemble_perfected_master()

if __name__ == "__main__":
    run_5_scene_angle_and_eyeline_update()
