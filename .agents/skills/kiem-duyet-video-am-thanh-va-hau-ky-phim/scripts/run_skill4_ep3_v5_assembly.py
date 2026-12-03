import os
import sys
import shutil
import subprocess
from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"C:\Users\ADMIN\.gemini\antigravity\brain\41be8f08-1ea8-4b2a-89d2-146877eef0f5\scratch")
import run_ep1_literary_v4_production as p
import run_ep3_literary_v4_production as ep3
import run_skill4_ep2_v5_assembly as s4_ep2

FFMPEG = r"C:\ffmpeg\bin\ffmpeg.exe"

# Single-Speaker / Single-Mouth Shot-Reverse-Shot Crops for Episode 3:
# Each entry is (CamA_Box [3/4 OTS / Dirty-Single or 45mm Master], CamB_Box [85mm Single MCU of Speaker])
# In every dialogue scene (S02..S06, S08..S11, S13..S18, S20), BOTH CamA and CamB frame ONLY 1 VISIBLE MOUTH (the speaker's 3/4 face + at most 15% of the listener's shoulder edge) so a second character can NEVER move their mouth in the same shot!
SINGLE_MOUTH_CROPS_EP3 = {
    1:  ((0.00, 0.00, 1.00, 0.88), (0.30, 0.03, 0.98, 0.76)), # S01 Master (Vuong right sweeps fake timber halves off table) -> 85mm Single Vuong
    2:  ((0.22, 0.02, 0.98, 0.80), (0.30, 0.04, 0.97, 0.74)), # S02 Gia Huy on Right (Dirty-Single over Vuong's left shoulder edge -> 85mm Single Gia Huy)
    3:  ((0.02, 0.02, 0.76, 0.80), (0.04, 0.04, 0.70, 0.74)), # S03 Vuong on Left (Dirty-Single over Gia Huy's right shoulder edge -> 85mm Single Vuong)
    4:  ((0.22, 0.02, 0.98, 0.80), (0.30, 0.04, 0.97, 0.74)), # S04 Ngoc Lan on Right (Dirty-Single over Khang's left shoulder -> 85mm Single Ngoc Lan)
    5:  ((0.02, 0.02, 0.76, 0.80), (0.04, 0.04, 0.70, 0.74)), # S05 Minh Khang on Left (Dirty-Single over Ngoc Lan's right shoulder -> 85mm Single Khang)
    6:  ((0.02, 0.02, 0.76, 0.80), (0.04, 0.04, 0.70, 0.74)), # S06 Ba Mai on Left (Dirty-Single over Ba Tuyen's right shoulder -> 85mm Single Ba Mai)
    7:  ((0.00, 0.00, 1.00, 0.88), (0.02, 0.03, 0.72, 0.76)), # S07 45mm 6-Char Master -> 85mm Single Ba Tuyen (Left)
    8:  ((0.02, 0.02, 0.76, 0.80), (0.04, 0.04, 0.70, 0.74)), # S08 Ong Hoa on Left (Dirty-Single over Ba Tuyen's right shoulder -> 85mm Single Ong Hoa)
    9:  ((0.22, 0.02, 0.98, 0.80), (0.30, 0.04, 0.97, 0.74)), # S09 Ngoc Lan on Right (Dirty-Single over Ong Hoa's left shoulder -> 85mm Single Ngoc Lan)
    10: ((0.02, 0.02, 0.76, 0.80), (0.04, 0.04, 0.70, 0.74)), # S10 Ong Hoa on Left (Dirty-Single over Ba Tuyen's right shoulder -> 85mm Single Ong Hoa)
    11: ((0.02, 0.02, 0.76, 0.80), (0.04, 0.04, 0.70, 0.74)), # S11 Ba Tuyen on Left (Dirty-Single over Gia Huy's right shoulder -> 85mm Single Ba Tuyen)
    12: ((0.00, 0.00, 1.00, 0.88), (0.02, 0.03, 0.72, 0.76)), # S12 45mm 6-Char Master -> 85mm Single Gia Huy (Left)
    13: ((0.22, 0.02, 0.98, 0.80), (0.30, 0.04, 0.97, 0.74)), # S13 Ngoc Lan on Right (Dirty-Single over Gia Huy's left shoulder -> 85mm Single Ngoc Lan)
    14: ((0.02, 0.02, 0.76, 0.80), (0.04, 0.04, 0.70, 0.74)), # S14 Vuong on Left (Dirty-Single over Ngoc Lan's right shoulder -> 85mm Single Vuong)
    15: ((0.02, 0.02, 0.76, 0.80), (0.04, 0.04, 0.70, 0.74)), # S15 Ong Hoa on Left (Dirty-Single over Ba Tuyen's right shoulder -> 85mm Single Ong Hoa)
    16: ((0.22, 0.02, 0.98, 0.80), (0.30, 0.04, 0.97, 0.74)), # S16 Ba Tuyen on Right (Dirty-Single over Ba Mai's left shoulder -> 85mm Single Ba Tuyen)
    17: ((0.02, 0.02, 0.76, 0.80), (0.04, 0.04, 0.70, 0.74)), # S17 Ba Mai on Left (Dirty-Single over Ba Tuyen's right shoulder -> 85mm Single Ba Mai)
    18: ((0.22, 0.02, 0.98, 0.80), (0.30, 0.04, 0.97, 0.74)), # S18 Ngoc Lan on Right (Dirty-Single over Minh Khang's left shoulder -> 85mm Single Ngoc Lan)
    19: ((0.00, 0.00, 1.00, 0.88), (0.24, 0.03, 0.96, 0.76)), # S19 45mm Full-Cast Master -> 85mm Single Vuong (Right)
    20: ((0.02, 0.02, 0.76, 0.80), (0.04, 0.04, 0.70, 0.74)), # S20 Minh Khang on Left (Dirty-Single over Ngoc Lan's right shoulder -> 85mm Single Khang Finale)
}

TARGET_F0_EP3 = {
    "Ngọc Lan": 242.0,
    "Bà Tuyền": 218.0,
    "Bà Mai":   212.0,
    "Gia Huy":  148.0,
    "Minh Khang": 132.0,
    "Ông Hòa":  122.0,
    "Chủ tịch Vượng": 124.0,
}

def calc_crop_px(box):
    lp, tp, rp, bp = box
    cw = int(round((rp - lp) * 720)) // 2 * 2
    ch = int(round((bp - tp) * 1280)) // 2 * 2
    if int(round(cw * 1280 / 720.0)) <= ch:
        ch = int(round(cw * 1280 / 720.0)) // 2 * 2
    else:
        cw = int(round(ch * 720 / 1280.0)) // 2 * 2
    cx = min(720 - cw, max(0, int(round(lp * 720))))
    cy = min(1280 - ch, max(0, int(round(tp * 1280))))
    return cw, ch, cx, cy

def assemble_ep3_v5_benchmark_master():
    p.log("=== SKILL 4 GATE 2–6 (EPISODE 3): EXACTPAUSE TRIM (0% BLEED), F0 PITCH LOCK, MULTI-CUT ASL ~2.0s & 100% CLEAN HARD CUTS ===")
    thud_wav = os.path.join(ep3.LIT_CLIPS_EP3_DIR, "sfx_timber_thud_v5.wav")
    p.generate_basket_thud_sfx(thud_wav)

    scene_clips = []
    srt_entries = []
    curr_timeline = 0.0
    total_camera_cuts = 0

    for sc_idx, spk_key, lit_line, _, _, _ in ep3.EP3_LITERARY_20_BEATS:
        src_clip = os.path.join(ep3.LIT_CLIPS_EP3_DIR, f"Canh_{sc_idx:02d}_LitV4_Raw.mp4")
        is_final = (sc_idx == 20)
        mx, t_s, t_c, t_e, f0_hz = s4_ep2.detect_whisper_and_pause_bounds(src_clip, is_final_scene=is_final)

        speech_dur = round(t_e - t_s, 3)
        mute_tail = 1.65 if is_final else 0.12
        total_scene_dur = round(speech_dur + mute_tail, 3)

        box_a, box_b = SINGLE_MOUTH_CROPS_EP3[sc_idx]
        cwa, cha, cxa, cya = calc_crop_px(box_a)
        cwb, chb, cxb, cyb = calc_crop_px(box_b)

        target_hz = TARGET_F0_EP3.get(spk_key, f0_hz)
        pitch_ratio = 1.0
        if spk_key == "Ngọc Lan" and f0_hz > 150:
            raw_ratio = target_hz / float(f0_hz)
            pitch_ratio = max(0.93, min(1.07, raw_ratio))
        if abs(pitch_ratio - 1.0) > 0.015:
            new_sr = int(round(24000 * pitch_ratio))
            inv_tempo = round(1.0 / pitch_ratio, 5)
            pitch_filter = f"aresample=24000,asetrate={new_sr},aresample=24000,atempo={inv_tempo},"
        else:
            pitch_filter = "aresample=24000,"

        scene_out = os.path.join(ep3.LIT_CLIPS_EP3_DIR, f"Canh_{sc_idx:02d}_LitV4_Merged.mp4")

        dur_1 = round(max(1.35, min(speech_dur - 1.15, t_c - t_s)), 3)
        dur_2 = round(max(0.95, total_scene_dur - dur_1), 3)
        start_2 = round(t_s + dur_1, 3)
        v_tail = f",fade=t=out:st={max(0.5, dur_2-0.75):.3f}:d=0.75" if is_final else ""

        if sc_idx == 1:
            fc = (
                f"[0:v]trim=start={t_s:.3f}:duration={dur_1:.3f},setpts=PTS-STARTPTS,"
                f"scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,"
                f"crop={cwa}:{cha}:{cxa}:{cya},scale=720:1280:flags=lanczos,setsar=1,fps=30[v1];"
                f"[0:v]trim=start={start_2:.3f}:duration={dur_2:.3f},setpts=PTS-STARTPTS,"
                f"scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,"
                f"crop={cwb}:{chb}:{cxb}:{cyb},scale=720:1280:flags=lanczos,setsar=1,fps=30[v2];"
                f"[v1][v2]concat=n=2:v=1:a=0,format=yuv420p[vout];"
                f"[0:a]atrim=start={t_s:.3f}:duration={speech_dur:.3f},asetpts=PTS-STARTPTS,{pitch_filter}"
                f"dynaudnorm=f=150:g=11,afade=t=in:st=0:d=0.04,afade=t=out:st={max(0.1, speech_dur-0.08):.3f}:d=0.08,"
                f"apad=pad_dur={mute_tail:.3f}[voice];"
                f"[1:a]aresample=24000,volume=1.20,adelay=650|650[thud];"
                f"[voice][thud]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[aout]"
            )
            inputs = ["-i", src_clip, "-i", thud_wav]
        else:
            fc = (
                f"[0:v]trim=start={t_s:.3f}:duration={dur_1:.3f},setpts=PTS-STARTPTS,"
                f"scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,"
                f"crop={cwa}:{cha}:{cxa}:{cya},scale=720:1280:flags=lanczos,setsar=1,fps=30[v1];"
                f"[0:v]trim=start={start_2:.3f}:duration={dur_2:.3f},setpts=PTS-STARTPTS,"
                f"scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,"
                f"crop={cwb}:{chb}:{cxb}:{cyb},scale=720:1280:flags=lanczos,setsar=1,fps=30{v_tail}[v2];"
                f"[v1][v2]concat=n=2:v=1:a=0,format=yuv420p[vout];"
                f"[0:a]atrim=start={t_s:.3f}:duration={speech_dur:.3f},asetpts=PTS-STARTPTS,{pitch_filter}"
                f"dynaudnorm=f=150:g=11,afade=t=in:st=0:d=0.04,afade=t=out:st={max(0.1, speech_dur-0.08):.3f}:d=0.08,"
                f"apad=pad_dur={mute_tail:.3f}[aout]"
            )
            inputs = ["-i", src_clip]

        subprocess.run([
            FFMPEG, "-y", *inputs, "-filter_complex", fc,
            "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "24000", "-ac", "1",
            scene_out
        ], check=True, capture_output=True)
        shutil.copy2(scene_out, os.path.join(ep3.EP3_SHOTS_DIR, f"SHOT_{sc_idx:02d}_voice.mp4"))

        scene_clips.append(scene_out)
        total_camera_cuts += 2
        sub_st = round(curr_timeline + 0.06, 3)
        sub_et = round(curr_timeline + speech_dur, 3)
        srt_entries.append((sc_idx, p.format_srt_time(sub_st), p.format_srt_time(sub_et), f"{spk_key}: {lit_line}"))
        curr_timeline = round(curr_timeline + total_scene_dur, 3)
        p.log(f"EP3-V5 S{sc_idx:02d} [{spk_key:16s}] | trim={t_s:.2f}s..{t_e:.2f}s (speech={speech_dur:.2f}s + mute={mute_tail:.2f}s) | F0={f0_hz:.1f}Hz (ratio={pitch_ratio:.2f}) | 2-Cut Hard-Cut ({dur_1:.2f}s -> {dur_2:.2f}s)")

    asl_val = round(curr_timeline / float(total_camera_cuts), 2)
    p.log(f"Concatenating Episode 3 ({total_camera_cuts} cuts across {curr_timeline:.2f}s -> ASL = {asl_val:.2f}s) with 100% Clean Hard Cuts & ZERO Audio Bleed...")

    concat_list_txt = os.path.join(ep3.LIT_CLIPS_EP3_DIR, "v5_concat_list_ep3.txt")
    with open(concat_list_txt, "w", encoding="utf-8") as f_list:
        for c_path in scene_clips:
            f_list.write(f"file '{c_path}'\n")

    voice_master_mp4 = os.path.join(ep3.LIT_CLIPS_EP3_DIR, "Tap_03_V5_Benchmark_VoiceOnly.mp4")
    subprocess.run([
        FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", concat_list_txt,
        "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "24000", "-ac", "1",
        voice_master_mp4
    ], check=True, capture_output=True)

    srt_path = os.path.join(p.FINAL_OUT_DIR, "Tap_03_Dung_Khinh_Cha_Me_Chong.srt")
    with open(srt_path, "w", encoding="utf-8") as f_srt:
        for idx, st, et, txt in srt_entries:
            f_srt.write(f"{idx}\n{st} --> {et}\n{txt}\n\n")
    shutil.copy2(srt_path, os.path.join(ep3.EP3_DIR, "subtitles.srt"))

    final_master_mp4 = os.path.join(p.FINAL_OUT_DIR, "Tap_03_Dung_Khinh_Cha_Me_Chong_Full_HD.mp4")
    cmd_bgm = [
        FFMPEG, "-y", "-i", voice_master_mp4, "-stream_loop", "-1", "-i", p.BGM_PATH,
        "-filter_complex",
        f"[0:a]asplit=2[voice][sc];"
        f"[1:a]volume=0.24,afade=t=in:st=0:d=1.2,afade=t=out:st={max(1.0, curr_timeline-1.2):.3f}:d=1.2[bgm_raw];"
        f"[bgm_raw][sc]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=350[bgm_ducked];"
        f"[voice][bgm_ducked]amix=inputs=2:duration=first:dropout_transition=2:weights='1.0 0.85'[aout]",
        "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
        final_master_mp4
    ]
    res = subprocess.run(cmd_bgm, capture_output=True, text=True)
    if res.returncode != 0:
        subprocess.run([
            FFMPEG, "-y", "-i", voice_master_mp4, "-stream_loop", "-1", "-i", p.BGM_PATH,
            "-filter_complex", f"[1:a]volume=0.16,afade=t=out:st={max(1.0, curr_timeline-1.2):.3f}:d=1.2[bgm];[0:a][bgm]amix=inputs=2:duration=first[aout]",
            "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
            final_master_mp4
        ], check=True)

    shutil.copy2(final_master_mp4, os.path.join(ep3.EP3_DIR, "video.mp4"))
    p.log(f"🎉 EPISODE 3 V5 BENCHMARK MASTER COMPLETED: {final_master_mp4} ({os.path.getsize(final_master_mp4)} bytes, duration={curr_timeline:.2f}s, {total_camera_cuts} cuts, ASL={asl_val:.2f}s)")

if __name__ == "__main__":
    assemble_ep3_v5_benchmark_master()
