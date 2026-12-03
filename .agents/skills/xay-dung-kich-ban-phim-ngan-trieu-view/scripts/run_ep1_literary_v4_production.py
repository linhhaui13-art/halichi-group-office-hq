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
LIT_CLIPS_DIR = os.path.join(FINAL_OUT_DIR, "Video_Clips_Tap_01_Literary_V4")
BGM_PATH = os.path.join(TOOL_DIR, "data", "scene-postproduction", "music", "bgm_kVQbz5MG2Ms.mp3")
EP1_DIR = r"C:\Users\ADMIN\AppData\Local\XuongPhim\output\family_drama_batches\batch_20261124_124536_827071\series_001_BATCH_20261124_124536_827071\ep_001"
EP1_KF_DIR = os.path.join(EP1_DIR, "keyframes")
EP1_SHOTS_DIR = os.path.join(EP1_DIR, "shots")
ARTIFACT_DIR = r"C:\Users\ADMIN\.gemini\antigravity\brain\41be8f08-1ea8-4b2a-89d2-146877eef0f5"
FFMPEG = r"C:\ffmpeg\bin\ffmpeg.exe"

os.makedirs(LIT_CLIPS_DIR, exist_ok=True)
os.makedirs(EP1_KF_DIR, exist_ok=True)
os.makedirs(EP1_SHOTS_DIR, exist_ok=True)

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def is_port_open():
    for _ in range(3):
        try:
            with socket.create_connection(("127.0.0.1", 28790), timeout=5):
                return True
        except Exception:
            time.sleep(1)
    return False

def ensure_server_running():
    if is_port_open():
        return
    # Double check if process is already running before spawning a new one
    res = subprocess.run(["tasklist", "/FI", "IMAGENAME eq HaHanhNhi-XuongSanXuatFilmViet.exe"], capture_output=True, text=True)
    if "HaHanhNhi-XuongSanXuatFilmViet.exe" in res.stdout:
        time.sleep(3)
        if is_port_open():
            return
    log("Starting HaHanhNhi-XuongSanXuatFilmViet.exe on port 28790...")
    try:
        conn = sqlite3.connect(DB_PATH, timeout=15)
        conn.execute("UPDATE tasks SET status='queued', progress=0, error=NULL WHERE status='running'")
        conn.commit()
        conn.close()
    except Exception:
        pass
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

VOICE_PROFILES = {
    "Bà Tuyền": (
        1,
        "the 58-year-old haughty wealthy Vietnamese matriarch in her burgundy-red lace áo dài and white pearl necklace",
        "locked consistent haughty authoritative mature Vietnamese female contralto voice, 180Hz, crisp stern upper-class diction, native Northern Vietnamese Hanoi accent (Giọng nữ trưởng bối quyền quý sắc lạnh, phát âm tiếng Việt giọng Miền Bắc Hà Nội chuẩn 100%, rõ từng chữ, TUYỆT ĐỐI KHÔNG nói giọng miền Nam)"
    ),
    "Minh Khang": (
        2,
        "the 35-year-old handsome upright Vietnamese architect in his dark navy tailored suit jacket with emerald satin lapels and bow tie",
        "locked consistent bright confident young Vietnamese male tenor voice, 136Hz, clear resolute dramatic timbre, native Northern Vietnamese Hanoi accent (Giọng nam trẻ sáng rõ khỏe khoắn, đanh thép bản lĩnh, phát âm tiếng Việt giọng Miền Bắc Hà Nội chuẩn 100%, rõ từng chữ, TUYỆT ĐỐI KHÔNG nói giọng miền Nam)"
    ),
    "Ngọc Lan": (
        3,
        "the 32-year-old haughty wealthy Vietnamese wife with long straight dark hair in her dark navy silk button-down blouse",
        "locked consistent sharp haughty young Vietnamese female mezzo-soprano voice, 238Hz, cold piercing cadence, native Northern Vietnamese Hanoi accent (Giọng nữ trẻ đanh sắc kiêu ngạo, lạnh lùng cao ngạo, phát âm tiếng Việt giọng Miền Bắc Hà Nội chuẩn 100%, rõ từng chữ, TUYỆT ĐỐI KHÔNG nói giọng miền Nam)"
    ),
    "Bà Mai": (
        10,
        "the 60-year-old humble kind-hearted Vietnamese countryside mother in her plain grey short-sleeve collared blouse",
        "locked consistent gentle warm emotional elderly Vietnamese female voice, 186Hz, tender maternal timbre, native Northern Vietnamese Hanoi accent (Giọng người mẹ quê hiền hậu ấm áp, xúc động nghẹn ngào, phát âm tiếng Việt giọng Miền Bắc Hà Nội chuẩn 100%, rõ từng chữ, TUYỆT ĐỐI KHÔNG nói giọng miền Nam)"
    ),
    "Ông Hòa": (
        10,
        "the 63-year-old dignified Vietnamese countryside father in his simple worn grey short-sleeve cotton button-down shirt",
        "locked consistent dignified deep elderly Vietnamese male bass-baritone voice, 108Hz, solemn calm paternal authority, native Northern Vietnamese Hanoi accent (Giọng nam trưởng bối Chủ tịch trầm vang uy nghiêm đĩnh đạc, nhịp nói chắc nặng ký, phát âm tiếng Việt giọng Miền Bắc Hà Nội chuẩn 100%, rõ từng chữ, TUYỆT ĐỐI KHÔNG nói giọng miền Nam)"
    ),
    "Gia Huy": (
        11,
        "the 26-year-old arrogant wealthy young Vietnamese man in his tailored navy double-breasted suit jacket with gold buttons over burgundy shirt",
        "locked consistent smug arrogant young Vietnamese male lyric-tenor voice, 130Hz, mocking cadence, native Northern Vietnamese Hanoi accent (Giọng nam trẻ ngạo mạn khinh khỉnh, phát âm tiếng Việt giọng Miền Bắc Hà Nội chuẩn 100%, rõ từng chữ, TUYỆT ĐỐI KHÔNG nói giọng miền Nam)"
    ),
}

# 20 Interlocking Literary Beats of Episode 1:
# (sc_idx, speaker_key, literary_hook_dialogue, edit_mode, axial_crop_box, motion_desc)
EP1_LITERARY_20_BEATS = [
    (1,  "Bà Tuyền",
         "Ông bà mang giỏ quà quê rẻ tiền này vào đây, chỉ làm xấu mặt buổi tiệc thượng lưu của nhà tôi!",
         "inclip_punchin", (0.0, 0.04, 0.72, 0.76),
         "Bà Tuyền on the left forcefully sweeps her right hand across the white banquet table to knock the woven bamboo countryside gift basket flying off the table edge so it crashes heavily down to the floor with a loud thud while speaking coldly; Ông Hòa and Bà Mai on the right flinch in hurt shock with their lips 100% sealed shut."),
    (2,  "Bà Mai",
         "Thấy các con mở tiệc mừng lớn, bố mẹ mới mang hộp trà sen tự ướp ở quê lên biếu thông gia.",
         "single_cama",    (0.0, 0.04, 0.70, 0.76),
         "Bà Mai on the left holds up the slightly dented brown kraft-paper lotus tea box tied with hemp twine that she just picked up at chest height toward Minh Khang while speaking with trembling maternal warmth; Minh Khang and Ông Hòa listen with their lips 100% sealed shut."),
    (3,  "Gia Huy",
         "Mẹ nhìn hộp trà móp méo với bộ đồ bạc màu kìa, trông chẳng khác gì người giúp việc mới dưới quê lên!",
         "inclip_punchin", (0.0, 0.03, 0.74, 0.77),
         "Gia Huy on the left holds his crystal red wine glass at chest height and points mockingly toward the dented tea box and faded clothes while speaking with an arrogant sneer; Bà Tuyền beside him on the right keeps her arms folded with her lips 100% sealed shut."),
    (4,  "Ngọc Lan",
         "Khách quý sắp tới mà để họ thấy cảnh quê mùa này, anh Khang bảo bố mẹ đứng khuất vào góc tường đi!",
         "single_camb",    (0.28, 0.03, 1.0, 0.75),
         "Ngọc Lan checks her wristwatch at chest height in impatient embarrassment and immediately speaks with cold dismissive urgency."),
    (5,  "Bà Tuyền",
         "Ngọc Lan nói đúng đấy, tiệc rượu vang đón Chủ tịch Hoàng Gia chứ có phải chỗ uống trà quê rẻ rúng đâu!",
         "single_cama",    (0.26, 0.03, 1.0, 0.75),
         "Bà Tuyền on the right keeps her arms folded across her burgundy lace áo dài behind the red wine bottle and speaks scornfully while looking down at the lotus tea packet; Bà Mai on the left keeps her lips 100% sealed shut."),
    (6,  "Minh Khang",
         "Bố mẹ anh vượt trăm cây số lên mừng buổi tiệc đón Chủ tịch Hoàng Gia, sao cả nhà lại coi thường ông bà như vậy?",
         "inclip_punchin", (0.14, 0.03, 0.86, 0.75),
         "Minh Khang in the center foreground raises his hand protectively at chest height to shield his parents and speaks with righteous indignation; Ngọc Lan and Gia Huy behind him keep their lips 100% sealed shut."),
    (7,  "Ngọc Lan",
         "Vì tối nay là lễ ký hợp đồng năm mươi tỷ với Tập đoàn Hoàng Gia, tôi không cho phép ai làm hỏng cơ hội của công ty!",
         "single_cama",    (0.04, 0.03, 0.80, 0.76),
         "Ngọc Lan on the left presses one hand on the leather project contract dossier on the podium and raises her champagne flute while speaking with cold ambition; Bà Tuyền on the right keeps her lips 100% sealed shut."),
    (8,  "Minh Khang",
         "Em sợ bố mẹ anh làm hỏng hợp đồng năm mươi tỷ, nhưng chính bản quy hoạch gỗ này là anh thức trắng ba tháng vẽ cho em đấy!",
         "inclip_punchin", (0.0, 0.03, 0.72, 0.76),
         "Minh Khang on the left presses his open palm firmly down onto the white architectural blueprint on the counter while speaking with earnest betrayal; Ngọc Lan on the right keeps her lips 100% sealed shut."),
    (9,  "Ngọc Lan",
         "Anh thức trắng vẽ trong nhà thì chỉ là người vẽ thuê, đứng trên bản hợp đồng thương trường tối nay là tên của tôi!",
         "single_camb",    (0.28, 0.03, 1.0, 0.75),
         "Ngọc Lan tilts her chin up haughtily and points her hand proudly to her own chest as she speaks with cold ungrateful arrogance."),
    (10, "Ông Hòa",
         "Ba năm qua thằng Khang lùi về sau nhường tên cho con, sao giờ con lại bảo chồng mình chỉ là người vẽ thuê?",
         "single_cama",    (0.16, 0.03, 0.84, 0.75),
         "Ông Hòa in the center foreground stands upright in his simple worn grey shirt and speaks with calm, solemn paternal reproach; Minh Khang and Bà Mai beside him keep their lips 100% sealed shut."),
    (11, "Ngọc Lan",
         "Bố ở dưới quê biết gì chuyện hợp đồng doanh nghiệp lớn, mà dám lên tiếng dạy bảo con giữa sảnh tiệc này!",
         "inclip_punchin", (0.0, 0.03, 0.68, 0.75),
         "Ngọc Lan on the left keeps one arm folded and waves her other hand dismissively while speaking insolently toward her father-in-law; Ông Hòa and Bà Mai on the right keep their lips 100% sealed shut."),
    (12, "Bà Tuyền",
         "Đã không biết chuyện thượng lưu thì đừng đứng ở sảnh nữa, đưa ông bà xuống ngồi ăn tạm dưới góc bếp đi!",
         "single_cama",    (0.12, 0.03, 0.88, 0.76),
         "Bà Tuyền in the center foreground extends her right arm pointing commandingly toward the back kitchen corridor while speaking cruelly; Ông Hòa and Bà Mai behind her keep their lips 100% sealed shut."),
    (13, "Minh Khang",
         "Các người dám đuổi đấng sinh thành của tôi xuống góc bếp, thì dự án này tôi cũng không hợp tác nữa!",
         "inclip_punchin", (0.12, 0.03, 0.86, 0.76),
         "Minh Khang in the center foreground grips the woven bamboo gift basket handle firmly at chest height while speaking with blazing righteous fury; Ông Hòa and Bà Mai behind him keep their lips 100% sealed shut."),
    (14, "Gia Huy",
         "Anh dọa không hợp tác với ai, tôi đã gạch tên anh khỏi hồ sơ để tôi đứng tên Tổng công trình sư rồi!",
         "inclip_punchin", (0.0, 0.03, 0.72, 0.75),
         "Gia Huy on the left holds up the dark hardbound project folder with the crossed-out line at chest height and taps it smugly while speaking boastfully; Minh Khang on the right keeps his lips 100% sealed shut."),
    (15, "Ông Hòa",
         "Cậu cướp chức Tổng công trình sư, mà không nhận ra khối gỗ mẫu trong hồ sơ này là gỗ tạp không chịu được ẩm sao?",
         "single_cama",    (0.0, 0.03, 0.72, 0.76),
         "Ông Hòa on the left points one steady weathered index finger down at the wooden timber sample block on the counter while speaking with razor-sharp master-craftsman authority; Gia Huy on the right keeps his lips 100% sealed shut."),
    (16, "Minh Khang",
         "Đã tự xưng là Tổng công trình sư mà không phân biệt nổi gỗ mẫu, vậy tôi rút toàn bộ bản vẽ gốc ngay tại đây!",
         "inclip_punchin", (0.04, 0.03, 0.78, 0.75),
         "Minh Khang on the left grips the rolled white architectural blueprint tube on the table while keeping his left arm protectively around his father Ông Hòa and speaking with ice-cold resolve; Ông Hòa and Bà Mai keep their lips 100% sealed shut."),
    (17, "Bà Tuyền",
         "Anh dám ôm bản vẽ bỏ đi vì bố mẹ quê, thì bước ra khỏi cửa biệt thự này đừng bao giờ quay lại nữa!",
         "single_cama",    (0.0, 0.03, 0.74, 0.75),
         "Bà Tuyền on the left stands with one hand on her waist and points furiously toward the main exit door while shouting; Ngọc Lan beside her on the right keeps her lips 100% sealed shut."),
    (18, "Bà Mai",
         "Chúng tôi bước ra khỏi cửa nhà cô ngay bây giờ, chỉ tiếc ba năm qua đã thương lầm một nàng dâu vô ơn!",
         "single_cama",    (0.0, 0.03, 0.70, 0.75),
         "Bà Mai on the left cradles the woven bamboo countryside gift basket against her chest with both hands and speaks with heartbroken moral dignity; Ngọc Lan on the right keeps her lips 100% sealed shut."),
    (19, "Ông Hòa",
         "Alô lâm trường à, hủy ngay lô gỗ lim xanh cấp cho Hoàng Gia, tuyệt đối không giao một tấc gỗ nào cho nhà họ Đặng!",
         "single_camb",    (0.0, 0.03, 0.72, 0.75),
         "Outside in the illuminated nighttime villa courtyard, Ông Hòa presses the black smartphone to his ear and speaks aloud with the supreme commanding authority of a hidden timber syndicate chairman."),
    (20, "Minh Khang",
         "Khi nguồn gỗ độc quyền bị chính người cha quê các người khinh rẻ khóa lại, liệu hợp đồng năm mươi tỷ kia còn giữ nổi không?",
         "single_cama",    (0.04, 0.03, 0.76, 0.75),
         "In the nighttime villa courtyard foreground, Minh Khang rests his hand on the open black luxury car door frame, turns his head back over his shoulder, and speaks the final question aloud with piercing resolve; Ngọc Lan in the blurred background keeps her lips 100% sealed shut.")
]

def wait_for_db_tasks(prefix):
    while True:
        ensure_server_running()
        try:
            conn = sqlite3.connect(DB_PATH, timeout=30)
            cur = conn.cursor()
            now = time.time()
            cur.execute(f"""
                UPDATE tasks
                SET status='queued', thread_url=NULL, account_id=NULL, attempts=0, error=NULL, progress=0, updated_at=?
                WHERE name LIKE '{prefix}' AND (status='error' OR status='draft' OR (status='running' AND updated_at < ?))
            """, (now, now - 140))
            conn.commit()
            rows = cur.execute(f"SELECT id, name, status, outputs FROM tasks WHERE name LIKE '{prefix}' ORDER BY id").fetchall()
            conn.close()
        except Exception as e:
            log(f"DB busy ({e}), retrying in 3s...")
            time.sleep(3)
            continue

        done_cnt = sum(1 for r in rows if r[2] == "done")
        run_cnt  = sum(1 for r in rows if r[2] == "running")
        que_cnt  = sum(1 for r in rows if r[2] == "queued")
        log(f"Progress [{prefix}]: {done_cnt}/{len(rows)} done | running={run_cnt} | queued={que_cnt}")
        if done_cnt >= len(rows) and len(rows) > 0:
            return rows
        time.sleep(8)

def update_scene01_knock_basket_keyframe():
    """Updates Scene 01 Keyframe to show Bà Tuyền forcefully knocking the bamboo gift basket flying off the table edge."""
    log("=== STEP 1: UPDATING SCENE 01 KEYFRAME (BÀ TUYỀN HẤT TUNG GIỎ QUÀ QUÊ VĂNG KHỎI BÀN RƠI XUỐNG ĐẤT) ===")
    configure_5_workers()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("UPDATE tasks SET status='draft' WHERE status IN ('queued', 'running', 'error')")
    cur.execute("DELETE FROM tasks WHERE name LIKE 'T01-LITKF-%'")
    now = time.time()

    prompt_s01_a = (
        "Photorealistic 9:16 vertical High-Key Commercial Short-Drama Waist-Up Medium Shot (60mm f/2.0 portrait lens, ReelShort / Douyin commercial drama visual style). "
        "FRAMING & SCALE LOCK: Frame characters strictly from WAIST / HIP BELT UP (characters fill 75% of the vertical frame height with 1:1 realistic human head and eye-level proportions). "
        "LIGHTING & BOKEH: Bright high-key studio softbox commercial lighting with luminous porcelain-peach skin tones, crisp eye catchlights, and a softly blurred f/2.0 creamy bokeh luxury champagne-cream banquet wall background matching Reference Image #3. "
        "EXPLOSIVE OPENING HOOK ACTION: At the white banquet table edge in the lower foreground, on the LEFT the 58-year-old haughty wealthy Vietnamese matriarch (Bà Tuyền, exact face/high chignon hair/white pearl necklace/burgundy-red lace áo dài from Reference Image #1) forcefully sweeps the back of her hand to knock a rustic woven bamboo countryside gift basket (with oranges, green bananas, and a brown kraft-paper lotus tea box) tilting and flying off the table edge in mid-air as it plunges toward the floor! On the RIGHT at identical eye level, the 63-year-old countryside father (Ông Hòa, LEFT of Reference Image #2, in simple worn grey cotton shirt) and the 60-year-old countryside mother (Bà Mai, RIGHT of Reference Image #2, in plain grey blouse) reach their hands out in startled shock as the basket falls. "
        "All mouths naturally closed at 0.0s ready for speech. STRICT ZERO-TEXT RULE: 0% text, 0% letters, 0% subtitles, 0% logos or watermarks anywhere."
    )
    refs_s01_a = [
        {"file": "rpng_actor_tuyen.png", "name": "Reference Image #1 — Bà Đặng Bích Tuyền"},
        {"file": "rpng_duo_hoa_mai.png", "name": "Reference Image #2 — Ông Vũ Văn Hòa (trái) & Bà Lê Thị Mai (phải)"},
        {"file": "rpng_chain_anchor_s01.png", "name": "Reference Image #3 — Khóa không gian sảnh tiệc kem sáng"}
    ]
    cur.execute("""
        INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, attempts, created_at, updated_at)
        VALUES (2, 1, 'T01-LITKF-S01-CamA', 'image', ?, '9:16', 1, ?, 'queued', 0, 'Đang tạo Keyframe Cảnh 01 hất tung giỏ quà...', 1, 0, ?, ?)
    """, (prompt_s01_a, json.dumps(refs_s01_a, ensure_ascii=False), now, now))
    conn.commit()
    conn.close()

    rows = wait_for_db_tasks("T01-LITKF-S01-CamA")
    outs = json.loads(rows[0][3] or "[]")
    if outs and os.path.exists(outs[0].get("path", "")):
        out_a = os.path.join(STORYBOARD_DIR, "Canh_01_CamA_KhongGian.png")
        shutil.copy2(outs[0]["path"], out_a)
        shutil.copy2(outs[0]["path"], os.path.join(EP1_KF_DIR, "SHOT_01_muse.png"))
        shutil.copy2(outs[0]["path"], os.path.join(EP1_KF_DIR, "SHOT_01_9x16_preview.png"))
        im_a = Image.open(out_a).convert("RGB")
        w, h = im_a.size
        crop_b = im_a.crop((0, int(h * 0.04), int(w * 0.72), int(h * 0.76))).resize((540, 960), Image.Resampling.LANCZOS)
        crop_b.save(os.path.join(STORYBOARD_DIR, "Canh_01_CamB_CanCanh_OTS.png"), "PNG")
        log("✅ Updated Scene 01 Keyframe (hất tung giỏ quà quê văng khỏi bàn)!")

def build_full_sentence_prompt(speaker_key, full_line, motion_desc, is_camb=False):
    _, spk_desc, voice_desc = VOICE_PROFILES[speaker_key]
    lens_str = "85mm f/1.8 High-Key Commercial Short-Drama Close-Up shot" if is_camb else "60mm f/2.0 High-Key Commercial Short-Drama Waist-Up Medium shot"
    return (
        f"Photorealistic live-action 9:16 vertical High-Key Commercial Short-Drama video ({lens_str}, ReelShort / Douyin commercial drama style). "
        "ABSOLUTE ZERO TEXT & ZERO SUBTITLES LOCK: Do NOT render, draw, or overlay ANY subtitles, captions, spoken words, letters, logos, or watermarks anywhere on the video frames (0% text on screen). "
        "Animate the attached opening frame faithfully in ONE continuous locked camera shot with NO camera cut, NO angle switch, and 100% ZERO face/age/hair/outfit/prop drift. "
        f"Subtle natural acting movement: {motion_desc} "
        f"MANDATORY AUDIBLE VIETNAMESE SPEECH & IMMEDIATE LIP-SYNC ONSET AT 0.08s: Starting immediately at 0.08s at a natural Vietnamese drama speaking pace (1.0x natural tempo), ONLY {spk_desc} MUST visibly open their mouth and speak out loud with exact 1-to-1 Vietnamese lip-sync in a {voice_desc}: \"{full_line}\" "
        "Immediately after the final syllable, the speaker closes their mouth cleanly with zero extra mumbling and holds a sharp silent micro-expression. "
        "STRICT SILENT-LISTENER MOUTH LOCK: Every other person visible in the frame MUST keep their lips 100% FIRMLY SEALED SHUT and motionless from 0.0s to the end of the clip — zero dual-talking. "
        "Clear loud spoken dialogue voice and quiet room tone only; no background music, no off-screen narration."
    )

def find_strict_speech_and_comma(mp4_path):
    cmd = [FFMPEG, "-v", "error", "-i", mp4_path, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    if not raw or len(raw) < 1600:
        return 0, 0.2, 2.5, 5.2
    samples = struct.unpack(f"<{len(raw)//2}h", raw)
    win = 800  # 50ms
    rms = [math.sqrt(sum(x * x for x in samples[i:i + win]) / float(win)) for i in range(0, len(samples) - win, win)]
    sorted_r = sorted(rms)
    nf = sorted_r[int(len(sorted_r) * 0.20)]
    pk = sorted_r[int(len(sorted_r) * 0.92)]
    mx = int(max(rms))

    th = max(nf * 3.0, pk * 0.36, 1800.0)
    active = [i for i, r in enumerate(rms) if r >= th]
    if not active:
        th = max(nf * 2.2, pk * 0.28, 1100.0)
        active = [i for i, r in enumerate(rms) if r >= th]
    valid = [i for i in active if (i + 1 in active or i - 1 in active)] or active

    i_start = valid[0]
    max_span = int(6.8 / 0.05)
    capped = [i for i in valid if i <= i_start + max_span]
    i_end = capped[-1] if capped else valid[-1]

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

    t_s = round(max(0.0, i_start * 0.05 - 0.08), 3)
    t_c = round(min_idx * 0.05, 3)
    t_e = round(min(9.95, (i_end + 1) * 0.05 + 0.16), 3)
    return mx, t_s, t_c, t_e

def render_20_literary_singletake_videos():
    """Renders 20 Single-Take videos with the new 20 Interlocking Literary Dialogue Lines, preserving character thread_url affinity."""
    log("=== STEP 2: QUEUING 20 INTERLOCKING LITERARY SINGLE-TAKE VIDEOS WITH CHARACTER THREAD_URL AFFINITY ===")
    configure_5_workers()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Fetch each account's active thread_url so each character's scenes stay in their consistent Muse chat thread
    acc_threads = {}
    for aid in [1, 2, 3, 10, 11]:
        r = cur.execute("SELECT thread_url FROM tasks WHERE account_id=? AND thread_url IS NOT NULL AND thread_url != '' ORDER BY id DESC LIMIT 1", (aid,)).fetchone()
        acc_threads[aid] = r[0] if r else None

    cur.execute("UPDATE tasks SET status='draft' WHERE status IN ('queued', 'running', 'error')")
    cur.execute("DELETE FROM tasks WHERE name LIKE 'T01-LITV4-%'")
    now = time.time()

    for sc_idx, spk_key, lit_line, edit_mode, crop_box, motion_desc in EP1_LITERARY_20_BEATS:
        use_camb_kf = (edit_mode == "single_camb")
        kf_src = os.path.join(STORYBOARD_DIR, f"Canh_{sc_idx:02d}_{'CamB_CanCanh_OTS' if use_camb_kf else 'CamA_KhongGian'}.png")
        ref_fn = f"rpng_litv4_s{sc_idx:02d}_kf.png"
        shutil.copy2(kf_src, os.path.join(REFS_DIR, ref_fn))

        prompt = build_full_sentence_prompt(spk_key, lit_line, motion_desc, is_camb=use_camb_kf)
        refs_json = json.dumps([{"file": ref_fn, "name": f"Khung mở Cảnh {sc_idx:02d} (0.0s Exact First Frame)"}], ensure_ascii=False)
        pref_acc, _, _ = VOICE_PROFILES[spk_key]
        t_url = acc_threads.get(pref_acc)
        t_name = f"T01-LITV4-S{sc_idx:02d}"

        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, thread_url, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'video', ?, '9:16', 1, ?, 'queued', 0, 'Đang quay Video Kịch bản Văn học móc xích...', ?, ?, 0, ?, ?)
        """, (sc_idx, t_name, prompt, refs_json, pref_acc, t_url, now, now))

    conn.commit()
    conn.close()
    rows = wait_for_db_tasks("T01-LITV4-S%")

    # Quality Gate: ensure all 20 clips have loud audible speech (max_rms >= 3200)
    for _ in range(2):
        silent_ids = []
        for tid, name, status, outputs_json in rows:
            outs = json.loads(outputs_json or "[]")
            if not outs or not os.path.exists(outs[0].get("path", "")):
                silent_ids.append((tid, name, 0))
                continue
            mx_r, _, _, _ = find_strict_speech_and_comma(outs[0]["path"])
            if mx_r < 3200:
                silent_ids.append((tid, name, mx_r))
        if not silent_ids:
            log("✅ Quality Gate Passed: All 20 Interlocking Literary Single-Take videos have loud active speech!")
            break
        log(f"Re-queuing {len(silent_ids)} low-voice clips: {silent_ids}")
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        now = time.time()
        for tid, name, _ in silent_ids:
            cur.execute("DELETE FROM tasks WHERE id=?", (tid,))
            sc_idx = int(name.split("-S")[1])
            _, spk_key, lit_line, edit_mode, _, motion_desc = EP1_LITERARY_20_BEATS[sc_idx - 1]
            use_camb_kf = (edit_mode == "single_camb")
            ref_fn = f"rpng_litv4_s{sc_idx:02d}_kf.png"
            prompt = build_full_sentence_prompt(spk_key, lit_line, motion_desc, is_camb=use_camb_kf)
            refs_json = json.dumps([{"file": ref_fn, "name": f"Khung mở Cảnh {sc_idx:02d} (0.0s Exact First Frame)"}], ensure_ascii=False)
            cur.execute("""
                INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, attempts, created_at, updated_at)
                VALUES (2, ?, ?, 'video', ?, '9:16', 1, ?, 'queued', 0, 'Đang quay bù clip Kịch bản Văn học...', 0, ?, ?)
            """, (sc_idx, name, prompt, refs_json, now, now))
        conn.commit()
        conn.close()
        rows = wait_for_db_tasks("T01-LITV4-S%")

    for tid, name, status, outputs_json in rows:
        outs = json.loads(outputs_json or "[]")
        if outs and os.path.exists(outs[0].get("path", "")):
            sc_idx = int(name.split("-S")[1])
            shutil.copy2(outs[0]["path"], os.path.join(LIT_CLIPS_DIR, f"Canh_{sc_idx:02d}_LitV4_Raw.mp4"))

def generate_basket_thud_sfx(wav_path):
    """Synthesizes a realistic heavy physical floor-impact thud ('bịch!') + bamboo basket rattle at 0.55s for Scene 01 Hook."""
    sr = 24000
    dur = 1.4
    n = int(sr * dur)
    samples = []
    for i in range(n):
        t = i / float(sr)
        val = 0.0
        # Heavy floor thud ('bịch!') at t = 0.52s
        if t >= 0.52:
            dt = t - 0.52
            # Low frequency impact punch (58Hz -> 34Hz pitch drop with fast exponential decay)
            freq = 34.0 + 28.0 * math.exp(-dt * 22.0)
            thud = math.sin(2.0 * math.pi * freq * dt) * math.exp(-dt * 11.0) * 0.85
            # Secondary woody basket bounce at dt = 0.14s
            bounce = 0.0
            if dt >= 0.14:
                dt2 = dt - 0.14
                bounce = math.sin(2.0 * math.pi * 82.0 * dt2) * math.exp(-dt2 * 18.0) * 0.42
            val = thud + bounce
        s16 = max(-32767, min(32767, int(val * 32767)))
        samples.append(s16)
    raw_pcm = struct.pack(f"<{len(samples)}h", *samples)
    subprocess.run([
        FFMPEG, "-y", "-f", "s16le", "-ar", str(sr), "-ac", "1", "-i", "-",
        wav_path
    ], input=raw_pcm, check=True, capture_output=True)

def format_srt_time(seconds):
    ms = int(round((seconds - int(seconds)) * 1000))
    s = int(seconds)
    hrs = s // 3600
    mins = (s % 3600) // 60
    secs = s % 60
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"

def assemble_literary_v4_master():
    log("=== STEP 3: ASSEMBLING 20 INTERLOCKING LITERARY SCENES (100% NATIVE 1.0x + BASKET THUD SFX + IN-CLIP OPTICAL PUNCH-IN + XFADE) ===")
    thud_wav = os.path.join(LIT_CLIPS_DIR, "sfx_basket_thud.wav")
    generate_basket_thud_sfx(thud_wav)

    scene_clips = []
    scene_durations = []

    for sc_idx, spk_key, lit_line, edit_mode, (lp, tp, rp, bp), _ in EP1_LITERARY_20_BEATS:
        src_clip = os.path.join(LIT_CLIPS_DIR, f"Canh_{sc_idx:02d}_LitV4_Raw.mp4")
        mx, t_s, t_c, t_e = find_strict_speech_and_comma(src_clip)
        scene_dur = round(t_e - t_s, 3)
        scene_out = os.path.join(LIT_CLIPS_DIR, f"Canh_{sc_idx:02d}_LitV4_Merged.mp4")

        if edit_mode in ("single_cama", "single_camb"):
            fc = (
                f"[0:v]trim=start={t_s:.3f}:duration={scene_dur:.3f},setpts=PTS-STARTPTS,"
                f"scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p[vout];"
                f"[0:a]atrim=start={t_s:.3f}:duration={scene_dur:.3f},asetpts=PTS-STARTPTS,aresample=24000,"
                f"afade=t=in:st=0:d=0.05,afade=t=out:st={max(0.1, scene_dur-0.08):.3f}:d=0.08[aout]"
            )
            inputs = ["-i", src_clip]
            mode_desc = f"100% Single-Take ({'85mm Close-Up' if edit_mode=='single_camb' else '60mm Waist-Up'})"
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
                # Layer the heavy physical basket floor thud ('bịch!') into Scene 01 audio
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
                mode_desc = f"In-Clip Optical Punch-In + Floor Thud SFX ('Bịch!') at comma {t_c:.2f}s"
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
                mode_desc = f"In-Clip Optical Punch-In (60mm -> 85mm at comma {t_c:.2f}s on SAME video stream)"

        subprocess.run([
            FFMPEG, "-y", *inputs,
            "-filter_complex", fc, "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "24000", "-ac", "1",
            scene_out
        ], check=True, capture_output=True)

        shutil.copy2(scene_out, os.path.join(EP1_SHOTS_DIR, f"SHOT_{sc_idx:02d}.mp4"))
        scene_clips.append(scene_out)
        scene_durations.append(scene_dur)
        log(f"Scene {sc_idx:02d} ({scene_dur:.2f}s, rms={mx}) | {mode_desc}")

    log("Applying inter-scene cinematic xfade & acrossfade transitions across all 20 interlocking scenes...")
    curr_merged = scene_clips[0]
    curr_dur = scene_durations[0]
    srt_entries = [(1, format_srt_time(0.0), format_srt_time(max(0.5, curr_dur - 0.15)), f"{EP1_LITERARY_20_BEATS[0][1]}: {EP1_LITERARY_20_BEATS[0][2]}")]

    for idx in range(1, len(scene_clips)):
        sc_no = idx + 1
        next_clip = scene_clips[idx]
        next_dur = scene_durations[idx]
        trans_type = "fadeblack" if sc_no == 19 else "fade"
        xf_d = 0.48 if sc_no == 19 else 0.22
        offset = round(max(0.5, curr_dur - xf_d), 3)

        step_out = os.path.join(LIT_CLIPS_DIR, f"lit_chain_step_{sc_no:02d}.mp4")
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
        srt_entries.append((sc_no, format_srt_time(sub_start), format_srt_time(sub_end), f"{EP1_LITERARY_20_BEATS[idx][1]}: {EP1_LITERARY_20_BEATS[idx][2]}"))
        curr_merged = step_out
        curr_dur = round(curr_dur + next_dur - xf_d, 3)

    voice_master_mp4 = os.path.join(LIT_CLIPS_DIR, "Tap_01_Literary_V4_VoiceOnly.mp4")
    shutil.copy2(curr_merged, voice_master_mp4)

    srt_path = os.path.join(FINAL_OUT_DIR, "Tap_01_Dung_Khinh_Cha_Me_Chong.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        for idx, st, et, txt in srt_entries:
            f.write(f"{idx}\n{st} --> {et}\n{txt}\n\n")
    shutil.copy2(srt_path, os.path.join(EP1_DIR, "subtitles.srt"))

    final_master_mp4 = os.path.join(FINAL_OUT_DIR, "Tap_01_Dung_Khinh_Cha_Me_Chong_Full_HD.mp4")
    cmd_bgm = [
        FFMPEG, "-y", "-i", voice_master_mp4, "-stream_loop", "-1", "-i", BGM_PATH,
        "-filter_complex",
        "[0:a]asplit=2[voice][sc];"
        "[1:a]volume=0.25,afade=t=in:st=0:d=1.5[bgm_raw];"
        "[bgm_raw][sc]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=350[bgm_ducked];"
        "[voice][bgm_ducked]amix=inputs=2:duration=first:dropout_transition=2:weights='1.0 0.85'[aout]",
        "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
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

    shutil.copy2(final_master_mp4, os.path.join(EP1_DIR, "video.mp4"))
    log(f"🎉 EPISODE 1 LITERARY-CONNECTED V4 MASTER COMPLETED: {final_master_mp4} ({os.path.getsize(final_master_mp4)} bytes, duration={curr_dur:.2f}s)")

if __name__ == "__main__":
    update_scene01_knock_basket_keyframe()
    render_20_literary_singletake_videos()
    assemble_literary_v4_master()
