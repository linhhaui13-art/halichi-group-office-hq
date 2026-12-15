# language: Python 3.11, file: backend/core/muse_live_login_portal.py, target: Windows 11
"""
Interactive Live Remote Login Portal for Master PC Chrome (Muse AI + Facebook).
Allows the Captain to log into Muse / Facebook / pass 2FA or Captcha directly inside
the HALICHI STUDIO Zalo chat card — streaming the Master PC's real Chrome profile
viewport over authenticated HTTP frames and forwarding mouse/keyboard input natively,
so session cookies persist 100% inside the Master PC profile (`acc_dept_room1` or Station 4 profiles).
"""
from __future__ import annotations

import asyncio
import os
import subprocess
import time
from pathlib import Path
from typing import Any

from core.station4_muse_autoconnect import (
    CHECK_CONNECTED_TEXT_JS,
    CONNECT_CLICK_JS,
    _is_fb_or_meta_oauth,
    _is_muse_logged_in,
    _is_muse_url,
    _submit_muse_prompt,
)

VIEWPORT_W = 1120
VIEWPORT_H = 700
MUSE_URL = "https://muse.ai/thread/new"
FB_URL = "https://www.facebook.com/"


def release_locked_chrome_profile(profile_dir: str | Path) -> dict[str, Any]:
    """
    Safely terminates ONLY Chrome processes locking `profile_dir` (never touches unrelated Chrome windows)
    and removes stale SingletonLock / SingletonCookie / SingletonSocket files.
    """
    p_str = str(Path(profile_dir).resolve())
    p_norm = p_str.replace("'", "''")
    killed = 0
    if os.name == "nt":
        ps = (
            f"$target = '{p_norm}'.ToLower(); "
            "$procs = Get-CimInstance Win32_Process -Filter \"Name='chrome.exe'\" -ErrorAction SilentlyContinue; "
            "$cnt = 0; "
            "foreach ($pr in $procs) { "
            "  $cl = [string]$pr.CommandLine; "
            "  if ($cl -and $cl.ToLower().Contains($target)) { "
            "    Stop-Process -Id $pr.ProcessId -Force -ErrorAction SilentlyContinue; "
            "    $cnt++; "
            "  } "
            "}; "
            "Write-Output $cnt"
        )
        try:
            res = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                capture_output=True,
                text=True,
                timeout=12,
                creationflags=0x08000000,
            )
            for ln in (res.stdout or "").splitlines():
                if ln.strip().isdigit():
                    killed = int(ln.strip())
        except Exception:
            pass
        if killed > 0:
            time.sleep(0.8)

    removed_locks: list[str] = []
    prof_path = Path(profile_dir)
    if prof_path.is_dir():
        for name in ("SingletonLock", "SingletonCookie", "SingletonSocket", "lockfile"):
            fp = prof_path / name
            if fp.exists():
                try:
                    fp.unlink()
                    removed_locks.append(name)
                except Exception:
                    pass
    return {"killed": killed, "removedLocks": removed_locks}


class LiveMuseLoginPortal:
    """Manages one interactive Playwright browser session on Master PC streamed into Zalo chat."""

    def __init__(self, hq_root: str | Path):
        self.hq_root = Path(hq_root).resolve()
        self._lock = asyncio.Lock()
        self._pw: Any = None
        self._ctx: Any = None
        self._muse_pg: Any = None
        self._fb_pg: Any = None
        self._active_tab: str = "muse"
        self._profile_dir: Path | None = None
        self._profile_key: str = "room1"
        self._incident_id: str = ""
        self._last_touch: float = 0.0
        self._last_frame: bytes = b""
        self._last_frame_at: float = 0.0
        self._status_msg: str = ""

    def _resolve_profile_dir(self, profile_key: str) -> Path:
        key = (profile_key or "room1").strip()
        if key in ("room1", "muse", "radar", "acc_dept_room1"):
            return self.hq_root / "data" / "muse_chrome" / "acc_dept_room1"
        local_app = Path(os.environ.get("LOCALAPPDATA") or Path.home())
        safe_id = "".join(ch for ch in key if ch.isalnum() or ch in ("-", "_")) or "room1"
        return local_app / "HalichiStation4" / "profiles" / safe_id

    def _find_ext_dir(self) -> str:
        cand = self.hq_root / "backend" / "browser_extensions" / "mod_muse_00"
        if (cand / "manifest.json").is_file():
            local_app = Path(os.environ.get("LOCALAPPDATA") or Path.home())
            rt = local_app / "HalichiStation4" / "ext" / "mod_muse_00"
            if (rt / "manifest.json").is_file():
                return str(rt)
            return str(cand)
        return ""

    def _is_alive(self) -> bool:
        try:
            if self._ctx is None:
                return False
            pages = [p for p in self._ctx.pages if not p.is_closed()]
            return len(pages) > 0
        except Exception:
            return False

    def _active_page(self) -> Any:
        if not self._ctx:
            return None
        pages = [p for p in self._ctx.pages if not p.is_closed()]
        if not pages:
            return None
        # Prefer active OAuth popup if one just opened!
        oauth_pg = next((p for p in reversed(pages) if _is_fb_or_meta_oauth(p.url)), None)
        if oauth_pg is not None:
            return oauth_pg
        if self._active_tab == "facebook":
            if self._fb_pg and not self._fb_pg.is_closed():
                return self._fb_pg
            fb = next((p for p in pages if "facebook.com" in (p.url or "").lower()), None)
            if fb:
                self._fb_pg = fb
                return fb
        if self._muse_pg and not self._muse_pg.is_closed():
            return self._muse_pg
        ms = next((p for p in pages if _is_muse_url(p.url)), None)
        if ms:
            self._muse_pg = ms
            return ms
        return pages[0]

    async def _detect_auth_flags(self) -> tuple[bool, bool]:
        fb_logged = False
        muse_logged = False
        if not self._ctx:
            return False, False
        try:
            cookies = await self._ctx.cookies(["https://www.facebook.com"])
            fb_logged = any(c.get("name") == "c_user" for c in cookies)
        except Exception:
            pass
        try:
            pages = [p for p in self._ctx.pages if not p.is_closed()]
            ms = next((p for p in pages if _is_muse_url(p.url)), None)
            if ms is not None:
                muse_logged = await _is_muse_logged_in(ms)
        except Exception:
            pass
        return fb_logged, muse_logged

    async def start(
        self,
        profile_key: str = "room1",
        incident_id: str = "",
        start_tab: str = "muse",
        profile_dir_override: str | Path | None = None,
    ) -> dict[str, Any]:
        async with self._lock:
            target_dir = Path(profile_dir_override) if profile_dir_override else self._resolve_profile_dir(profile_key)
            if self._is_alive() and self._profile_dir == target_dir:
                self._incident_id = incident_id or self._incident_id
                self._last_touch = time.monotonic()
                if start_tab in ("muse", "facebook"):
                    self._active_tab = start_tab
                fb_ok, muse_ok = await self._detect_auth_flags()
                return {
                    "ok": True,
                    "active": True,
                    "width": VIEWPORT_W,
                    "height": VIEWPORT_H,
                    "activeTab": self._active_tab,
                    "fbLogged": fb_ok,
                    "museLogged": muse_ok,
                    "profileKey": self._profile_key,
                    "incidentId": self._incident_id,
                    "statusMsg": self._status_msg or "Màn hình đăng nhập trực tiếp đang sẵn sàng.",
                }

            await self._close_unlocked()
            target_dir.mkdir(parents=True, exist_ok=True)
            # Clear any stale locked Chrome process on this exact profile directory!
            await asyncio.to_thread(release_locked_chrome_profile, target_dir)

            from playwright.async_api import async_playwright

            self._pw = await async_playwright().start()
            args = [
                "--no-first-run",
                "--no-default-browser-check",
                "--window-position=80,60",
                "--window-size=1160,780",
                "--disable-blink-features=AutomationControlled",
                "--lang=vi",
            ]
            ext_dir = "" if profile_dir_override else self._find_ext_dir()
            if ext_dir:
                args.append("--disable-features=DisableLoadExtensionCommandLineSwitch")
                args.append(f"--disable-extensions-except={ext_dir}")
                args.append(f"--load-extension={ext_dir}")

            # Use real installed Google Chrome / Edge on Master PC (never requires ms-playwright Chromium download!)
            chrome_cands = [
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Google\Chrome\Application\chrome.exe"),
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            ]
            chrome_exe = next((c for c in chrome_cands if c and os.path.isfile(c)), "")

            launch_kwargs: dict[str, Any] = {
                "user_data_dir": str(target_dir),
                "headless": False,
                "viewport": {"width": VIEWPORT_W, "height": VIEWPORT_H},
                "args": args,
            }
            if chrome_exe:
                launch_kwargs["executable_path"] = chrome_exe
            try:
                self._ctx = await self._pw.chromium.launch_persistent_context(**launch_kwargs)
            except Exception:
                launch_kwargs["headless"] = True
                self._ctx = await self._pw.chromium.launch_persistent_context(**launch_kwargs)

            pages = [p for p in self._ctx.pages if not p.is_closed()]
            self._muse_pg = pages[0] if pages else await self._ctx.new_page()
            try:
                await self._muse_pg.goto(MUSE_URL, wait_until="domcontentloaded", timeout=30000)
            except Exception:
                pass
            self._fb_pg = await self._ctx.new_page()
            try:
                await self._fb_pg.goto(FB_URL, wait_until="domcontentloaded", timeout=30000)
            except Exception:
                pass

            self._profile_dir = target_dir
            self._profile_key = profile_key or "room1"
            self._incident_id = incident_id or ""
            self._active_tab = start_tab if start_tab in ("muse", "facebook") else "muse"
            self._last_touch = time.monotonic()
            self._last_frame = b""
            self._status_msg = "Đã mở màn hình trình duyệt trực tiếp của Máy Chủ — Sếp bấm và đăng nhập ngay trên khung hình bên dưới."

            act_pg = self._active_page()
            if act_pg:
                try:
                    await act_pg.bring_to_front()
                except Exception:
                    pass

            fb_ok, muse_ok = await self._detect_auth_flags()
            return {
                "ok": True,
                "active": True,
                "width": VIEWPORT_W,
                "height": VIEWPORT_H,
                "activeTab": self._active_tab,
                "fbLogged": fb_ok,
                "museLogged": muse_ok,
                "profileKey": self._profile_key,
                "incidentId": self._incident_id,
                "statusMsg": self._status_msg,
            }

    async def capture_frame(self) -> dict[str, Any]:
        async with self._lock:
            if not self._is_alive():
                return {"ok": False, "active": False}
            self._last_touch = time.monotonic()
            pg = self._active_page()
            if pg is None:
                return {"ok": False, "active": False}

            now = time.monotonic()
            if not self._last_frame or (now - self._last_frame_at) > 0.25:
                try:
                    self._last_frame = await pg.screenshot(type="jpeg", quality=68, timeout=6000)
                    self._last_frame_at = now
                except Exception:
                    pass
            fb_ok, muse_ok = await self._detect_auth_flags()
            return {
                "ok": True,
                "active": True,
                "jpeg": self._last_frame,
                "url": str(pg.url or ""),
                "activeTab": self._active_tab,
                "fbLogged": fb_ok,
                "museLogged": muse_ok,
                "statusMsg": self._status_msg,
            }

    async def handle_input(self, body: dict[str, Any]) -> dict[str, Any]:
        async with self._lock:
            if not self._is_alive():
                return {"ok": False, "error": "Màn hình đăng nhập chưa mở hoặc đã đóng."}
            self._last_touch = time.monotonic()
            act = str(body.get("action") or "").strip().lower()
            pg = self._active_page()
            if pg is None:
                return {"ok": False, "error": "Không tìm thấy trang đang hiển thị."}

            if act == "click":
                x = max(0.0, min(float(VIEWPORT_W - 1), float(body.get("x") or 0)))
                y = max(0.0, min(float(VIEWPORT_H - 1), float(body.get("y") or 0)))
                await pg.mouse.click(x, y)
            elif act == "dblclick":
                x = max(0.0, min(float(VIEWPORT_W - 1), float(body.get("x") or 0)))
                y = max(0.0, min(float(VIEWPORT_H - 1), float(body.get("y") or 0)))
                await pg.mouse.dblclick(x, y)
            elif act == "type":
                text = str(body.get("text") or "")
                if text:
                    await pg.keyboard.insert_text(text)
                if body.get("pressEnter"):
                    await pg.keyboard.press("Enter")
            elif act == "key":
                key = str(body.get("key") or "").strip()
                if key:
                    await pg.keyboard.press(key)
            elif act == "scroll":
                dy = float(body.get("deltaY") or 240)
                await pg.mouse.wheel(0, dy)
            elif act == "switch_tab":
                tab = str(body.get("tab") or "muse").strip().lower()
                if tab in ("muse", "facebook"):
                    self._active_tab = tab
                    pg2 = self._active_page()
                    if pg2:
                        try:
                            await pg2.bring_to_front()
                        except Exception:
                            pass
            elif act == "reload":
                try:
                    await pg.reload(wait_until="domcontentloaded", timeout=20000)
                except Exception:
                    pass
            elif act == "auto_connect_muse":
                self._active_tab = "muse"
                ms = self._active_page()
                if ms and _is_muse_url(ms.url):
                    prompt = (
                        "Hãy kiểm tra kết nối Facebook Connector (Meta Accounts Center) và cấp quyền Fanpage. "
                        "Nếu chưa kết nối, hãy hiển thị ngay thẻ Kết nối để tôi bấm Kết nối."
                    )
                    sent = await _submit_muse_prompt(ms, prompt)
                    if sent:
                        self._status_msg = "AI đã gửi lệnh nối Facebook trên Muse — đang tự bấm nút Kết nối nếu hiện bảng..."
                        await asyncio.sleep(3.0)
                        try:
                            await ms.evaluate(CONNECT_CLICK_JS, "muse")
                        except Exception:
                            pass
                        # Check OAuth tab if opened
                        await asyncio.sleep(2.0)
                        pages_now = [p for p in self._ctx.pages if not p.is_closed()]
                        oauth_pg = next((p for p in reversed(pages_now) if _is_fb_or_meta_oauth(p.url)), None)
                        if oauth_pg:
                            try:
                                await oauth_pg.evaluate(CONNECT_CLICK_JS, "oauth")
                            except Exception:
                                pass
                        try:
                            if await ms.evaluate(CHECK_CONNECTED_TEXT_JS):
                                self._status_msg = "AI đã xác nhận Muse kết nối Facebook thành công!"
                        except Exception:
                            pass
            else:
                return {"ok": False, "error": f"Thao tác không hỗ trợ: {act}"}

            self._last_frame = b""
            fb_ok, muse_ok = await self._detect_auth_flags()
            return {
                "ok": True,
                "activeTab": self._active_tab,
                "fbLogged": fb_ok,
                "museLogged": muse_ok,
                "statusMsg": self._status_msg,
            }

    async def _close_unlocked(self) -> None:
        if self._ctx is not None:
            try:
                await self._ctx.close()
            except Exception:
                pass
        if self._pw is not None:
            try:
                await self._pw.stop()
            except Exception:
                pass
        self._ctx = None
        self._pw = None
        self._muse_pg = None
        self._fb_pg = None
        self._last_frame = b""

    async def stop(self) -> dict[str, Any]:
        async with self._lock:
            inc_id = self._incident_id
            prof_key = self._profile_key
            await self._close_unlocked()
            self._incident_id = ""
            self._status_msg = ""
            return {"ok": True, "stopped": True, "incidentId": inc_id, "profileKey": prof_key}
