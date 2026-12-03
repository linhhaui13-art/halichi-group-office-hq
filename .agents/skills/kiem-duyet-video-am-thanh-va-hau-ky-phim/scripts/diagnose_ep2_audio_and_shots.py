import os, sys, struct, math, sqlite3, subprocess
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"C:\Users\ADMIN\.gemini\antigravity\brain\41be8f08-1ea8-4b2a-89d2-146877eef0f5\scratch")
import run_ep1_literary_v4_production as p
import run_ep2_literary_v4_production as ep2
import fix_master_ensemble_and_ending_ep1 as f

FFMPEG = r"C:\ffmpeg\bin\ffmpeg.exe"

def estimate_f0_hz(samples, sr=16000):
    # Simple autocorrelation pitch estimator on voiced windows
    win = int(sr * 0.04)  # 40ms
    f0s = []
    min_lag = int(sr / 340.0)
    max_lag = int(sr / 85.0)
    for i in range(0, len(samples) - win, win):
        chunk = samples[i:i + win]
        rms = math.sqrt(sum(x * x for x in chunk) / float(win))
        if rms < 2200:
            continue
        # Zero-crossing / peak autocorrelation
        best_lag = 0
        best_corr = -1e18
        # downsample by 2 for speed
        c2 = chunk[::2]
        for lag in range(min_lag // 2, max_lag // 2):
            corr = sum(c2[j] * c2[j + lag] for j in range(len(c2) - lag))
            if corr > best_corr:
                best_corr = corr
                best_lag = lag * 2
        if best_lag > 0:
            f0s.append(sr / float(best_lag))
    if not f0s:
        return 0.0
    f0s.sort()
    return round(f0s[len(f0s) // 2], 1)

for sc_idx, spk_key, lit_line, edit_mode, _, _ in ep2.EP2_LITERARY_20_BEATS:
    mp4 = os.path.join(ep2.LIT_CLIPS_EP2_DIR, f"Canh_{sc_idx:02d}_LitV4_Raw.mp4")
    cmd = [FFMPEG, "-v", "error", "-i", mp4, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    samples = struct.unpack(f"<{len(raw)//2}h", raw) if raw else []
    win = 800  # 50ms
    rms = [math.sqrt(sum(x * x for x in samples[i:i + win]) / float(win)) for i in range(0, len(samples) - win, win)]
    mx, ts, tc, te = f.find_clean_speech_bounds(mp4, is_final_scene=(sc_idx == 20))
    # Also check where the FIRST real speech burst (>2500 rms) starts and if there is a gap > 0.40s (8 windows) followed by trailing speech
    active = [i for i, r in enumerate(rms) if r > max(1800, mx * 0.22)]
    real_onset = round(active[0] * 0.05, 2) if active else 0.0
    # Find first pause >= 0.45s (9 windows) after at least 3.2s of speech
    true_end = te
    if active:
        prev = active[0]
        for idx in active:
            if (idx - prev) >= 9 and (prev - active[0]) >= int(3.2 / 0.05):
                true_end = round((prev + 1) * 0.05, 2)
                break
            prev = idx
    f0 = estimate_f0_hz(samples[int(real_onset*16000):int(min(len(samples), true_end*16000))])
    print(f"S{sc_idx:02d} [{spk_key:16s}] | real_onset={real_onset:4.2f}s (used ts={ts:4.2f}s) | true_end={true_end:4.2f}s (used te={te:4.2f}s, bleed={max(0.0, te-true_end):4.2f}s) | F0={f0:5.1f}Hz")
