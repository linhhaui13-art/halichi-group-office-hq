import os
import sys
import json
import math
import re
import subprocess
from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")

FFMPEG = r"C:\ffmpeg\bin\ffmpeg.exe"
FFPROBE = r"C:\ffmpeg\bin\ffprobe.exe"
VIDEO_PATH = r"C:\Users\ADMIN\Downloads\Chủ Tịch giả nghèo đi làm mướn tìm chồng, chỉ thằng nhà quê không chê bai nguyện sống nghèo cùng cô! [DNJd4DkhttQ].mp4"
OUT_DIR = r"C:\Users\ADMIN\.gemini\antigravity\brain\41be8f08-1ea8-4b2a-89d2-146877eef0f5\scratch\benchmark_analysis"
ARTIFACT_DIR = r"C:\Users\ADMIN\.gemini\antigravity\brain\41be8f08-1ea8-4b2a-89d2-146877eef0f5"
os.makedirs(OUT_DIR, exist_ok=True)

def main():
    # 1. Detect scene cuts in the first 180s using select='gt(scene,0.22)',showinfo
    print("=== 1. SCENE CUT DETECTION (FIRST 180 SECONDS) ===")
    sc_cmd = [
        FFMPEG, "-hide_banner", "-i", VIDEO_PATH, "-t", "180",
        "-vf", "select='gt(scene,0.22)',showinfo", "-an", "-f", "null", "-"
    ]
    sc_res = subprocess.run(sc_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    cuts = [0.0]
    for line in sc_res.stderr.splitlines():
        if "pts_time:" in line:
            m = re.search(r"pts_time:([0-9.]+)", line)
            if m:
                t_val = float(m.group(1))
                if t_val - cuts[-1] >= 0.40:
                    cuts.append(round(t_val, 2))

    shot_durs = [round(cuts[i+1] - cuts[i], 2) for i in range(len(cuts)-1)]
    print(f"Total shots in first 180s: {len(cuts)} shots ({len(shot_durs)} intervals)")
    print("First 45 cut timestamps (s):", cuts[:45])
    print("First 44 shot durations (s):", shot_durs[:44])
    if shot_durs:
        avg_dur = sum(shot_durs) / len(shot_durs)
        sorted_d = sorted(shot_durs)
        med_dur = sorted_d[len(sorted_d)//2]
        u2 = sum(1 for d in shot_durs if d < 2.0)
        b2_4 = sum(1 for d in shot_durs if 2.0 <= d <= 4.0)
        b4_6 = sum(1 for d in shot_durs if 4.0 < d <= 6.0)
        o6 = sum(1 for d in shot_durs if d > 6.0)
        print(f"ASL (Mean Shot Length): {avg_dur:.2f}s | Median Shot Length: {med_dur:.2f}s")
        print(f"Distribution: <2.0s: {u2} ({u2*100//len(shot_durs)}%) | 2.0-4.0s: {b2_4} ({b2_4*100//len(shot_durs)}%) | 4.0-6.0s: {b4_6} ({b4_6*100//len(shot_durs)}%) | >6.0s: {o6} ({o6*100//len(shot_durs)}%)")

    # 2. Extract 30 consecutive shots from the opening (Shot #1 .. Shot #30) into a 6x5 contact sheet
    pw, ph = 180, 320
    cols = 6
    n_shots = min(30, max(1, len(cuts) - 1))
    rows = math.ceil(n_shots / cols)
    sheet1 = Image.new("RGB", (cols * pw, rows * (ph + 26)), (18, 18, 24))
    draw1 = ImageDraw.Draw(sheet1)

    for idx in range(n_shots):
        t_start = cuts[idx]
        t_end   = cuts[idx + 1] if idx + 1 < len(cuts) else t_start + 2.5
        t_mid   = round((t_start + t_end) * 0.5, 2)
        d_shot  = round(t_end - t_start, 2)
        jpg_p = os.path.join(OUT_DIR, f"shot_{idx+1:02d}.jpg")
        subprocess.run([FFMPEG, "-y", "-ss", str(t_mid), "-i", VIDEO_PATH, "-frames:v", "1", "-vf", "scale=360:640", "-q:v", "3", jpg_p], capture_output=True)
        if os.path.exists(jpg_p):
            r, c = divmod(idx, cols)
            im = Image.open(jpg_p).convert("RGB").resize((pw - 4, ph), Image.Resampling.LANCZOS)
            sheet1.paste(im, (c * pw + 2, r * (ph + 26) + 24))
            draw1.text((c * pw + 6, r * (ph + 26) + 4), f"#{idx+1:02d} @{t_start:.1f}s ({d_shot:.1f}s)", fill=(100, 255, 160) if d_shot <= 3.5 else (255, 220, 100))

    sheet1_path = os.path.join(ARTIFACT_DIR, "benchmark_opening_30_shots.jpg")
    sheet1.save(sheet1_path, quality=80)
    print("Saved opening 30-shot sheet:", sheet1_path)

    # 3. Extract another 24 consecutive shots from a high-drama dialogue confrontation scene (e.g. around t=420s..520s)
    sc_cmd2 = [
        FFMPEG, "-hide_banner", "-ss", "420", "-i", VIDEO_PATH, "-t", "90",
        "-vf", "select='gt(scene,0.20)',showinfo", "-an", "-f", "null", "-"
    ]
    sc_res2 = subprocess.run(sc_cmd2, capture_output=True, text=True, encoding="utf-8", errors="replace")
    cuts2 = [420.0]
    for line in sc_res2.stderr.splitlines():
        if "pts_time:" in line:
            m = re.search(r"pts_time:([0-9.]+)", line)
            if m:
                t_val = round(420.0 + float(m.group(1)), 2)
                if t_val - cuts2[-1] >= 0.40:
                    cuts2.append(t_val)

    n_shots2 = min(24, max(1, len(cuts2) - 1))
    rows2 = math.ceil(n_shots2 / cols)
    sheet2 = Image.new("RGB", (cols * pw, rows2 * (ph + 26)), (18, 18, 24))
    draw2 = ImageDraw.Draw(sheet2)
    for idx in range(n_shots2):
        t_start = cuts2[idx]
        t_end   = cuts2[idx + 1] if idx + 1 < len(cuts2) else t_start + 2.5
        t_mid   = round((t_start + t_end) * 0.5, 2)
        d_shot  = round(t_end - t_start, 2)
        jpg_p = os.path.join(OUT_DIR, f"dlg_{idx+1:02d}.jpg")
        subprocess.run([FFMPEG, "-y", "-ss", str(t_mid), "-i", VIDEO_PATH, "-frames:v", "1", "-vf", "scale=360:640", "-q:v", "3", jpg_p], capture_output=True)
        if os.path.exists(jpg_p):
            r, c = divmod(idx, cols)
            im = Image.open(jpg_p).convert("RGB").resize((pw - 4, ph), Image.Resampling.LANCZOS)
            sheet2.paste(im, (c * pw + 2, r * (ph + 26) + 24))
            draw2.text((c * pw + 6, r * (ph + 26) + 4), f"D#{idx+1:02d} @{t_start:.1f}s ({d_shot:.1f}s)", fill=(100, 230, 255))

    sheet2_path = os.path.join(ARTIFACT_DIR, "benchmark_dialogue_24_shots.jpg")
    sheet2.save(sheet2_path, quality=80)
    print("Saved dialogue 24-shot sheet:", sheet2_path)

    # 4. Run faster-whisper on the first 120 seconds to analyze dialogue pacing, words per cut, and silence gaps!
    try:
        from faster_whisper import WhisperModel
        wav_120 = os.path.join(OUT_DIR, "first_120s.wav")
        subprocess.run([FFMPEG, "-y", "-i", VIDEO_PATH, "-t", "120", "-vn", "-ac", "1", "-ar", "16000", wav_120], capture_output=True)
        model = WhisperModel("base", device="cpu", compute_type="int8")
        segments, _ = model.transcribe(wav_120, language="vi", word_timestamps=True)
        print("\n=== 4. DIALOGUE PACING & PAUSE GAP ANALYSIS (FIRST 120s) ===")
        prev_end = 0.0
        gaps = []
        durs = []
        for seg in segments:
            gap = round(seg.start - prev_end, 2)
            seg_dur = round(seg.end - seg.start, 2)
            words = len(seg.text.strip().split())
            wps = round(words / max(0.3, seg_dur), 1)
            # count how many camera cuts happen INSIDE this single spoken segment
            cuts_inside = [c for c in cuts if seg.start < c < seg.end]
            print(f"[{seg.start:5.2f}s -> {seg.end:5.2f}s] (dur={seg_dur:4.2f}s | gap={gap:+5.2f}s | {words:2d}w @ {wps:3.1f}w/s | cuts_in_line={len(cuts_inside)}): {seg.text.strip()}")
            if prev_end > 0 and gap >= 0:
                gaps.append(gap)
            durs.append(seg_dur)
            prev_end = seg.end
        if gaps:
            print(f"\nMean inter-sentence pause gap: {sum(gaps)/len(gaps):.2f}s | Median gap: {sorted(gaps)[len(gaps)//2]:.2f}s | Mean utterance duration: {sum(durs)/len(durs):.2f}s")
    except Exception as e:
        print("Whisper analysis error:", e)

if __name__ == "__main__":
    main()
