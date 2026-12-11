# language: Python 3.11+, file: backend/core/voiceprint_gate.py, target: Windows 11 / FFmpeg + NumPy
# Hệ thống Phễu Kiểm Duyệt Tự Động 2 Tầng (2-Stage Adaptive QA Funnel) & Khóa Đồng Bộ Giọng Nói Xuyên Tập (Series Voiceprint Lock)
# Thực thi Vòng lặp 5 bước: Nguyên nhân -> Giải pháp -> Đúc kết ngưỡng số -> Triển khai tự động -> Đo kiểm tối ưu liên tục.

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any
import numpy as np

try:
    import cv2
except ImportError:
    cv2 = None  # type: ignore


VOICEPRINT_COS_MIN = 0.982
CENTROID_DIFF_MAX_HZ = 200.0
F2_DIFF_MAX_HZ = 150.0
VISUAL_BG_DRIFT_MAX = 26.0
WORD_COVERAGE_MIN = 0.85


def extract_mono_16k_pcm(ffmpeg_exe: str, media_path: str | Path, start_sec: float = 0.0, dur_sec: float = 12.0) -> np.ndarray | None:
    cmd = [
        ffmpeg_exe,
        "-v",
        "error",
        "-ss",
        f"{max(0.0, start_sec):.3f}",
        "-t",
        f"{max(0.8, dur_sec):.3f}",
        "-i",
        str(media_path),
        "-f",
        "s16le",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-",
    ]
    raw = subprocess.run(cmd, capture_output=True, check=False).stdout
    if not raw or len(raw) < 3200:
        return None
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def compute_voiceprint(ffmpeg_exe: str, media_path: str | Path, start_sec: float = 0.0, dur_sec: float = 12.0) -> dict[str, Any] | None:
    """Compute 24-band log-spectral CMS voiceprint vector, raw 24-band spectrum, F0, Centroid, and Formants F1/F2/F3."""
    pcm = extract_mono_16k_pcm(ffmpeg_exe, media_path, start_sec, dur_sec)
    if pcm is None:
        return None

    sr = 16000.0
    win, hop = 1024, 256
    freqs = np.fft.rfftfreq(win, 1.0 / sr)
    edges = np.geomspace(110.0, 6800.0, 25)

    cms_vecs: list[np.ndarray] = []
    raw_vecs: list[np.ndarray] = []
    f0s: list[float] = []
    centroids: list[float] = []
    f1s: list[float] = []
    f2s: list[float] = []
    f3s: list[float] = []

    min_lag = int(sr / 340.0)
    max_lag = int(sr / 75.0)

    for i in range(0, len(pcm) - win, hop):
        ch = pcm[i : i + win]
        if float(np.sqrt(np.mean(ch * ch))) < 0.040:
            continue
        ch0 = ch - float(np.mean(ch))
        corr = np.correlate(ch0, ch0, mode="full")[win - 1 :]
        sub = corr[min_lag:max_lag]
        if len(sub) == 0 or corr[0] <= 1e-7 or float(np.max(sub)) < 0.30 * float(corr[0]):
            continue
        lag = min_lag + int(np.argmax(sub))
        f0s.append(sr / lag)

        mag = np.abs(np.fft.rfft(ch * np.hanning(win))) + 1e-9
        centroids.append(float(np.sum(freqs * mag) / np.sum(mag)))

        env = np.convolve(mag, np.ones(11) / 11.0, mode="same")
        for lo, hi, bucket in ((280, 880, f1s), (880, 2300, f2s), (2300, 3600, f3s)):
            m = (freqs >= lo) & (freqs < hi)
            bucket.append(float(freqs[m][int(np.argmax(env[m]))]))

        be_vals: list[float] = []
        for b in range(24):
            m = (freqs >= edges[b]) & (freqs < edges[b + 1])
            if not np.any(m):
                idx_near = int(np.argmin(np.abs(freqs - 0.5 * (edges[b] + edges[b + 1]))))
                be_vals.append(float(np.log(mag[idx_near] + 1e-8)))
            else:
                be_vals.append(float(np.log(np.mean(mag[m]) + 1e-8)))
        be = np.array(be_vals, dtype=np.float64)
        raw_vecs.append(be)
        cms_vecs.append(be - float(np.mean(be)))

    if not cms_vecs:
        return None

    mean_cms = np.mean(cms_vecs, axis=0)
    mean_cms = mean_cms / (float(np.linalg.norm(mean_cms)) + 1e-9)
    mean_raw = np.mean(raw_vecs, axis=0)

    return {
        "cms_vec": [round(float(x), 6) for x in mean_cms],
        "raw_vec": [round(float(x), 6) for x in mean_raw],
        "f0_med": round(float(np.median(f0s)), 1),
        "f0_iqr": round(float(np.percentile(f0s, 75) - np.percentile(f0s, 25)), 1),
        "centroid_hz": round(float(np.mean(centroids)), 0),
        "f1": round(float(np.median(f1s)), 0),
        "f2": round(float(np.median(f2s)), 0),
        "f3": round(float(np.median(f3s)), 0),
    }


def build_series_voiceprint_registry(
    ffmpeg_exe: str,
    character_clips: dict[str, list[Path]],
    out_json: Path | None = None,
) -> dict[str, dict[str, Any]]:
    """Build or update the persistent Series Master Voiceprint Registry across approved anchor clips."""
    registry: dict[str, dict[str, Any]] = {}
    for char_key, paths in character_clips.items():
        profs = [p for p in (compute_voiceprint(ffmpeg_exe, mp) for mp in paths if mp.is_file()) if p is not None]
        if not profs:
            continue
        cms = np.mean([np.array(p["cms_vec"]) for p in profs], axis=0)
        cms = cms / (float(np.linalg.norm(cms)) + 1e-9)
        raw = np.mean([np.array(p["raw_vec"]) for p in profs], axis=0)
        registry[char_key] = {
            "anchor_count": len(profs),
            "cms_vec": [round(float(x), 6) for x in cms],
            "raw_vec": [round(float(x), 6) for x in raw],
            "f0_med": round(float(np.median([p["f0_med"] for p in profs])), 1),
            "centroid_hz": round(float(np.median([p["centroid_hz"] for p in profs])), 0),
            "f2": round(float(np.median([p["f2"] for p in profs])), 0),
            "f3": round(float(np.median([p["f3"] for p in profs])), 0),
        }
    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(registry, ensure_ascii=False, indent=2), encoding="utf-8")
    return registry


def evaluate_clip_against_master(
    ffmpeg_exe: str,
    clip_path: Path,
    master_entry: dict[str, Any],
    cos_min: float = VOICEPRINT_COS_MIN,
    centroid_diff_max: float = CENTROID_DIFF_MAX_HZ,
) -> dict[str, Any]:
    """Stage-2 Automated Gate: check if a rendered clip matches the character's Series Master Voiceprint."""
    prof = compute_voiceprint(ffmpeg_exe, clip_path)
    if prof is None:
        return {"passed": False, "reason": "NO_VOICED_AUDIO", "cos_sim": 0.0, "centroid_diff": 999.0, "profile": None}

    m_cms = np.array(master_entry["cms_vec"], dtype=np.float64)
    c_cms = np.array(prof["cms_vec"], dtype=np.float64)
    cos_sim = round(float(np.dot(m_cms, c_cms)), 4)
    centroid_diff = round(abs(float(prof["centroid_hz"]) - float(master_entry["centroid_hz"])), 1)
    f2_diff = round(abs(float(prof["f2"]) - float(master_entry["f2"])), 1)

    reasons: list[str] = []
    if cos_sim < cos_min:
        reasons.append(f"cos_sim={cos_sim}<{cos_min}")
    if centroid_diff > centroid_diff_max:
        reasons.append(f"centroid_diff={centroid_diff}Hz>{centroid_diff_max}Hz")
    if f2_diff > F2_DIFF_MAX_HZ:
        reasons.append(f"f2_diff={f2_diff}Hz>{F2_DIFF_MAX_HZ}Hz")

    # Composite ranking score for selecting winner among 3 Candidate Takes
    rank_score = round(
        cos_sim * 100.0 - (centroid_diff / 30.0) - (f2_diff / 35.0) - abs(prof["f3"] - master_entry["f3"]) / 40.0,
        2,
    )
    return {
        "passed": len(reasons) == 0,
        "reason": "PASS" if not reasons else "; ".join(reasons),
        "cos_sim": cos_sim,
        "centroid_diff": centroid_diff,
        "rank_score": rank_score,
        "profile": prof,
    }


def build_8band_formant_eq_filter(clip_prof: dict[str, Any] | None, master_entry: dict[str, Any] | None) -> str:
    """Layer-3 Zero-Phase 8-Band Parametric Spectral Formant EQ Matcher (+/- 4.2 dB max, ZERO asetrate warp)."""
    if not clip_prof or not master_entry:
        return ""
    src_vec = np.array(clip_prof["raw_vec"], dtype=np.float64)
    tgt_vec = np.array(master_entry["raw_vec"], dtype=np.float64)
    edges = np.geomspace(110.0, 6500.0, 25)
    centers = [int(np.sqrt(edges[i] * edges[i + 1])) for i in range(24)]

    diff_db = (tgt_vec - src_vec) * (20.0 / np.log(10.0))
    diff_db = diff_db - float(np.mean(diff_db))
    smooth_db = np.convolve(diff_db, [0.25, 0.50, 0.25], mode="same")
    smooth_db = np.clip(smooth_db, -4.2, 4.2)

    eq_parts: list[str] = []
    for idx in (2, 5, 8, 11, 14, 17, 20, 22):
        fc = centers[idx]
        gain = round(float(smooth_db[idx]), 2)
        if abs(gain) >= 0.35:
            eq_parts.append(f"equalizer=f={fc}:t=q:w=1.2:g={gain}")
    return ",".join(eq_parts)


def measure_visual_drift_from_keyframe(keyframe_png: Path, video_mp4: Path) -> float:
    """Detect background crowd hallucination or lighting/face collapse between 0.0s keyframe and mid-clip frame."""
    if cv2 is None or not keyframe_png.is_file() or not video_mp4.is_file():
        return 0.0
    kf_buf = np.fromfile(str(keyframe_png), dtype=np.uint8)
    kf = cv2.imdecode(kf_buf, cv2.IMREAD_COLOR)
    if kf is None:
        return 0.0
    import shutil, tempfile

    tmp_v = Path(tempfile.gettempdir()) / f"vdrift_{video_mp4.name}"
    shutil.copy2(video_mp4, tmp_v)
    cap = cv2.VideoCapture(str(tmp_v))
    tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 60
    cap.set(cv2.CAP_PROP_POS_FRAMES, tot // 2)
    ok, mid = cap.read()
    cap.release()
    if not ok or mid is None:
        return 0.0
    kf_s = cv2.resize(kf, (180, 320))
    mid_s = cv2.resize(mid, (180, 320))
    # Compare upper background corners (y=0..35%, left 25% + right 25%) in LAB color space
    kf_lab = cv2.cvtColor(kf_s, cv2.COLOR_BGR2LAB).astype(np.float32)
    mid_lab = cv2.cvtColor(mid_s, cv2.COLOR_BGR2LAB).astype(np.float32)
    dl = float(np.mean(np.abs(kf_lab[:110, :45] - mid_lab[:110, :45])))
    dr = float(np.mean(np.abs(kf_lab[:110, 135:] - mid_lab[:110, 135:])))
    return round(max(dl, dr), 2)
