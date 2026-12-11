# language: Python 3.11, file: backend/launch_halichi_app.py, target: Windows 11
"""Silent Desktop App Launcher for HALICHI STUDIO (opens Chrome/Edge standalone app window like Zalo PC)."""
from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HQ_ROOT = Path(__file__).resolve().parent.parent
CLIENT_CFG = HQ_ROOT / "config.client.json"
APP_PROFILE_DIR = HQ_ROOT / "data" / "halichi_app_profile"


def _msgbox(title: str, text: str, flags: int = 0x30) -> None:
    try:
        ctypes.windll.user32.MessageBoxW(0, text, title, flags)
    except Exception:
        print(f"[{title}] {text}")


def _find_browser_exe() -> str | None:
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Google\Chrome\Application\chrome.exe"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    return None


def _is_url_reachable(base_url: str, timeout: float = 3.0) -> bool:
    try:
        req = urllib.request.Request(f"{base_url.rstrip('/')}/api/cloud-sync", method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status < 500
    except urllib.error.HTTPError as exc:
        # 401/403 still means the server IS online and responding!
        return exc.code in (401, 403)
    except Exception:
        return False


def _resolve_target_url() -> tuple[str, str, bool]:
    """Returns (base_url, full_app_url, is_client_mode)."""
    if CLIENT_CFG.is_file():
        try:
            cfg = json.loads(CLIENT_CFG.read_text(encoding="utf-8"))
            base_url = str(cfg.get("remoteServerUrl") or "").strip().rstrip("/")
            pin = str(cfg.get("rolePin") or "").strip()
            if base_url:
                full_url = f"{base_url}/?pin={urllib.parse.quote(pin)}" if pin else f"{base_url}/"
                return base_url, full_url, True
        except Exception:
            pass
    return "http://localhost:8787", "http://localhost:8787/", False


def main() -> None:
    base_url, full_url, is_client = _resolve_target_url()

    if is_client:
        if not _is_url_reachable(base_url, timeout=3.0):
            _msgbox(
                "HALICHI STUDIO — Chưa kết nối được Máy Chủ",
                (
                    f"Chưa liên lạc được tới Máy Chủ Trung Tâm ({base_url}).\n\n"
                    "Anh kiểm tra nhanh 2 ý:\n"
                    "1. Phần mềm mạng riêng (Tailscale) trên máy này và Máy Chủ đã bật chưa?\n"
                    "2. Văn phòng ảo trên Máy Chủ Trung Tâm đang mở chưa?\n\n"
                    "Sau khi kiểm tra xong, anh nhấp đúp lại biểu tượng HALICHI STUDIO nhé."
                ),
            )
            return
    else:
        if not _is_url_reachable(base_url, timeout=1.5):
            bat = HQ_ROOT / "Chay-May-Chu-Trung-Tam.bat"
            if bat.is_file():
                subprocess.Popen(
                    ["cmd.exe", "/c", str(bat), "--background"],
                    cwd=str(HQ_ROOT),
                    creationflags=0x08000000,
                )
                for _ in range(12):
                    time.sleep(0.5)
                    if _is_url_reachable(base_url, timeout=1.2):
                        break

    browser = _find_browser_exe()
    if browser:
        APP_PROFILE_DIR.mkdir(parents=True, exist_ok=True)
        cmd = [
            browser,
            f"--app={full_url}",
            f"--user-data-dir={str(APP_PROFILE_DIR)}",
            "--window-size=1440,900",
            "--no-first-run",
            "--no-default-browser-check",
        ]
        subprocess.Popen(cmd, creationflags=0x00000008 | 0x00000200, close_fds=True)
    else:
        os.startfile(full_url)


if __name__ == "__main__":
    main()
