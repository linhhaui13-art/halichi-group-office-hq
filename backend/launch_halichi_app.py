# language: Python 3.11, file: backend/launch_halichi_app.py, target: Windows 11
"""Silent Desktop App Launcher for HALICHI STUDIO (runs from pure-ASCII %LOCALAPPDATA%\\HalichiStudio)."""
from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


def _resolve_hq_root() -> Path:
    here = Path(__file__).resolve().parent
    cfg_file = here / "launcher_config.json"
    if cfg_file.is_file():
        try:
            d = json.loads(cfg_file.read_text(encoding="utf-8"))
            p = Path(str(d.get("hqRoot") or ""))
            if p.is_dir():
                return p
        except Exception:
            pass
    return here.parent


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
        return exc.code in (401, 403)
    except Exception:
        return False


def _resolve_target_url(hq_root: Path) -> tuple[str, str, bool]:
    client_cfg = hq_root / "config.client.json"
    if client_cfg.is_file():
        try:
            cfg = json.loads(client_cfg.read_text(encoding="utf-8"))
            base_url = str(cfg.get("remoteServerUrl") or "").strip().rstrip("/")
            pin = str(cfg.get("rolePin") or "").strip()
            if base_url:
                full_url = f"{base_url}/?pin={urllib.parse.quote(pin)}" if pin else f"{base_url}/"
                return base_url, full_url, True
        except Exception:
            pass
    return "http://localhost:8787", "http://localhost:8787/", False


def _ensure_tray_notifier_running(bundle_dir: Path) -> None:
    notifier = bundle_dir / "halichi_tray_notifier.py"
    if not notifier.is_file():
        return
    exe = Path(sys.executable)
    pyw = exe.parent / "pythonw.exe"
    runner = str(pyw if pyw.is_file() else exe)
    try:
        subprocess.Popen([runner, str(notifier)], creationflags=0x00000008 | 0x00000200, close_fds=True)
    except Exception:
        pass


def main() -> None:
    hq_root = _resolve_hq_root()
    base_url, full_url, is_client = _resolve_target_url(hq_root)
    channel = ""
    if "--channel" in sys.argv:
        idx = sys.argv.index("--channel")
        if idx + 1 < len(sys.argv):
            channel = str(sys.argv[idx + 1] or "").strip()
    if channel:
        sep = "&" if "?" in full_url else "?"
        full_url = f"{full_url}{sep}channel={urllib.parse.quote(channel)}"

    local_app = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
    bundle_dir = local_app / "HalichiStudio"
    app_profile_dir = bundle_dir / "app_profile"
    _ensure_tray_notifier_running(bundle_dir)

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
            bat = hq_root / "Chay-May-Chu-Trung-Tam.bat"
            if bat.is_file():
                subprocess.Popen(
                    ["cmd.exe", "/c", str(bat), "--background"],
                    cwd=str(hq_root),
                    creationflags=0x08000000,
                )
                for _ in range(12):
                    time.sleep(0.5)
                    if _is_url_reachable(base_url, timeout=1.2):
                        break

    browser = _find_browser_exe()
    if browser:
        app_profile_dir.mkdir(parents=True, exist_ok=True)
        cmd = [
            browser,
            f"--app={full_url}",
            f"--user-data-dir={str(app_profile_dir)}",
            "--window-size=1440,900",
            "--no-first-run",
            "--no-default-browser-check",
        ]
        subprocess.Popen(cmd, creationflags=0x00000008 | 0x00000200, close_fds=True)
    else:
        os.startfile(full_url)


if __name__ == "__main__":
    main()
