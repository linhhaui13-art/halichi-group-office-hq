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

def lift_high_key(im, gamma=0.60, bright=1.20, sat=0.82, contrast=1.02):
    lut = [min(255, int(((i / 255.0) ** gamma) * 255.0)) for i in range(256)] * 3
    out = im.point(lut)
    out = ImageEnhance.Brightness(out).enhance(bright)
    out = ImageEnhance.Color(out).enhance(sat)
    out = ImageEnhance.Contrast(out).enhance(contrast)
    return out

def prepare_full_space_master_refs():
    p.log("Preparing Full-Space High-Key Master Location & Full-Body Actor References for 35mm Master Shots (Cảnh 01, 07, 12, 19)...")
    # 1. Full-room High-Key Banquet Hall (bottom half of LOC_01, sharp & unblurred so ceiling chandelier, walls, banquet table & marble floor are all visible!)
    im_b = Image.open(os.path.join(p.REFS_DIR, "BATCH_20_A599_LOC_01_SANH_TIEC_BIET_THU_HO_muse_loc_v3.png")).convert("RGB")
    wb, hb = im_b.size
    c_banquet = im_b.crop((int(wb * 0.02), int(hb * 0.51), int(wb * 0.98), int(hb * 0.98))).resize((540, 960), Image.Resampling.LANCZOS)
    c_banquet = lift_high_key(c_banquet, gamma=0.58, bright=1.22, sat=0.78)
    c_banquet.save(os.path.join(p.REFS_DIR, "rpng_master_banquet_full.png"), "PNG")

    # 2. Full-space Nighttime Villa Courtyard & Mansion Facade
    im_c = Image.open(os.path.join(p.REFS_DIR, "BATCH_20_A599_LOC_04_SAN_TRUOC_BIET_THU_HO_muse_loc_v3.png")).convert("RGB")
    wc, hc = im_c.size
    c_court = im_c.crop((int(wc * 0.02), int(hc * 0.04), int(wc * 0.98), int(hc * 0.96))).resize((540, 960), Image.Resampling.LANCZOS)
    c_court = lift_high_key(c_court, gamma=0.70, bright=1.16, sat=0.88)
    c_court.save(os.path.join(p.REFS_DIR, "rpng_master_courtyard_full.png"), "PNG")

    # 3. Full-body same-floor scale-locked Actor References (head-to-toe so 35mm Master Shots show full standing figures in the room!)
    FB_ACTORS = {
        "hoa":   ("actor_wardrobe_clean_ong_hoa_que.png",          1.12),
        "mai":   ("actor_wardrobe_clean_ba_mai_que.png",           1.10),
        "khang": ("actor_wardrobe_clean_07ae48a1d3bee90ea4de.png", 1.15),
        "tuyen": ("actor_wardrobe_clean_2e66e04dab230b23dbd7.png", 1.14),
        "lan":   ("actor_wardrobe_clean_2227faa8f8bf1fd44725.png", 1.15),
    }
    fb_ims = {}
    for k, (fn, br) in FB_ACTORS.items():
        im = Image.open(os.path.join(p.REFS_DIR, fn)).convert("RGB").resize((540, 960), Image.Resampling.LANCZOS)
        im = ImageEnhance.Brightness(im).enhance(br)
        im.save(os.path.join(p.REFS_DIR, f"rpng_fb_{k}.png"), "PNG")
        fb_ims[k] = im

    # Full-body Duo: Ông Hòa (1m70) + Bà Mai (1m58) standing on the same floor
    duo_hm = Image.new("RGB", (1080, 960), (242, 236, 226))
    duo_hm.paste(fb_ims["hoa"], (0, 14))
    duo_hm.paste(fb_ims["mai"], (540, 46))
    duo_hm.save(os.path.join(p.REFS_DIR, "rpng_fb_duo_hoa_mai.png"), "PNG")

DESC_TUYEN = "the 58-year-old haughty wealthy Vietnamese matriarch (Bà Tuyền, exact face/high chignon hair/white pearl necklace/burgundy-red lace áo dài from Reference)"
DESC_HOA   = "the 63-year-old humble dignified Vietnamese countryside father (Ông Hòa, exact face/salt-and-pepper hair/simple worn short-sleeve grey cotton button-down shirt from Reference, NO suit jacket, NO tie)"
DESC_MAI   = "the 60-year-old humble kind-hearted Vietnamese countryside mother (Bà Mai, exact face/low bun hair/plain grey short-sleeve collared blouse from Reference, ZERO jewelry, ZERO pearls)"
DESC_KHANG = "the 35-year-old handsome upright Vietnamese architect (Minh Khang, exact face/dark navy tailored suit jacket with emerald satin lapels and bow tie from Reference)"
DESC_LAN   = "the 32-year-old haughty wealthy Vietnamese wife (Ngọc Lan, exact face/long straight dark hair/dark navy silk button-down blouse and high-waisted charcoal trousers from Reference)"
ZERO_TEXT_TAIL = " All mouths naturally closed at 0.0s ready for speech. STRICT ZERO-TEXT RULE: 0% text, 0% letters, 0% subtitles, 0% logos or watermarks anywhere."

MASTER_35MM_HEADER = (
    "Photorealistic 9:16 vertical High-Key Commercial Short-Drama 35mm High-Angle Master Wide Establishing Shot (camera elevated looking slightly down 15 degrees across the entire grand room, exact spatial composition style of ReelShort / Douyin commercial drama master establishing shots). "
    "FULL-SPACE ARCHITECTURAL GEOGRAPHY: Show the ENTIRE grand luxury champagne-cream banquet hall from ceiling crystal chandeliers down to the polished marble floor and full banquet table layout matching Reference Image #3, with characters visible in FULL-BODY / THREE-QUARTER scale standing on the marble floor at realistic 1:1 human height proportions so the viewer clearly sees the entire room environment and spatial relationship between both sides. "
    "LIGHTING: Bright high-key commercial studio softbox lighting illuminating the entire hall with luminous porcelain skin tones and crisp architectural depth. "
)

MASTER_COURTYARD_HEADER = (
    "Photorealistic 9:16 vertical High-Key Commercial Short-Drama 35mm Exterior Nighttime Master Wide Establishing Shot (camera capturing the entire grand illuminated villa courtyard, mansion facade, and luxury black sedan). "
    "FULL-SPACE EXTERIOR GEOGRAPHY: Show the ENTIRE grand classical villa facade glowing with warm architectural lights in the background, the wide stone-paved courtyard ground, and a glossy black luxury executive sedan parked in the courtyard matching Reference Image #3, with characters visible in full three-quarter / full-body scale beside the car so the viewer sees the complete exterior estate environment. "
)

# 4 Master Wide Establishing Shots at the 4 Act / Spatial Turning Points: Cảnh 01, Cảnh 07, Cảnh 12, Cảnh 19
FOUR_MASTER_SPECS = [
    # SCENE 01: Master Wide of Grand Banquet Hall + Gift Basket Crashed on the Marble Floor
    (1, 1,
     [("rpng_fb_tuyen.png", "Reference Image #1 — Bà Đặng Bích Tuyền"),
      ("rpng_fb_duo_hoa_mai.png", "Reference Image #2 — Ông Vũ Văn Hòa (trái) & Bà Lê Thị Mai (phải)"),
      ("rpng_master_banquet_full.png", "Reference Image #3 — Toàn cảnh Đại Sảnh Tiệc Biệt Thự Họ Đặng")],
     MASTER_35MM_HEADER +
     f"EXPLOSIVE OPENING MASTER SCENE: Inside the grand champagne-cream banquet hall with glowing crystal chandelier above and white banquet table in the center, on the LEFT stands {DESC_TUYEN} (Reference Image #1) having just forcefully swept her hand across the banquet table edge. Right on the polished marble floor in front of the table lies the overturned rustic woven bamboo countryside gift basket that just crashed to the floor, with oranges, green bananas, and the brown kraft-paper lotus tea packet scattered on the marble floor! On the RIGHT side of the table, {DESC_HOA} (LEFT of Reference Image #2) and {DESC_MAI} (RIGHT of Reference Image #2) stand in full view looking down in hurt shock at their gift basket fallen on the marble floor." + ZERO_TEXT_TAIL,
     "In this 35mm Master Wide shot of the grand banquet hall, Bà Tuyền on the left forcefully sweeps her hand after knocking the bamboo gift basket onto the marble floor and speaks coldly; Ông Hòa and Bà Mai on the right look at the fallen gift basket on the floor in hurt shock with their lips 100% sealed shut."),

    # SCENE 07: Master Wide of Grand Head Table & 50-Billion Project Architectural Display Area
    (7, 3,
     [("rpng_fb_lan.png", "Reference Image #1 — Đặng Ngọc Lan"),
      ("rpng_fb_tuyen.png", "Reference Image #2 — Bà Đặng Bích Tuyền"),
      ("rpng_master_banquet_full.png", "Reference Image #3 — Toàn cảnh Đại Sảnh Tiệc & Khu Bàn Chủ Tọa Dự Án 50 Tỷ")],
     MASTER_35MM_HEADER +
     f"ACT 2 MASTER ESTABLISHING SCENE: A full 35mm High-Angle Master Wide view of the grand central architectural display table and VIP head podium inside the bright champagne-cream banquet hall (Reference Image #3), where large white architectural blueprints (pure geometric lines, 0% text), a dark leather contract dossier, and a wooden timber sample block are laid out on the grand table. On the LEFT side of the grand table stand {DESC_LAN} (Reference Image #1) resting one hand on the leather dossier while raising a crystal champagne flute alongside {DESC_TUYEN} (Reference Image #2), establishing the full spatial layout of the 50-billion project presentation area." + ZERO_TEXT_TAIL,
     "In this 35mm Master Wide shot of the grand banquet hall display table, Ngọc Lan rests one hand on the leather project dossier and raises her champagne flute while speaking boastfully across the hall; Bà Tuyền beside her smiles smugly with her lips 100% sealed shut."),

    # SCENE 12: Master Deep-Space Wide of Grand Banquet Hall vs. Back Kitchen Corridor
    (12, 2,
     [("rpng_fb_tuyen.png", "Reference Image #1 — Bà Đặng Bích Tuyền"),
      ("rpng_fb_duo_hoa_mai.png", "Reference Image #2 — Ông Vũ Văn Hòa (trái) & Bà Lê Thị Mai (phải)"),
      ("rpng_master_banquet_full.png", "Reference Image #3 — Toàn cảnh Đại Sảnh Tiệc & Trục Hành Lang Bếp Sau")],
     MASTER_35MM_HEADER +
     f"DEEP-SPACE SPATIAL CONFLICT MASTER SCENE: A full 35mm Master Wide view showing the spatial contrast of the grand luxury banquet hall (Reference Image #3) and the side corridor doorway leading toward the back service kitchen in the background. In the center of the grand marble floor stands {DESC_TUYEN} (Reference Image #1) extending her right arm straight out, pointing commandingly across the hall toward the back kitchen corridor to banish her countryside in-laws, while {DESC_HOA} (LEFT of Reference Image #2) and {DESC_MAI} (RIGHT of Reference Image #2) stand together on the right side of the banquet table." + ZERO_TEXT_TAIL,
     "In this 35mm Master Wide shot of the grand banquet hall, Bà Tuyền in the center extends her arm pointing commandingly toward the back kitchen corridor while speaking cruelly; Ông Hòa and Bà Mai stand on the right with their lips 100% sealed shut."),

    # SCENE 19: Master Exterior Wide of Nighttime Villa Courtyard, Illuminated Mansion Facade & Black Luxury Sedan
    (19, 10,
     [("rpng_fb_hoa.png", "Reference Image #1 — Ông Vũ Văn Hòa"),
      ("rpng_fb_khang.png", "Reference Image #2 — Vũ Minh Khang"),
      ("rpng_master_courtyard_full.png", "Reference Image #3 — Toàn cảnh Sân Cổng Đêm Biệt Thự & Mặt Tiền Biệt Thự")],
     MASTER_COURTYARD_HEADER +
     f"ACT 4 EXTERIOR MASTER ESTABLISHING SCENE: A grand 35mm Master Wide view of the entire illuminated villa courtyard at night (Reference Image #3) showing the grand lighted mansion facade and stone steps in the background, the wide stone-paved courtyard, and a sleek glossy black luxury sedan parked in the center-right foreground with its door ready. Standing tall in the courtyard beside the black luxury sedan, {DESC_HOA} (Reference Image #1, in his simple worn grey short-sleeve cotton shirt, zero suit jacket) holds a black smartphone to his ear radiating the supreme authority of a hidden timber syndicate chairman, while {DESC_KHANG} (Reference Image #2) stands respectfully beside him by the car." + ZERO_TEXT_TAIL,
     "In this 35mm Exterior Master Wide shot of the illuminated nighttime villa courtyard and mansion facade, Ông Hòa stands beside the black luxury sedan pressing his smartphone to his ear and speaking aloud with supreme chairman authority; Minh Khang stands respectfully beside him with his lips 100% sealed shut.")
]

def run_4_master_keyframes_and_videos():
    prepare_full_space_master_refs()
    p.configure_5_workers()

    # 1. Queue the 4 Master 35mm Keyframes in parallel across 4 accounts
    p.log("=== STEP 1: GENERATING 4 MASTER 35MM WIDE ESTABLISHING KEYFRAMES (CẢNH 01, 07, 12, 19) ===")
    conn = sqlite3.connect(p.DB_PATH)
    cur = conn.cursor()
    cur.execute("UPDATE tasks SET status='draft' WHERE status IN ('queued', 'running', 'error')")
    cur.execute("DELETE FROM tasks WHERE name LIKE 'T01-MW35-%'")
    now = time.time()

    for sc_idx, acc_id, refs_list, kf_prompt, _ in FOUR_MASTER_SPECS:
        t_name = f"T01-MW35-KF-S{sc_idx:02d}"
        refs_json = json.dumps([{"file": fn, "name": lbl} for fn, lbl in refs_list], ensure_ascii=False)
        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'image', ?, '9:16', 1, ?, 'queued', 0, 'Đang tạo Cảnh Toàn 35mm thiết lập không gian...', ?, 0, ?, ?)
        """, (sc_idx, t_name, kf_prompt, refs_json, acc_id, now, now))
    conn.commit()
    conn.close()

    kf_rows = p.wait_for_db_tasks("T01-MW35-KF-S%")
    for tid, name, status, outputs_json in kf_rows:
        outs = json.loads(outputs_json or "[]")
        if outs and os.path.exists(outs[0].get("path", "")):
            sc_idx = int(name.split("-S")[1])
            out_a = os.path.join(p.STORYBOARD_DIR, f"Canh_{sc_idx:02d}_CamA_KhongGian.png")
            shutil.copy2(outs[0]["path"], out_a)
            shutil.copy2(outs[0]["path"], os.path.join(p.EP1_KF_DIR, f"SHOT_{sc_idx:02d}_muse.png"))
            shutil.copy2(outs[0]["path"], os.path.join(p.EP1_KF_DIR, f"SHOT_{sc_idx:02d}_9x16_preview.png"))
            p.log(f"✅ Saved 35mm Master Wide Keyframe for Scene {sc_idx:02d}: {out_a}")

    # Update the Storyboard contact sheets so AN0N can see the 4 Master Wide shots in the storyboard
    w, h = 270, 480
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
            lbl_a = "35mm CANH TOAN KHONG GIAN" if sc_idx in (1, 7, 12, 19) else "60mm Trung Canh Khoa Khong Gian"
            draw.text((x_a + 8, y_top + 8), f"CANH {sc_idx:02d} - {lbl_a}", fill=(100, 255, 160) if sc_idx in (1, 7, 12, 19) else (100, 230, 255))
            draw.text((x_b + 8, y_top + 8), f"CANH {sc_idx:02d} - CAM B (85mm Day Can)", fill=(255, 220, 100))
        for dst_dir in [p.STORYBOARD_DIR, p.ARTIFACT_DIR]:
            sheet.save(os.path.join(dst_dir, f"Bang_Storyboard_Tap01_RPNG_Phan{part_no}.jpg"), quality=92)

    # 2. Queue the 4 Master 35mm Wide Establishing Videos in parallel across 4 accounts (inherits thread_url from the keyframe task!)
    p.log("=== STEP 2: RENDERING 4 MASTER 35MM WIDE ESTABLISHING VIDEOS (CẢNH 01, 07, 12, 19) ON SAME ACCOUNT & THREAD ===")
    conn = sqlite3.connect(p.DB_PATH)
    cur = conn.cursor()
    beats_lookup = {b[0]: b for b in p.EP1_LITERARY_20_BEATS}
    now = time.time()

    for sc_idx, acc_id, _, _, vid_motion in FOUR_MASTER_SPECS:
        _, spk_key, lit_line, _, _, _ = beats_lookup[sc_idx]
        _, spk_desc, voice_desc = p.VOICE_PROFILES[spk_key]
        kf_src = os.path.join(p.STORYBOARD_DIR, f"Canh_{sc_idx:02d}_CamA_KhongGian.png")
        ref_fn = f"rpng_mw35_s{sc_idx:02d}_kf.png"
        shutil.copy2(kf_src, os.path.join(p.REFS_DIR, ref_fn))

        # Get the exact thread_url just used by T01-MW35-KF-S{sc_idx:02d}
        r_th = cur.execute("SELECT thread_url FROM tasks WHERE name=? ORDER BY id DESC LIMIT 1", (f"T01-MW35-KF-S{sc_idx:02d}",)).fetchone()
        t_url = r_th[0] if (r_th and r_th[0]) else None

        vid_prompt = (
            "Photorealistic live-action 9:16 vertical High-Key Commercial Short-Drama 35mm Master Wide Establishing video (ReelShort / Douyin commercial drama style). "
            "ABSOLUTE ZERO TEXT & ZERO SUBTITLES LOCK: Do NOT render, draw, or overlay ANY subtitles, captions, spoken words, letters, logos, or watermarks anywhere on the video frames (0% text on screen). "
            "Animate the attached 35mm Master Wide opening frame faithfully in ONE continuous locked camera shot preserving the full room/courtyard architecture, crystal chandeliers, floor, and every character's exact appearance. "
            f"Subtle natural acting movement: {vid_motion} "
            f"MANDATORY AUDIBLE VIETNAMESE SPEECH & IMMEDIATE LIP-SYNC ONSET AT 0.08s: Starting immediately at 0.08s at a natural Vietnamese drama speaking pace (1.0x natural tempo), ONLY {spk_desc} MUST visibly open their mouth and speak out loud with exact 1-to-1 Vietnamese lip-sync in a {voice_desc}: \"{lit_line}\" "
            "Immediately after the final syllable, the speaker closes their mouth cleanly. "
            "STRICT SILENT-LISTENER MOUTH LOCK: Every other person visible in the frame MUST keep their lips 100% FIRMLY SEALED SHUT and motionless from 0.0s to the end of the clip. "
            "Clear loud spoken dialogue voice and quiet room tone only; no background music."
        )
        refs_json = json.dumps([{"file": ref_fn, "name": f"Khung mở Toàn Cảnh {sc_idx:02d} (0.0s Exact First Frame)"}], ensure_ascii=False)
        t_name = f"T01-MW35-VID-S{sc_idx:02d}"
        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, thread_url, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'video', ?, '9:16', 1, ?, 'queued', 0, 'Đang quay Video Toàn Cảnh 35mm thiết lập không gian...', ?, ?, 0, ?, ?)
        """, (sc_idx, t_name, vid_prompt, refs_json, acc_id, t_url, now, now))

    conn.commit()
    conn.close()

    vid_rows = p.wait_for_db_tasks("T01-MW35-VID-S%")
    for tid, name, status, outputs_json in vid_rows:
        outs = json.loads(outputs_json or "[]")
        if outs and os.path.exists(outs[0].get("path", "")):
            sc_idx = int(name.split("-S")[1])
            shutil.copy2(outs[0]["path"], os.path.join(p.LIT_CLIPS_DIR, f"Canh_{sc_idx:02d}_LitV4_Raw.mp4"))
            p.log(f"✅ Replaced Scene {sc_idx:02d} with 35mm Master Wide Establishing Video!")

    # Note: For Scene 19, make sure EP1_LITERARY_20_BEATS uses single_cama (35mm Master Wide) instead of single_camb so the full courtyard & car remain visible!
    for i, b in enumerate(p.EP1_LITERARY_20_BEATS):
        if b[0] in (7, 12, 19):
            p.EP1_LITERARY_20_BEATS[i] = (b[0], b[1], b[2], "single_cama", b[4], b[5])

    p.assemble_literary_v4_master()

if __name__ == "__main__":
    run_4_master_keyframes_and_videos()
