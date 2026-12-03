import os
import sys
import json
import time
import shutil
import socket
import struct
import math
import sqlite3
import subprocess
import urllib.request
from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")

BASE_URL = "http://127.0.0.1:28790"
TOOL_DIR = r"d:\Tool khác\Tool Hani\HaHanhNhi-XuongSanXuatFilmViet"
TOOL_EXE = os.path.join(TOOL_DIR, "HaHanhNhi-XuongSanXuatFilmViet.exe")
DB_PATH = os.path.join(TOOL_DIR, "data", "muse_studio.db")
REFS_DIR = os.path.join(TOOL_DIR, "data", "refs")
STORYBOARD_DIR = os.path.join(TOOL_DIR, "San_Pham_Hoan_Chinh_3_Tap", "Storyboard_Tap_01_40_Keyframes")
FINAL_OUT_DIR = os.path.join(TOOL_DIR, "San_Pham_Hoan_Chinh_3_Tap")
MULTICAM_CLIPS_DIR = os.path.join(FINAL_OUT_DIR, "Video_Clips_Tap_01_MultiCam_V2")
BGM_PATH = os.path.join(TOOL_DIR, "data", "scene-postproduction", "music", "bgm_kVQbz5MG2Ms.mp3")
EP1_DIR = r"C:\Users\ADMIN\AppData\Local\XuongPhim\output\family_drama_batches\batch_20261124_124536_827071\series_001_BATCH_20261124_124536_827071\ep_001"
EP1_KF_DIR = os.path.join(EP1_DIR, "keyframes")
EP1_SHOTS_DIR = os.path.join(EP1_DIR, "shots")
ARTIFACT_DIR = r"C:\Users\ADMIN\.gemini\antigravity\brain\41be8f08-1ea8-4b2a-89d2-146877eef0f5"
FFMPEG = r"C:\ffmpeg\bin\ffmpeg.exe"

os.makedirs(STORYBOARD_DIR, exist_ok=True)
os.makedirs(MULTICAM_CLIPS_DIR, exist_ok=True)
os.makedirs(EP1_KF_DIR, exist_ok=True)
os.makedirs(EP1_SHOTS_DIR, exist_ok=True)

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def is_port_open():
    try:
        with socket.create_connection(("127.0.0.1", 28790), timeout=3):
            return True
    except Exception:
        return False

def ensure_server_running():
    if is_port_open():
        return
    log("Starting HaHanhNhi-XuongSanXuatFilmViet.exe on port 28790...")
    env = os.environ.copy()
    env["MUSE_STUDIO_DATA"] = os.path.join(TOOL_DIR, "data")
    env["MUSE_STUDIO_OUTPUT"] = os.path.join(os.environ.get("LOCALAPPDATA", r"C:\Users\ADMIN\AppData\Local"), "XuongPhim", "output")
    subprocess.Popen([TOOL_EXE], cwd=TOOL_DIR, env=env)
    for _ in range(30):
        time.sleep(2)
        if is_port_open():
            time.sleep(2)
            log("✅ Tool server online at http://127.0.0.1:28790!")
            return

def configure_5_workers():
    ensure_server_running()
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE accounts SET enabled=1, img_threads=1, vid_threads=1 WHERE id IN (1, 2, 3, 10, 11)")
    conn.commit()
    conn.close()
    for aid in [1, 2, 3, 10, 11]:
        req = urllib.request.Request(
            f"{BASE_URL}/api/accounts/{aid}",
            data=json.dumps({"enabled": 1, "img_threads": 1, "vid_threads": 1}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="PATCH"
        )
        try:
            urllib.request.urlopen(req, timeout=10).read()
        except Exception:
            pass
    log("Configured all 5 Muse accounts (muse 1..5 = 5 parallel workers).")

REF_HOA   = "rpng_actor_hoa.png"
REF_MAI   = "rpng_actor_mai.png"
REF_KHANG = "rpng_actor_khang.png"
REF_TUYEN = "rpng_actor_tuyen.png"
REF_LAN   = "rpng_actor_lan.png"
REF_HUY   = "rpng_actor_huy.png"
DUO_KHANG_HOA = "rpng_duo_khang_hoa.png"

DESC_TUYEN = "the 58-year-old haughty wealthy Vietnamese matriarch (Bà Tuyền, exact face/high chignon hair/white pearl necklace/burgundy-red lace áo dài from Reference)"
DESC_HOA   = "the 63-year-old humble dignified Vietnamese countryside father (Ông Hòa, exact face/salt-and-pepper hair/simple worn short-sleeve grey cotton button-down shirt from Reference, NO suit jacket, NO tie)"
DESC_MAI   = "the 60-year-old humble kind-hearted Vietnamese countryside mother (Bà Mai, exact face/low bun hair/plain grey short-sleeve collared blouse from Reference, ZERO jewelry, ZERO pearls)"
DESC_KHANG = "the 35-year-old handsome upright Vietnamese architect (Minh Khang, exact face/dark navy tailored suit jacket with emerald satin lapels and bow tie from Reference)"
DESC_LAN   = "the 32-year-old haughty wealthy Vietnamese wife (Ngọc Lan, exact face/long straight dark hair/dark navy silk button-down blouse and high-waisted charcoal trousers from Reference)"
DESC_HUY   = "the 26-year-old arrogant wealthy young Vietnamese man (Gia Huy, exact face/tailored navy double-breasted suit jacket with gold buttons over burgundy shirt from Reference)"

CHAINED_SPATIAL_HEADER = (
    "Photorealistic 9:16 vertical High-Key Commercial Short-Drama Waist-Up Medium Shot (60mm f/2.0 portrait lens, ReelShort / Douyin commercial drama visual style). "
    "STRICT SPATIAL & BACKGROUND CONTINUITY LOCK TO REFERENCE IMAGE #3 (PREVIOUS SCENE IN THE SAME BANQUET HALL): "
    "Keep 100% the exact same bright champagne-cream classical banquet hall wall panels, warm glowing wall sconces, white banquet table setting, and high-key studio softbox lighting temperature from Reference Image #3 so there is ZERO spatial jump between scenes. "
    "FRAMING & SCALE LOCK: Frame characters strictly from WAIST / HIP BELT UP (0% floor visible; characters fill 75% of the vertical frame height with 1:1 realistic human head and eye-level proportions). "
)

AXIAL_LOCK_PREFIX = (
    "Photorealistic 9:16 vertical High-Key Commercial Short-Drama 85mm f/1.8 Axial Cut-In Close-Up (exact optical zoom-in from Reference Image #1, ReelShort / Douyin commercial drama style). "
    "STRICT 100% CAMERA AXIS, POSE, POSITION, LIGHTING & BACKGROUND LOCK TO REFERENCE IMAGE #1: "
    "Keep 100% the exact same camera axis, character left/right placement, head orientation, hand gesture, prop, bright high-key softbox porcelain skin lighting, and creamy f/1.8 champagne-cream banquet wall bokeh background from Reference Image #1 — "
    "do NOT rotate the camera into an angled OTS shot, do NOT move any adjacent person in front of the lens. "
)

ZERO_TEXT_TAIL = " All mouths naturally closed at 0.0s ready for speech. STRICT ZERO-TEXT RULE: 0% text, 0% letters, 0% subtitles, 0% logos or watermarks anywhere."

# Scenes 02, 03, 04, 05, 18 previously used Foyer/Lounge instead of chaining the Banquet Hall space from Scene 01 / previous scene!
CHAINED_KEYFRAME_FIX_SPECS = [
    (2, "Canh_01_CamA_KhongGian.png",
     [(REF_MAI, "Reference Image #1 — Bà Lê Thị Mai"), (DUO_KHANG_HOA, "Reference Image #2 — Vũ Minh Khang (trái) & Ông Vũ Văn Hòa (phải)")],
     CHAINED_SPATIAL_HEADER + f"HERO ACTION AT CHEST LEVEL IN THE SAME BANQUET HALL AS REFERENCE IMAGE #3: Standing at the exact same white banquet table in the bright champagne-cream banquet hall with warm wall sconces from Reference Image #3, on the LEFT {DESC_MAI} (Reference Image #1) holds up a rustic brown kraft-paper lotus tea box tied with hemp twine at chest height with both hands, offering it warmly to her son {DESC_KHANG} (LEFT of Reference Image #2) in the CENTER, while {DESC_HOA} (RIGHT of Reference Image #2) stands close beside them on the RIGHT at waist height." + ZERO_TEXT_TAIL,
     REF_MAI, (0.0, 0.04, 0.70, 0.76),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_MAI} (Reference Image #2) in her plain grey blouse holding the brown kraft-paper lotus tea box tied with hemp twine at chest level with a gentle maternal smile against the exact same bright champagne-cream banquet hall bokeh from Reference Image #1, with the soft-blurred dark-navy suit sleeve of Minh Khang on the right edge."),

    (3, "Canh_01_CamA_KhongGian.png",
     [(REF_HUY, "Reference Image #1 — Đặng Gia Huy"), (REF_TUYEN, "Reference Image #2 — Bà Đặng Bích Tuyền")],
     CHAINED_SPATIAL_HEADER + f"HERO ACTION AT CHEST LEVEL IN THE SAME BANQUET HALL AS REFERENCE IMAGE #3: Standing in the exact same bright champagne-cream banquet hall with warm wall sconces from Reference Image #3 (NO dark window, NO plants), on the LEFT {DESC_HUY} (Reference Image #1) holds a crystal glass of red wine at chest height in one hand and points his other index finger mockingly toward the left with an arrogant sneer. Right beside him on the RIGHT, {DESC_TUYEN} (Reference Image #2) stands waist-up with arms folded across her burgundy lace áo dài." + ZERO_TEXT_TAIL,
     REF_HUY, (0.0, 0.03, 0.74, 0.77),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_HUY} (Reference Image #2) holding his crystal red wine glass at chest level and pointing his index finger mockingly with a smug sneer against the exact same bright champagne-cream banquet hall bokeh from Reference Image #1, with Bà Tuyền's burgundy lace shoulder softly visible on the right edge."),

    (4, "Canh_01_CamA_KhongGian.png",
     [(REF_LAN, "Reference Image #1 — Đặng Ngọc Lan"), (REF_KHANG, "Reference Image #2 — Vũ Minh Khang")],
     CHAINED_SPATIAL_HEADER + f"HERO ACTION AT CHEST LEVEL IN THE SAME BANQUET HALL AS REFERENCE IMAGE #3: Standing in the exact same bright champagne-cream banquet hall with warm wall sconces from Reference Image #3, on the LEFT {DESC_KHANG} (Reference Image #2) turns toward his wife gesturing gently with his open hand at chest height, while on the RIGHT {DESC_LAN} (Reference Image #1) turns her shoulders coldly half-away, raising her left wrist to chest height to check her luxury wristwatch with impatient annoyance." + ZERO_TEXT_TAIL,
     REF_LAN, (0.28, 0.03, 1.0, 0.75),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_LAN} (Reference Image #2) on the right looking down at her wristwatch at chest level with cold dismissive impatience against the exact same bright champagne-cream banquet hall bokeh from Reference Image #1, keeping only a soft-blurred sliver of Minh Khang's dark navy suit shoulder on the far left edge."),

    (5, "Canh_01_CamA_KhongGian.png",
     [(REF_TUYEN, "Reference Image #1 — Bà Đặng Bích Tuyền"), (REF_MAI, "Reference Image #2 — Bà Lê Thị Mai")],
     CHAINED_SPATIAL_HEADER + f"HERO ACTION AT WAIST LEVEL IN THE SAME BANQUET HALL AS REFERENCE IMAGE #3: Standing at the exact same white banquet table in the bright champagne-cream banquet hall with warm wall sconces from Reference Image #3 (NO dark night window behind them!), where a rustic brown kraft-paper lotus tea packet sits next to a red wine bottle at waist height. On the LEFT, {DESC_MAI} (Reference Image #2, in plain grey blouse, zero jewelry) stands waist-up at realistic eye level (158cm vs 163cm) with hands clasped humbly. On the RIGHT, {DESC_TUYEN} (Reference Image #1, in burgundy lace áo dài and white pearls) stands waist-up with arms folded, looking down at the lotus tea packet with cold contempt." + ZERO_TEXT_TAIL,
     REF_TUYEN, (0.26, 0.03, 1.0, 0.75),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_TUYEN} (Reference Image #2) on the right with her arms folded over her burgundy lace áo dài and white pearl necklace, chin raised in cold upper-class scorn against the exact same bright champagne-cream banquet hall wall bokeh from Reference Image #1, with the blurred grey shoulder of Bà Mai on the far left edge."),

    (18, "Canh_17_CamA_KhongGian.png",
     [(REF_MAI, "Reference Image #1 — Bà Lê Thị Mai"), (REF_LAN, "Reference Image #2 — Đặng Ngọc Lan")],
     CHAINED_SPATIAL_HEADER + f"STRICT 1:1 SAME-FLOOR EYE-LEVEL HEIGHT LOCK IN THE SAME BANQUET HALL AS REFERENCE IMAGE #3: Standing in the exact same bright champagne-cream banquet hall from Reference Image #3 — Bà Mai (158cm) on the left reaches the eyebrow/temple level of Ngọc Lan (168cm) on the right. On the LEFT (waist-up), {DESC_MAI} (Reference Image #1, in her plain grey blouse, zero jewelry) cradles the woven bamboo countryside gift basket against her chest with both hands, looking with heartbroken moral sorrow toward {DESC_LAN} (Reference Image #2) standing waist-up on the RIGHT." + ZERO_TEXT_TAIL,
     REF_MAI, (0.0, 0.03, 0.70, 0.75),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_MAI} (Reference Image #2) on the left in her humble grey blouse hugging the woven bamboo gift basket against her chest with heartbroken dignity against the exact same bright champagne-cream banquet hall bokeh from Reference Image #1, keeping only a soft-blurred sliver of Ngọc Lan's dark navy sleeve on the far right edge.")
]

def wait_for_db_tasks(prefix):
    while True:
        ensure_server_running()
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        now = time.time()
        # Requeue any error or timed-out draft tasks matching prefix
        cur.execute(f"""
            UPDATE tasks
            SET status='queued', thread_url=NULL, account_id=NULL, attempts=0, error=NULL, progress=0, updated_at=?
            WHERE name LIKE '{prefix}' AND (status='error' OR (status='draft' AND message LIKE '%Hết thời gian%'))
        """, (now,))
        if cur.rowcount > 0:
            log(f"Auto-requeued {cur.rowcount} failed/timed-out tasks for {prefix}.")
        conn.commit()
        rows = cur.execute(f"SELECT id, name, status, outputs FROM tasks WHERE name LIKE '{prefix}' ORDER BY id").fetchall()
        conn.close()

        done_cnt = sum(1 for r in rows if r[2] == "done")
        run_cnt  = sum(1 for r in rows if r[2] == "running")
        que_cnt  = sum(1 for r in rows if r[2] == "queued")
        log(f"Progress [{prefix}]: {done_cnt}/{len(rows)} done | running={run_cnt} | queued={que_cnt}")
        if done_cnt >= len(rows) and len(rows) > 0:
            return rows
        time.sleep(8)

def run_stage1_chained_keyframes():
    log("=== STAGE 1: RE-GENERATING SCENES 02, 03, 04, 05, 18 WITH CHAINED SPATIAL REFERENCE FROM PREVIOUS SCENE ===")
    # Copy Canh_01_CamA_KhongGian.png and Canh_17_CamA_KhongGian.png into data/refs as spatial anchors
    shutil.copy2(os.path.join(STORYBOARD_DIR, "Canh_01_CamA_KhongGian.png"), os.path.join(REFS_DIR, "rpng_chain_anchor_s01.png"))
    shutil.copy2(os.path.join(STORYBOARD_DIR, "Canh_17_CamA_KhongGian.png"), os.path.join(REFS_DIR, "rpng_chain_anchor_s17.png"))

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("UPDATE tasks SET status='draft' WHERE status IN ('queued', 'running', 'error')")
    cur.execute("DELETE FROM tasks WHERE name LIKE 'T01-CHKF-%'")
    now = time.time()

    for sc_idx, prev_fn, actor_refs, prompt_a, spk_ref, crop_box, detail_b in CHAINED_KEYFRAME_FIX_SPECS:
        anchor_ref_fn = "rpng_chain_anchor_s17.png" if sc_idx == 18 else "rpng_chain_anchor_s01.png"
        full_refs_a = [{"file": fn, "name": lbl} for fn, lbl in actor_refs] + [
            {"file": anchor_ref_fn, "name": f"Reference Image #3 — Khóa đồng nhất không gian sảnh tiệc kem sáng từ Cảnh trước ({prev_fn})"}
        ]
        name_a = f"T01-CHKF-S{sc_idx:02d}-CamA"
        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'image', ?, '9:16', 1, ?, 'queued', 0, 'Đang tạo Cam A khóa liên kết không gian cảnh trước...', 0, ?, ?)
        """, (sc_idx * 2 - 1, name_a, prompt_a, json.dumps(full_refs_a, ensure_ascii=False), now, now))

    conn.commit()
    conn.close()
    cama_rows = wait_for_db_tasks("T01-CHKF-S%-CamA")

    # Now crop Optical Axial Punch-In Guides from the newly generated Cam A images and queue Cam B
    cama_files = {}
    for tid, name, status, outputs_json in cama_rows:
        outs = json.loads(outputs_json or "[]")
        if outs and os.path.exists(outs[0].get("path", "")):
            cama_files[name] = outs[0]["path"]

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    now = time.time()
    for sc_idx, prev_fn, actor_refs, prompt_a, spk_ref, (lp, tp, rp, bp), detail_b in CHAINED_KEYFRAME_FIX_SPECS:
        na = f"T01-CHKF-S{sc_idx:02d}-CamA"
        nb = f"T01-CHKF-S{sc_idx:02d}-CamB"
        pa = cama_files[na]
        out_a = os.path.join(STORYBOARD_DIR, f"Canh_{sc_idx:02d}_CamA_KhongGian.png")
        shutil.copy2(pa, out_a)
        shutil.copy2(pa, os.path.join(EP1_KF_DIR, f"SHOT_{sc_idx:02d}_muse.png"))
        shutil.copy2(pa, os.path.join(EP1_KF_DIR, f"SHOT_{sc_idx:02d}_9x16_preview.png"))

        im_a = Image.open(out_a).convert("RGB")
        w, h = im_a.size
        crop_guide = im_a.crop((int(w * lp), int(h * tp), int(w * rp), int(h * bp))).resize((540, 960), Image.Resampling.LANCZOS)
        anchor_b_fn = f"rpng_cama_axial_v2_s{sc_idx:02d}.png"
        crop_guide.save(os.path.join(REFS_DIR, anchor_b_fn), "PNG")

        refs_b = [
            {"file": anchor_b_fn, "name": f"Reference Image #1 — Khung cắt dẫn hướng đồng trục 85mm từ Cam A Cảnh {sc_idx:02d}"},
            {"file": spk_ref, "name": f"Reference Image #2 — Khóa độ nét gương mặt nhân vật chính Cảnh {sc_idx:02d}"}
        ]
        prompt_b = AXIAL_LOCK_PREFIX + detail_b + ZERO_TEXT_TAIL
        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'image', ?, '9:16', 1, ?, 'queued', 0, 'Đang đẩy cận đồng trục 85mm Cam B khóa không gian...', 0, ?, ?)
        """, (sc_idx * 2, nb, prompt_b, json.dumps(refs_b, ensure_ascii=False), now, now))

    conn.commit()
    conn.close()
    camb_rows = wait_for_db_tasks("T01-CHKF-S%-CamB")
    for tid, name, status, outputs_json in camb_rows:
        outs = json.loads(outputs_json or "[]")
        if outs and os.path.exists(outs[0].get("path", "")):
            sc_idx = int(name.split("-S")[1].split("-")[0])
            out_b = os.path.join(STORYBOARD_DIR, f"Canh_{sc_idx:02d}_CamB_CanCanh_OTS.png")
            shutil.copy2(outs[0]["path"], out_b)
            shutil.copy2(outs[0]["path"], os.path.join(EP1_KF_DIR, f"SHOT_{sc_idx:02d}_T2_muse.png"))

    # Re-assemble updated contact sheets
    w, h = 270, 480
    pairs = [(i, os.path.join(STORYBOARD_DIR, f"Canh_{i:02d}_CamA_KhongGian.png"), os.path.join(STORYBOARD_DIR, f"Canh_{i:02d}_CamB_CanCanh_OTS.png")) for i in range(1, 21)]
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
            draw.text((x_a + 8, y_top + 8), f"CANH {sc_idx:02d} - CAM A (60mm Khoa Khong Gian)", fill=(100, 230, 255))
            draw.text((x_b + 8, y_top + 8), f"CANH {sc_idx:02d} - CAM B (85mm Day Can Dong Truc)", fill=(255, 220, 100))
        for dst_dir in [STORYBOARD_DIR, ARTIFACT_DIR]:
            sheet.save(os.path.join(dst_dir, f"Bang_Storyboard_Tap01_RPNG_Phan{part_no}.jpg"), quality=92)
    log("✅ Stage 1 Completed: All 20 scenes locked in continuous spatial zones!")

VOICE_PROFILES = {
    "Bà Tuyền": (
        "the 58-year-old haughty wealthy Vietnamese matriarch in her burgundy-red lace áo dài and white pearl necklace",
        "locked consistent haughty authoritative mature Vietnamese female contralto voice, 180Hz, crisp stern upper-class diction, native Northern Vietnamese Hanoi accent (Giọng nữ trưởng bối quyền quý sắc lạnh, phát âm tiếng Việt giọng Miền Bắc Hà Nội chuẩn 100%, rõ từng chữ, TUYỆT ĐỐI KHÔNG nói giọng miền Nam)"
    ),
    "Bà Mai": (
        "the 60-year-old humble kind-hearted Vietnamese countryside mother in her plain grey short-sleeve collared blouse",
        "locked consistent gentle warm emotional elderly Vietnamese female voice, 186Hz, tender maternal timbre, native Northern Vietnamese Hanoi accent (Giọng người mẹ quê hiền hậu ấm áp, xúc động nghẹn ngào, phát âm tiếng Việt giọng Miền Bắc Hà Nội chuẩn 100%, rõ từng chữ, TUYỆT ĐỐI KHÔNG nói giọng miền Nam)"
    ),
    "Ông Hòa": (
        "the 63-year-old dignified Vietnamese countryside father in his simple worn grey short-sleeve cotton button-down shirt",
        "locked consistent dignified deep elderly Vietnamese male bass-baritone voice, 108Hz, solemn calm paternal authority, native Northern Vietnamese Hanoi accent (Giọng nam trưởng bối Chủ tịch trầm vang uy nghiêm đĩnh đạc, nhịp nói chắc nặng ký, phát âm tiếng Việt giọng Miền Bắc Hà Nội chuẩn 100%, rõ từng chữ, TUYỆT ĐỐI KHÔNG nói giọng miền Nam)"
    ),
    "Minh Khang": (
        "the 35-year-old handsome upright Vietnamese architect in his dark navy tailored suit jacket with emerald satin lapels and bow tie",
        "locked consistent bright confident young Vietnamese male tenor voice, 136Hz, clear resolute dramatic timbre, native Northern Vietnamese Hanoi accent (Giọng nam trẻ sáng rõ khỏe khoắn, đanh thép bản lĩnh, phát âm tiếng Việt giọng Miền Bắc Hà Nội chuẩn 100%, rõ từng chữ, TUYỆT ĐỐI KHÔNG nói giọng miền Nam)"
    ),
    "Ngọc Lan": (
        "the 32-year-old haughty wealthy Vietnamese wife with long straight dark hair in her dark navy silk button-down blouse",
        "locked consistent sharp haughty young Vietnamese female mezzo-soprano voice, 238Hz, cold piercing cadence, native Northern Vietnamese Hanoi accent (Giọng nữ trẻ đanh sắc kiêu ngạo, lạnh lùng cao ngạo, phát âm tiếng Việt giọng Miền Bắc Hà Nội chuẩn 100%, rõ từng chữ, TUYỆT ĐỐI KHÔNG nói giọng miền Nam)"
    ),
    "Gia Huy": (
        "the 26-year-old arrogant wealthy young Vietnamese man in his tailored navy double-breasted suit jacket with gold buttons over burgundy shirt",
        "locked consistent smug arrogant young Vietnamese male lyric-tenor voice, 130Hz, mocking cadence, native Northern Vietnamese Hanoi accent (Giọng nam trẻ ngạo mạn khinh khỉnh, phát âm tiếng Việt giọng Miền Bắc Hà Nội chuẩn 100%, rõ từng chữ, TUYỆT ĐỐI KHÔNG nói giọng miền Nam)"
    ),
}

# 20 Scenes with Split-Clause Native Lip-Sync:
# (sc_idx, speaker_key, clause_a_camA, clause_b_camB, cama_motion, camb_motion)
EP1_SPLIT_CLAUSE_SCENES = [
    (1, "Bà Tuyền",
     "Ông bà mang giỏ quà quê rẻ tiền này vào đây,",
     "chỉ làm xấu mặt thông gia nhà họ Đặng!",
     "Bà Tuyền on the left disdainfully pushes the woven bamboo gift basket toward the table edge with two fingers while speaking immediately; Ông Hòa and Bà Mai on the right keep their lips 100% sealed shut.",
     "Bà Tuyền sneers coldly with sharp upper-class contempt as she finishes speaking, pulling her fingers back from the bamboo gift basket."),
    (2, "Bà Mai",
     "Bố mẹ mang hộp trà sen ướp thủ công ở quê lên,",
     "để mừng ngày vui của hai con trên thành phố.",
     "Bà Mai on the left warmly lifts the brown kraft-paper lotus tea box tied with hemp twine at chest height toward Minh Khang while speaking immediately; Minh Khang and Ông Hòa keep their lips 100% sealed shut.",
     "Bà Mai holds the brown kraft-paper lotus tea box at chest height and speaks warmly with a gentle maternal smile."),
    (3, "Gia Huy",
     "Nhìn bộ quần áo vải thô bạc màu kìa mẹ,",
     "trông chẳng khác gì người giúp việc dưới quê mới lên!",
     "Gia Huy on the left holds his crystal red wine glass at chest level and points mockingly while speaking immediately; Bà Tuyền beside him on the right keeps her lips 100% sealed shut.",
     "Gia Huy swirls his red wine glass and points mockingly with an arrogant grin as he speaks."),
    (4, "Ngọc Lan",
     "Em đang bận đón Chủ tịch Tập đoàn Hoàng Gia,",
     "anh bảo bố mẹ đứng gọn vào góc kia đi.",
     "Ngọc Lan on the right glances at her wristwatch at chest height and immediately opens her mouth to speak coldly; Minh Khang on the left keeps his lips 100% sealed shut.",
     "Ngọc Lan lowers her wristwatch slightly at chest height and speaks with cold, dismissive impatience."),
    (5, "Bà Tuyền",
     "Nhà này chỉ uống rượu vang ngoại nhập đắt tiền,",
     "thứ trà quê rẻ rúng đó ai mà nuốt nổi.",
     "Bà Tuyền on the right keeps her arms folded across her burgundy lace áo dài and speaks scornfully while looking at the tea packet; Bà Mai on the left keeps her lips 100% sealed shut.",
     "Bà Tuyền raises her chin with arms folded over her burgundy lace áo dài and speaks with icy upper-class disdain."),
    (6, "Minh Khang",
     "Bố mẹ anh vượt trăm cây số lên mừng các con,",
     "em và gia đình đừng có quá đáng như vậy!",
     "Minh Khang in the center foreground raises his hand protectively at chest height and speaks immediately with righteous anger; Ngọc Lan and Gia Huy behind him keep their lips 100% sealed shut.",
     "Minh Khang clenches his jaw and speaks with fierce protective authority and righteous indignation."),
    (7, "Ngọc Lan",
     "Dự án năm mươi tỷ của Tập đoàn Hoàng Gia tối nay,",
     "chắc chắn thuộc về công ty em và Gia Huy.",
     "Ngọc Lan on the left rests one hand on the leather dossier and raises her champagne flute while speaking boastfully; Bà Tuyền on the right keeps her lips 100% sealed shut.",
     "Ngọc Lan holds her crystal champagne flute at chest height and speaks with a smug, self-satisfied smile."),
    (8, "Minh Khang",
     "Bản quy hoạch gỗ sinh thái tâm huyết này,",
     "anh đã thức trắng ba tháng để vẽ cho công ty em đấy!",
     "Minh Khang on the left presses his open palm firmly down onto the white architectural blueprint on the counter while speaking immediately; Ngọc Lan on the right keeps her lips 100% sealed shut.",
     "Minh Khang presses his hand down toward the blueprint and speaks with hurt betrayal and earnest intensity."),
    (9, "Ngọc Lan",
     "Anh chỉ là người vẽ thuê không tên tuổi trong nhà,",
     "đứng trên thương trường ký kết là tên của tôi!",
     "Ngọc Lan on the right points her right hand proudly to her own chest while speaking arrogantly across the counter; Minh Khang on the left keeps his lips 100% sealed shut.",
     "Ngọc Lan tilts her chin up haughtily and points to her own chest as she speaks with cold, ungrateful arrogance."),
    (10, "Ông Hòa",
     "Ba năm qua thằng Khang lùi về sau hỗ trợ con,",
     "sao con nỡ phủi sạch công sức của chồng mình?",
     "Ông Hòa in the center foreground stands upright in his simple worn grey shirt and speaks with calm paternal dignity; Minh Khang and Bà Mai beside him keep their lips 100% sealed shut.",
     "Ông Hòa speaks in a calm, deep, resonant voice, his weathered face radiating quiet paternal dignity and reproach."),
    (11, "Ngọc Lan",
     "Bố ở dưới quê biết gì chuyện doanh nghiệp lớn,",
     "mà dám lên tiếng dạy bảo con ở đây!",
     "Ngọc Lan on the left keeps one arm folded and waves her other hand dismissively while speaking insolently; Ông Hòa and Bà Mai on the right keep their lips 100% sealed shut.",
     "Ngọc Lan waves her hand dismissively at chest height and speaks with an insolent, condescending sneer."),
    (12, "Bà Tuyền",
     "Khách quý thượng lưu sắp tới dự tiệc rồi,",
     "đưa ông bà xuống ăn tạm dưới góc bếp đi!",
     "Bà Tuyền in the center foreground extends her right arm pointing commandingly toward the right while speaking cruelly; Ông Hòa and Bà Mai behind her keep their lips 100% sealed shut.",
     "Bà Tuyền points her arm commandingly to the right and speaks with cold, ruthless arrogance."),
    (13, "Minh Khang",
     "Người không tôn trọng đấng sinh thành của tôi,",
     "thì không xứng đáng ngồi chung một bàn tiệc!",
     "Minh Khang in the center foreground grips the woven bamboo gift basket handle firmly at chest height while speaking with blazing fury; Ông Hòa and Bà Mai behind him keep their lips 100% sealed shut.",
     "Minh Khang grips the bamboo basket handle tightly and speaks with blazing righteous fury and filial devotion."),
    (14, "Gia Huy",
     "Anh làm cao với ai, tôi đã gạch tên anh khỏi hồ sơ,",
     "để tôi đứng tên Tổng công trình sư dự án rồi!",
     "Gia Huy on the left holds up the dark hardbound project folder at chest height and taps it smugly while speaking boastfully; Minh Khang on the right keeps his lips 100% sealed shut.",
     "Gia Huy taps the dark project folder at chest height and speaks with a brazen, boastful grin."),
    (15, "Ông Hòa",
     "Tập đoàn Hoàng Gia yêu cầu gỗ lim xanh kháng ẩm đặc chủng,",
     "thông số gỗ thường này sẽ trượt thầu ngay lập tức.",
     "Ông Hòa on the left points one steady weathered index finger down at the wooden timber sample block on the counter while speaking clearly; Gia Huy on the right keeps his lips 100% sealed shut.",
     "Ông Hòa points his finger steadily at the timber block and speaks with razor-sharp master-craftsman authority."),
    (16, "Minh Khang",
     "Kể từ giây phút này, tôi chấm dứt tư cách cố vấn,",
     "và rút toàn bộ bản vẽ thiết kế khỏi công ty!",
     "Minh Khang on the left presses his right hand firmly onto the rolled white blueprint tube while speaking resolutely; Ông Hòa and Bà Mai beside him keep their lips 100% sealed shut.",
     "Minh Khang grips the rolled white blueprint tube and speaks with ice-cold, uncompromising resolve."),
    (17, "Bà Tuyền",
     "Bước chân ra khỏi cánh cửa biệt thự này,",
     "thì đừng bao giờ quay lại ăn bám nhà họ Đặng nữa!",
     "Bà Tuyền on the left stands with one hand on her waist and points furiously toward the left exit while shouting immediately; Ngọc Lan on the right keeps her lips 100% sealed shut.",
     "Bà Tuyền points her finger furiously toward the left and speaks with a venomous, arrogant glare."),
    (18, "Bà Mai",
     "Mẹ từng thương yêu con như con đẻ trong nhà,",
     "không ngờ đồng tiền làm con quên hết đạo lý làm người.",
     "Bà Mai on the left cradles the woven bamboo countryside gift basket against her chest with both hands and speaks with heartbroken moral dignity; Ngọc Lan on the right keeps her lips 100% sealed shut.",
     "Bà Mai hugs the woven bamboo gift basket against her chest and speaks with tearful, heartbroken dignity."),
    (19, "Ông Hòa",
     "Thông báo cho lâm trường dừng ngay toàn bộ lô gỗ lim xanh,",
     "không cấp một tấc gỗ nào cho công ty Hoàng Lan nữa!",
     "Outside in the illuminated villa courtyard, Ông Hòa on the left holds his black smartphone to his ear and immediately opens his mouth to speak with commanding authority; Minh Khang on the right keeps his lips 100% sealed shut.",
     "Ông Hòa presses the black smartphone to his ear and speaks aloud with the supreme commanding authority of a hidden timber syndicate chairman."),
    (20, "Minh Khang",
     "Khi nhà vợ chà đạp cha mẹ chồng dưới chân,",
     "liệu người chồng nào còn có thể nhẫn nhịn được nữa?",
     "In the villa courtyard foreground, Minh Khang rests his hand on the open black car door frame, turns his head back over his shoulder, and speaks immediately; Ngọc Lan in the blurred background keeps her lips 100% sealed shut.",
     "Minh Khang holds the black car door frame, looks back over his shoulder with a piercing gaze, and speaks the final question aloud with deep emotional resonance.")
]

def build_clause_video_prompt(speaker_key, clause_text, motion_desc, is_camb=False):
    spk_desc, voice_desc = VOICE_PROFILES[speaker_key]
    lens_str = "85mm f/1.8 High-Key Commercial Short-Drama Close-Up shot" if is_camb else "60mm f/2.0 High-Key Commercial Short-Drama Waist-Up Medium shot"
    return (
        f"Photorealistic live-action 9:16 vertical High-Key Commercial Short-Drama video ({lens_str}, ReelShort / Douyin commercial drama style). "
        "ABSOLUTE ZERO TEXT & ZERO SUBTITLES LOCK: Do NOT render, draw, or overlay ANY subtitles, captions, spoken words, letters, logos, or watermarks anywhere on the video frames (0% text on screen). "
        "Animate the attached opening frame faithfully in ONE continuous locked camera shot with NO camera cut, NO angle switch, and 100% ZERO face/age/hair/outfit/prop drift. "
        f"Subtle natural acting movement: {motion_desc} "
        f"MANDATORY AUDIBLE VIETNAMESE SPEECH & IMMEDIATE LIP-SYNC ONSET AT 0.08s (ZERO SILENT ACTING): Starting immediately at 0.08s at a natural Vietnamese drama speaking pace (1.0x natural tempo), ONLY {spk_desc} MUST visibly open their mouth and speak out loud with exact 1-to-1 Vietnamese lip-sync in a {voice_desc}: \"{clause_text}\" "
        "Immediately after the final syllable, the speaker closes their mouth cleanly with zero extra mumbling and holds a sharp silent micro-expression. "
        "STRICT SILENT-LISTENER MOUTH LOCK: Every other person visible in the frame MUST keep their lips 100% FIRMLY SEALED SHUT and motionless from 0.0s to the end of the clip — zero dual-talking. "
        "Clear loud spoken dialogue voice and quiet room tone only; no background music, no off-screen narration."
    )

def compute_clip_speech_window(mp4_path):
    """Returns (max_rms, t_speech_start, t_speech_end) where speech is strictly active (RMS >= 36% of peak), eliminating all closed-mouth frames."""
    cmd = [FFMPEG, "-v", "error", "-i", mp4_path, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    if not raw or len(raw) < 1600:
        return 0, 0.1, 2.8
    samples = struct.unpack(f"<{len(raw)//2}h", raw)
    sr = 16000
    win = int(0.05 * sr) # 50ms
    rms_list = [math.sqrt(sum(x*x for x in samples[i:i+win]) / float(win)) for i in range(0, len(samples) - win, win)]
    if not rms_list:
        return 0, 0.1, 2.8
    sorted_r = sorted(rms_list)
    noise_floor = sorted_r[int(len(sorted_r) * 0.20)]
    peak_level  = sorted_r[int(len(sorted_r) * 0.92)]
    max_rms = int(max(rms_list))

    # Strict vocal threshold: must be well above rustle/cloth noise
    thresh = max(noise_floor * 2.5, noise_floor + (peak_level - noise_floor) * 0.34, 1400.0)
    active = [idx for idx, r in enumerate(rms_list) if r >= thresh]
    if not active:
        thresh_low = max(noise_floor * 1.8, 800.0)
        active = [idx for idx, r in enumerate(rms_list) if r >= thresh_low]
    if not active:
        return max_rms, 0.1, 2.8

    # Require at least 2 consecutive 50ms windows (100ms of solid vocal energy) to mark speech start
    valid_idxs = [idx for idx in active if (idx+1 in active or idx-1 in active)]
    if not valid_idxs:
        valid_idxs = active

    first_idx = valid_idxs[0]
    # Clause length is 7-10 words (~2.2s - 3.6s); ignore any trailing noise > 4.2s after speech start
    max_last_idx = first_idx + int(4.2 / 0.05)
    clause_idxs = [idx for idx in valid_idxs if idx <= max_last_idx]
    last_idx = clause_idxs[-1] if clause_idxs else valid_idxs[-1]

    t_start = max(0.0, first_idx * 0.05 - 0.10)
    t_end   = min(9.9, (last_idx + 1) * 0.05 + 0.24)
    if t_end - t_start < 1.85:
        t_end = min(9.9, t_start + 2.35)
    return max_rms, round(t_start, 3), round(t_end, 3)

def run_stage2_split_clause_videos():
    log("=== STAGE 2: QUEUING 40 SPLIT-CLAUSE MULTI-CAM VIDEOS (CAM A = CLAUSE 1, CAM B = CLAUSE 2, 100% NATIVE LIP-SYNC) ===")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("UPDATE tasks SET status='draft' WHERE status IN ('queued', 'running', 'error')")
    cur.execute("DELETE FROM tasks WHERE name LIKE 'T01-SCV2-%'")
    now = time.time()

    for sc_idx, speaker_key, clause_a, clause_b, motion_a, motion_b in EP1_SPLIT_CLAUSE_SCENES:
        src_a = os.path.join(STORYBOARD_DIR, f"Canh_{sc_idx:02d}_CamA_KhongGian.png")
        src_b = os.path.join(STORYBOARD_DIR, f"Canh_{sc_idx:02d}_CamB_CanCanh_OTS.png")
        ref_a_fn = f"rpng_v2_ep1_s{sc_idx:02d}_cama_kf.png"
        ref_b_fn = f"rpng_v2_ep1_s{sc_idx:02d}_camb_kf.png"
        shutil.copy2(src_a, os.path.join(REFS_DIR, ref_a_fn))
        shutil.copy2(src_b, os.path.join(REFS_DIR, ref_b_fn))

        name_a = f"T01-SCV2-S{sc_idx:02d}-CamA"
        prompt_a = build_clause_video_prompt(speaker_key, clause_a, motion_a, is_camb=False)
        refs_a = json.dumps([{"file": ref_a_fn, "name": f"Khung mở Cảnh {sc_idx:02d} Cam A (0.0s Exact First Frame)"}], ensure_ascii=False)

        name_b = f"T01-SCV2-S{sc_idx:02d}-CamB"
        prompt_b = build_clause_video_prompt(speaker_key, clause_b, motion_b, is_camb=True)
        refs_b = json.dumps([{"file": ref_b_fn, "name": f"Khung mở Cảnh {sc_idx:02d} Cam B (0.0s Exact First Frame)"}], ensure_ascii=False)

        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'video', ?, '9:16', 1, ?, 'queued', 0, 'Đang quay Cam A (Vế 1 thoại gốc)...', 0, ?, ?)
        """, (sc_idx * 2 - 1, name_a, prompt_a, refs_a, now, now))

        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'video', ?, '9:16', 1, ?, 'queued', 0, 'Đang quay Cam B (Vế 2 thoại gốc)...', 0, ?, ?)
        """, (sc_idx * 2, name_b, prompt_b, refs_b, now, now))

    conn.commit()
    conn.close()
    rows = wait_for_db_tasks("T01-SCV2-S%")

    # Quality Gate: verify every clip has audible speech (max_rms >= 3200); auto-regenerate any silent-mouth clip up to 2 passes
    for retry_pass in range(2):
        silent_task_ids = []
        for tid, name, status, outputs_json in rows:
            outs = json.loads(outputs_json or "[]")
            if not outs or not os.path.exists(outs[0].get("path", "")):
                silent_task_ids.append((tid, name, 0))
                continue
            mx_rms, _, _ = compute_clip_speech_window(outs[0]["path"])
            if mx_rms < 3200:
                silent_task_ids.append((tid, name, mx_rms))
        if not silent_task_ids:
            log("✅ Quality Gate Passed: All 40 Split-Clause clips have loud, active lip-synced speech!")
            break
        log(f"Quality Gate found {len(silent_task_ids)} low-voice/silent-mouth clips: {[(n, r) for _, n, r in silent_task_ids]} -> Re-queuing on Muse...")
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        now = time.time()
        for tid, name, _ in silent_task_ids:
            cur.execute("UPDATE tasks SET status='queued', account_id=NULL, thread_url=NULL, progress=0, attempts=0, error=NULL, outputs='[]', updated_at=? WHERE id=?", (now, tid))
        conn.commit()
        conn.close()
        rows = wait_for_db_tasks("T01-SCV2-S%")

    return rows

def format_srt_time(seconds):
    ms = int(round((seconds - int(seconds)) * 1000))
    s = int(seconds)
    hrs = s // 3600
    mins = (s % 3600) // 60
    secs = s % 60
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"

def run_stage3_smooth_xfade_assembly(video_rows=None):
    log("=== STAGE 3: ASSEMBLING 20 SCENES WITH 100% NATIVE LIP-SYNC & CINEMATIC XFADE / ACROSSFADE TRANSITIONS ===")
    clip_map = {}
    if video_rows:
        for tid, name, status, outputs_json in video_rows:
            outs = json.loads(outputs_json or "[]")
            if outs and os.path.exists(outs[0].get("path", "")):
                clip_map[name] = outs[0]["path"]

    scene_clips = []
    scene_durations = []

    for sc_idx, speaker_key, clause_a, clause_b, _, _ in EP1_SPLIT_CLAUSE_SCENES:
        na = f"T01-SCV2-S{sc_idx:02d}-CamA"
        nb = f"T01-SCV2-S{sc_idx:02d}-CamB"
        raw_a = os.path.join(MULTICAM_CLIPS_DIR, f"Canh_{sc_idx:02d}_CamA_V2_Raw.mp4")
        raw_b = os.path.join(MULTICAM_CLIPS_DIR, f"Canh_{sc_idx:02d}_CamB_V2_Raw.mp4")
        if na in clip_map and os.path.exists(clip_map[na]):
            shutil.copy2(clip_map[na], raw_a)
        if nb in clip_map and os.path.exists(clip_map[nb]):
            shutil.copy2(clip_map[nb], raw_b)

        mx_a, sa, ea = compute_clip_speech_window(raw_a)
        mx_b, sb, eb = compute_clip_speech_window(raw_b)
        dur_a = round(ea - sa, 3)
        dur_b = round(eb - sb, 3)

        # Intra-scene optical dissolve (0.14s xfade + 0.14s acrossfade) between Cam A (Vế 1) and Cam B (Vế 2)
        xf_in = 0.14
        offset_in = round(max(0.5, dur_a - xf_in), 3)
        merged_dur = round(dur_a + dur_b - xf_in, 3)

        scene_out = os.path.join(MULTICAM_CLIPS_DIR, f"Canh_{sc_idx:02d}_MultiCam_V2.mp4")
        fc = (
            f"[0:v]trim=start={sa:.3f}:duration={dur_a:.3f},setpts=PTS-STARTPTS,scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p[va];"
            f"[1:v]trim=start={sb:.3f}:duration={dur_b:.3f},setpts=PTS-STARTPTS,scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p[vb];"
            f"[va][vb]xfade=transition=fade:duration={xf_in}:offset={offset_in}[vout];"
            f"[0:a]atrim=start={sa:.3f}:duration={dur_a:.3f},asetpts=PTS-STARTPTS,aresample=24000,afade=t=in:st=0:d=0.05[aa];"
            f"[1:a]atrim=start={sb:.3f}:duration={dur_b:.3f},asetpts=PTS-STARTPTS,aresample=24000,afade=t=out:st={max(0.1, dur_b-0.08):.3f}:d=0.08[ab];"
            f"[aa][ab]acrossfade=d={xf_in}:c1=tri:c2=tri[aout]"
        )
        subprocess.run([
            FFMPEG, "-y", "-i", raw_a, "-i", raw_b,
            "-filter_complex", fc, "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "24000", "-ac", "1",
            scene_out
        ], check=True, capture_output=True)

        shutil.copy2(scene_out, os.path.join(EP1_SHOTS_DIR, f"SHOT_{sc_idx:02d}.mp4"))
        scene_clips.append(scene_out)
        scene_durations.append(merged_dur)
        log(f"Scene {sc_idx:02d} Merged ({merged_dur:.2f}s) | CamA Vế 1 [{sa:.2f}s..{ea:.2f}s, rms={mx_a}] --(0.14s xfade)--> CamB Vế 2 [{sb:.2f}s..{eb:.2f}s, rms={mx_b}]")

    # Chain all 20 scenes with inter-scene smooth transitions:
    # - 0.22s soft fade dissolve between indoor banquet scenes (Scenes 01..18) and courtyard scenes (19..20)
    # - 0.50s fadeblack (Dip-to-Black) between Scene 18 (Indoor Banquet Hall) and Scene 19 (Nighttime Villa Courtyard)
    log("Applying inter-scene cinematic xfade & acrossfade transitions across all 20 scenes...")
    curr_merged = scene_clips[0]
    curr_dur = scene_durations[0]
    srt_entries = []

    # Track exact subtitle start/end times accounting for xfade overlaps
    sc0_spk = EP1_SPLIT_CLAUSE_SCENES[0][1]
    sc0_txt = f"{EP1_SPLIT_CLAUSE_SCENES[0][2]} {EP1_SPLIT_CLAUSE_SCENES[0][3]}"
    srt_entries.append((1, format_srt_time(0.0), format_srt_time(max(0.5, curr_dur - 0.15)), f"{sc0_spk}: {sc0_txt}"))

    for idx in range(1, len(scene_clips)):
        sc_no = idx + 1
        next_clip = scene_clips[idx]
        next_dur = scene_durations[idx]

        # Scene 18 -> Scene 19 is the space transition from Indoor Banquet Hall to Nighttime Villa Courtyard
        if sc_no == 19:
            trans_type = "fadeblack"
            xf_d = 0.48
        else:
            trans_type = "fade"
            xf_d = 0.22

        offset = round(max(0.5, curr_dur - xf_d), 3)
        step_out = os.path.join(MULTICAM_CLIPS_DIR, f"chain_step_{sc_no:02d}.mp4")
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

        sub_start = offset
        sub_end = round(offset + next_dur - 0.15, 3)
        spk = EP1_SPLIT_CLAUSE_SCENES[idx][1]
        full_line = f"{EP1_SPLIT_CLAUSE_SCENES[idx][2]} {EP1_SPLIT_CLAUSE_SCENES[idx][3]}"
        srt_entries.append((sc_no, format_srt_time(sub_start), format_srt_time(sub_end), f"{spk}: {full_line}"))

        curr_merged = step_out
        curr_dur = round(curr_dur + next_dur - xf_d, 3)

    voice_master_mp4 = os.path.join(MULTICAM_CLIPS_DIR, "Tap_01_MultiCam_V2_VoiceOnly.mp4")
    shutil.copy2(curr_merged, voice_master_mp4)

    srt_path = os.path.join(FINAL_OUT_DIR, "Tap_01_Dung_Khinh_Cha_Me_Chong.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        for idx, st, et, txt in srt_entries:
            f.write(f"{idx}\n{st} --> {et}\n{txt}\n\n")
    shutil.copy2(srt_path, os.path.join(EP1_DIR, "subtitles.srt"))

    # Mix custom YouTube BGM with sidechain ducking
    final_master_mp4 = os.path.join(FINAL_OUT_DIR, "Tap_01_Dung_Khinh_Cha_Me_Chong_Full_HD.mp4")
    cmd_bgm = [
        FFMPEG, "-y", "-i", voice_master_mp4, "-stream_loop", "-1", "-i", BGM_PATH,
        "-filter_complex",
        "[0:a]asplit=2[voice][sc];"
        "[1:a]volume=0.25,afade=t=in:st=0:d=1.5[bgm_raw];"
        "[bgm_raw][sc]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=350[bgm_ducked];"
        "[voice][bgm_ducked]amix=inputs=2:duration=first:dropout_transition=2:weights='1.0 0.85'[aout]",
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
        final_master_mp4
    ]
    res = subprocess.run(cmd_bgm, capture_output=True, text=True)
    if res.returncode != 0:
        subprocess.run([
            FFMPEG, "-y", "-i", voice_master_mp4, "-stream_loop", "-1", "-i", BGM_PATH,
            "-filter_complex", "[1:a]volume=0.16[bgm];[0:a][bgm]amix=inputs=2:duration=first[aout]",
            "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
            final_master_mp4
        ], check=True)

    ui_master_path = os.path.join(EP1_DIR, "video.mp4")
    shutil.copy2(final_master_mp4, ui_master_path)
    log(f"🎉 EPISODE 1 V2 MASTER (CHAINED SPACE + SPLIT-CLAUSE NATIVE LIP-SYNC + XFADE TRANSITIONS) COMPLETED: {final_master_mp4} ({os.path.getsize(final_master_mp4)} bytes, duration={curr_dur:.2f}s)")

if __name__ == "__main__":
    configure_5_workers()
    run_stage1_chained_keyframes()
    v_rows = run_stage2_split_clause_videos()
    run_stage3_smooth_xfade_assembly(v_rows)
