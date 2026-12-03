import os
import sys
import json
import time
import shutil
import struct
import math
import sqlite3
import subprocess
from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"C:\Users\ADMIN\.gemini\antigravity\brain\41be8f08-1ea8-4b2a-89d2-146877eef0f5\scratch")
import run_ep1_literary_v4_production as p
import fix_master_ensemble_and_ending_ep1 as f

FFMPEG = r"C:\ffmpeg\bin\ffmpeg.exe"

def generate_hook_transition_sfx(wav_path):
    """Generates a clean cinematic 'Whoosh + Deep Sub-Bass Boom' transition SFX (0.75s)
    to clearly separate Scene 01 (Opening Hook) from Scene 02 (Story Entry)."""
    sr = 24000
    dur = 0.75
    n = int(sr * dur)
    samples = []
    import random
    random.seed(99)
    lp_noise = 0.0
    for i in range(n):
        t = i / float(sr)
        # 1. Cinematic air whoosh (0.0s -> 0.45s, peaking at 0.22s)
        whoosh_env = math.sin(min(1.0, t / 0.45) * math.pi) if t < 0.45 else 0.0
        raw_n = random.uniform(-1.0, 1.0)
        # dynamic filter sweep
        alpha = 0.12 + 0.28 * whoosh_env
        lp_noise = (1.0 - alpha) * lp_noise + alpha * raw_n
        whoosh_sig = lp_noise * whoosh_env * 0.55

        # 2. Deep dramatic sub-bass transition boom at 0.20s -> 0.75s (85Hz dropping to 36Hz)
        if t >= 0.18:
            tb = t - 0.18
            boom_env = math.exp(-tb * 7.5) * min(1.0, tb / 0.015)
            freq = 85.0 * math.exp(-tb * 4.2) + 34.0
            boom_sig = math.sin(2.0 * math.pi * freq * tb) * boom_env * 0.80
        else:
            boom_sig = 0.0

        val = max(-0.95, min(0.95, whoosh_sig + boom_sig))
        samples.append(int(val * 32767))

    import wave
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))

def run_scene01_basket_fall_fix():
    p.configure_5_workers()
    conn = sqlite3.connect(p.DB_PATH)
    cur = conn.cursor()
    cur.execute("UPDATE tasks SET status='draft' WHERE status IN ('queued', 'running', 'error')")
    cur.execute("DELETE FROM tasks WHERE name LIKE 'T01-HOOKFALL-%'")
    now = time.time()

    # Why did the basket stay frozen on the table previously?
    # Because the previous keyframe showed the basket ALREADY tilted on the table with fruit glued to the tablecloth!
    # Solution: In the 0.0s Keyframe, place the woven bamboo countryside gift basket sitting UPRIGHT right at the front edge of the white banquet table
    # with Bà Tuyền's right hand raised in mid-swing 5cm beside the basket ready to strike it off the table edge!
    p.log("=== STEP 1: GENERATING SCENE 01 PRE-STRIKE KEYFRAME (BASKET AT TABLE EDGE, BÀ TUYỀN HAND POISED TO KNOCK IT OFF) ===")
    kf_prompt = (
        "Photorealistic 9:16 vertical High-Key Commercial Short-Drama 45mm CHEST-LEVEL 3/4 DIAGONAL THREE-QUARTER 6-CHARACTER MASTER SHOT "
        "(camera positioned strictly at 1m40 human chest/eye height with 0-DEGREE HORIZONTAL TILT looking straight across the room — NEVER high-angle top-down). "
        "FRAMING & TABLE RATIO LOCK: Frame ALL 6 MAIN CHARACTERS from MID-THIGH / KNEE UP (Three-Quarter Master Shot, characters fill 75% of the vertical 9:16 frame height). "
        "The white banquet table edge sits ONLY in the lower 20% foreground of the frame. "
        "MANDATORY 6-CHARACTER SPATIAL GEOGRAPHY & PRE-STRIKE HOOK ACTION AT 0.0s: "
        f"On the LEFT behind the lower table edge stand {f.DESC_WIFE_TRIO} framed from mid-thigh up. "
        f"Directly opposite on the RIGHT stand {f.DESC_HUSBAND_TRIO} framed from mid-thigh up looking directly across at Bà Tuyền. "
        "Right on the front corner edge of the white banquet table between them sits ONE rustic woven bamboo countryside gift basket holding oranges, green bananas, and a brown kraft-paper lotus tea packet. "
        "Bà Tuyền (in her burgundy-red lace áo dài and white pearl necklace) has her right arm raised in mid-swing with the back of her hand touching the side of the bamboo gift basket, poised in the exact split-second to strike and shove the entire bamboo gift basket off the table edge onto the floor! "
        "Bright champagne-cream classical wall with warm crystal sconces at eye level matching Reference Image #3. "
        "All mouths naturally closed at 0.0s. STRICT ZERO-TEXT RULE: 0% text, 0% letters, 0% subtitles, 0% logos anywhere."
    )
    refs_list = [
        {"file": "rpng_3q_wife_trio.png", "name": "Reference Image #1 — 3 Nhân vật Phe Nhà Vợ Bên Trái (Gia Huy, Bà Tuyền, Ngọc Lan)"},
        {"file": "rpng_3q_husband_trio.png", "name": "Reference Image #2 — 3 Nhân vật Phe Nhà Chồng Bên Phải (Minh Khang, Ông Hòa, Bà Mai)"},
        {"file": "rpng_banquet_chestlevel.png", "name": "Reference Image #3 — Tường Sảnh Tiệc Kem Sáng Ngang Tầm Mắt 0 Độ"}
    ]
    cur.execute("""
        INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, attempts, created_at, updated_at)
        VALUES (2, 1, 'T01-HOOKFALL-KF-S01', 'image', ?, '9:16', 1, ?, 'queued', 0, 'Đang tạo Keyframe Cảnh 01 chuẩn bị hất rơi giỏ quà...', 1, 0, ?, ?)
    """, (kf_prompt, json.dumps(refs_list, ensure_ascii=False), now, now))
    conn.commit()
    conn.close()

    kf_rows = p.wait_for_db_tasks("T01-HOOKFALL-KF-S01")
    outs = json.loads(kf_rows[0][3] or "[]")
    out_a = os.path.join(p.STORYBOARD_DIR, "Canh_01_CamA_KhongGian.png")
    shutil.copy2(outs[0]["path"], out_a)
    shutil.copy2(outs[0]["path"], os.path.join(p.EP1_KF_DIR, "SHOT_01_muse.png"))
    shutil.copy2(outs[0]["path"], os.path.join(p.EP1_KF_DIR, "SHOT_01_9x16_preview.png"))
    ref_fn = "rpng_hookfall_s01_kf.png"
    shutil.copy2(out_a, os.path.join(p.REFS_DIR, ref_fn))
    p.log("✅ Saved new Scene 01 Pre-Strike Keyframe!")

    # Step 2: Queue 3 parallel video takes across accounts 1, 2, 10 with explicit gravity-fall physics so we pick the take where the basket completely falls off the table!
    p.log("=== STEP 2: RENDERING 3 PARALLEL TAKES OF SCENE 01 VIDEO TO GUARANTEE COMPLETE BASKET FALL OFF THE TABLE ===")
    conn = sqlite3.connect(p.DB_PATH)
    cur = conn.cursor()
    _, spk_key, lit_line, _, _, _ = p.EP1_LITERARY_20_BEATS[0]
    _, spk_desc, voice_desc = p.VOICE_PROFILES[spk_key]
    now = time.time()

    vid_prompts = [
        # Take 1 (acc 1): Immediate violent sweep at 0.3s knocking the basket completely off the table out of the bottom of the frame
        (1, "T01-HOOKFALL-VID-T1",
         "Photorealistic live-action 9:16 vertical High-Key Commercial Short-Drama video (45mm Chest-Level 6-Character Three-Quarter Master Shot). "
         "CRITICAL NO-SUBTITLES & NO-TEXT LOCK: NEVER draw, render, or overlay ANY subtitles, captions, text, or words anywhere on screen (0% burned-in subtitles). "
         "MANDATORY COMPLETE BASKET FALL OFF TABLE ACTION (0.2s -> 1.6s): Immediately at 0.2s, Bà Tuyền on the left violently swings her right arm forward, striking the woven bamboo gift basket and knocking the ENTIRE bamboo gift basket, oranges, bananas, and tea packet completely off the edge of the white table so the basket falls straight down to the floor out of the bottom of the frame (by 1.8s the basket has completely fallen off the table onto the floor below, leaving the table empty)! "
         "Ông Hòa, Bà Mai, and Minh Khang on the right flinch and look down at the floor in shock as the basket falls. "
         f"MANDATORY AUDIBLE VIETNAMESE SPEECH & IMMEDIATE LIP-SYNC ONSET AT 0.08s: Starting immediately at 0.08s at a natural Vietnamese drama speaking pace (1.0x natural tempo), ONLY {spk_desc} MUST visibly open their mouth and speak out loud with exact 1-to-1 Vietnamese lip-sync in a {voice_desc}: \"{lit_line}\" "
         "Immediately after the final syllable, the speaker closes their mouth cleanly. "
         "STRICT SILENT-LISTENER MOUTH LOCK: Every other person visible in the frame MUST keep their lips 100% FIRMLY SEALED SHUT and motionless. "
         "Clear loud spoken dialogue voice and realistic sound of the bamboo basket crashing onto the floor; no background music."),

        # Take 2 (acc 2): Emphatic two-stage physical shove & gravity drop to the floor
        (2, "T01-HOOKFALL-VID-T2",
         "Photorealistic live-action 9:16 vertical High-Key Commercial Short-Drama video (45mm Chest-Level 6-Character Master Shot). "
         "CRITICAL NO-SUBTITLES LOCK: 0% subtitles, 0% text, 0% letters anywhere on screen. "
         "REAL PHYSICS GRAVITY FALL — THE GIFT BASKET MUST FALL COMPLETELY OFF THE TABLE TO THE FLOOR: "
         "In the first second (0.2s to 1.5s), Bà Tuyền in the burgundy lace áo dài on the left forcefully shoves and sweeps the woven bamboo gift basket right off the front edge of the table! The bamboo gift basket tips over the table edge and plummets completely down to the floor (disappearing below the bottom edge of the table as it crashes onto the ground, NOT staying on the table)! "
         "Minh Khang, Ông Hòa, and Bà Mai on the right recoil in shock watching the basket fall to the floor. "
         f"MANDATORY AUDIBLE VIETNAMESE SPEECH & IMMEDIATE LIP-SYNC ONSET AT 0.08s: Starting immediately at 0.08s at a natural Vietnamese drama speaking pace (1.0x natural tempo), ONLY {spk_desc} MUST visibly open their mouth and speak out loud with exact 1-to-1 Vietnamese lip-sync in a {voice_desc}: \"{lit_line}\" "
         "Immediately after the final syllable, the speaker closes their mouth cleanly. "
         "STRICT SILENT-LISTENER MOUTH LOCK: Every other person visible in the frame MUST keep their lips 100% FIRMLY SEALED SHUT. "
         "Clear loud spoken dialogue voice and quiet room tone only; no background music."),

        # Take 3 (acc 10): Backhand slap sending basket flying off the table onto the floor
        (10, "T01-HOOKFALL-VID-T3",
         "Photorealistic live-action 9:16 vertical High-Key Commercial Short-Drama video. "
         "0% subtitles, 0% text on screen. "
         "EXPLOSIVE PHYSICAL ACTION: Bà Tuyền on the left forcefully knocks the woven bamboo gift basket off the white tablecloth with her right hand so the entire basket and fruits slide over the table edge and fall all the way down to the floor below (the basket MUST fall completely off the table, leaving the table surface bare after it falls)! "
         "Ông Hòa, Bà Mai, and Minh Khang on the right flinch in shock as the basket drops off the table. "
         f"MANDATORY AUDIBLE VIETNAMESE SPEECH & IMMEDIATE LIP-SYNC ONSET AT 0.08s: Starting immediately at 0.08s at a natural Vietnamese drama speaking pace (1.0x natural tempo), ONLY {spk_desc} MUST visibly open their mouth and speak out loud with exact 1-to-1 Vietnamese lip-sync in a {voice_desc}: \"{lit_line}\" "
         "Every other character keeps their lips 100% sealed shut. Clear loud spoken dialogue voice; no background music.")
    ]

    refs_json = json.dumps([{"file": ref_fn, "name": "Khung mở Cảnh 01 Chuẩn Bị Hất Rơi Giỏ Quà (0.0s Exact First Frame)"}], ensure_ascii=False)
    for acc_id, t_name, v_prompt in vid_prompts:
        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, thread_url, attempts, created_at, updated_at)
            VALUES (2, 1, ?, 'video', ?, '9:16', 1, ?, 'queued', 0, 'Đang quay Video Cảnh 01 hất rơi giỏ quà xuống đất...', ?, NULL, 0, ?, ?)
        """, (t_name, v_prompt, refs_json, acc_id, now, now))
    conn.commit()
    conn.close()

    vid_rows = p.wait_for_db_tasks("T01-HOOKFALL-VID-T%")

    # Build a 3-row x 4-column visual comparison grid (0.3s, 1.2s, 2.5s, 4.2s) of the 3 takes so we can see which take drops the basket completely off the table!
    w, h = 220, 391
    comp = Image.new("RGB", (4 * w, 3 * (h + 28)), (18, 18, 24))
    draw = ImageDraw.Draw(comp)
    take_paths = {}

    for row_idx, (tid, name, status, outputs_json) in enumerate(vid_rows):
        outs = json.loads(outputs_json or "[]")
        if outs and os.path.exists(outs[0].get("path", "")):
            v_path = outs[0]["path"]
            take_paths[name] = v_path
            mx, ts, tc, te = f.find_clean_speech_bounds(v_path)
            p.log(f"Candidate {name}: path={v_path} | rms={mx} | speech={ts:.2f}s..{te:.2f}s (dur={te-ts:.2f}s)")
            for col_idx, t_sec in enumerate([0.3, 1.2, 2.5, 4.2]):
                jpg_tmp = os.path.join(p.LIT_CLIPS_DIR, f"tmp_{name}_{col_idx}.jpg")
                subprocess.run([FFMPEG, "-y", "-ss", str(t_sec), "-i", v_path, "-frames:v", "1", "-q:v", "3", jpg_tmp], capture_output=True)
                if os.path.exists(jpg_tmp):
                    im = Image.open(jpg_tmp).convert("RGB").resize((w - 4, h), Image.Resampling.LANCZOS)
                    comp.paste(im, (col_idx * w + 2, row_idx * (h + 28) + 26))
                    draw.text((col_idx * w + 8, row_idx * (h + 28) + 5), f"{name} @ {t_sec}s (rms={mx})", fill=(100, 255, 160))

    comp_path = os.path.join(p.ARTIFACT_DIR, "audit_s01_3takes_basket_fall.jpg")
    comp.save(comp_path, quality=82)
    p.log(f"✅ Saved 3-take basket-fall comparison sheet: {comp_path}")

if __name__ == "__main__":
    run_scene01_basket_fall_fix()
