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

sys.stdout.reconfigure(encoding="utf-8")

BASE_URL = "http://127.0.0.1:28790"
TOOL_DIR = r"d:\Tool khác\Tool Hani\HaHanhNhi-XuongSanXuatFilmViet"
TOOL_EXE = os.path.join(TOOL_DIR, "HaHanhNhi-XuongSanXuatFilmViet.exe")
DB_PATH = os.path.join(TOOL_DIR, "data", "muse_studio.db")
REFS_DIR = os.path.join(TOOL_DIR, "data", "refs")
STORYBOARD_DIR = os.path.join(TOOL_DIR, "San_Pham_Hoan_Chinh_3_Tap", "Storyboard_Tap_01_40_Keyframes")
FINAL_OUT_DIR = os.path.join(TOOL_DIR, "San_Pham_Hoan_Chinh_3_Tap")
V1_CLIPS_DIR = os.path.join(FINAL_OUT_DIR, "Video_Clips_Tap_01_MultiCam")
V2_CLIPS_DIR = os.path.join(FINAL_OUT_DIR, "Video_Clips_Tap_01_MultiCam_V2")
BGM_PATH = os.path.join(TOOL_DIR, "data", "scene-postproduction", "music", "bgm_kVQbz5MG2Ms.mp3")
EP1_DIR = r"C:\Users\ADMIN\AppData\Local\XuongPhim\output\family_drama_batches\batch_20261124_124536_827071\series_001_BATCH_20261124_124536_827071\ep_001"
EP1_SHOTS_DIR = os.path.join(EP1_DIR, "shots")
FFMPEG = r"C:\ffmpeg\bin\ffmpeg.exe"

os.makedirs(V2_CLIPS_DIR, exist_ok=True)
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

# 20 Scenes Metadata:
# (sc_idx, speaker_key, full_dialogue_line, edit_mode, axial_crop_box, motion_desc)
# edit_mode:
#   "single_cama" = 100% unbroken 60mm Waist-Up single-take shot from start to finish of sentence
#   "single_camb" = 100% unbroken 85mm Close-Up single-take shot from start to finish of sentence
#   "inclip_punchin" = 100% single-take video + audio at 1.0x, with In-Clip Axial Optical Punch-In (60mm -> 85mm crop on the EXACT SAME VIDEO STREAM [0:v]) at the comma pause!
EP1_V4_SCENES = [
    (1,  "Bà Tuyền",   "Ông bà mang giỏ quà quê rẻ tiền này vào đây chỉ làm xấu mặt thông gia!",
         "inclip_punchin", (0.0, 0.04, 0.72, 0.76),
         "Bà Tuyền on the left disdainfully pushes the woven bamboo gift basket toward the table edge with two fingers while speaking coldly; Ông Hòa and Bà Mai on the right keep their lips 100% sealed shut."),
    (2,  "Bà Mai",     "Bố mẹ mang hộp trà sen ướp thủ công ở quê lên mừng ngày vui của hai con.",
         "single_cama",    (0.0, 0.04, 0.70, 0.76),
         "Bà Mai on the left warmly lifts the brown kraft-paper lotus tea box tied with hemp twine at chest height toward Minh Khang while speaking immediately; Minh Khang and Ông Hòa keep their lips 100% sealed shut."),
    (3,  "Gia Huy",    "Nhìn bộ quần áo bạc màu kìa mẹ, trông chẳng khác gì người giúp việc dưới quê mới lên!",
         "inclip_punchin", (0.0, 0.03, 0.74, 0.77),
         "Gia Huy on the left holds his crystal red wine glass at chest level and points mockingly while speaking immediately; Bà Tuyền beside him on the right keeps her lips 100% sealed shut."),
    (4,  "Ngọc Lan",   "Em đang bận đón Chủ tịch Hoàng Gia, anh bảo bố mẹ đứng gọn vào góc kia đi.",
         "single_camb",    (0.28, 0.03, 1.0, 0.75),
         "Ngọc Lan checks her wristwatch at chest height and immediately speaks with cold dismissive impatience."),
    (5,  "Bà Tuyền",   "Nhà này chỉ uống rượu vang ngoại nhập, thứ trà quê rẻ tiền đó ai mà nuốt nổi.",
         "single_cama",    (0.26, 0.03, 1.0, 0.75),
         "Bà Tuyền on the right keeps her arms folded across her burgundy lace áo dài and speaks scornfully while looking at the tea packet; Bà Mai on the left keeps her lips 100% sealed shut."),
    (6,  "Minh Khang", "Bố mẹ anh vượt trăm cây số lên mừng các con, em và gia đình đừng quá đáng!",
         "inclip_punchin", (0.14, 0.03, 0.86, 0.75),
         "Minh Khang in the center foreground raises his hand protectively at chest height and speaks with righteous anger; Ngọc Lan and Gia Huy behind him keep their lips 100% sealed shut."),
    (7,  "Ngọc Lan",   "Dự án năm mươi tỷ của Tập đoàn Hoàng Gia tối nay chắc chắn thuộc về công ty em và Gia Huy.",
         "single_cama",    (0.04, 0.03, 0.80, 0.76),
         "Ngọc Lan on the left rests one hand on the leather dossier and raises her champagne flute while speaking boastfully; Bà Tuyền on the right keeps her lips 100% sealed shut."),
    (8,  "Minh Khang", "Bản quy hoạch gỗ sinh thái này anh thức trắng ba tháng để vẽ cho công ty em đấy!",
         "inclip_punchin", (0.0, 0.03, 0.72, 0.76),
         "Minh Khang on the left presses his open palm firmly down onto the white architectural blueprint on the counter while speaking earnestly; Ngọc Lan on the right keeps her lips 100% sealed shut."),
    (9,  "Ngọc Lan",   "Anh chỉ là người vẽ thuê trong nhà, đứng trên thương trường ký kết là tên của tôi!",
         "single_camb",    (0.28, 0.03, 1.0, 0.75),
         "Ngọc Lan tilts her chin up haughtily and points to her own chest as she speaks with cold ungrateful arrogance."),
    (10, "Ông Hòa",    "Ba năm qua thằng Khang lùi về sau hỗ trợ con, sao con nỡ phủi sạch công sức của chồng?",
         "single_cama",    (0.16, 0.03, 0.84, 0.75),
         "Ông Hòa in the center foreground stands upright in his simple worn grey shirt and speaks with calm paternal dignity; Minh Khang and Bà Mai beside him keep their lips 100% sealed shut."),
    (11, "Ngọc Lan",   "Bố ở dưới quê biết gì chuyện doanh nghiệp lớn mà lên tiếng dạy bảo con ở đây!",
         "inclip_punchin", (0.0, 0.03, 0.68, 0.75),
         "Ngọc Lan on the left keeps one arm folded and waves her other hand dismissively while speaking insolently; Ông Hòa and Bà Mai on the right keep their lips 100% sealed shut."),
    (12, "Bà Tuyền",   "Khách quý sắp tới rồi, đưa ông bà xuống ngồi ăn tạm dưới góc bếp với người giúp việc đi!",
         "single_cama",    (0.12, 0.03, 0.88, 0.76),
         "Bà Tuyền in the center foreground extends her right arm pointing commandingly toward the right while speaking cruelly; Ông Hòa and Bà Mai behind her keep their lips 100% sealed shut."),
    (13, "Minh Khang", "Người không tôn trọng đấng sinh thành của tôi thì không xứng đáng ngồi chung một bàn!",
         "inclip_punchin", (0.12, 0.03, 0.86, 0.76),
         "Minh Khang in the center foreground grips the woven bamboo gift basket handle firmly at chest height while speaking with blazing fury; Ông Hòa and Bà Mai behind him keep their lips 100% sealed shut."),
    (14, "Gia Huy",    "Anh làm cao với ai, tôi đã gạch tên anh khỏi hồ sơ để tôi đứng tên Tổng công trình sư rồi!",
         "inclip_punchin", (0.0, 0.03, 0.72, 0.75),
         "Gia Huy on the left holds up the dark hardbound project folder at chest height and taps it smugly while speaking boastfully; Minh Khang on the right keeps his lips 100% sealed shut."),
    (15, "Ông Hòa",    "Tập đoàn Hoàng Gia yêu cầu gỗ lim xanh kháng ẩm đặc chủng, thông số gỗ thường này sẽ trượt thầu ngay.",
         "single_cama",    (0.0, 0.03, 0.72, 0.76),
         "Ông Hòa on the left points one steady weathered index finger down at the wooden timber sample block on the counter while speaking clearly; Gia Huy on the right keeps his lips 100% sealed shut."),
    (16, "Minh Khang", "Kể từ giây phút này, tôi chấm dứt toàn bộ tư cách cố vấn và rút mọi bản vẽ khỏi công ty!",
         "inclip_punchin", (0.04, 0.03, 0.78, 0.75),
         "Minh Khang on the left presses his right hand firmly onto the rolled white blueprint tube while speaking resolutely; Ông Hòa and Bà Mai beside him keep their lips 100% sealed shut."),
    (17, "Bà Tuyền",   "Bước chân ra khỏi cửa này thì đừng bao giờ quay lại ăn bám nhà họ Đặng nữa!",
         "single_cama",    (0.0, 0.03, 0.74, 0.75),
         "Bà Tuyền on the left stands with one hand on her waist and points furiously toward the left exit while shouting immediately; Ngọc Lan on the right keeps her lips 100% sealed shut."),
    (18, "Bà Mai",     "Mẹ từng thương con như con ruột, không ngờ đồng tiền lại làm con quên hết đạo lý làm người.",
         "single_cama",    (0.0, 0.03, 0.70, 0.75),
         "Bà Mai on the left cradles the woven bamboo countryside gift basket against her chest with both hands and speaks with heartbroken moral dignity; Ngọc Lan on the right keeps her lips 100% sealed shut."),
    (19, "Ông Hòa",    "Thông báo cho lâm trường dừng ngay toàn bộ lô gỗ lim xanh ưu đãi từng cấp cho công ty Hoàng Lan!",
         "single_camb",    (0.0, 0.03, 0.72, 0.75),
         "Ông Hòa presses the black smartphone to his ear and speaks aloud with the supreme commanding authority of a hidden timber syndicate chairman."),
    (20, "Minh Khang", "Khi nhà vợ chà đạp cha mẹ chồng dưới chân, liệu người chồng nào còn có thể nhẫn nhịn?",
         "single_cama",    (0.04, 0.03, 0.76, 0.75),
         "In the villa courtyard foreground, Minh Khang rests his hand on the open black car door frame, turns his head back over his shoulder, and speaks the final question aloud.")
]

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

def get_account_last_thread(conn, acc_id):
    row = conn.execute(
        "SELECT thread_url FROM tasks WHERE account_id=? AND thread_url IS NOT NULL AND thread_url != '' ORDER BY id DESC LIMIT 1",
        (acc_id,)
    ).fetchone()
    return row[0] if row else None

def render_5_chained_full_sentence_clips():
    """Renders 5 full-sentence single-take clips for the Chained Banquet Hall scenes (02, 03, 04, 05, 18) locked to character account_id & thread_url."""
    log("=== STAGE 1 (V4): RENDERING 5 FULL-SENTENCE SINGLE-TAKE CLIPS FOR CHAINED BANQUET SCENES (02, 03, 04, 05, 18) WITH SAME-ACCOUNT & SAME-THREAD LOCK ===")
    configure_5_workers()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("UPDATE tasks SET status='draft' WHERE status IN ('queued', 'running', 'error')")
    cur.execute("DELETE FROM tasks WHERE name LIKE 'T01-V4ST-%'")
    now = time.time()

    # Map the 5 tasks across 5 distinct accounts (1, 2, 3, 10, 11) so all 5 run in parallel in 1 single batch (~70s),
    # while inheriting each account's active thread_url!
    target_scenes = [(2, 10, False), (3, 11, False), (4, 3, True), (5, 1, False), (18, 2, False)]
    sc_lookup = {x[0]: x for x in EP1_V4_SCENES}

    for sc_idx, assigned_acc, use_camb_kf in target_scenes:
        _, spk_key, full_line, edit_mode, crop_box, motion_desc = sc_lookup[sc_idx]
        kf_src = os.path.join(STORYBOARD_DIR, f"Canh_{sc_idx:02d}_{'CamB_CanCanh_OTS' if use_camb_kf else 'CamA_KhongGian'}.png")
        ref_fn = f"rpng_v4_s{sc_idx:02d}_kf.png"
        shutil.copy2(kf_src, os.path.join(REFS_DIR, ref_fn))

        prompt = build_full_sentence_prompt(spk_key, full_line, motion_desc, is_camb=use_camb_kf)
        refs_json = json.dumps([{"file": ref_fn, "name": f"Khung mở Cảnh {sc_idx:02d} (0.0s Exact First Frame)"}], ensure_ascii=False)
        thread_url = get_account_last_thread(conn, assigned_acc)
        t_name = f"T01-V4ST-S{sc_idx:02d}"

        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, thread_url, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'video', ?, '9:16', 1, ?, 'queued', 0, 'Đang quay 1 cảnh xuyên suốt trên cùng thread...', ?, ?, 0, ?, ?)
        """, (sc_idx, t_name, prompt, refs_json, assigned_acc, thread_url, now, now))
        log(f"Queued {t_name} -> Account {assigned_acc} | Thread: {thread_url}")

    conn.commit()
    conn.close()

    while True:
        ensure_server_running()
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        now = time.time()
        cur.execute("""
            UPDATE tasks
            SET status='queued', thread_url=NULL, account_id=NULL, attempts=0, error=NULL, progress=0, updated_at=?
            WHERE name LIKE 'T01-V4ST-S%' AND (status='error' OR (status='draft' AND message LIKE '%Hết thời gian%'))
        """, (now,))
        conn.commit()
        rows = cur.execute("SELECT id, name, status, outputs FROM tasks WHERE name LIKE 'T01-V4ST-S%' ORDER BY id").fetchall()
        conn.close()

        done_cnt = sum(1 for r in rows if r[2] == "done")
        run_cnt  = sum(1 for r in rows if r[2] == "running")
        que_cnt  = sum(1 for r in rows if r[2] == "queued")
        log(f"V4 Single-Take Progress: {done_cnt}/{len(rows)} done | running={run_cnt} | queued={que_cnt}")
        if done_cnt >= len(rows) and len(rows) > 0:
            for tid, name, status, outputs_json in rows:
                outs = json.loads(outputs_json or "[]")
                if outs and os.path.exists(outs[0].get("path", "")):
                    sc_idx = int(name.split("-S")[1])
                    dst = os.path.join(V2_CLIPS_DIR, f"Canh_{sc_idx:02d}_V4_SingleTake_Raw.mp4")
                    shutil.copy2(outs[0]["path"], dst)
            return
        time.sleep(8)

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
    max_span = int(6.6 / 0.05)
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

def format_srt_time(seconds):
    ms = int(round((seconds - int(seconds)) * 1000))
    s = int(seconds)
    hrs = s // 3600
    mins = (s % 3600) // 60
    secs = s % 60
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"

def assemble_v4_master():
    log("=== STAGE 2 (V4): ASSEMBLING 20 SCENES (100% NATIVE 1.0x SINGLE-TAKE VIDEO+AUDIO + IN-CLIP AXIAL OPTICAL PUNCH-IN ON 8 CLIMAX SCENES + XFADE) ===")
    scene_clips = []
    scene_durations = []

    for sc_idx, spk_key, full_line, edit_mode, (lp, tp, rp, bp), _ in EP1_V4_SCENES:
        v4_st = os.path.join(V2_CLIPS_DIR, f"Canh_{sc_idx:02d}_V4_SingleTake_Raw.mp4")
        v1_a  = os.path.join(V1_CLIPS_DIR, f"Canh_{sc_idx:02d}_CamA_Raw.mp4")
        v1_b  = os.path.join(V1_CLIPS_DIR, f"Canh_{sc_idx:02d}_CamB_Raw.mp4")

        # Choose the single-take source file:
        # If V4 Chained-Space SingleTake exists and has clear speech (mx >= 3200), use it!
        src_clip = None
        if os.path.exists(v4_st):
            mx_v4, _, _, _ = find_strict_speech_and_comma(v4_st)
            if mx_v4 >= 3200:
                src_clip = v4_st

        if not src_clip:
            src_clip = v1_b if edit_mode == "single_camb" else v1_a

        mx, t_s, t_c, t_e = find_strict_speech_and_comma(src_clip)
        scene_dur = round(t_e - t_s, 3)
        scene_out = os.path.join(V2_CLIPS_DIR, f"Canh_{sc_idx:02d}_V4_Merged.mp4")

        if edit_mode in ("single_cama", "single_camb"):
            # 100% Unbroken Single-Take Shot from start to finish of sentence (1.0x native video + 1.0x native audio!)
            fc = (
                f"[0:v]trim=start={t_s:.3f}:duration={scene_dur:.3f},setpts=PTS-STARTPTS,"
                f"scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p[vout];"
                f"[0:a]atrim=start={t_s:.3f}:duration={scene_dur:.3f},asetpts=PTS-STARTPTS,aresample=24000,"
                f"afade=t=in:st=0:d=0.05,afade=t=out:st={max(0.1, scene_dur-0.08):.3f}:d=0.08[aout]"
            )
            mode_desc = f"100% Single-Take ({'85mm Close-Up' if edit_mode=='single_camb' else '60mm Waist-Up'})"
        else:
            # In-Clip Axial Optical Punch-In on the EXACT SAME VIDEO STREAM [0:v] at t_comma!
            # Both the 60mm Waist-Up (Vế 1) and the 85mm Axial Crop (Vế 2) come from [0:v] at 1.0x speed, synced 1:1 with unbroken [0:a]!
            xf_in = 0.14
            dur_1 = round((t_c - t_s) + xf_in * 0.5, 3)
            start_2 = round(t_c - xf_in * 0.5, 3)
            dur_2 = round(t_e - start_2, 3)
            xf_offset = round(max(0.4, dur_1 - xf_in), 3)

            # Calculate even crop dimensions on 720x1280 scaled frame
            cw = int(round((rp - lp) * 720)) // 2 * 2
            ch = int(round(cw * 1280 / 720.0)) // 2 * 2
            if ch > 1280:
                ch = 1280
                cw = int(round(ch * 720 / 1280.0)) // 2 * 2
            cx = min(720 - cw, max(0, int(round(lp * 720))))
            cy = min(1280 - ch, max(0, int(round(tp * 1280))))

            fc = (
                f"[0:v]scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,split=2[vsrc1][vsrc2];"
                f"[vsrc1]trim=start={t_s:.3f}:duration={dur_1:.3f},setpts=PTS-STARTPTS,format=yuv420p[va];"
                f"[vsrc2]trim=start={start_2:.3f}:duration={dur_2:.3f},setpts=PTS-STARTPTS,"
                f"crop={cw}:{ch}:{cx}:{cy},scale=720:1280:flags=lanczos,unsharp=3:3:0.6:3:3:0.0,format=yuv420p[vb];"
                f"[va][vb]xfade=transition=fade:duration={xf_in}:offset={xf_offset}[vout];"
                f"[0:a]atrim=start={t_s:.3f}:duration={scene_dur:.3f},asetpts=PTS-STARTPTS,aresample=24000,"
                f"afade=t=in:st=0:d=0.05,afade=t=out:st={max(0.1, scene_dur-0.08):.3f}:d=0.08[aout]"
            )
            mode_desc = f"In-Clip Optical Punch-In (60mm -> 85mm at comma {t_c:.2f}s on SAME video stream)"

        subprocess.run([
            FFMPEG, "-y", "-i", src_clip,
            "-filter_complex", fc, "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "24000", "-ac", "1",
            scene_out
        ], check=True, capture_output=True)

        shutil.copy2(scene_out, os.path.join(EP1_SHOTS_DIR, f"SHOT_{sc_idx:02d}.mp4"))
        scene_clips.append(scene_out)
        scene_durations.append(scene_dur)
        log(f"Scene {sc_idx:02d} ({scene_dur:.2f}s, rms={mx}) | {mode_desc}")

    # Chain all 20 scenes with inter-scene smooth transitions (0.22s fade in same space, 0.48s fadeblack to courtyard at Scene 19)
    log("Applying inter-scene cinematic xfade & acrossfade transitions across all 20 scenes...")
    curr_merged = scene_clips[0]
    curr_dur = scene_durations[0]
    srt_entries = [(1, format_srt_time(0.0), format_srt_time(max(0.5, curr_dur - 0.15)), f"{EP1_V4_SCENES[0][1]}: {EP1_V4_SCENES[0][2]}")]

    for idx in range(1, len(scene_clips)):
        sc_no = idx + 1
        next_clip = scene_clips[idx]
        next_dur = scene_durations[idx]
        trans_type = "fadeblack" if sc_no == 19 else "fade"
        xf_d = 0.48 if sc_no == 19 else 0.22
        offset = round(max(0.5, curr_dur - xf_d), 3)

        step_out = os.path.join(V2_CLIPS_DIR, f"v4_chain_step_{sc_no:02d}.mp4")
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
        srt_entries.append((sc_no, format_srt_time(sub_start), format_srt_time(sub_end), f"{EP1_V4_SCENES[idx][1]}: {EP1_V4_SCENES[idx][2]}"))
        curr_merged = step_out
        curr_dur = round(curr_dur + next_dur - xf_d, 3)

    voice_master_mp4 = os.path.join(V2_CLIPS_DIR, "Tap_01_MultiCam_V4_SingleTake_VoiceOnly.mp4")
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
    log(f"🎉 EPISODE 1 V4 OPTIMAL MASTER COMPLETED: {final_master_mp4} ({os.path.getsize(final_master_mp4)} bytes, duration={curr_dur:.2f}s)")

if __name__ == "__main__":
    render_5_chained_full_sentence_clips()
    assemble_v4_master()
