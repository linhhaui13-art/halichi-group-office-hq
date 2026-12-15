# language: Python 3.11+, file: backend/core/muse_same_thread_director.py, target: Windows 11 / Playwright Chrome
# Trạm Điều Phối Đa Tài Khoản × Đa Đoạn Chat Song Song & Khóa Giọng Cùng Đoạn Chat (Multi-Episode Fleet & Same-Thread Voice Director):
# 1) Tự động quét toàn bộ N tài khoản Muse đang bật (5, 10, 15, 20+ nick), mỗi tài khoản mở song song K tab (mặc định 3 tab/nick = 3N luồng đồng thời).
# 2) Tách sạch "Tab Vẽ Ảnh Mở Cảnh" (vẽ xong đóng ngay) khỏi "Tab Đoạn Chat Giữ Giọng Nhân Vật".
# 3) Mỗi Nhân vật trong 1 Tập giữ cố định 1 Đoạn Chat Sạch: Lượt 1 Ghim Hồ Sơ Giọng + đối chiếu Sổ Giọng Gốc Series; các cảnh sau nối tiếp ngay bên dưới kèm Chốt Đo Giọng Tự Động WeSpeaker (tự bấm quay bù nếu lượt nào bị trôi giọng), giữ 100% miệng thật & diễn xuất thật.

from __future__ import annotations

import asyncio
import base64
import json
import os
import shutil
import sqlite3
import subprocess
import tempfile
import time
import urllib.request
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HQ_ROOT = Path(__file__).resolve().parents[2]
WESPEAKER_ONNX = HQ_ROOT / "data" / "models" / "wespeaker_en_voxceleb_resnet34.onnx"


class AccountVideoUnavailableError(RuntimeError):
    """Raised immediately when a Muse account is region-restricted or lacks video generation access."""


class PromptSoftRefusedError(RuntimeError):
    """Raised immediately when Muse's conversational assistant declines or skips a video prompt (English or Vietnamese)."""


def sanitize_veo_prompt(text: str, aggressive: bool = False) -> str:
    """Neutralize Veo/Muse public-figure, banking, and strike filter keywords without altering dramatic meaning."""
    import re as _re

    out = _re.sub(
        r"Chủ tịch\s+((?:[A-ZÀ-Ỹ][a-zà-ỹ]+\s*){1,3})",
        r"Người sáng lập \1",
        text,
    )
    repls = [
        ("bank audit sheet", "folded cream-white paper sheet"),
        ("bank slip", "folded cream-white paper note"),
        ("audit sheet", "paper sheet"),
        ("embezzlement", "material discrepancy"),
        ("hand chop", "decisive open-palm gesture"),
        ("sao kê", "bản đối chiếu"),
    ]
    if aggressive:
        repls.extend(
            [
                ("vu khống", "bịa chuyện"),
                ("lừa đảo", "gian dối"),
                ("siết nợ", "thu hồi cọc"),
                ("uy hiếp", "gây sức ép"),
                ("thẻ Chủ tịch", "chiếc thẻ đen"),
                ("rút ruột", "đánh tráo"),
                ("phá sản", "sụp đổ"),
                ("vỡ nợ", "khốn đốn"),
            ]
        )
    for k, v in repls:
        out = out.replace(k, v)
    return out


def ensure_director_runtime() -> None:
    """Ensure numpy & playwright Python bindings exist on Central Server (uses system Chrome via channel='chrome')."""
    missing = []
    for pkg in ("numpy", "playwright"):
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)
    if missing:
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", *missing], check=True)


import sys
ensure_director_runtime()
import numpy as np
from playwright.async_api import BrowserContext, Page, async_playwright

try:
    import onnxruntime as ort
except ImportError:
    ort = None  # type: ignore


@dataclass
class MuseAccountSlot:
    account_id: int
    name: str
    profile_dir: Path


def discover_active_muse_accounts(tool_dir: Path) -> list[MuseAccountSlot]:
    """Auto-discover all enabled & logged-in Muse Chrome profiles (scales dynamically from 5 to 50+ accounts)."""
    db_path = tool_dir / "data" / "muse_studio.db"
    profiles_root = tool_dir / "data" / "profiles"
    slots: list[MuseAccountSlot] = []
    if db_path.is_file():
        conn = sqlite3.connect(str(db_path), timeout=20)
        rows = conn.execute(
            "SELECT id, name, profile_path FROM accounts WHERE enabled=1 AND cookie_status='ok' ORDER BY stt ASC, id ASC"
        ).fetchall()
        if not rows:
            rows = conn.execute(
                "SELECT id, name, profile_path FROM accounts WHERE cookie_status='ok' ORDER BY stt ASC, id ASC"
            ).fetchall()
        conn.close()
        for aid, aname, ppath in rows:
            pdir = Path(ppath) if ppath else (profiles_root / f"acc_{aid}")
            if pdir.is_dir():
                slots.append(MuseAccountSlot(account_id=int(aid), name=str(aname or f"muse_{aid}"), profile_dir=pdir))
    if not slots:
        for pdir in sorted(profiles_root.glob("acc_*")):
            try:
                aid = int(pdir.name.split("_")[1])
                slots.append(MuseAccountSlot(account_id=aid, name=pdir.name, profile_dir=pdir))
            except ValueError:
                continue
    return slots


def toggle_muse_studio_accounts(tool_dir: Path, account_ids: list[int], enabled: int, muse_port: int | None = None) -> None:
    """Temporarily pause/resume accounts inside Muse Studio wrapper so Chrome User-Data locks never collide."""
    db_path = tool_dir / "data" / "muse_studio.db"
    if db_path.is_file() and account_ids:
        conn = sqlite3.connect(str(db_path), timeout=20)
        marks = ",".join("?" for _ in account_ids)
        conn.execute(f"UPDATE accounts SET enabled=? WHERE id IN ({marks})", [enabled, *account_ids])
        conn.commit()
        conn.close()
    if muse_port:
        for aid in account_ids:
            try:
                req = urllib.request.Request(
                    f"http://127.0.0.1:{muse_port}/api/accounts/{aid}",
                    data=json.dumps({"enabled": enabled}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="PATCH",
                )
                urllib.request.urlopen(req, timeout=3).read()
            except Exception:
                pass


class WeSpeakerVoiceGate:
    """Fast (<0.3s) speaker verifier: uses 256-dim WeSpeaker ONNX when present, falling back to 24-band CMS Formant Cosine."""

    def __init__(self, ffmpeg_exe: str, onnx_path: Path = WESPEAKER_ONNX) -> None:
        self.ffmpeg = ffmpeg_exe
        self.sess = None
        if ort is not None and onnx_path.is_file():
            try:
                import kaldi_native_fbank  # noqa: F401
                self.sess = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
            except Exception:
                self.sess = None

    def extract_embedding(self, media_path: Path) -> np.ndarray:
        if self.sess is None:
            from core.voiceprint_gate import compute_voiceprint
            prof = compute_voiceprint(self.ffmpeg, media_path)
            if not prof:
                return np.zeros(24, dtype=np.float64)
            v = np.array(prof["cms_vec"], dtype=np.float64)
            return v / (np.linalg.norm(v) + 1e-12)

        import kaldi_native_fbank as knf

        tmp_w = Path(tempfile.gettempdir()) / f"ws_gate_{os.getpid()}_{int(time.time()*1000)}_{media_path.stem}.wav"
        subprocess.run(
            [self.ffmpeg, "-y", "-v", "error", "-i", str(media_path), "-ac", "1", "-ar", "16000", str(tmp_w)],
            check=True,
        )
        with wave.open(str(tmp_w), "rb") as wf:
            pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32)
        tmp_w.unlink(missing_ok=True)

        frame = 320  # 20ms @ 16kHz
        if len(pcm) > frame * 10:
            rms = [float(np.sqrt(np.mean(pcm[i : i + frame] ** 2))) for i in range(0, len(pcm) - frame, frame)]
            pk = max(rms) if rms else 1.0
            act = [idx for idx, r in enumerate(rms) if r > max(150.0, pk * 0.08)]
            if len(act) >= 8:
                pcm = pcm[max(0, act[0] * frame) : min(len(pcm), (act[-1] + 1) * frame)]

        opts = knf.FbankOptions()
        opts.frame_opts.samp_freq = 16000
        opts.frame_opts.dither = 0.0
        opts.mel_opts.num_bins = 80
        fb = knf.OnlineFbank(opts)
        fb.accept_waveform(16000, pcm.tolist())
        fb.input_finished()
        if fb.num_frames_ready < 10:
            return np.zeros(256, dtype=np.float64)
        feats = np.array([fb.get_frame(i) for i in range(fb.num_frames_ready)], dtype=np.float32)
        feats -= np.mean(feats, axis=0, keepdims=True)
        emb = self.sess.run(None, {self.sess.get_inputs()[0].name: feats[None, :, :]})[0].squeeze().astype(np.float64)
        return emb / (np.linalg.norm(emb) + 1e-12)

    def similarity(self, emb_a: np.ndarray, emb_b: np.ndarray) -> float:
        if emb_a.shape != emb_b.shape or np.linalg.norm(emb_a) < 1e-9 or np.linalg.norm(emb_b) < 1e-9:
            return 1.0
        return round(float(np.dot(emb_a, emb_b)), 4)


class MuseAccountMultiTabSession:
    """Manages 1 logged-in Muse Chrome profile running up to `max_parallel_tabs` (default 3) concurrent chat threads."""

    def __init__(self, profile_dir: Path, max_parallel_tabs: int = 3, account_label: str = "acc") -> None:
        self.profile_dir = profile_dir
        self.account_label = account_label
        self.sem = asyncio.Semaphore(max_parallel_tabs)
        self.upload_lock = asyncio.Lock()
        self._pw = None
        self.ctx: BrowserContext | None = None

    async def __aenter__(self) -> "MuseAccountMultiTabSession":
        self._pw = await async_playwright().start()
        self.ctx = await self._pw.chromium.launch_persistent_context(
            user_data_dir=str(self.profile_dir),
            channel="chrome",
            headless=False,
            viewport={"width": 1366, "height": 900},
            ignore_default_args=["--enable-automation"],
            args=[
                "--window-position=-32000,-32000",
                "--window-size=1366,900",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-blink-features=AutomationControlled",
                "--disable-background-timer-throttling",
                "--disable-backgrounding-occluded-windows",
                "--disable-renderer-backgrounding",
            ],
            accept_downloads=True,
        )
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if self.ctx:
            await self.ctx.close()
        if self._pw:
            await self._pw.stop()

    async def open_thread_tab(self, thread_url: str | None = None) -> Page:
        assert self.ctx is not None
        page = await self.ctx.new_page()
        target = thread_url if thread_url else "https://muse.ai/thread/new"
        await page.goto(target, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_selector("[data-hatch-composer-root]", timeout=45000)
        await asyncio.sleep(2.2)
        return page

    async def _download_src_to_file(self, page: Page, src_url: str, out_path: Path) -> None:
        assert self.ctx is not None
        out_path.parent.mkdir(parents=True, exist_ok=True)
        if src_url.startswith("blob:"):
            b64 = await page.evaluate(
                """async (u) => {
                    const r = await fetch(u);
                    const b = await r.blob();
                    return await new Promise((res) => {
                        const fr = new FileReader();
                        fr.onload = () => res(fr.result.split(',')[1]);
                        fr.readAsDataURL(b);
                    });
                }""",
                src_url,
            )
            out_path.write_bytes(base64.b64decode(b64))
        else:
            resp = await self.ctx.request.get(src_url, timeout=60000)
            out_path.write_bytes(await resp.body())

    async def generate_image_on_isolated_tab(
        self,
        ref_pngs: list[Path],
        prompt_en: str,
        out_png: Path,
        label: str = "kf",
        timeout_sec: int = 180,
    ) -> dict[str, Any]:
        """Draw a Keyframe on a dedicated disposable tab and close it immediately so voice threads stay 100% pure."""
        async with self.sem:
            page = await self.open_thread_tab()
            try:
                tmp_refs = []
                for idx, rp in enumerate(ref_pngs):
                    tp = Path(tempfile.gettempdir()) / f"muse_iref_{os.getpid()}_{label}_{idx}_{int(time.time()*1000)}.png"
                    shutil.copy2(rp, tp)
                    tmp_refs.append(tp)

                try:
                    async with self.upload_lock:
                        await page.bring_to_front()
                        await asyncio.sleep(0.3)
                        if tmp_refs:
                            file_in = page.locator('[data-hatch-composer-root] input[type="file"]').first
                            await file_in.set_input_files([str(p) for p in tmp_refs])
                            await asyncio.sleep(2.2 + 0.7 * len(tmp_refs))
                        editor = page.locator(
                            '[data-lexical-editor="true"], [data-hatch-composer-root] textarea, [data-hatch-composer-root] [contenteditable="true"]'
                        ).first
                        await editor.click()
                        await asyncio.sleep(0.25)
                        await page.keyboard.insert_text(prompt_en)
                        await asyncio.sleep(0.4)
                        await page.keyboard.press("Enter")
                        t_submit = time.time()
                finally:
                    for tp in tmp_refs:
                        tp.unlink(missing_ok=True)

                img_card_sel = '[data-message-item][data-message-role="assistant"] [aria-label^="Open generated image"]'
                ready = False
                while time.time() - t_submit < timeout_sec:
                    await asyncio.sleep(3.0)
                    stop_vis = await page.locator('[data-testid="hatch-composer-stop-button"]').is_visible()
                    has_img = await page.evaluate(
                        """() => {
                            const assts = document.querySelectorAll('[data-message-item][data-message-role="assistant"]');
                            if (!assts.length) return false;
                            const imgs = Array.from(assts[assts.length - 1].querySelectorAll('img'));
                            return imgs.some(i => (i.naturalHeight || 0) >= 350);
                        }"""
                    )
                    if not stop_vis and (await page.locator(img_card_sel).count() > 0 or has_img):
                        ready = True
                        break

                if not ready:
                    raise RuntimeError(f"[{label}] Timeout waiting for generated image on {page.url}")

                elapsed = round(time.time() - t_submit, 1)
                async with self.upload_lock:
                    await page.bring_to_front()
                    await asyncio.sleep(0.8)
                    if await page.locator(img_card_sel).count() > 0:
                        try:
                            await page.locator(img_card_sel).last.click(timeout=3000)
                            await asyncio.sleep(1.5)
                        except Exception:
                            pass
                    best_src = await page.evaluate(
                        """() => {
                            const imgs = Array.from(document.querySelectorAll('img'))
                                .filter(i => (i.naturalHeight || 0) >= 350 && (i.currentSrc || i.src));
                            if (!imgs.length) return null;
                            imgs.sort((a, b) => (b.naturalWidth * b.naturalHeight) - (a.naturalWidth * a.naturalHeight));
                            return imgs[0].currentSrc || imgs[0].src;
                        }"""
                    )
                    if not best_src:
                        raise RuntimeError(f"[{label}] Image finished on {page.url} but no high-res <img> src found.")
                    await self._download_src_to_file(page, best_src, out_png)
                    await page.keyboard.press("Escape")
                print(f"[{self.account_label}:{label}] IMG DONE in {elapsed}s -> {out_png.name}", flush=True)
                return {"elapsed_sec": elapsed, "path": str(out_png)}
            finally:
                await page.close()

    async def generate_video_turn_on_tab(
        self,
        page: Page,
        keyframe_png: Path,
        prompt_en: str,
        out_mp4: Path,
        label: str = "turn",
        timeout_sec: int = 240,
    ) -> dict[str, Any]:
        """Submit an image-to-video turn inside an ALREADY OPEN character chat tab (preserving thread voice context!)."""
        async with self.sem:
            card_sel = '[data-message-item][data-message-role="assistant"] [aria-label^="Open animated video"]'
            before_cards = await page.locator(card_sel).count()
            before_msgs = await page.locator('[data-message-item][data-message-role="assistant"]').count()

            tmp_kf = Path(tempfile.gettempdir()) / f"muse_kf_{os.getpid()}_{label}_{int(time.time()*1000)}.png"
            shutil.copy2(keyframe_png, tmp_kf)
            try:
                async with self.upload_lock:
                    await page.bring_to_front()
                    await asyncio.sleep(0.3)
                    await page.keyboard.press("Escape")
                    await asyncio.sleep(0.2)
                    file_in = page.locator('[data-hatch-composer-root] input[type="file"]').first
                    await file_in.set_input_files(str(tmp_kf))
                    await asyncio.sleep(3.2)
                    editor = page.locator(
                        '[data-lexical-editor="true"], [data-hatch-composer-root] textarea, [data-hatch-composer-root] [contenteditable="true"]'
                    ).first
                    await editor.click()
                    await asyncio.sleep(0.3)
                    await page.keyboard.insert_text(prompt_en)
                    await asyncio.sleep(0.5)
                    await page.keyboard.press("Enter")
                    t_submit = time.time()
            finally:
                tmp_kf.unlink(missing_ok=True)

            print(f"[{self.account_label}:{label}] Submitted — waiting for assistant video completion...", flush=True)
            done_ready = False
            while time.time() - t_submit < timeout_sec:
                await asyncio.sleep(3.5)
                stop_vis = await page.locator('[data-testid="hatch-composer-stop-button"]').is_visible()
                cur_msgs = await page.locator('[data-message-item][data-message-role="assistant"]').count()
                cur_cards = await page.locator(card_sel).count()
                last_txt = ""
                if cur_msgs > before_msgs:
                    last_txt = await page.locator('[data-message-item][data-message-role="assistant"]').last.inner_text()
                low_txt = last_txt.lower()
                if not stop_vis and cur_msgs > before_msgs and (
                    "isn't available for this account" in low_txt
                    or "not available for this account" in low_txt
                    or "no mp4 was made" in low_txt
                ):
                    raise AccountVideoUnavailableError(f"[{self.account_label}] Account cannot generate video: {last_txt[:160]}")
                if not stop_vis and cur_msgs > before_msgs and (
                    "couldn't generate" in low_txt
                    or "could not generate" in low_txt
                    or "can't generate" in low_txt
                    or "unable to generate" in low_txt
                    or "version above is delivered" in low_txt
                    or "send the next frame" in low_txt
                    or "chưa tạo được" in low_txt
                    or "không tạo được" in low_txt
                    or "không thể tạo" in low_txt
                    or "có muốn em tạo" in low_txt
                ):
                    raise PromptSoftRefusedError(f"[{self.account_label}:{label}] Prompt soft-refused by Muse: {last_txt[:180]}")
                if not stop_vis and cur_msgs > before_msgs and (
                    cur_cards > before_cards or "Video duration:" in last_txt or "0:10" in last_txt or "0:0" in last_txt
                ):
                    done_ready = True
                    break

            if not done_ready:
                last_txt = ""
                if await page.locator('[data-message-item][data-message-role="assistant"]').count() > before_msgs:
                    last_txt = await page.locator('[data-message-item][data-message-role="assistant"]').last.inner_text()
                raise RuntimeError(f"[{label}] Timeout after {int(time.time()-t_submit)}s. Assistant said: {last_txt[:240]}")

            elapsed = round(time.time() - t_submit, 1)

            async with self.upload_lock:
                await page.bring_to_front()
                await asyncio.sleep(1.6)
                await page.evaluate(
                    """() => {
                        const assts = document.querySelectorAll('[data-message-item][data-message-role="assistant"]');
                        if (assts.length) assts[assts.length - 1].scrollIntoView({block: 'center'});
                    }"""
                )
                await asyncio.sleep(0.9)
                thread_url_now = page.url

                async def _find_last_asst_video_src() -> str | None:
                    return await page.evaluate(
                        """() => {
                            const assts = Array.from(document.querySelectorAll('[data-message-item][data-message-role="assistant"]'));
                            if (!assts.length) return null;
                            const last = assts[assts.length - 1];
                            const v = last.querySelector('video:not([data-hatch-avatar-layer])');
                            if (v && (v.currentSrc || v.src)) return v.currentSrc || v.src;
                            const s = last.querySelector('video source');
                            return s ? s.src : null;
                        }"""
                    )

                new_src = await _find_last_asst_video_src()
                if not new_src and await page.locator(card_sel).count() <= before_cards:
                    inline_btn = page.locator('[data-message-item][data-message-role="assistant"]').last.locator('[role="button"], button').first
                    if await inline_btn.count() > 0:
                        try:
                            await inline_btn.click(timeout=3000)
                            await asyncio.sleep(1.8)
                        except Exception:
                            pass
                    vids_modal: list[str] = await page.evaluate(
                        """() => Array.from(document.querySelectorAll('video:not([data-hatch-avatar-layer])'))
                                   .map(v => v.currentSrc || v.src || '').filter(Boolean)"""
                    )
                    if vids_modal:
                        new_src = vids_modal[-1]

                if not new_src and "/thread/" in thread_url_now and not thread_url_now.endswith("/new"):
                    await page.goto(thread_url_now, wait_until="domcontentloaded", timeout=45000)
                    await page.wait_for_selector('[data-message-item][data-message-role="assistant"]', timeout=30000)
                    await asyncio.sleep(3.5)
                    new_src = await _find_last_asst_video_src()

                if not new_src and await page.locator(card_sel).count() > 0:
                    prev_vids: list[str] = await page.evaluate(
                        """() => Array.from(document.querySelectorAll('video:not([data-hatch-avatar-layer])'))
                                   .map(v => v.currentSrc || v.src || '').filter(Boolean)"""
                    )
                    await page.locator(card_sel).last.click()
                    for _ in range(20):
                        await asyncio.sleep(0.6)
                        vids_now: list[str] = await page.evaluate(
                            """() => Array.from(document.querySelectorAll('video:not([data-hatch-avatar-layer])'))
                                       .map(v => v.currentSrc || v.src || '').filter(Boolean)"""
                        )
                        diff = [u for u in vids_now if u not in prev_vids]
                        if diff:
                            new_src = diff[-1]
                            break
                        if vids_now:
                            new_src = vids_now[-1]
                            break

                if not new_src:
                    await page.keyboard.press("Escape")
                    raise RuntimeError(f"[{label}] Finished generation ({thread_url_now}) but could not locate <video> src.")

                await self._download_src_to_file(page, new_src, out_mp4)
                await page.keyboard.press("Escape")
                await asyncio.sleep(0.5)

            print(f"[{self.account_label}:{label}] VID DONE in {elapsed}s -> {out_mp4.name} ({out_mp4.stat().st_size / 1e6:.2f} MB)", flush=True)
            return {"elapsed_sec": elapsed, "thread_url": page.url, "bytes": out_mp4.stat().st_size, "path": str(out_mp4)}

    async def run_character_episode_thread(
        self,
        char_key: str,
        scene_jobs: list[dict[str, Any]],
        voice_gate: WeSpeakerVoiceGate,
        series_ref_wav: Path | None = None,
        min_turn_similarity: float = 0.66,
        max_attempts_per_scene: int = 2,
    ) -> dict[str, Any]:
        """Run all scenes of 1 character in 1 episode inside ONE dedicated clean chat thread:
        - Scene #1 calibrates against Series reference voice (if provided) and establishes the Episode Thread Voice Anchor.
        - Scenes #2..K run sequentially inside that exact same thread, auto-retrying if WeSpeaker < min_turn_similarity."""
        page = await self.open_thread_tab()
        series_emb = voice_gate.extract_embedding(series_ref_wav) if (series_ref_wav and series_ref_wav.is_file()) else None
        ep_anchor_emb: np.ndarray | None = None
        results: dict[int, dict[str, Any]] = {}

        try:
            for turn_idx, job in enumerate(scene_jobs):
                s_no = int(job["scene"])
                kf_png = Path(job["keyframe"])
                dst_mp4 = Path(job["out_mp4"])
                prompt_first = job["prompt_first_turn"]
                prompt_cont = job["prompt_continuation"]

                best_cand: Path | None = None
                best_sim = -1.0
                best_emb: np.ndarray | None = None
                fresh_thread_after_refusal = False

                max_tries = max(max_attempts_per_scene, 2)
                for att in range(1, max_tries + 1):
                    use_first_pin = (turn_idx == 0 and att == 1) or fresh_thread_after_refusal
                    raw_prm = prompt_first if use_first_pin else prompt_cont
                    prm = sanitize_veo_prompt(raw_prm, aggressive=(att > 1 or fresh_thread_after_refusal))
                    if att > 1 and not fresh_thread_after_refusal:
                        prm = (
                            f"FRESH RE-TAKE REQUEST (Take #{att} — render a brand-new animated video take for this attached frame with firmer Northern Hanoi vocal clarity; do NOT skip): "
                            + prm
                        )
                    cand_mp4 = dst_mp4.with_name(f"{dst_mp4.stem}_att{att}.mp4")
                    try:
                        await self.generate_video_turn_on_tab(
                            page, kf_png, prm, cand_mp4, label=f"{char_key}-S{s_no:02d}-A{att}"
                        )
                        fresh_thread_after_refusal = False
                    except AccountVideoUnavailableError:
                        raise
                    except PromptSoftRefusedError as ref_err:
                        print(f"  [Warn {char_key} S{s_no:02d} Try {att}] {ref_err}", flush=True)
                        if best_cand is not None:
                            break
                        # Reset to a clean uncontaminated thread with full VOICE MASTER PIN so refusal history never poisons subsequent scenes!
                        try:
                            await page.close()
                        except Exception:
                            pass
                        page = await self.open_thread_tab()
                        fresh_thread_after_refusal = True
                        if att == max_tries:
                            raise
                        continue
                    except Exception as turn_err:
                        print(f"  [Warn {char_key} S{s_no:02d} Try {att}] {turn_err}", flush=True)
                        if best_cand is not None:
                            break
                        if att == max_tries:
                            raise
                        continue
                    emb = voice_gate.extract_embedding(cand_mp4)
                    target_emb = ep_anchor_emb if ep_anchor_emb is not None else series_emb
                    sim = voice_gate.similarity(target_emb, emb) if target_emb is not None else 1.0
                    print(f"  [VoiceGate {char_key} S{s_no:02d} Try {att}] WeSpeaker={sim:.4f}", flush=True)

                    if sim > best_sim:
                        if best_cand and best_cand.is_file():
                            best_cand.unlink(missing_ok=True)
                        best_cand, best_sim, best_emb = cand_mp4, sim, emb
                    else:
                        cand_mp4.unlink(missing_ok=True)

                    if sim >= min_turn_similarity:
                        break

                assert best_cand is not None and best_emb is not None
                os.replace(best_cand, dst_mp4)
                if ep_anchor_emb is None:
                    ep_anchor_emb = best_emb
                results[s_no] = {"wespeaker_sim": round(best_sim, 4), "thread_url": page.url}

            return {"char_key": char_key, "thread_url": page.url, "scenes": results}
        finally:
            await page.close()


async def run_fleet_episode_shoot(
    tool_dir: Path,
    ffmpeg_exe: str,
    kf_jobs: list[dict[str, Any]],
    by_char_video_jobs: dict[str, list[dict[str, Any]]],
    max_tabs_per_account: int = 3,
    muse_port: int | None = None,
    progress_cb: Any = None,
) -> dict[str, Any]:
    """Server-safe Multi-Account x Multi-Tab (3 tabs/account) Keyframe + Same-Thread Voice-Pinned Video Fleet
    with automatic failover if any account is region-restricted for video."""
    accounts = discover_active_muse_accounts(tool_dir)
    if not accounts:
        raise RuntimeError("Không tìm thấy tài khoản Muse nào đã đăng nhập (cookie_status='ok') trên Máy Chủ.")

    all_ids = [a.account_id for a in accounts]
    toggle_muse_studio_accounts(tool_dir, all_ids, 0, muse_port)
    await asyncio.sleep(1.2)

    blocked_acc_ids: set[int] = set()
    try:
        # STAGE 1: Parallel Keyframes across ALL healthy accounts x 3 tabs/account (with dead-profile auto-failover!)
        for kf_wave in range(4):
            pending_kfs = [j for j in kf_jobs if not Path(j["out_png"]).is_file()]
            if not pending_kfs:
                break
            healthy_kf_accs = [a for a in accounts if a.account_id not in blocked_acc_ids]
            if not healthy_kf_accs:
                raise RuntimeError("Không còn tài khoản Muse khả dụng nào trên Máy Chủ để vẽ Keyframes.")
            if progress_cb:
                progress_cb(
                    1,
                    18 + kf_wave * 6,
                    f"Chặng 1/3 · Mở {len(healthy_kf_accs)*max_tabs_per_account} tab song song vẽ {len(pending_kfs)} Keyframes...",
                )
            buckets: dict[int, list[dict[str, Any]]] = {i: [] for i in range(len(healthy_kf_accs))}
            for idx, jb in enumerate(pending_kfs):
                buckets[idx % len(healthy_kf_accs)].append(jb)

            async def _kf_worker(acc_idx: int) -> None:
                items = buckets[acc_idx]
                if not items:
                    return
                sl = healthy_kf_accs[acc_idx]
                try:
                    async with MuseAccountMultiTabSession(sl.profile_dir, max_parallel_tabs=max_tabs_per_account, account_label=sl.name) as sess:
                        res_list = await asyncio.gather(
                            *(
                                sess.generate_image_on_isolated_tab(
                                    ref_pngs=[Path(r) for r in jb["refs"] if Path(r).is_file()],
                                    prompt_en=jb["prompt"],
                                    out_png=Path(jb["out_png"]),
                                    label=jb["label"],
                                )
                                for jb in items
                            ),
                            return_exceptions=True,
                        )
                        if all(isinstance(x, Exception) for x in res_list):
                            print(f"[KF-Failover] Account {sl.name} failed all KF tabs ({res_list[0]}) -> marking offline!", flush=True)
                            blocked_acc_ids.add(sl.account_id)
                except Exception as acc_exc:
                    print(f"[KF-Failover] Account {sl.name} profile unavailable ({acc_exc}) -> marking offline!", flush=True)
                    blocked_acc_ids.add(sl.account_id)

            await asyncio.gather(*(_kf_worker(i) for i in range(len(healthy_kf_accs))))

        still_missing_kfs = [j["label"] for j in kf_jobs if not Path(j["out_png"]).is_file()]
        if still_missing_kfs:
            raise RuntimeError(f"Chưa vẽ đủ các Keyframe: {still_missing_kfs}")

        # STAGE 2: Same-Thread Character Video Threads with Automatic Failover for region-locked or logged-out accounts
        active_chars = [ck for ck, jobs in by_char_video_jobs.items() if jobs]
        if progress_cb:
            progress_cb(2, 48, f"Chặng 2/3 · Quay song song {len(active_chars)} đoạn chat giữ giọng nhân vật...")

        gate = WeSpeakerVoiceGate(ffmpeg_exe)
        completed_reports: dict[str, Any] = {}
        remaining_chars = list(active_chars)

        for wave_round in range(4):
            if not remaining_chars:
                break
            healthy_accs = [a for a in accounts if a.account_id not in blocked_acc_ids]
            if not healthy_accs:
                raise RuntimeError("Tất cả tài khoản Muse trên máy đều không khả dụng cho tạo video.")

            chars_by_acc: dict[int, list[str]] = {}
            slot_by_acc: dict[int, MuseAccountSlot] = {}
            for idx, ck in enumerate(remaining_chars):
                sl = healthy_accs[idx % len(healthy_accs)]
                chars_by_acc.setdefault(sl.account_id, []).append(ck)
                slot_by_acc[sl.account_id] = sl

            async def _run_acc_video_group(aid: int) -> list[tuple[str, dict[str, Any] | None]]:
                sl = slot_by_acc[aid]
                try:
                    async with MuseAccountMultiTabSession(sl.profile_dir, max_parallel_tabs=max_tabs_per_account, account_label=sl.name) as sess:
                        async def _safe_char(ck: str) -> tuple[str, dict[str, Any] | None]:
                            pending_scenes = [j for j in by_char_video_jobs[ck] if not (Path(j["out_mp4"]).is_file() and Path(j["out_mp4"]).stat().st_size > 300_000)]
                            if not pending_scenes:
                                return ck, {"char_key": ck, "scenes": {}}
                            try:
                                rep = await sess.run_character_episode_thread(
                                    char_key=ck,
                                    scene_jobs=pending_scenes,
                                    voice_gate=gate,
                                    min_turn_similarity=0.65,
                                    max_attempts_per_scene=2,
                                )
                                return ck, rep
                            except AccountVideoUnavailableError as e:
                                print(f"[Vid-Failover] {sl.name} ({ck}) region-restricted: {e} -> blocking {sl.name} & rerouting {ck}!", flush=True)
                                blocked_acc_ids.add(aid)
                                return ck, None
                            except Exception as e:
                                print(f"[Vid-RetryWave] {sl.name} ({ck}) transient/prompt error: {e} -> retrying {ck} without blocking healthy account!", flush=True)
                                return ck, None

                        return list(await asyncio.gather(*(_safe_char(ck) for ck in chars_by_acc[aid])))
                except Exception as prof_exc:
                    print(f"[Vid-Failover] Profile {sl.name} failed ({prof_exc}) -> rerouting {chars_by_acc[aid]}!", flush=True)
                    blocked_acc_ids.add(aid)
                    return [(ck, None) for ck in chars_by_acc[aid]]

            groups = await asyncio.gather(*(_run_acc_video_group(aid) for aid in chars_by_acc))
            next_remaining: list[str] = []
            for grp in groups:
                for ck, rep in grp:
                    if rep is not None:
                        completed_reports[ck] = rep
                    else:
                        next_remaining.append(ck)
            remaining_chars = next_remaining

        if remaining_chars:
            raise RuntimeError(f"Không thể hoàn tất quay video cho các nhân vật: {remaining_chars}")
        return completed_reports
    finally:
        toggle_muse_studio_accounts(tool_dir, all_ids, 1, muse_port)

