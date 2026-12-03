import os
import sys
import json
import time
import shutil
import struct
import math
import sqlite3
import subprocess

sys.stdout.reconfigure(encoding="utf-8")

TOOL_DIR = r"d:\Tool khác\Tool Hani\HaHanhNhi-XuongSanXuatFilmViet"
DB_PATH = os.path.join(TOOL_DIR, "data", "muse_studio.db")
FINAL_OUT_DIR = os.path.join(TOOL_DIR, "San_Pham_Hoan_Chinh_3_Tap")
V1_CLIPS_DIR = os.path.join(FINAL_OUT_DIR, "Video_Clips_Tap_01_MultiCam")
V2_CLIPS_DIR = os.path.join(FINAL_OUT_DIR, "Video_Clips_Tap_01_MultiCam_V2")
BGM_PATH = os.path.join(TOOL_DIR, "data", "scene-postproduction", "music", "bgm_kVQbz5MG2Ms.mp3")
EP1_DIR = r"C:\Users\ADMIN\AppData\Local\XuongPhim\output\family_drama_batches\batch_20261124_124536_827071\series_001_BATCH_20261124_124536_827071\ep_001"
EP1_SHOTS_DIR = os.path.join(EP1_DIR, "shots")
FFMPEG = r"C:\ffmpeg\bin\ffmpeg.exe"

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def find_strict_speech_and_comma(mp4_path, is_single_clause=False):
    """Detects exact active mouth/vocal onset, mid-sentence comma pause valley, and exact mouth-closure offset."""
    cmd = [FFMPEG, "-v", "error", "-i", mp4_path, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    if not raw or len(raw) < 1600:
        return 0, 0.2, 2.5, 5.2
    samples = struct.unpack(f"<{len(raw)//2}h", raw)
    win = 800  # 50ms window
    rms = [math.sqrt(sum(x * x for x in samples[i:i + win]) / float(win)) for i in range(0, len(samples) - win, win)]
    sorted_r = sorted(rms)
    nf = sorted_r[int(len(sorted_r) * 0.20)]
    pk = sorted_r[int(len(sorted_r) * 0.92)]
    mx = int(max(rms))

    # Strict vocal threshold: 36% of 92nd-percentile peak, minimum 1800 (eliminates all pre-speech cloth rustle & post-speech hum)
    th = max(nf * 3.0, pk * 0.36, 1800.0)
    active = [i for i, r in enumerate(rms) if r >= th]
    if not active:
        th = max(nf * 2.2, pk * 0.28, 1100.0)
        active = [i for i, r in enumerate(rms) if r >= th]
    valid = [i for i in active if (i + 1 in active or i - 1 in active)] or active

    i_start = valid[0]
    max_span = int((3.8 if is_single_clause else 6.6) / 0.05)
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

    t_s = round(max(0.0, i_start * 0.05 - 0.06), 3)
    t_c = round(min_idx * 0.05, 3)
    t_e = round(min(9.95, (i_end + 1) * 0.05 + 0.14), 3)
    return mx, t_s, t_c, t_e

SCENES_META = [
    (1,  "Bà Tuyền",   "Ông bà mang giỏ quà quê rẻ tiền này vào đây, chỉ làm xấu mặt thông gia!"),
    (2,  "Bà Mai",     "Bố mẹ mang hộp trà sen ướp thủ công ở quê lên mừng ngày vui của hai con."),
    (3,  "Gia Huy",    "Nhìn bộ quần áo bạc màu kìa mẹ, trông chẳng khác gì người giúp việc dưới quê mới lên!"),
    (4,  "Ngọc Lan",   "Em đang bận đón Chủ tịch Hoàng Gia, anh bảo bố mẹ đứng gọn vào góc kia đi."),
    (5,  "Bà Tuyền",   "Nhà này chỉ uống rượu vang ngoại nhập, thứ trà quê rẻ tiền đó ai mà nuốt nổi."),
    (6,  "Minh Khang", "Bố mẹ anh vượt trăm cây số lên mừng các con, em và gia đình đừng quá đáng!"),
    (7,  "Ngọc Lan",   "Dự án năm mươi tỷ của Tập đoàn Hoàng Gia tối nay chắc chắn thuộc về công ty em và Gia Huy."),
    (8,  "Minh Khang", "Bản quy hoạch gỗ sinh thái này anh thức trắng ba tháng để vẽ cho công ty em đấy!"),
    (9,  "Ngọc Lan",   "Anh chỉ là người vẽ thuê trong nhà, đứng trên thương trường ký kết là tên của tôi!"),
    (10, "Ông Hòa",    "Ba năm qua thằng Khang lùi về sau hỗ trợ con, sao con nỡ phủi sạch công sức của chồng?"),
    (11, "Ngọc Lan",   "Bố ở dưới quê biết gì chuyện doanh nghiệp lớn mà lên tiếng dạy bảo con ở đây!"),
    (12, "Bà Tuyền",   "Khách quý sắp tới rồi, đưa ông bà xuống ngồi ăn tạm dưới góc bếp với người giúp việc đi!"),
    (13, "Minh Khang", "Người không tôn trọng đấng sinh thành của tôi thì không xứng đáng ngồi chung một bàn!"),
    (14, "Gia Huy",    "Anh làm cao với ai, tôi đã gạch tên anh khỏi hồ sơ để tôi đứng tên Tổng công trình sư rồi!"),
    (15, "Ông Hòa",    "Tập đoàn Hoàng Gia yêu cầu gỗ lim xanh kháng ẩm đặc chủng, thông số gỗ thường này sẽ trượt thầu ngay."),
    (16, "Minh Khang", "Kể từ giây phút này, tôi chấm dứt toàn bộ tư cách cố vấn và rút mọi bản vẽ khỏi công ty!"),
    (17, "Bà Tuyền",   "Bước chân ra khỏi cửa này thì đừng bao giờ quay lại ăn bám nhà họ Đặng nữa!"),
    (18, "Bà Mai",     "Mẹ từng thương con như con ruột, không ngờ đồng tiền lại làm con quên hết đạo lý làm người."),
    (19, "Ông Hòa",    "Thông báo cho lâm trường dừng ngay toàn bộ lô gỗ lim xanh ưu đãi từng cấp cho công ty Hoàng Lan!"),
    (20, "Minh Khang", "Khi nhà vợ chà đạp cha mẹ chồng dưới chân, liệu người chồng nào còn có thể nhẫn nhịn?")
]

def format_srt_time(seconds):
    ms = int(round((seconds - int(seconds)) * 1000))
    s = int(seconds)
    hrs = s // 3600
    mins = (s % 3600) // 60
    secs = s % 60
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"

def main():
    log("=== BUILDING EPISODE 1 V3 MASTER: 100% SINGLE UNBROKEN VOICE PER SCENE + STRICT ACTIVE LIP-WINDOW ALIGNMENT + CHAINED SPACE + XFADE ===")
    CHAINED_SPACE_SCENES = {2, 3, 4, 5, 18}
    scene_clips = []
    scene_durations = []

    for sc_idx, speaker_key, full_line in SCENES_META:
        v1_a = os.path.join(V1_CLIPS_DIR, f"Canh_{sc_idx:02d}_CamA_Raw.mp4")
        v1_b = os.path.join(V1_CLIPS_DIR, f"Canh_{sc_idx:02d}_CamB_Raw.mp4")
        v2_a = os.path.join(V2_CLIPS_DIR, f"Canh_{sc_idx:02d}_CamA_V2_Raw.mp4")
        v2_b = os.path.join(V2_CLIPS_DIR, f"Canh_{sc_idx:02d}_CamB_V2_Raw.mp4")

        mx1a, s1a, c1a, e1a = find_strict_speech_and_comma(v1_a, is_single_clause=False)
        mx1b, s1b, c1b, e1b = find_strict_speech_and_comma(v1_b, is_single_clause=False)

        # 1. Pick the single unbroken full-sentence master voice track for this scene:
        # Prefer V1 CamA unless V1 CamB has significantly stronger/cleaner vocal recording (e.g., Scene 04, Scene 19)
        use_v1b_voice = (sc_idx in {4, 19}) or (mx1a < 5500 and mx1b > mx1a)
        voice_src_file = v1_b if use_v1b_voice else v1_a
        v_start, v_comma, v_end = (s1b, c1b, e1b) if use_v1b_voice else (s1a, c1a, e1a)

        master_dur = round(v_end - v_start, 3)
        dur_clause1 = round(v_comma - v_start, 3)
        dur_clause2 = round(v_end - v_comma, 3)

        # 2. Pick the Video Sources & exact active mouth-moving windows for Cam A (Clause 1) and Cam B (Clause 2):
        # For scenes 02, 03, 04, 05, 18 (Chained Banquet Hall space) or Scene 19 CamA, use V2's active speaking window!
        if sc_idx in CHAINED_SPACE_SCENES or sc_idx == 19:
            vid_a_file = v2_a
            _, va_s, _, va_e = find_strict_speech_and_comma(v2_a, is_single_clause=True)
        else:
            vid_a_file = v1_a
            va_s, va_e = s1a, c1a

        if sc_idx in CHAINED_SPACE_SCENES:
            vid_b_file = v2_b
            _, vb_s, _, vb_e = find_strict_speech_and_comma(v2_b, is_single_clause=True)
        else:
            vid_b_file = v1_b
            vb_s, vb_e = c1b, e1b

        # Add 0.14s overlap buffer for the smooth intra-scene optical dissolve (xfade) at the comma pause
        xf_in = 0.14
        target_va_dur = round(dur_clause1 + xf_in * 0.5, 3)
        target_vb_dur = round(dur_clause2 + xf_in * 0.5, 3)

        raw_va_dur = max(0.5, round(va_e - va_s, 3))
        raw_vb_dur = max(0.5, round(vb_e - vb_s, 3))

        pts_a = round(target_va_dur / raw_va_dur, 4)
        pts_b = round(target_vb_dur / raw_vb_dur, 4)
        xf_offset = round(max(0.4, target_va_dur - xf_in), 3)

        scene_out = os.path.join(V2_CLIPS_DIR, f"Canh_{sc_idx:02d}_MultiCam_V3_SingleVoice.mp4")
        # Inputs: 0 = vid_a_file, 1 = vid_b_file, 2 = voice_src_file (100% single unbroken voice track!)
        fc = (
            f"[0:v]trim=start={va_s:.3f}:duration={raw_va_dur:.3f},setpts={pts_a}*(PTS-STARTPTS),scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p[va];"
            f"[1:v]trim=start={vb_s:.3f}:duration={raw_vb_dur:.3f},setpts={pts_b}*(PTS-STARTPTS),scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p[vb];"
            f"[va][vb]xfade=transition=fade:duration={xf_in}:offset={xf_offset}[vout];"
            f"[2:a]atrim=start={v_start:.3f}:duration={master_dur:.3f},asetpts=PTS-STARTPTS,aresample=24000,afade=t=in:st=0:d=0.05,afade=t=out:st={max(0.1, master_dur-0.08):.3f}:d=0.08[aout]"
        )
        subprocess.run([
            FFMPEG, "-y",
            "-i", vid_a_file,
            "-i", vid_b_file,
            "-i", voice_src_file,
            "-filter_complex", fc,
            "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "24000", "-ac", "1",
            scene_out
        ], check=True, capture_output=True)

        shutil.copy2(scene_out, os.path.join(EP1_SHOTS_DIR, f"SHOT_{sc_idx:02d}.mp4"))
        scene_clips.append(scene_out)
        scene_durations.append(master_dur)
        log(f"Scene {sc_idx:02d} ({master_dur:.2f}s) | 100% Single Voice [{'CamB' if use_v1b_voice else 'CamA'} {v_start:.2f}..{v_end:.2f}s, comma={v_comma:.2f}s] | CamA Lip [{va_s:.2f}..{va_e:.2f}s] --(0.14s xfade)--> CamB Lip [{vb_s:.2f}..{vb_e:.2f}s]")

    # Chain all 20 scenes with inter-scene smooth transitions (0.22s fade in same space, 0.48s fadeblack to courtyard at Scene 19)
    log("Applying inter-scene cinematic xfade & acrossfade transitions across all 20 scenes...")
    curr_merged = scene_clips[0]
    curr_dur = scene_durations[0]
    srt_entries = [(1, format_srt_time(0.0), format_srt_time(max(0.5, curr_dur - 0.15)), f"{SCENES_META[0][1]}: {SCENES_META[0][2]}")]

    for idx in range(1, len(scene_clips)):
        sc_no = idx + 1
        next_clip = scene_clips[idx]
        next_dur = scene_durations[idx]
        trans_type = "fadeblack" if sc_no == 19 else "fade"
        xf_d = 0.48 if sc_no == 19 else 0.22
        offset = round(max(0.5, curr_dur - xf_d), 3)

        step_out = os.path.join(V2_CLIPS_DIR, f"v3_chain_step_{sc_no:02d}.mp4")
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
        srt_entries.append((sc_no, format_srt_time(sub_start), format_srt_time(sub_end), f"{SCENES_META[idx][1]}: {SCENES_META[idx][2]}"))
        curr_merged = step_out
        curr_dur = round(curr_dur + next_dur - xf_d, 3)

    voice_master_mp4 = os.path.join(V2_CLIPS_DIR, "Tap_01_MultiCam_V3_SingleVoice_VoiceOnly.mp4")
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
    log(f"🎉 EPISODE 1 V3 MASTER COMPLETED: {final_master_mp4} ({os.path.getsize(final_master_mp4)} bytes, duration={curr_dur:.2f}s)")

if __name__ == "__main__":
    main()
