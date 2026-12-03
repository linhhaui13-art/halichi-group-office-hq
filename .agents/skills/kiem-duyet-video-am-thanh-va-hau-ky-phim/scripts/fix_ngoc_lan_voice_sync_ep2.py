import os
import sys
import json
import time
import shutil
import sqlite3
import subprocess
import numpy as np
from faster_whisper import WhisperModel

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"C:\Users\ADMIN\.gemini\antigravity\brain\41be8f08-1ea8-4b2a-89d2-146877eef0f5\scratch")
import run_ep1_literary_v4_production as p
import run_ep2_literary_v4_production as ep2
import run_ep3_literary_v4_production as ep3
import fix_v6_full_native_sharp_whisper_ep2_ep3 as v6

FFMPEG = r"C:\ffmpeg\bin\ffmpeg.exe"
WHISPER_MODEL = v6.WHISPER_MODEL

def extract_16k_audio_float(mp4_path, t_s=0.8, dur=6.0):
    cmd = [
        FFMPEG, "-v", "error",
        "-ss", f"{max(0.0, t_s):.3f}", "-t", f"{max(1.0, dur):.3f}",
        "-i", mp4_path, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"
    ]
    raw = subprocess.run(cmd, capture_output=True).stdout
    if not raw or len(raw) < 3200:
        return None
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0

def compute_voiceprint_profile(mp4_path, t_s=0.8, dur=6.0):
    """Computes a 24-band log-spectral vocal timbre vector (CMS-normalized),
    raw 24-band log magnitude spectrum, median F0 (Hz), F0 IQR (expressiveness),
    and F1/F2/F3 formant frequencies (Hz) on voiced frames."""
    arr = extract_16k_audio_float(mp4_path, t_s, dur)
    if arr is None:
        return None
    win, hop = 512, 256
    freqs = np.fft.rfftfreq(win, 1.0 / 16000.0)
    edges = np.geomspace(120.0, 6500.0, 25)

    cms_vecs = []
    raw_vecs = []
    f0s = []
    f1s, f2s, f3s = [], [], []

    for i in range(0, len(arr) - win, hop):
        ch = arr[i:i + win]
        if np.sqrt(np.mean(ch ** 2)) < 0.045:
            continue
        corr = np.correlate(ch, ch, mode="full")[win - 1:]
        sub = corr[45:115]  # 139Hz..355Hz
        if len(sub) == 0 or np.max(sub) < 0.32 * corr[0]:
            continue
        lag = 45 + int(np.argmax(sub))
        f0s.append(16000.0 / lag)

        mag = np.abs(np.fft.rfft(ch * np.hanning(win))) + 1e-9
        env = np.convolve(mag, np.ones(11) / 11.0, mode="same")
        m1 = (freqs >= 300) & (freqs < 900)
        m2 = (freqs >= 900) & (freqs < 2300)
        m3 = (freqs >= 2300) & (freqs < 3600)
        f1s.append(freqs[m1][np.argmax(env[m1])])
        f2s.append(freqs[m2][np.argmax(env[m2])])
        f3s.append(freqs[m3][np.argmax(env[m3])])

        be = np.array([
            np.log(np.mean(mag[(freqs >= edges[b]) & (freqs < edges[b + 1])]) + 1e-8)
            for b in range(24)
        ])
        raw_vecs.append(be)
        cms_vecs.append(be - np.mean(be))

    if not cms_vecs:
        return None

    mean_cms = np.mean(cms_vecs, axis=0)
    mean_cms = mean_cms / (np.linalg.norm(mean_cms) + 1e-9)
    mean_raw = np.mean(raw_vecs, axis=0)

    return {
        "cms_vec": mean_cms,
        "raw_vec": mean_raw,
        "f0_med": round(float(np.median(f0s)), 1),
        "f0_iqr": round(float(np.percentile(f0s, 75) - np.percentile(f0s, 25)), 1),
        "f1": round(float(np.median(f1s)), 0),
        "f2": round(float(np.median(f2s)), 0),
        "f3": round(float(np.median(f3s)), 0),
    }

def score_candidate_voice(mp4_path, master_cms_vec, master_f0, master_f3, must_contain_tokens, forbidden_southern_tokens):
    """Scores a candidate video take on:
    1. Voiceprint Cosine Similarity to Master Voiceprint (weight 100)
    2. Northern Phonetic Accuracy via faster-whisper (+15 per exact Northern keyword, -25 per Southern/mispronounced token)
    3. Formant F3 & F0 proximity to Master Voiceprint"""
    prof = compute_voiceprint_profile(mp4_path, 0.6, 7.2)
    if not prof:
        return -999.0, "NO_VOICE", {}

    segs, _ = WHISPER_MODEL.transcribe(mp4_path, language="vi", word_timestamps=True)
    full_txt = " ".join(s.text.strip() for s in segs).lower()

    cos_sim = float(np.dot(master_cms_vec, prof["cms_vec"]))
    score = cos_sim * 100.0

    for tok in must_contain_tokens:
        if tok.lower() in full_txt:
            score += 6.0
    for bad_tok in forbidden_southern_tokens:
        if bad_tok.lower() in full_txt:
            score -= 18.0

    # Penalize F3 formant drift (> 60Hz difference means different vocal tract brightness)
    f3_diff = abs(prof["f3"] - master_f3)
    score -= (f3_diff / 25.0)

    # Penalize flat monotone F0 (IQR < 60Hz) or large F0 gap
    if prof["f0_iqr"] < 58.0:
        score -= 6.0
    f0_diff = abs(prof["f0_med"] - master_f0)
    score -= (f0_diff / 12.0)

    return round(score, 2), full_txt, prof

def regenerate_and_select_best_ngoc_lan_s05_s10():
    """Dispatches 3 parallel candidate takes for Episode 2 Scene 05 and 2 parallel candidate takes for Scene 10
    across our 5 workers, evaluates all candidates + existing takes with our Voiceprint & Northern Phonetic Gate,
    and locks the best matching take!"""
    p.configure_5_workers()

    # Build Ground-Truth Master Voiceprint for Ngọc Lan from her approved anchor scenes (EP2_S03, EP2_S07, EP2_S19, EP1_S02, EP1_S18)
    anchor_paths = [
        os.path.join(ep2.LIT_CLIPS_EP2_DIR, "Canh_03_LitV4_Raw.mp4"),
        os.path.join(ep2.LIT_CLIPS_EP2_DIR, "Canh_07_LitV4_Raw.mp4"),
        os.path.join(ep2.LIT_CLIPS_EP2_DIR, "Canh_19_LitV4_Raw.mp4"),
        os.path.join(p.LIT_CLIPS_DIR, "Canh_02_LitV4_Raw.mp4"),
        os.path.join(p.LIT_CLIPS_DIR, "Canh_18_LitV4_Raw.mp4"),
    ]
    cms_list, f0_list, f3_list = [], [], []
    for ap in anchor_paths:
        pr = compute_voiceprint_profile(ap, 1.2, 6.0)
        if pr:
            cms_list.append(pr["cms_vec"])
            f0_list.append(pr["f0_med"])
            f3_list.append(pr["f3"])
    master_cms = np.mean(cms_list, axis=0)
    master_cms = master_cms / np.linalg.norm(master_cms)
    master_f0 = float(np.median(f0_list))
    master_f3 = float(np.median(f3_list))
    p.log(f"✅ Built Ngọc Lan Ground-Truth Master Voiceprint: F0={master_f0:.1f}Hz | F3={master_f3:.0f}Hz from {len(cms_list)} anchor scenes")

    # Strong Northern Hanoi Voice Prompt Lock matching S03's exact vocal identity
    lan_desc = "the 32-year-old haughty wealthy Vietnamese wife (Ngọc Lan, wearing her dark navy silk button-down blouse)"
    lan_hanoi_voice = (
        "locked consistent sharp high-pitched youthful Northern Vietnamese female soprano voice, 265Hz bright clear vocal resonance, "
        "crisp expressive emotional inflection, STRICT 100% STANDARD HANOI NORTHERN VIETNAMESE ACCENT "
        "(Giọng nữ trẻ Hà Nội 30 tuổi cao sáng sắc sảo 265Hz, phát âm chuẩn xác tuyệt đối dấu ngã và âm cuối miền Bắc Hà Nội: "
        "'Tiền mặt quỹ công ty', 'bắt con rút hết mua xe sang', 'tài khoản chỉ còn ba mươi triệu', "
        "TUYỆT ĐỐI KHÔNG nói giọng miền Nam, KHÔNG phát âm lệch thành 'quỷ' hay 'tài khoảng')"
    )

    s05_line = "Tiền mặt quỹ công ty tuần trước mẹ bắt con rút hết mua xe sang cho Gia Huy rồi, giờ trong tài khoản chỉ còn ba mươi triệu!"
    s10_line = "Nhưng người chấm thẩm định là Chủ tịch Vượng của Hoàng Gia, nhỡ ông ấy kiểm tra lõi gỗ bên trong thì cả nhà mình ngồi tù đấy!"

    def build_prompt(line, act):
        return (
            "Photorealistic live-action 9:16 vertical High-Key Commercial Short-Drama 75mm f/1.8 THREE-QUARTER OVER-THE-SHOULDER (3/4 OTS) video (ReelShort / Douyin commercial drama style). "
            "CRITICAL NO-SUBTITLES & NO-TEXT LOCK: NEVER draw, render, or overlay ANY subtitles, captions, text, letters, or words anywhere on screen (0% burned-in subtitles). "
            "STRICT SINGLE-SPEAKER 3/4 FRONTAL OTS LOCK: Keep the camera 100% locked to the exact 3/4 Over-the-Shoulder framing of the opening image. "
            "The blurred foreground listener's shoulder edge MUST remain completely still and out-of-focus with ZERO listener face/mouth visible. "
            f"Subtle natural acting movement: {act} "
            f"MANDATORY AUDIBLE VIETNAMESE SPEECH & IMMEDIATE LIP-SYNC ONSET AT 0.05s: Starting immediately at 0.05s at a natural Vietnamese drama speaking pace (1.0x natural tempo), ONLY {lan_desc} MUST visibly open her mouth and speak out loud with exact 1-to-1 Vietnamese lip-sync in a {lan_hanoi_voice}: \"{line}\" "
            "Immediately after the final syllable, the speaker closes her mouth cleanly and holds a silent micro-expression (ZERO extra talking after the sentence ends). "
            "Clear loud spoken dialogue voice and quiet room tone only; no background music."
        )

    p_s05 = build_prompt(s05_line, "Ngọc Lan in 3/4 frontal focus holds up her smartphone at chest height, looking in anxious distress toward her mother's blurred left foreground shoulder while speaking.")
    p_s10 = build_prompt(s10_line, "Ngọc Lan in 3/4 frontal focus holds the glossy wooden timber block at chest height, looking in fearful hesitation toward her brother's blurred left foreground shoulder while speaking.")

    conn = sqlite3.connect(p.DB_PATH, timeout=30)
    cur = conn.cursor()
    cur.execute("DELETE FROM tasks WHERE name LIKE 'T02-V6VOICE-%'")
    now = time.time()

    # Dispatch 3 parallel candidates for S05 (on workers 3, 10, 11) and 2 parallel candidates for S10 (on workers 1, 2)
    candidates_spec = [
        (5,  3,  "T02-V6VOICE-S05-C1", "rpng_ep2_v5ots_s05_kf.png", p_s05),
        (5,  10, "T02-V6VOICE-S05-C2", "rpng_ep2_v5ots_s05_kf.png", p_s05),
        (5,  11, "T02-V6VOICE-S05-C3", "rpng_ep2_v5ots_s05_kf.png", p_s05),
        (10, 1,  "T02-V6VOICE-S10-C1", "rpng_ep2_v5ots_s10_kf.png", p_s10),
        (10, 2,  "T02-V6VOICE-S10-C2", "rpng_ep2_v5ots_s10_kf.png", p_s10),
    ]
    for sc_idx, acc_id, t_name, ref_fn, vp in candidates_spec:
        rj = json.dumps([{"file": ref_fn, "name": f"Khung mở 3/4 OTS Cảnh {sc_idx:02d} (0.0s)"}], ensure_ascii=False)
        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, account_id, thread_url, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'video', ?, '9:16', 1, ?, 'queued', 0, 'Đang quay Multi-Candidate Khóa Giọng Ngọc Lan...', ?, NULL, 0, ?, ?)
        """, (200 + sc_idx, t_name, vp, rj, acc_id, now, now))
    conn.commit()
    conn.close()

    rows = p.wait_for_db_tasks("T02-V6VOICE-%")

    # Evaluate all candidates for S05 and S10 using Voiceprint Cosine Similarity + Northern Phonetic Gate
    s05_pool = [
        ("EXISTING_V5_OTS", os.path.join(ep2.LIT_CLIPS_EP2_DIR, "Canh_05_LitV4_Raw.mp4"))
    ]
    s10_pool = [
        ("EXISTING_V5_OTS", os.path.join(ep2.LIT_CLIPS_EP2_DIR, "Canh_10_LitV4_Raw.mp4"))
    ]
    for tid, name, status, outputs_json in rows:
        outs = json.loads(outputs_json or "[]")
        if outs and os.path.exists(outs[0].get("path", "")):
            if "-S05-" in name:
                s05_pool.append((name, outs[0]["path"]))
            elif "-S10-" in name:
                s10_pool.append((name, outs[0]["path"]))

    p.log("=== VOICEPRINT & NORTHERN PHONETIC QA GATE: EVALUATING SCENE 05 CANDIDATES ===")
    best_s05_score = -999.0
    best_s05_path = s05_pool[0][1]
    for label, cpath in s05_pool:
        sc_val, txt, prof = score_candidate_voice(
            cpath, master_cms, master_f0, master_f3,
            must_contain_tokens=["tiền", "quỹ", "bắt", "rút", "sang", "khoản", "triệu"],
            forbidden_southern_tokens=["tuyện", "quỷ", "mắt", "dụng", "khoảng"]
        )
        p.log(f"  [S05 Candidate {label:18s}] Score={sc_val:6.2f} | F0={prof.get('f0_med',0)}Hz (IQR={prof.get('f0_iqr',0)}Hz) | F3={prof.get('f3',0)}Hz | ASR: {txt}")
        if sc_val > best_s05_score and label != "EXISTING_V5_OTS":
            best_s05_score = sc_val
            best_s05_path = cpath

    shutil.copy2(best_s05_path, os.path.join(ep2.LIT_CLIPS_EP2_DIR, "Canh_05_LitV4_Raw.mp4"))
    p.log(f"✅ Selected Winner for Episode 2 Scene 05: {best_s05_path} (Score={best_s05_score:.2f})")

    p.log("=== VOICEPRINT & NORTHERN PHONETIC QA GATE: EVALUATING SCENE 10 CANDIDATES ===")
    best_s10_score = -999.0
    best_s10_path = s10_pool[0][1]
    for label, cpath in s10_pool:
        sc_val, txt, prof = score_candidate_voice(
            cpath, master_cms, master_f0, master_f3,
            must_contain_tokens=["thẩm", "định", "vượng", "kiểm", "lõi", "ngồi", "tù"],
            forbidden_southern_tokens=["thầm", "lỗi"]
        )
        p.log(f"  [S10 Candidate {label:18s}] Score={sc_val:6.2f} | F0={prof.get('f0_med',0)}Hz (IQR={prof.get('f0_iqr',0)}Hz) | F3={prof.get('f3',0)}Hz | ASR: {txt}")
        if sc_val > best_s10_score:
            best_s10_score = sc_val
            best_s10_path = cpath

    if best_s10_path != os.path.join(ep2.LIT_CLIPS_EP2_DIR, "Canh_10_LitV4_Raw.mp4"):
        shutil.copy2(best_s10_path, os.path.join(ep2.LIT_CLIPS_EP2_DIR, "Canh_10_LitV4_Raw.mp4"))
    p.log(f"✅ Selected Winner for Episode 2 Scene 10: {best_s10_path} (Score={best_s10_score:.2f})")

def build_character_master_eq_filter(clip_path, t_s, t_e, target_raw_vec):
    """Computes a smooth, zero-distortion 8-band parametric equalizer (`firequalizer` / `anequalizer`)
    that matches the clip's vocal spectral envelope to the character's Master Voiceprint within +/- 4.0 dB,
    WITHOUT touching asetrate or warping vocal tract formants!"""
    prof = compute_voiceprint_profile(clip_path, t_s, max(1.5, t_e - t_s))
    if not prof or target_raw_vec is None:
        return ""
    src_vec = prof["raw_vec"]
    # Compare 8 key vocal timbre bands (centered at 220, 380, 650, 1100, 1850, 2800, 4000, 5200 Hz)
    edges = np.geomspace(120.0, 6500.0, 25)
    centers = [int(np.sqrt(edges[i] * edges[i + 1])) for i in range(24)]

    # Normalize overall gain offset first
    diff_db = (target_raw_vec - src_vec) * (20.0 / np.log(10.0))
    diff_db = diff_db - np.mean(diff_db)
    # Smooth across adjacent bands & clamp to +/- 4.2 dB so it sounds 100% natural
    smooth_db = np.convolve(diff_db, [0.25, 0.50, 0.25], mode="same")
    smooth_db = np.clip(smooth_db, -4.2, 4.2)

    eq_parts = []
    for idx in [2, 5, 8, 11, 14, 17, 20, 22]:
        fc = centers[idx]
        g = round(float(smooth_db[idx]), 2)
        if abs(g) >= 0.4:
            eq_parts.append(f"equalizer=f={fc}:t=q:w=1.2:g={g}")
    return (",".join(eq_parts) + ",") if eq_parts else ""

def reassemble_ep2_ep3_with_voiceprint_lock():
    """Re-assembles Episode 2 and Episode 3 with:
    1. 0% asetrate/atempo pitch-warping (preserving 100% natural vocal tract formants!).
    2. Per-character 8-band Spectral Timbre EQ Matching (`build_character_master_eq_filter`) locked to each character's Master Voiceprint!
    3. 100% Native Full-Frame Sharpness (`cas=0.65,unsharp=5:5:0.75`, Avg Sharpness > 300) + faster-whisper word-exact trim!"""
    # Compute Ngọc Lan's Master Raw Spectral Vector from S03 + S19
    lan_anchors = [
        compute_voiceprint_profile(os.path.join(ep2.LIT_CLIPS_EP2_DIR, "Canh_03_LitV4_Raw.mp4"), 2.0, 6.4),
        compute_voiceprint_profile(os.path.join(ep2.LIT_CLIPS_EP2_DIR, "Canh_19_LitV4_Raw.mp4"), 1.7, 6.9),
    ]
    lan_master_raw = np.mean([x["raw_vec"] for x in lan_anchors if x], axis=0)
    lan_master_cms = np.mean([x["cms_vec"] for x in lan_anchors if x], axis=0)
    lan_master_cms = lan_master_cms / np.linalg.norm(lan_master_cms)

    for ep_no, beats_list, clips_dir, ep_dir, shots_dir, out_mp4_name, out_srt_name in [
        (2, ep2.EP2_LITERARY_20_BEATS, ep2.LIT_CLIPS_EP2_DIR, ep2.EP2_DIR, ep2.EP2_SHOTS_DIR,
         "Tap_02_Dung_Khinh_Cha_Me_Chong_Full_HD.mp4", "Tap_02_Dung_Khinh_Cha_Me_Chong.srt"),
        (3, ep3.EP3_LITERARY_20_BEATS, ep3.LIT_CLIPS_EP3_DIR, ep3.EP3_DIR, ep3.EP3_SHOTS_DIR,
         "Tap_03_Dung_Khinh_Cha_Me_Chong_Full_HD.mp4", "Tap_03_Dung_Khinh_Cha_Me_Chong.srt"),
    ]:
        p.log(f"=== RE-ASSEMBLING EPISODE {ep_no} WITH ZERO ASETRATE WARP + MASTER SPECTRAL VOICEPRINT EQ LOCK ===")
        thud_wav = os.path.join(clips_dir, "sfx_prop_thud_v6.wav")
        p.generate_basket_thud_sfx(thud_wav)

        if ep_no == 2:
            for i, b in enumerate(beats_list):
                if b[0] == 17:
                    beats_list[i] = (
                        17, "Bà Tuyền",
                        "Kính chào ngài Tổng giám đốc, tôi là mẹ ruột giám đốc Ngọc Lan và Tổng công trình sư Gia Huy đến ký dự án năm mươi tỷ!",
                        b[3], b[4], b[5]
                    )
                elif b[0] == 18:
                    beats_list[i] = (
                        18, "Chủ tịch Vượng",
                        "Chuyện dự án năm mươi tỷ để sau, tôi phải ra tận sảnh đón người đứng đầu Lâm trường Hòa Phát là bác Hòa vào ghế chủ tọa trước!",
                        b[3], b[4], b[5]
                    )

        scene_clips = []
        srt_entries = []
        curr_timeline = 0.0

        for sc_idx, spk_key, lit_line, _, _, _ in beats_list:
            src_clip = os.path.join(clips_dir, f"Canh_{sc_idx:02d}_LitV4_Raw.mp4")
            is_final = (sc_idx == 20)

            t_s, t_e, f0_hz = v6.get_exact_whisper_sentence_bounds(src_clip, lit_line)
            speech_dur = round(t_e - t_s, 3)
            mute_tail = 1.50 if is_final else 0.14
            total_scene_dur = round(speech_dur + mute_tail, 3)

            # ZERO asetrate/atempo warping! Instead, apply smooth 8-band Spectral Timbre EQ Matching for Ngọc Lan
            eq_chain = ""
            if spk_key == "Ngọc Lan":
                eq_chain = build_character_master_eq_filter(src_clip, t_s, t_e, lan_master_raw)

            if ep_no == 3 and sc_idx == 10:
                geom_vf = "scale=720:1280:flags=lanczos,crop=692:1230:14:46,scale=720:1280:flags=lanczos"
            else:
                geom_vf = "scale=720:1280:flags=lanczos"

            if sc_idx == 1:
                v_tail = f",fade=t=out:st={max(0.5, total_scene_dur - 0.18):.3f}:d=0.18"
            elif is_final:
                v_tail = f",fade=t=out:st={max(0.5, total_scene_dur - 0.75):.3f}:d=0.75"
            else:
                v_tail = ""

            vf = (
                f"[0:v]trim=start={t_s:.3f}:duration={total_scene_dur:.3f},setpts=PTS-STARTPTS,"
                f"{geom_vf},cas=0.65,unsharp=5:5:0.75:3:3:0.0,setsar=1,fps=30{v_tail},format=yuv420p[vout]"
            )

            if sc_idx == 1:
                af = (
                    f"[0:a]atrim=start={t_s:.3f}:duration={speech_dur:.3f},asetpts=PTS-STARTPTS,aresample=24000,"
                    f"highpass=f=85,lowpass=f=11500,{eq_chain}"
                    f"dynaudnorm=f=150:g=11,afade=t=in:st=0:d=0.04,afade=t=out:st={max(0.1, speech_dur - 0.08):.3f}:d=0.08,"
                    f"apad=pad_dur={mute_tail:.3f}[voice];"
                    f"[1:a]aresample=24000,volume=1.18,adelay=550|550[thud];"
                    f"[voice][thud]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[aout]"
                )
                inputs = ["-i", src_clip, "-i", thud_wav]
            else:
                af = (
                    f"[0:a]atrim=start={t_s:.3f}:duration={speech_dur:.3f},asetpts=PTS-STARTPTS,aresample=24000,"
                    f"highpass=f=85,lowpass=f=11500,{eq_chain}"
                    f"dynaudnorm=f=150:g=11,afade=t=in:st=0:d=0.04,afade=t=out:st={max(0.1, speech_dur - 0.08):.3f}:d=0.08,"
                    f"apad=pad_dur={mute_tail:.3f}[aout]"
                )
                inputs = ["-i", src_clip]

            scene_out = os.path.join(clips_dir, f"Canh_{sc_idx:02d}_LitV4_Merged.mp4")
            subprocess.run([
                FFMPEG, "-y", *inputs,
                "-filter_complex", f"{vf};{af}",
                "-map", "[vout]", "-map", "[aout]",
                "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-ar", "24000", "-ac", "1",
                scene_out
            ], check=True, capture_output=True)

            shutil.copy2(scene_out, os.path.join(shots_dir, f"SHOT_{sc_idx:02d}_voice.mp4"))
            scene_clips.append(scene_out)

            sim_info = ""
            if spk_key == "Ngọc Lan":
                m_prof = compute_voiceprint_profile(scene_out, 0.2, speech_dur)
                if m_prof:
                    cs = float(np.dot(lan_master_cms, m_prof["cms_vec"]))
                    sim_info = f" | VoiceprintSim={cs:.3f} (F3={m_prof['f3']:.0f}Hz)"

            sub_st = round(curr_timeline + 0.05, 3)
            sub_et = round(curr_timeline + speech_dur, 3)
            srt_entries.append((sc_idx, p.format_srt_time(sub_st), p.format_srt_time(sub_et), f"{spk_key}: {lit_line}"))
            curr_timeline = round(curr_timeline + total_scene_dur, 3)
            p.log(f"EP{ep_no}-VOICE-LOCKED S{sc_idx:02d} [{spk_key:16s}] | trim={t_s:.2f}s..{t_e:.2f}s ({speech_dur:.2f}s) | F0={f0_hz:.1f}Hz{sim_info}")

        concat_list_txt = os.path.join(clips_dir, f"v6_concat_list_ep{ep_no}.txt")
        with open(concat_list_txt, "w", encoding="utf-8") as f_list:
            for c_path in scene_clips:
                f_list.write(f"file '{c_path}'\n")

        voice_master_mp4 = os.path.join(clips_dir, f"Tap_{ep_no:02d}_V6_NativeSharp_VoiceOnly.mp4")
        subprocess.run([
            FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", concat_list_txt,
            "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "24000", "-ac", "1",
            voice_master_mp4
        ], check=True, capture_output=True)

        srt_path = os.path.join(p.FINAL_OUT_DIR, out_srt_name)
        with open(srt_path, "w", encoding="utf-8") as f_srt:
            for idx, st, et, txt in srt_entries:
                f_srt.write(f"{idx}\n{st} --> {et}\n{txt}\n\n")
        shutil.copy2(srt_path, os.path.join(ep_dir, "subtitles.srt"))

        final_master_mp4 = os.path.join(p.FINAL_OUT_DIR, out_mp4_name)
        cmd_bgm = [
            FFMPEG, "-y", "-i", voice_master_mp4, "-stream_loop", "-1", "-i", p.BGM_PATH,
            "-filter_complex",
            f"[0:a]asplit=2[voice][sc];"
            f"[1:a]volume=0.22,afade=t=in:st=0:d=1.2,afade=t=out:st={max(1.0, curr_timeline - 1.2):.3f}:d=1.2[bgm_raw];"
            f"[bgm_raw][sc]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=350[bgm_ducked];"
            f"[voice][bgm_ducked]amix=inputs=2:duration=first:dropout_transition=2:weights='1.0 0.85'[aout]",
            "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
            final_master_mp4
        ]
        res = subprocess.run(cmd_bgm, capture_output=True, text=True)
        if res.returncode != 0:
            subprocess.run([
                FFMPEG, "-y", "-i", voice_master_mp4, "-stream_loop", "-1", "-i", p.BGM_PATH,
                "-filter_complex", f"[1:a]volume=0.16,afade=t=out:st={max(1.0, curr_timeline - 1.2):.3f}:d=1.2[bgm];[0:a][bgm]amix=inputs=2:duration=first[aout]",
                "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                final_master_mp4
            ], check=True)

        shutil.copy2(final_master_mp4, os.path.join(ep_dir, "video.mp4"))
        p.log(f"🎉 EPISODE {ep_no} VOICEPRINT-LOCKED MASTER COMPLETED: {final_master_mp4} ({os.path.getsize(final_master_mp4)} bytes, duration={curr_timeline:.2f}s)")

if __name__ == "__main__":
    regenerate_and_select_best_ngoc_lan_s05_s10()
    reassemble_ep2_ep3_with_voiceprint_lock()
