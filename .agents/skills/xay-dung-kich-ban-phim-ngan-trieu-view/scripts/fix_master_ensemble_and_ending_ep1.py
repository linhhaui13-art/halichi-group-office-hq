import os
import sys
import json
import time
import shutil
import struct
import math
import sqlite3
import subprocess
from PIL import Image, ImageEnhance, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"C:\Users\ADMIN\.gemini\antigravity\brain\41be8f08-1ea8-4b2a-89d2-146877eef0f5\scratch")
import run_ep1_literary_v4_production as p

FFMPEG = r"C:\ffmpeg\bin\ffmpeg.exe"

def build_3v3_ensemble_faction_refs():
    """Creates Two 3-Person Full-Body Faction Reference Plates (Wife's Family Trio on Left vs. Husband's Family Trio on Right)
    so 35mm Master Wide Establishing Shots show ALL 6 CHARACTERS in their exact spatial chessboard positions like Anh_Mau_03.png!"""
    p.log("Building 3-vs-3 Full-Cast Ensemble Faction Reference Plates (6 characters total)...")
    FB_FILES = {
        "tuyen": ("actor_wardrobe_clean_2e66e04dab230b23dbd7.png", 1.14, 38),  # 1m63
        "lan":   ("actor_wardrobe_clean_2227faa8f8bf1fd44725.png", 1.15, 22),  # 1m68
        "huy":   ("actor_wardrobe_clean_d1c101ee51c76cde5b0d.png", 1.15,  0),  # 1m82
        "khang": ("actor_wardrobe_clean_07ae48a1d3bee90ea4de.png", 1.15,  6),  # 1m78
        "hoa":   ("actor_wardrobe_clean_ong_hoa_que.png",          1.12, 20),  # 1m70
        "mai":   ("actor_wardrobe_clean_ba_mai_que.png",           1.10, 52),  # 1m58
    }
    actors = {}
    for k, (fn, br, y_off) in FB_FILES.items():
        im = Image.open(os.path.join(p.REFS_DIR, fn)).convert("RGB")
        w, h = im.size
        # Crop full standing figure (0.14..0.86 width, 0.01..0.96 height) -> resize to 360x920
        c = im.crop((int(w * 0.14), int(h * 0.01), int(w * 0.86), int(h * 0.96))).resize((360, 920), Image.Resampling.LANCZOS)
        c = ImageEnhance.Brightness(c).enhance(br)
        actors[k] = (c, y_off)

    # Plate 1: Wife's Family Faction (LEFT SIDE OF BANQUET HALL: Gia Huy + Bà Tuyền + Ngọc Lan)
    trio_wife = Image.new("RGB", (1080, 960), (242, 236, 226))
    for idx, k in enumerate(["huy", "tuyen", "lan"]):
        im_c, y_off = actors[k]
        trio_wife.paste(im_c, (idx * 360, y_off))
    trio_wife.save(os.path.join(p.REFS_DIR, "rpng_trio_wife_faction.png"), "PNG")

    # Plate 2: Husband's Family Faction (RIGHT SIDE OF BANQUET HALL: Minh Khang + Ông Hòa + Bà Mai)
    trio_husband = Image.new("RGB", (1080, 960), (242, 236, 226))
    for idx, k in enumerate(["khang", "hoa", "mai"]):
        im_c, y_off = actors[k]
        trio_husband.paste(im_c, (idx * 360, y_off))
    trio_husband.save(os.path.join(p.REFS_DIR, "rpng_trio_husband_faction.png"), "PNG")
    p.log("✅ Saved rpng_trio_wife_faction.png (Gia Huy, Bà Tuyền, Ngọc Lan) & rpng_trio_husband_faction.png (Minh Khang, Ông Hòa, Bà Mai)!")

DESC_WIFE_TRIO = (
    "the 3 wealthy wife-family members standing together on the LEFT side of the banquet table matching Reference Image #1 "
    "(Gia Huy in navy double-breasted gold-button suit holding a red wine glass, Bà Tuyền in burgundy-red lace áo dài and white pearl necklace in the lead, and Ngọc Lan in dark navy silk blouse and charcoal trousers)"
)
DESC_HUSBAND_TRIO = (
    "the 3 husband-family members standing together on the RIGHT side of the banquet table matching Reference Image #2 "
    "(Minh Khang in dark navy suit with emerald satin lapels and bow tie, Ông Hòa in simple worn grey short-sleeve cotton shirt with zero jacket, and Bà Mai in plain grey short-sleeve blouse with zero jewelry)"
)

ENSEMBLE_35MM_HEADER = (
    "Photorealistic 9:16 vertical High-Key Commercial Short-Drama 35mm High-Angle Full-Cast Ensemble Master Establishing Shot "
    "(camera elevated looking slightly down 18 degrees across the grand banquet hall, exact 6-character spatial chessboard composition style of ReelShort / Douyin commercial drama master establishing shots). "
    "MANDATORY 6-CHARACTER ENSEMBLE & FULL-ROOM GEOGRAPHY: Show ALL 6 MAIN CHARACTERS (all 3 people from Reference Image #1 on the LEFT side + all 3 people from Reference Image #2 on the RIGHT side = 6 people total in the room) "
    "standing at realistic 1:1 human height proportions inside the bright champagne-cream luxury banquet hall with glowing crystal chandeliers and polished marble floor matching Reference Image #3, "
    "so the viewer clearly sees every character's exact spatial position in the room before any medium close-up cut. "
    "STRICT ZERO-TEXT RULE: 0% text, 0% letters, 0% subtitles, 0% captions, 0% logos or watermarks anywhere on the image or props. "
)

ENSEMBLE_COURTYARD_HEADER = (
    "Photorealistic 9:16 vertical High-Key Commercial Short-Drama 35mm Exterior Nighttime 4-Character Master Establishing Shot. "
    "MANDATORY 4-CHARACTER EXTERIOR SPATIAL GEOGRAPHY: Show the ENTIRE grand illuminated stone villa facade and porch steps in the background, the wide stone courtyard, and a sleek glossy black luxury sedan parked in the courtyard matching Reference Image #3. "
    "Beside the open black luxury sedan in the courtyard foreground stand ALL 3 departing husband-family members from Reference Image #1 (Ông Hòa on the phone, Bà Mai holding the bamboo gift basket, and Minh Khang holding the car door), "
    "while in the background on the illuminated villa porch steps stands Ngọc Lan (Reference Image #2) watching them from a distance. "
    "STRICT ZERO-TEXT RULE: 0% text, 0% letters, 0% subtitles, 0% logos or watermarks anywhere. "
)

ENSEMBLE_4_MASTER_SPECS = [
    # SCENE 01: All 6 characters in the Grand Banquet Hall + Gift basket crashed on the marble floor
    (1, 1,
     [("rpng_trio_wife_faction.png", "Reference Image #1 — 3 Nhân vật Phe Nhà Vợ Bên Trái (Gia Huy, Bà Tuyền, Ngọc Lan)"),
      ("rpng_trio_husband_faction.png", "Reference Image #2 — 3 Nhân vật Phe Nhà Chồng Bên Phải (Minh Khang, Ông Hòa, Bà Mai)"),
      ("rpng_master_banquet_full.png", "Reference Image #3 — Toàn cảnh Đại Sảnh Tiệc Biệt Thự Họ Đặng")],
     ENSEMBLE_35MM_HEADER +
     f"SCENE 01 OPENING HOOK GEOGRAPHY: Around the white banquet table in the center of the grand hall, on the LEFT stand {DESC_WIFE_TRIO}, with Bà Tuyền stepping forward having just forcefully swept her hand across the table edge to knock the rustic woven bamboo countryside gift basket crashing down onto the polished marble floor (oranges, green bananas, and brown kraft-paper lotus tea packet scattered around the overturned bamboo basket on the floor). Across from them on the RIGHT stand {DESC_HUSBAND_TRIO} looking down in startled shock at the fallen gift basket on the floor. All 6 characters are clearly visible in their Left-vs-Right spatial positions.",
     "In this 35mm 6-character Master Wide shot of the grand banquet hall, Bà Tuyền on the left forcefully sweeps her hand after knocking the bamboo gift basket onto the marble floor and speaks coldly; Gia Huy, Ngọc Lan, Minh Khang, Ông Hòa, and Bà Mai remain in their exact positions with their lips 100% sealed shut."),

    # SCENE 07: All 6 characters around the Grand Project Display Table (ZERO text on folder or screen!)
    (7, 3,
     [("rpng_trio_wife_faction.png", "Reference Image #1 — 3 Nhân vật Phe Nhà Vợ Bên Trái (Gia Huy, Bà Tuyền, Ngọc Lan)"),
      ("rpng_trio_husband_faction.png", "Reference Image #2 — 3 Nhân vật Phe Nhà Chồng Bên Phải (Minh Khang, Ông Hòa, Bà Mai)"),
      ("rpng_master_banquet_full.png", "Reference Image #3 — Toàn cảnh Đại Sảnh Tiệc & Bàn Dự Án 50 Tỷ")],
     ENSEMBLE_35MM_HEADER +
     f"SCENE 07 ACT 2 SPATIAL GEOGRAPHY: Around the grand central banquet and architectural display table where a white architectural floorplan drawing (pure geometric lines only, 0% text), a plain unbranded dark brown leather folder (100% blank cover, 0% gold letters, 0% emblem), and a rectangular wooden timber sample block rest on the white tablecloth. On the LEFT side of the table stand {DESC_WIFE_TRIO}, with Ngọc Lan resting one hand on the blank leather folder and raising a champagne glass. Directly opposite on the RIGHT side of the table stand {DESC_HUSBAND_TRIO} (Minh Khang, Ông Hòa, Bà Mai) watching in tense confrontation. All 6 characters are clearly visible in the hall.",
     "In this 35mm 6-character Master Wide shot of the grand banquet table, ONLY Ngọc Lan on the left raises her champagne flute and speaks boastfully with a locked camera frame (NO camera tilt down, 0% subtitles or text on screen); Bà Tuyền, Gia Huy, Minh Khang, Ông Hòa, and Bà Mai keep their lips 100% sealed shut."),

    # SCENE 12: All 6 characters in Deep-Space Banquet Hall with Bà Tuyền pointing toward the Back Kitchen Corridor
    (12, 2,
     [("rpng_trio_wife_faction.png", "Reference Image #1 — 3 Nhân vật Phe Nhà Vợ Bên Trái (Gia Huy, Bà Tuyền, Ngọc Lan)"),
      ("rpng_trio_husband_faction.png", "Reference Image #2 — 3 Nhân vật Phe Nhà Chồng Bên Phải (Minh Khang, Ông Hòa, Bà Mai)"),
      ("rpng_master_banquet_full.png", "Reference Image #3 — Toàn cảnh Đại Sảnh Tiệc & Hành Lang Bếp Sau")],
     ENSEMBLE_35MM_HEADER +
     f"SCENE 12 DEEP-SPACE BANISHMENT GEOGRAPHY: A 35mm High-Angle 6-character Master Wide shot showing the grand banquet table in the foreground and the back corridor leading to the service kitchen in the distance. On the LEFT side stand {DESC_WIFE_TRIO} (Bà Tuyền, Ngọc Lan, Gia Huy), with Bà Tuyền extending her right arm straight out pointing commandingly toward the back kitchen corridor. On the RIGHT side stand {DESC_HUSBAND_TRIO} (Minh Khang standing beside Ông Hòa and Bà Mai) facing the humiliation together. All 6 characters are clearly visible in the grand room.",
     "In this 35mm 6-character Master Wide shot of the grand banquet hall, ONLY Bà Tuyền on the left extends her arm pointing commandingly toward the back kitchen corridor and speaks cruelly; Ngọc Lan, Gia Huy, Minh Khang, Ông Hòa, and Bà Mai keep their lips 100% sealed shut."),

    # SCENE 19: All 4 characters in the Nighttime Villa Courtyard (Ông Hòa, Bà Mai, Minh Khang by the black car + Ngọc Lan on the villa porch steps behind)
    (19, 10,
     [("rpng_trio_husband_faction.png", "Reference Image #1 — Gia đình Minh Khang, Ông Hòa, Bà Mai bên xe sang"),
      ("rpng_fb_lan.png", "Reference Image #2 — Đặng Ngọc Lan đứng trên bậc thềm sảnh biệt thự phía sau"),
      ("rpng_master_courtyard_full.png", "Reference Image #3 — Toàn cảnh Sân Cổng Đêm Biệt Thự & Xe Sedan Đen")],
     ENSEMBLE_COURTYARD_HEADER +
     "SCENE 19 ACT 4 COURTYARD GEOGRAPHY: In the illuminated stone courtyard foreground beside the sleek black luxury sedan, Ông Hòa (in his simple worn grey cotton shirt) stands tall pressing a black smartphone to his ear with supreme hidden-chairman authority, flanked by Bà Mai (cradling the woven bamboo gift basket) and Minh Khang (standing by the open car door). Further back on the warm-lit stone steps of the villa porch stands Ngọc Lan (Reference Image #2) looking out toward the courtyard, establishing the exact spatial positions for both Scene 19 and Scene 20.",
     "In this 35mm 4-character Exterior Master Wide shot of the nighttime villa courtyard, ONLY Ông Hòa beside the black luxury sedan speaks aloud into his smartphone with supreme chairman authority; Bà Mai, Minh Khang, and Ngọc Lan on the porch behind keep their lips 100% sealed shut.")
]

def find_clean_speech_bounds(mp4_path, is_final_scene=False):
    """Detects exact speech onset, mid-sentence comma pause, and true sentence completion (stopping at the first >=0.65s post-speech silence gap so trailing noise at 9.8s is never included!)."""
    cmd = [FFMPEG, "-v", "error", "-i", mp4_path, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    if not raw or len(raw) < 1600:
        return 0, 0.2, 2.5, 5.5
    samples = struct.unpack(f"<{len(raw)//2}h", raw)
    win = 800  # 50ms
    rms = [math.sqrt(sum(x * x for x in samples[i:i + win]) / float(win)) for i in range(0, len(samples) - win, win)]
    sorted_r = sorted(rms)
    nf = sorted_r[int(len(sorted_r) * 0.20)]
    pk = sorted_r[int(len(sorted_r) * 0.92)]
    mx = int(max(rms))

    th = max(nf * 3.0, pk * 0.34, 1600.0)
    active = [i for i, r in enumerate(rms) if r >= th]
    if not active:
        th = max(nf * 2.2, pk * 0.26, 1000.0)
        active = [i for i, r in enumerate(rms) if r >= th]
    valid = [i for i in active if (i + 1 in active or i - 1 in active)] or active

    i_start = valid[0]
    # Only stop before a trailing noise spike if there is >= 1.25s (25 windows) of continuous silence AFTER at least 5.0s of active speech!
    i_end = valid[0]
    for idx in valid:
        if (idx - i_end) > 25 and (i_end - i_start) >= int(5.0 / 0.05):
            break
        if (idx - i_start) <= int(7.2 / 0.05):
            i_end = idx

    span = max(8, i_end - i_start)
    s_low  = i_start + int(span * 0.34)
    s_high = i_start + int(span * 0.64)
    min_idx = (s_low + s_high) // 2
    min_val = 1e9
    for idx in range(s_low, max(s_low + 1, s_high)):
        v = sum(rms[max(0, idx - 1):min(len(rms), idx + 2)]) / 3.0
        if v < min_val:
            min_val = v
            min_idx = idx

    # Include +0.18s pre-speech and +0.35s post-speech (+1.75s for Scene 20 final cliffhanger hold!) so xfade never swallows syllables and the ending never feels cut off!
    pre_pad  = 0.18
    post_pad = 1.75 if is_final_scene else 0.34
    t_s = round(max(0.0, i_start * 0.05 - pre_pad), 3)
    t_c = round(min_idx * 0.05, 3)
    t_e = round(min(9.95, (i_end + 1) * 0.05 + post_pad), 3)
    return mx, t_s, t_c, t_e

def run_ensemble_master_update():
    build_3v3_ensemble_faction_refs()
    p.configure_5_workers()

    # 1. Generate the 4 Full-Cast Ensemble 35mm Master Keyframes (Cảnh 01, 07, 12, 19)
    p.log("=== STEP 1: GENERATING 4 FULL-CAST (6-CHARACTER) 35MM MASTER KEYFRAMES (CẢNH 01, 07, 12, 19) ===")
    conn = sqlite3.connect(p.DB_PATH)
    cur = conn.cursor()
    cur.execute("UPDATE tasks SET status='draft' WHERE status IN ('queued', 'running', 'error')")
    cur.execute("DELETE FROM tasks WHERE name LIKE 'T01-ENS35-%'")
    now = time.time()

    for sc_idx, acc_id, refs_list, kf_prompt, _ in ENSEMBLE_4_MASTER_SPECS:
        t_name = f"T01-ENS35-KF-S{sc_idx:02d}"
        refs_json = json.dumps([{"file": fn, "name": lbl} for fn, lbl in refs_list], ensure_ascii=False)
        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'image', ?, '9:16', 1, ?, 'queued', 0, 'Đang tạo Cảnh Toàn 35mm đủ 6 nhân vật...', ?, 0, ?, ?)
        """, (sc_idx, t_name, kf_prompt, refs_json, acc_id, now, now))
    conn.commit()
    conn.close()

    kf_rows = p.wait_for_db_tasks("T01-ENS35-KF-S%")
    for tid, name, status, outputs_json in kf_rows:
        outs = json.loads(outputs_json or "[]")
        if outs and os.path.exists(outs[0].get("path", "")):
            sc_idx = int(name.split("-S")[1])
            out_a = os.path.join(p.STORYBOARD_DIR, f"Canh_{sc_idx:02d}_CamA_KhongGian.png")
            shutil.copy2(outs[0]["path"], out_a)
            shutil.copy2(outs[0]["path"], os.path.join(p.EP1_KF_DIR, f"SHOT_{sc_idx:02d}_muse.png"))
            shutil.copy2(outs[0]["path"], os.path.join(p.EP1_KF_DIR, f"SHOT_{sc_idx:02d}_9x16_preview.png"))
            p.log(f"✅ Saved 6-Character Ensemble Master Keyframe for Scene {sc_idx:02d}")

    # Save updated 4-panel Master Wide preview & Storyboard sheets
    w, h = 270, 480
    mw_sheet = Image.new("RGB", (4 * w, h), (20, 20, 25))
    for idx, sc in enumerate([1, 7, 12, 19]):
        p_img = os.path.join(p.STORYBOARD_DIR, f"Canh_{sc:02d}_CamA_KhongGian.png")
        im = Image.open(p_img).convert("RGB").resize((w - 4, h), Image.Resampling.LANCZOS)
        mw_sheet.paste(im, (idx * w + 2, 0))
    mw_sheet.save(os.path.join(p.ARTIFACT_DIR, "preview_4_master_wides.jpg"), quality=82)

    pairs = [(i, os.path.join(p.STORYBOARD_DIR, f"Canh_{i:02d}_CamA_KhongGian.png"), os.path.join(p.STORYBOARD_DIR, f"Canh_{i:02d}_CamB_CanCanh_OTS.png")) for i in range(1, 21)]
    for part_no, chunk in [(1, pairs[:10]), (2, pairs[10:])]:
        sheet = Image.new("RGB", (4 * w, 5 * (h + 36)), (18, 18, 22))
        draw = ImageDraw.Draw(sheet)
        for idx, (sc_idx, pa, pb) in enumerate(chunk):
            r, pair_col = divmod(idx, 2)
            x_a = (pair_col * 2) * w
            x_b = (pair_col * 2 + 1) * w
            y_top = r * (h + 36)
            ima = Image.open(pa).convert("RGB").resize((w - 6, h), Image.Resampling.LANCZOS)
            imb = Image.open(pb).convert("RGB").resize((w - 6, h), Image.Resampling.LANCZOS)
            sheet.paste(ima, (x_a + 3, y_top + 32))
            sheet.paste(imb, (x_b + 3, y_top + 32))
            lbl_a = "35mm CANH TOAN DU 6 NV" if sc_idx in (1, 7, 12, 19) else "60mm Trung Canh Khoa Khong Gian"
            draw.text((x_a + 8, y_top + 8), f"CANH {sc_idx:02d} - {lbl_a}", fill=(100, 255, 160) if sc_idx in (1, 7, 12, 19) else (100, 230, 255))
            draw.text((x_b + 8, y_top + 8), f"CANH {sc_idx:02d} - CAM B (85mm Day Can)", fill=(255, 220, 100))
        for dst_dir in [p.STORYBOARD_DIR, p.ARTIFACT_DIR]:
            sheet.save(os.path.join(dst_dir, f"Bang_Storyboard_Tap01_RPNG_Phan{part_no}.jpg"), quality=92)

    # 2. Render the 4 Full-Cast Ensemble 35mm Master Videos
    p.log("=== STEP 2: RENDERING 4 FULL-CAST 35MM MASTER VIDEOS (CẢNH 01, 07, 12, 19) WITH STRICT ZERO-SUBTITLE LOCK ===")
    conn = sqlite3.connect(p.DB_PATH)
    cur = conn.cursor()
    beats_lookup = {b[0]: b for b in p.EP1_LITERARY_20_BEATS}
    now = time.time()

    for sc_idx, acc_id, _, _, vid_motion in ENSEMBLE_4_MASTER_SPECS:
        _, spk_key, lit_line, _, _, _ = beats_lookup[sc_idx]
        _, spk_desc, voice_desc = p.VOICE_PROFILES[spk_key]
        kf_src = os.path.join(p.STORYBOARD_DIR, f"Canh_{sc_idx:02d}_CamA_KhongGian.png")
        ref_fn = f"rpng_ens35_s{sc_idx:02d}_kf.png"
        shutil.copy2(kf_src, os.path.join(p.REFS_DIR, ref_fn))

        r_th = cur.execute("SELECT thread_url FROM tasks WHERE name=? ORDER BY id DESC LIMIT 1", (f"T01-ENS35-KF-S{sc_idx:02d}",)).fetchone()
        t_url = r_th[0] if (r_th and r_th[0]) else None

        vid_prompt = (
            "Photorealistic live-action 9:16 vertical High-Key Commercial Short-Drama 35mm Full-Cast Master Wide Establishing video (ReelShort / Douyin commercial drama style). "
            "CRITICAL NO-SUBTITLES & NO-TEXT LOCK: NEVER draw, render, or overlay ANY subtitles, captions, text, letters, or words at the bottom of the frame or anywhere on screen (100% clean cinema picture, 0% burned-in subtitles). "
            "STATIC LOCKED 35MM CAMERA: Keep the camera 100% stationary at the exact 35mm full-room framing of the opening image (do NOT tilt down to the table, do NOT zoom into objects, keep all characters visible in the room). "
            f"Subtle natural acting movement: {vid_motion} "
            f"MANDATORY AUDIBLE VIETNAMESE SPEECH & IMMEDIATE LIP-SYNC ONSET AT 0.08s: Starting immediately at 0.08s at a natural Vietnamese drama speaking pace (1.0x natural tempo), ONLY {spk_desc} MUST visibly open their mouth and speak out loud with exact 1-to-1 Vietnamese lip-sync in a {voice_desc}: \"{lit_line}\" "
            "Immediately after the final syllable, the speaker closes their mouth cleanly. "
            "STRICT SILENT-LISTENER MOUTH LOCK: Every other person visible in the frame MUST keep their lips 100% FIRMLY SEALED SHUT and motionless from 0.0s to the end of the clip. "
            "Clear loud spoken dialogue voice and quiet room tone only; no background music."
        )
        refs_json = json.dumps([{"file": ref_fn, "name": f"Khung mở Toàn Cảnh Đủ 6 NV Cảnh {sc_idx:02d} (0.0s Exact First Frame)"}], ensure_ascii=False)
        t_name = f"T01-ENS35-VID-S{sc_idx:02d}"
        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, thread_url, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'video', ?, '9:16', 1, ?, 'queued', 0, 'Đang quay Video Toàn Cảnh 35mm đủ 6 nhân vật...', ?, ?, 0, ?, ?)
        """, (sc_idx, t_name, vid_prompt, refs_json, acc_id, t_url, now, now))

    conn.commit()
    conn.close()

    vid_rows = p.wait_for_db_tasks("T01-ENS35-VID-S%")
    for tid, name, status, outputs_json in vid_rows:
        outs = json.loads(outputs_json or "[]")
        if outs and os.path.exists(outs[0].get("path", "")):
            sc_idx = int(name.split("-S")[1])
            shutil.copy2(outs[0]["path"], os.path.join(p.LIT_CLIPS_DIR, f"Canh_{sc_idx:02d}_LitV4_Raw.mp4"))
            p.log(f"✅ Saved 6-Character Ensemble Master Video for Scene {sc_idx:02d}!")

def assemble_perfected_master():
    p.log("=== STEP 3: ASSEMBLING 20 SCENES WITH BREATH-PADDED TRANSITIONS & +1.75S CLIFFHANGER ENDING HOLD + SMOOTH FADE-OUT ===")
    thud_wav = os.path.join(p.LIT_CLIPS_DIR, "sfx_basket_thud.wav")
    p.generate_basket_thud_sfx(thud_wav)

    scene_clips = []
    scene_durations = []

    # Make sure Scenes 07, 12, 19 stay full 35mm Master Wide (single_cama)
    for i, b in enumerate(p.EP1_LITERARY_20_BEATS):
        if b[0] in (7, 12, 19):
            p.EP1_LITERARY_20_BEATS[i] = (b[0], b[1], b[2], "single_cama", b[4], b[5])

    for sc_idx, spk_key, lit_line, edit_mode, (lp, tp, rp, bp), _ in p.EP1_LITERARY_20_BEATS:
        src_clip = os.path.join(p.LIT_CLIPS_DIR, f"Canh_{sc_idx:02d}_LitV4_Raw.mp4")
        is_final = (sc_idx == 20)
        mx, t_s, t_c, t_e = find_clean_speech_bounds(src_clip, is_final_scene=is_final)
        scene_dur = round(t_e - t_s, 3)
        scene_out = os.path.join(p.LIT_CLIPS_DIR, f"Canh_{sc_idx:02d}_LitV4_Merged.mp4")

        if edit_mode in ("single_cama", "single_camb"):
            # For Scene 20 (Final Cliffhanger), add a smooth 0.75s video fade-out at the end of the +1.75s dramatic reaction hold!
            v_tail = f",fade=t=out:st={max(1.0, scene_dur-0.75):.3f}:d=0.75" if is_final else ""
            a_tail = f",afade=t=out:st={max(1.0, scene_dur-0.55):.3f}:d=0.55" if is_final else f",afade=t=out:st={max(0.1, scene_dur-0.08):.3f}:d=0.08"
            fc = (
                f"[0:v]trim=start={t_s:.3f}:duration={scene_dur:.3f},setpts=PTS-STARTPTS,"
                f"scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30{v_tail},format=yuv420p[vout];"
                f"[0:a]atrim=start={t_s:.3f}:duration={scene_dur:.3f},asetpts=PTS-STARTPTS,aresample=24000,"
                f"afade=t=in:st=0:d=0.05{a_tail}[aout]"
            )
            inputs = ["-i", src_clip]
            mode_desc = f"100% Single-Take ({'35mm Master Wide' if sc_idx in (7,12,19) else ('85mm Close-Up' if edit_mode=='single_camb' else '60mm Waist-Up')})"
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
                    f"[vsrc1]trim=start={t_s:.3f}:duration={dur_1:.3f},setpts=PTS-STARTPTS,format=yuv420p[va];"
                    f"[vsrc2]trim=start={start_2:.3f}:duration={dur_2:.3f},setpts=PTS-STARTPTS,"
                    f"crop={cw}:{ch}:{cx}:{cy},scale=720:1280:flags=lanczos,unsharp=3:3:0.6:3:3:0.0,format=yuv420p[vb];"
                    f"[va][vb]xfade=transition=fade:duration={xf_in}:offset={xf_offset}[vout];"
                    f"[0:a]atrim=start={t_s:.3f}:duration={scene_dur:.3f},asetpts=PTS-STARTPTS,aresample=24000[avoice];"
                    f"[1:a]aresample=24000,volume=1.15[athud];"
                    f"[avoice][athud]amix=inputs=2:duration=first:dropout_transition=0:weights='1.0 0.85',"
                    f"afade=t=in:st=0:d=0.05,afade=t=out:st={max(0.1, scene_dur-0.08):.3f}:d=0.08[aout]"
                )
                inputs = ["-i", src_clip, "-i", thud_wav]
                mode_desc = f"35mm 6-Char Master -> 85mm Optical Punch-In + Floor Thud SFX ('Bịch!') at comma {t_c:.2f}s"
            else:
                fc = (
                    f"[0:v]scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,split=2[vsrc1][vsrc2];"
                    f"[vsrc1]trim=start={t_s:.3f}:duration={dur_1:.3f},setpts=PTS-STARTPTS,format=yuv420p[va];"
                    f"[vsrc2]trim=start={start_2:.3f}:duration={dur_2:.3f},setpts=PTS-STARTPTS,"
                    f"crop={cw}:{ch}:{cx}:{cy},scale=720:1280:flags=lanczos,unsharp=3:3:0.6:3:3:0.0,format=yuv420p[vb];"
                    f"[va][vb]xfade=transition=fade:duration={xf_in}:offset={xf_offset}[vout];"
                    f"[0:a]atrim=start={t_s:.3f}:duration={scene_dur:.3f},asetpts=PTS-STARTPTS,aresample=24000,"
                    f"afade=t=in:st=0:d=0.05,afade=t=out:st={max(0.1, scene_dur-0.08):.3f}:d=0.08[aout]"
                )
                inputs = ["-i", src_clip]
                mode_desc = f"In-Clip Optical Punch-In (60mm -> 85mm at comma {t_c:.2f}s)"

        subprocess.run([
            FFMPEG, "-y", *inputs,
            "-filter_complex", fc, "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "24000", "-ac", "1",
            scene_out
        ], check=True, capture_output=True)

        shutil.copy2(scene_out, os.path.join(p.EP1_SHOTS_DIR, f"SHOT_{sc_idx:02d}.mp4"))
        scene_clips.append(scene_out)
        scene_durations.append(scene_dur)
        p.log(f"Scene {sc_idx:02d} ({scene_dur:.2f}s, rms={mx}) | {mode_desc}")

    p.log("Chaining 20 scenes with breath-padded transitions (0.18s fade / 0.36s fadeblack at Scene 19)...")
    curr_merged = scene_clips[0]
    curr_dur = scene_durations[0]
    srt_entries = [(1, p.format_srt_time(0.0), p.format_srt_time(max(0.5, curr_dur - 0.18)), f"{p.EP1_LITERARY_20_BEATS[0][1]}: {p.EP1_LITERARY_20_BEATS[0][2]}")]

    for idx in range(1, len(scene_clips)):
        sc_no = idx + 1
        next_clip = scene_clips[idx]
        next_dur = scene_durations[idx]
        trans_type = "fadeblack" if sc_no == 19 else "fade"
        # Tighter transition duration that fits completely inside the +0.18s/+0.34s breath padding so 0% of speech is ever overlapped!
        xf_d = 0.34 if sc_no == 19 else 0.18
        offset = round(max(0.5, curr_dur - xf_d), 3)

        step_out = os.path.join(p.LIT_CLIPS_DIR, f"ens_chain_step_{sc_no:02d}.mp4")
        fc_chain = (
            f"[0:v][1:v]xfade=transition={trans_type}:duration={xf_d}:offset={offset},format=yuv420p[vout];"
            f"[0:a][1:a]acrossfade=d={xf_d}:c1=tri:c2=tri[aout]"
        )
        subprocess.run([
            FFMPEG, "-y", "-i", curr_merged, "-i", next_clip,
            "-filter_complex", fc_chain, "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "24000", "-ac", "1",
            step_out
        ], check=True, capture_output=True)

        sub_start = round(offset + 0.12, 3)
        sub_end = round(offset + next_dur - (1.20 if sc_no == 20 else 0.20), 3)
        srt_entries.append((sc_no, p.format_srt_time(sub_start), p.format_srt_time(sub_end), f"{p.EP1_LITERARY_20_BEATS[idx][1]}: {p.EP1_LITERARY_20_BEATS[idx][2]}"))
        curr_merged = step_out
        curr_dur = round(curr_dur + next_dur - xf_d, 3)

    voice_master_mp4 = os.path.join(p.LIT_CLIPS_DIR, "Tap_01_Ensemble_V4_VoiceOnly.mp4")
    shutil.copy2(curr_merged, voice_master_mp4)

    srt_path = os.path.join(p.FINAL_OUT_DIR, "Tap_01_Dung_Khinh_Cha_Me_Chong.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        for idx, st, et, txt in srt_entries:
            f.write(f"{idx}\n{st} --> {et}\n{txt}\n\n")
    shutil.copy2(srt_path, os.path.join(p.EP1_DIR, "subtitles.srt"))

    final_master_mp4 = os.path.join(p.FINAL_OUT_DIR, "Tap_01_Dung_Khinh_Cha_Me_Chong_Full_HD.mp4")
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

    shutil.copy2(final_master_mp4, os.path.join(p.EP1_DIR, "video.mp4"))
    p.log(f"🎉 EPISODE 1 6-CHARACTER ENSEMBLE & PERFECTED ENDING MASTER COMPLETED: {final_master_mp4} ({os.path.getsize(final_master_mp4)} bytes, duration={curr_dur:.2f}s)")

if __name__ == "__main__":
    run_ensemble_master_update()
    assemble_perfected_master()
