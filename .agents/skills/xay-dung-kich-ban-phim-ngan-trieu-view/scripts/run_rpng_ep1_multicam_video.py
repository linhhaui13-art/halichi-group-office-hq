import os
import sys
import json
import time
import shutil
import socket
import sqlite3
import subprocess
import urllib.request
import re

sys.stdout.reconfigure(encoding="utf-8")

BASE_URL = "http://127.0.0.1:28790"
TOOL_DIR = r"d:\Tool khác\Tool Hani\HaHanhNhi-XuongSanXuatFilmViet"
TOOL_EXE = os.path.join(TOOL_DIR, "HaHanhNhi-XuongSanXuatFilmViet.exe")
DB_PATH = os.path.join(TOOL_DIR, "data", "muse_studio.db")
REFS_DIR = os.path.join(TOOL_DIR, "data", "refs")
STORYBOARD_DIR = os.path.join(TOOL_DIR, "San_Pham_Hoan_Chinh_3_Tap", "Storyboard_Tap_01_40_Keyframes")
FINAL_OUT_DIR = os.path.join(TOOL_DIR, "San_Pham_Hoan_Chinh_3_Tap")
MULTICAM_CLIPS_DIR = os.path.join(FINAL_OUT_DIR, "Video_Clips_Tap_01_MultiCam")
BGM_PATH = os.path.join(TOOL_DIR, "data", "scene-postproduction", "music", "bgm_kVQbz5MG2Ms.mp3")
EP1_DIR = r"C:\Users\ADMIN\AppData\Local\XuongPhim\output\family_drama_batches\batch_20261124_124536_827071\series_001_BATCH_20261124_124536_827071\ep_001"
EP1_SHOTS_DIR = os.path.join(EP1_DIR, "shots")
FFMPEG = r"C:\ffmpeg\bin\ffmpeg.exe"
FFPROBE = r"C:\ffmpeg\bin\ffprobe.exe"

os.makedirs(MULTICAM_CLIPS_DIR, exist_ok=True)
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
    log("Configured all 5 Muse accounts (muse 1..5 = 5 parallel video workers).")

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

# 20 Scenes of Episode 1: (sc_idx, speaker_key, single_dialogue_line, cama_motion_desc, camb_motion_desc)
EP1_MULTICAM_SCENES = [
    (1, "Bà Tuyền",
     "Ông bà mang giỏ quà quê rẻ tiền này vào đây chỉ làm xấu mặt thông gia!",
     "Bà Tuyền on the left disdainfully pushes the woven bamboo gift basket toward the table edge with two fingers while speaking coldly; Ông Hòa and Bà Mai on the right reach out in hurt shock with their lips 100% sealed shut.",
     "Bà Tuyền sneers coldly with sharp upper-class contempt as she speaks, pulling her fingers back from the bamboo gift basket while Ông Hòa's shoulder on the right edge remains still."),
    (2, "Bà Mai",
     "Bố mẹ mang hộp trà sen ướp thủ công ở quê lên mừng ngày vui của hai con.",
     "Bà Mai on the left warmly lifts the brown kraft-paper lotus tea box tied with hemp twine at chest height toward Minh Khang while speaking gently; Minh Khang and Ông Hòa listen warmly with lips 100% sealed shut.",
     "Bà Mai holds the brown kraft-paper lotus tea box at chest height and speaks with a gentle, loving maternal smile."),
    (3, "Gia Huy",
     "Nhìn bộ quần áo bạc màu kìa mẹ, trông chẳng khác gì người giúp việc dưới quê mới lên!",
     "Gia Huy on the left holds his crystal red wine glass at chest level and points mockingly with a smug laugh while speaking; Bà Tuyền beside him on the right keeps her arms folded with a cold sneer and lips 100% sealed shut.",
     "Gia Huy swirls his red wine glass and points mockingly with an arrogant, mocking grin as he speaks."),
    (4, "Ngọc Lan",
     "Em đang bận đón Chủ tịch Hoàng Gia, anh bảo bố mẹ đứng gọn vào góc kia đi.",
     "Ngọc Lan on the right glances impatiently down at her wristwatch at chest height and speaks coldly; Minh Khang on the left gestures gently toward her with his lips 100% sealed shut.",
     "Ngọc Lan checks her wristwatch at chest height and speaks with cold, dismissive impatience."),
    (5, "Bà Tuyền",
     "Nhà này chỉ uống rượu vang ngoại nhập, thứ trà quê rẻ tiền đó ai mà nuốt nổi.",
     "Bà Tuyền on the right keeps her arms folded across her burgundy lace áo dài and looks down at the kraft-paper tea packet on the counter while speaking scornfully; Bà Mai on the left stands humbly with lips 100% sealed shut.",
     "Bà Tuyền raises her chin with arms folded over her burgundy lace áo dài and speaks with icy upper-class disdain."),
    (6, "Minh Khang",
     "Bố mẹ anh vượt trăm cây số lên mừng các con, em và gia đình đừng quá đáng!",
     "Minh Khang in the center foreground raises his hand protectively at chest height and speaks with righteous anger; Ngọc Lan and Gia Huy in the softly blurred background keep their lips 100% sealed shut.",
     "Minh Khang clenches his jaw and speaks with fierce protective authority and righteous indignation."),
    (7, "Ngọc Lan",
     "Dự án năm mươi tỷ của Tập đoàn Hoàng Gia tối nay chắc chắn thuộc về công ty em và Gia Huy.",
     "Ngọc Lan on the left rests one hand on the leather dossier and raises her champagne flute at chest height while speaking boastfully; Bà Tuyền on the right smiles smugly with her lips 100% sealed shut.",
     "Ngọc Lan raises her crystal champagne flute at chest height and speaks with a smug, self-satisfied smile."),
    (8, "Minh Khang",
     "Bản quy hoạch gỗ sinh thái này anh thức trắng ba tháng để vẽ cho công ty em đấy!",
     "Minh Khang on the left presses his open palm firmly down onto the white architectural blueprint on the counter while speaking earnestly; Ngọc Lan on the right stands with arms crossed and lips 100% sealed shut.",
     "Minh Khang presses his hand down toward the blueprint and speaks with hurt betrayal and earnest intensity."),
    (9, "Ngọc Lan",
     "Anh chỉ là người vẽ thuê trong nhà, đứng trên thương trường ký kết là tên của tôi!",
     "Ngọc Lan on the right points her right hand proudly to her own chest while speaking arrogantly across the counter; Minh Khang on the left watches in stunned silence with his lips 100% sealed shut.",
     "Ngọc Lan tilts her chin up haughtily and points to her own chest as she speaks with cold, ungrateful arrogance."),
    (10, "Ông Hòa",
     "Ba năm qua thằng Khang lùi về sau hỗ trợ con, sao con nỡ phủi sạch công sức của chồng?",
     "Ông Hòa in the center foreground stands upright in his simple worn grey shirt and speaks with calm, solemn paternal dignity; Minh Khang on the left and Bà Mai on the right keep their lips 100% sealed shut.",
     "Ông Hòa speaks in a calm, deep, resonant voice, his weathered face radiating quiet paternal dignity and reproach."),
    (11, "Ngọc Lan",
     "Bố ở dưới quê biết gì chuyện doanh nghiệp lớn mà lên tiếng dạy bảo con ở đây!",
     "Ngọc Lan on the left keeps one arm folded and waves her other hand dismissively while speaking insolently; Ông Hòa and Bà Mai on the right stand at matching eye level with their lips 100% sealed shut.",
     "Ngọc Lan waves her hand dismissively at chest height and speaks with an insolent, condescending sneer."),
    (12, "Bà Tuyền",
     "Khách quý sắp tới rồi, đưa ông bà xuống ngồi ăn tạm dưới góc bếp với người giúp việc đi!",
     "Bà Tuyền in the center foreground extends her right arm straight out pointing commandingly toward the right while speaking cruelly; Ông Hòa and Bà Mai in the blurred background keep their lips 100% sealed shut.",
     "Bà Tuyền points her arm commandingly to the right and speaks with cold, ruthless arrogance."),
    (13, "Minh Khang",
     "Người không tôn trọng đấng sinh thành của tôi thì không xứng đáng ngồi chung một bàn!",
     "Minh Khang in the center foreground grips the woven bamboo gift basket handle firmly at chest height to shield his parents while speaking with blazing fury; Ông Hòa and Bà Mai behind his shoulders keep their lips 100% sealed shut.",
     "Minh Khang grips the bamboo basket handle tightly and speaks with blazing righteous fury and filial devotion."),
    (14, "Gia Huy",
     "Anh làm cao với ai, tôi đã gạch tên anh khỏi hồ sơ để tôi đứng tên Tổng công trình sư rồi!",
     "Gia Huy on the left holds up the dark hardbound project folder at chest height and taps it smugly while speaking boastfully; Minh Khang on the right watches coldly with his lips 100% sealed shut.",
     "Gia Huy taps the dark project folder at chest height and speaks with a brazen, boastful grin."),
    (15, "Ông Hòa",
     "Tập đoàn Hoàng Gia yêu cầu gỗ lim xanh kháng ẩm đặc chủng, thông số gỗ thường này sẽ trượt thầu ngay.",
     "Ông Hòa on the left points one steady weathered index finger down at the wooden timber sample block on the counter while speaking with master-craftsman precision; Gia Huy on the right looks down in stunned silence with his lips 100% sealed shut.",
     "Ông Hòa points his finger steadily at the timber block and speaks with razor-sharp master-craftsman authority."),
    (16, "Minh Khang",
     "Kể từ giây phút này, tôi chấm dứt toàn bộ tư cách cố vấn và rút mọi bản vẽ khỏi công ty!",
     "Minh Khang on the left presses his right hand firmly onto the rolled white blueprint tube while keeping his left arm protectively around his father Ông Hòa and speaking resolutely; Ông Hòa and Bà Mai keep their lips 100% sealed shut.",
     "Minh Khang grips the rolled white blueprint tube and speaks with ice-cold, uncompromising resolve."),
    (17, "Bà Tuyền",
     "Bước chân ra khỏi cửa này thì đừng bao giờ quay lại ăn bám nhà họ Đặng nữa!",
     "Bà Tuyền on the left stands with one hand on her waist and points furiously toward the left exit while shouting; Ngọc Lan beside her on the right keeps her arms crossed with her lips 100% sealed shut.",
     "Bà Tuyền points her finger furiously toward the left and speaks with a venomous, arrogant glare."),
    (18, "Bà Mai",
     "Mẹ từng thương con như con ruột, không ngờ đồng tiền lại làm con quên hết đạo lý làm người.",
     "Bà Mai on the left cradles the woven bamboo countryside gift basket against her chest with both hands and speaks with heartbroken moral dignity toward Ngọc Lan on the right, who keeps her lips 100% sealed shut.",
     "Bà Mai hugs the woven bamboo gift basket against her chest and speaks with tearful, heartbroken dignity."),
    (19, "Ông Hòa",
     "Thông báo cho lâm trường dừng ngay toàn bộ lô gỗ lim xanh ưu đãi từng cấp cho công ty Hoàng Lan!",
     "Outside in the illuminated villa courtyard, Ông Hòa on the left holds his black smartphone to his ear and speaks with supreme hidden-chairman authority; Minh Khang on the right holds his phone respectfully with his lips 100% sealed shut.",
     "Ông Hòa presses the black smartphone to his ear and speaks with the supreme, commanding authority of a hidden timber syndicate chairman."),
    (20, "Minh Khang",
     "Khi nhà vợ chà đạp cha mẹ chồng dưới chân, liệu người chồng nào còn có thể nhẫn nhịn?",
     "In the villa courtyard foreground, Minh Khang rests his hand on the open black car door frame, turns his head back over his shoulder, and speaks with piercing resolve; Ngọc Lan in the blurred background keeps her lips 100% sealed shut.",
     "Minh Khang holds the black car door frame, looks back over his shoulder with a piercing gaze, and speaks the final question with deep emotional resonance.")
]

def build_video_prompt(speaker_key, dialogue_line, motion_desc, is_camb=False):
    spk_desc, voice_desc = VOICE_PROFILES[speaker_key]
    lens_str = "85mm f/1.8 High-Key Commercial Short-Drama Close-Up shot" if is_camb else "60mm f/2.0 High-Key Commercial Short-Drama Waist-Up Medium shot"
    return (
        f"Photorealistic live-action 9:16 vertical High-Key Commercial Short-Drama video ({lens_str}, ReelShort / Douyin commercial drama style). "
        "ABSOLUTE ZERO TEXT & ZERO SUBTITLES LOCK: Do NOT render, draw, or overlay ANY subtitles, captions, spoken words, letters, logos, or watermarks anywhere on the video frames (0% text on screen). "
        "Animate the attached opening frame faithfully in ONE continuous locked camera shot with NO camera cut, NO angle switch, and 100% ZERO face/age/hair/outfit/prop drift. "
        f"Subtle natural acting movement: {motion_desc} "
        f"IMMEDIATE SINGLE-SPEAKER ONSET AT 0.08s (ZERO DEAD AIR): Starting immediately at 0.08s at a natural Vietnamese drama speaking pace (1.0x natural tempo, ~3.6 words/sec), ONLY {spk_desc} opens their mouth with exact 1-to-1 Vietnamese lip-sync in a {voice_desc}: \"{dialogue_line}\" "
        "Immediately after the final syllable, the speaker closes their mouth cleanly with zero extra mumbling and holds a sharp silent micro-expression for 0.5s. "
        "STRICT SILENT-LISTENER MOUTH LOCK: Every other person visible in the frame MUST keep their lips 100% FIRMLY SEALED SHUT and motionless from 0.0s to the end of the clip — zero dual-talking, reacting ONLY through eye gaze and subtle head/body posture. "
        "Natural dialogue voice and quiet room tone only; no background music, no off-screen narration."
    )

def queue_40_multicam_video_tasks():
    log("Copying 40 approved Rạp Phim Ngôn Tình keyframes into data/refs and queuing 40 Multi-Cam video tasks...")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("UPDATE tasks SET status='draft' WHERE status IN ('queued', 'running', 'error')")
    cur.execute("DELETE FROM tasks WHERE name LIKE 'T01-MCV-%'")
    now = time.time()

    for sc_idx, speaker_key, dialogue_line, cama_motion, camb_motion in EP1_MULTICAM_SCENES:
        src_a = os.path.join(STORYBOARD_DIR, f"Canh_{sc_idx:02d}_CamA_KhongGian.png")
        src_b = os.path.join(STORYBOARD_DIR, f"Canh_{sc_idx:02d}_CamB_CanCanh_OTS.png")
        ref_a_fn = f"rpng_ep1_s{sc_idx:02d}_cama_kf.png"
        ref_b_fn = f"rpng_ep1_s{sc_idx:02d}_camb_kf.png"
        shutil.copy2(src_a, os.path.join(REFS_DIR, ref_a_fn))
        shutil.copy2(src_b, os.path.join(REFS_DIR, ref_b_fn))

        name_a = f"T01-MCV-S{sc_idx:02d}-CamA"
        prompt_a = build_video_prompt(speaker_key, dialogue_line, cama_motion, is_camb=False)
        refs_a = json.dumps([{"file": ref_a_fn, "name": f"Khung mở Cảnh {sc_idx:02d} Cam A (0.0s Exact First Frame)"}], ensure_ascii=False)

        name_b = f"T01-MCV-S{sc_idx:02d}-CamB"
        prompt_b = build_video_prompt(speaker_key, dialogue_line, camb_motion, is_camb=True)
        refs_b = json.dumps([{"file": ref_b_fn, "name": f"Khung mở Cảnh {sc_idx:02d} Cam B (0.0s Exact First Frame)"}], ensure_ascii=False)

        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'video', ?, '9:16', 1, ?, 'queued', 0, 'Đang quay Video Cam A (60mm Trung cảnh)...', 0, ?, ?)
        """, (sc_idx * 2 - 1, name_a, prompt_a, refs_a, now, now))

        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'video', ?, '9:16', 1, ?, 'queued', 0, 'Đang quay Video Cam B (85mm Đẩy cận đồng trục)...', 0, ?, ?)
        """, (sc_idx * 2, name_b, prompt_b, refs_b, now, now))

    conn.commit()
    conn.close()
    log("Queued all 40 Multi-Cam Video tasks (T01-MCV-S01..S20 CamA & CamB)!")

def wait_for_video_tasks(prefix="T01-MCV-S%"):
    while True:
        ensure_server_running()
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(f"""
            UPDATE tasks
            SET status='queued', thread_url=NULL, account_id=NULL, attempts=0, error=NULL
            WHERE name LIKE '{prefix}' AND status='error'
        """)
        if cur.rowcount > 0:
            log(f"Auto-requeued {cur.rowcount} error video tasks.")
        conn.commit()
        rows = cur.execute(f"SELECT id, name, status, outputs FROM tasks WHERE name LIKE '{prefix}' ORDER BY id").fetchall()
        conn.close()

        done_cnt = sum(1 for r in rows if r[2] == "done")
        run_cnt  = sum(1 for r in rows if r[2] == "running")
        que_cnt  = sum(1 for r in rows if r[2] == "queued")
        log(f"Video Progress [{prefix}]: {done_cnt}/{len(rows)} done | running={run_cnt} | queued={que_cnt}")
        if done_cnt >= len(rows) and len(rows) > 0:
            return rows
        time.sleep(10)

import struct
import math

def analyze_speech_rms(mp4_path):
    """Computes exact 50ms RMS energy envelope to detect true speech start and end without cutting mid-sentence pauses."""
    cmd = [FFMPEG, "-v", "error", "-i", mp4_path, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    if not raw or len(raw) < 1600:
        return 0.1, 5.8
    samples = struct.unpack(f"<{len(raw)//2}h", raw)
    sr = 16000
    win = int(0.05 * sr)
    rms_list = []
    for i in range(0, len(samples) - win, win):
        chunk = samples[i:i+win]
        rms_list.append(math.sqrt(sum(x*x for x in chunk) / float(win)))
    if not rms_list:
        return 0.1, 5.8
    sorted_r = sorted(rms_list)
    noise_floor = sorted_r[int(len(sorted_r) * 0.20)]
    peak_level  = sorted_r[int(len(sorted_r) * 0.90)]
    thresh = max(noise_floor * 2.2, noise_floor + (peak_level - noise_floor) * 0.18, 250.0)
    active = [idx for idx, r in enumerate(rms_list) if r >= thresh]
    if not active:
        return 0.1, 5.8
    valid_idxs = [idx for idx in active if (idx+1 in active or idx-1 in active)]
    if not valid_idxs:
        valid_idxs = active
    first_idx = valid_idxs[0]
    max_last_idx = first_idx + int(6.6 / 0.05)
    capped_idxs = [idx for idx in valid_idxs if idx <= max_last_idx]
    last_idx = capped_idxs[-1] if capped_idxs else valid_idxs[-1]

    t_start = max(0.0, first_idx * 0.05 - 0.14)
    t_end   = min(10.0, (last_idx + 1) * 0.05 + 0.36)
    if t_end - t_start < 4.5:
        t_end = min(10.0, t_start + 5.2)
    return round(t_start, 3), round(t_end, 3)

def format_srt_time(seconds):
    ms = int(round((seconds - int(seconds)) * 1000))
    s = int(seconds)
    hrs = s // 3600
    mins = (s % 3600) // 60
    secs = s % 60
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"

def edit_multicam_audio_lock(video_rows=None):
    log("Starting RMS-Aligned Multi-Cam Audio-Lock Assembly across all 20 scenes...")
    clip_map = {}
    if video_rows:
        for tid, name, status, outputs_json in video_rows:
            outs = json.loads(outputs_json or "[]")
            if outs and os.path.exists(outs[0].get("path", "")):
                clip_map[name] = outs[0]["path"]

    edited_scene_files = []
    srt_entries = []
    curr_time = 0.0

    for sc_idx, speaker_key, dialogue_line, _, _ in EP1_MULTICAM_SCENES:
        na = f"T01-MCV-S{sc_idx:02d}-CamA"
        nb = f"T01-MCV-S{sc_idx:02d}-CamB"
        raw_a_dst = os.path.join(MULTICAM_CLIPS_DIR, f"Canh_{sc_idx:02d}_CamA_Raw.mp4")
        raw_b_dst = os.path.join(MULTICAM_CLIPS_DIR, f"Canh_{sc_idx:02d}_CamB_Raw.mp4")
        if na in clip_map and os.path.exists(clip_map[na]):
            shutil.copy2(clip_map[na], raw_a_dst)
        if nb in clip_map and os.path.exists(clip_map[nb]):
            shutil.copy2(clip_map[nb], raw_b_dst)

        sa, ea = analyze_speech_rms(raw_a_dst)
        sb, eb = analyze_speech_rms(raw_b_dst)
        dur_a = round(ea - sa, 3)
        dur_b = round(eb - sb, 3)

        # Pick master audio source: prefer CamA unless CamA has trailing background noise (>6.8s) and CamB is cleaner
        use_b_audio = (dur_a > 6.8 and 4.5 <= dur_b <= 6.7)
        master_dur  = dur_b if use_b_audio else dur_a
        audio_idx   = 1 if use_b_audio else 0
        audio_start = sb if use_b_audio else sa

        # First 45% on Cam A (space + prop interaction), remaining 55% on Cam B (85mm emotional close-up)
        cut_ratio = 0.45
        dur_part1 = round(master_dur * cut_ratio, 3)
        dur_part2 = round(master_dur - dur_part1, 3)

        src_dur_a1   = round(dur_a * cut_ratio, 3)
        src_start_b2 = round(sb + dur_b * cut_ratio, 3)
        src_dur_b2   = round(dur_b * (1.0 - cut_ratio), 3)

        pts_scale_a = round(dur_part1 / max(0.5, src_dur_a1), 4)
        pts_scale_b = round(dur_part2 / max(0.5, src_dur_b2), 4)

        scene_out = os.path.join(MULTICAM_CLIPS_DIR, f"Canh_{sc_idx:02d}_MultiCam_Merged.mp4")
        fc = (
            f"[0:v]trim=start={sa:.3f}:duration={src_dur_a1:.3f},setpts={pts_scale_a}*(PTS-STARTPTS),scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p[va];"
            f"[1:v]trim=start={src_start_b2:.3f}:duration={src_dur_b2:.3f},setpts={pts_scale_b}*(PTS-STARTPTS),scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p[vb];"
            f"[va][vb]concat=n=2:v=1:a=0[vout];"
            f"[{audio_idx}:a]atrim=start={audio_start:.3f}:duration={master_dur:.3f},asetpts=PTS-STARTPTS,aresample=24000,afade=t=in:st=0:d=0.05,afade=t=out:st={max(0.1, master_dur-0.08):.3f}:d=0.08[aout]"
        )
        cmd = [
            FFMPEG, "-y",
            "-i", raw_a_dst,
            "-i", raw_b_dst,
            "-filter_complex", fc,
            "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "24000", "-ac", "1",
            scene_out
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        edited_scene_files.append(scene_out)

        ui_shot_path = os.path.join(EP1_SHOTS_DIR, f"SHOT_{sc_idx:02d}.mp4")
        shutil.copy2(scene_out, ui_shot_path)

        t0 = curr_time
        t1 = curr_time + master_dur
        srt_entries.append((sc_idx, format_srt_time(t0), format_srt_time(max(t0 + 0.5, t1 - 0.15)), f"{speaker_key}: {dialogue_line}"))
        curr_time = t1
        log(f"Merged Scene {sc_idx:02d} Multi-Cam Audio-Lock ({master_dur:.2f}s | Audio={'CamB' if use_b_audio else 'CamA'} [{audio_start:.2f}s..{audio_start+master_dur:.2f}s] | CamA 0..{dur_part1:.2f}s -> CamB {dur_part1:.2f}..{master_dur:.2f}s)")

    # Write SRT file
    srt_path = os.path.join(FINAL_OUT_DIR, "Tap_01_Dung_Khinh_Cha_Me_Chong.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        for idx, st, et, txt in srt_entries:
            f.write(f"{idx}\n{st} --> {et}\n{txt}\n\n")
    shutil.copy2(srt_path, os.path.join(EP1_DIR, "subtitles.srt"))

    # Concatenate all 20 Multi-Cam merged scenes
    concat_list_path = os.path.join(MULTICAM_CLIPS_DIR, "concat_list.txt")
    with open(concat_list_path, "w", encoding="utf-8") as f:
        for p in edited_scene_files:
            f.write(f"file '{p}'\n")

    voice_master_mp4 = os.path.join(MULTICAM_CLIPS_DIR, "Tap_01_MultiCam_VoiceOnly.mp4")
    subprocess.run([
        FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", concat_list_path,
        "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        voice_master_mp4
    ], check=True, capture_output=True)

    # Mix custom YouTube BGM with sidechain ducking
    final_master_mp4 = os.path.join(FINAL_OUT_DIR, "Tap_01_Dung_Khinh_Cha_Me_Chong_Full_HD.mp4")
    if os.path.exists(BGM_PATH):
        cmd_bgm = [
            FFMPEG, "-y",
            "-i", voice_master_mp4,
            "-stream_loop", "-1", "-i", BGM_PATH,
            "-filter_complex",
            "[0:a]asplit=2[voice][sc];"
            "[1:a]volume=0.26,afade=t=in:st=0:d=1.5[bgm_raw];"
            "[bgm_raw][sc]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=350[bgm_ducked];"
            "[voice][bgm_ducked]amix=inputs=2:duration=first:dropout_transition=2:weights='1.0 0.85'[aout]",
            "-map", "0:v", "-map", "[aout]",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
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
    else:
        shutil.copy2(voice_master_mp4, final_master_mp4)

    # Sync final master back to Tool UI paths and DB
    ui_master_path = os.path.join(EP1_DIR, "video.mp4")
    shutil.copy2(final_master_mp4, ui_master_path)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    row = cur.execute("SELECT payload FROM family_drama_batches WHERE id=1").fetchone()
    if row:
        b = json.loads(row[0])
        ep1 = b["series_list"][0]["episodes"][0]
        ep1["state"] = "completed"
        if not ep1.get("render_manifest"):
            ep1["render_manifest"] = {}
        ep1["render_manifest"]["video_file"] = ui_master_path
        ep1["render_manifest"]["subtitles_file"] = os.path.join(EP1_DIR, "subtitles.srt")
        for idx, sh in enumerate(ep1.get("shots", []), 1):
            sh["status"] = "completed"
            sh["output_file"] = os.path.join(EP1_SHOTS_DIR, f"SHOT_{idx:02d}.mp4")
        cur.execute("UPDATE family_drama_batches SET payload=?, updated_at=? WHERE id=1", (json.dumps(b, ensure_ascii=False), time.time()))
        conn.commit()
    conn.close()
    log(f"🎉 EPISODE 1 MULTI-CAM AUDIO-LOCK MASTER COMPLETED: {final_master_mp4} ({os.path.getsize(final_master_mp4)} bytes)")

if __name__ == "__main__":
    if "--assemble-only" in sys.argv:
        edit_multicam_audio_lock(None)
    else:
        configure_5_workers()
        queue_40_multicam_video_tasks()
        v_rows = wait_for_video_tasks("T01-MCV-S%")
        edit_multicam_audio_lock(v_rows)
