# language: Python 3.11, file: backend/create_desktop_shortcut.py, target: Windows 11
"""Installs HALICHI STUDIO launcher + custom icon into pure-ASCII %LOCALAPPDATA%\\HalichiStudio and creates Desktop & Start Menu shortcuts."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HQ_ROOT = Path(__file__).resolve().parent.parent
ICO_SRC = HQ_ROOT / "public" / "halichi-icon.ico"
PNG_SRC = HQ_ROOT / "public" / "halichi-icon.png"
LAUNCHER_SRC = HQ_ROOT / "backend" / "launch_halichi_app.py"
TRAY_SRC = HQ_ROOT / "backend" / "halichi_tray_notifier.py"


def _find_pythonw() -> str:
    exe = Path(sys.executable)
    pw = exe.parent / "pythonw.exe"
    if pw.is_file():
        return str(pw)
    local_app = Path(os.environ.get("LOCALAPPDATA", ""))
    for ver in ("Python311", "Python312", "Python313"):
        cand = local_app / "Programs" / "Python" / ver / "pythonw.exe"
        if cand.is_file():
            return str(cand)
    return str(exe)


def install_local_bundle() -> tuple[Path, Path]:
    """Copies launcher & icon into pure-ASCII %LOCALAPPDATA%\\HalichiStudio so Vietnamese folder paths never break Windows .lnk shortcuts."""
    local_app = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
    bundle_dir = local_app / "HalichiStudio"
    bundle_dir.mkdir(parents=True, exist_ok=True)

    if not ICO_SRC.is_file():
        try:
            sys.path.insert(0, str(HQ_ROOT / "backend"))
            import make_halichi_icon

            make_halichi_icon.generate_halichi_icon()
        except Exception:
            pass

    dst_ico = bundle_dir / "halichi-icon.ico"
    dst_png = bundle_dir / "halichi-icon.png"
    dst_py = bundle_dir / "launch_halichi_app.py"
    dst_tray = bundle_dir / "halichi_tray_notifier.py"
    dst_cfg = bundle_dir / "launcher_config.json"

    if ICO_SRC.is_file():
        shutil.copy2(ICO_SRC, dst_ico)
    if PNG_SRC.is_file():
        shutil.copy2(PNG_SRC, dst_png)
    shutil.copy2(LAUNCHER_SRC, dst_py)
    if TRAY_SRC.is_file():
        shutil.copy2(TRAY_SRC, dst_tray)
    dst_cfg.write_text(
        json.dumps({"hqRoot": str(HQ_ROOT)}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return dst_py, dst_ico


def create_shortcuts() -> list[str]:
    dst_py, dst_ico = install_local_bundle()
    pyw = _find_pythonw()
    bundle_dir = dst_py.parent

    ps_script = r"""
$ErrorActionPreference = 'Stop'
$WshShell = New-Object -ComObject WScript.Shell
$desktop = [Environment]::GetFolderPath('Desktop')
$startMenu = Join-Path ([Environment]::GetFolderPath('Programs')) 'HALICHI STUDIO.lnk'
$targets = @(
    (Join-Path $desktop 'HALICHI STUDIO.lnk'),
    $startMenu
)
foreach ($lnkPath in $targets) {
    if (Test-Path $lnkPath) { Remove-Item -Force $lnkPath -ErrorAction SilentlyContinue }
    $sc = $WshShell.CreateShortcut($lnkPath)
    $sc.TargetPath = $env:HALICHI_PYW
    $sc.Arguments = '"' + $env:HALICHI_PY + '"'
    $sc.WorkingDirectory = $env:HALICHI_BUNDLE
    $sc.Description = 'HALICHI STUDIO - Van phong ao dieu hanh 15 Nhan su AI'
    if (Test-Path $env:HALICHI_ICO) {
        $sc.IconLocation = $env:HALICHI_ICO + ',0'
    }
    $sc.Save()
    Write-Output $lnkPath
}
# Auto-start silent System Tray Notifier with Windows (Telegram/Zalo style taskbar alerts)
$startupDir = [Environment]::GetFolderPath('Startup')
$trayLnk = Join-Path $startupDir 'HALICHI STUDIO Notifier.lnk'
$trayPy = Join-Path $env:HALICHI_BUNDLE 'halichi_tray_notifier.py'
if (Test-Path $trayPy) {
    if (Test-Path $trayLnk) { Remove-Item -Force $trayLnk -ErrorAction SilentlyContinue }
    $tsc = $WshShell.CreateShortcut($trayLnk)
    $tsc.TargetPath = $env:HALICHI_PYW
    $tsc.Arguments = '"' + $trayPy + '"'
    $tsc.WorkingDirectory = $env:HALICHI_BUNDLE
    $tsc.Description = 'HALICHI STUDIO - Thong bao tren thanh cong cu Windows'
    if (Test-Path $env:HALICHI_ICO) { $tsc.IconLocation = $env:HALICHI_ICO + ',0' }
    $tsc.Save()
    Write-Output $trayLnk
}
# Refresh Windows Explorer icon cache so custom logo renders immediately
Start-Process -FilePath "ie4uinit.exe" -ArgumentList "-show" -WindowStyle Hidden -ErrorAction SilentlyContinue
"""
    env = os.environ.copy()
    env["HALICHI_PYW"] = pyw
    env["HALICHI_PY"] = str(dst_py)
    env["HALICHI_ICO"] = str(dst_ico)
    env["HALICHI_BUNDLE"] = str(bundle_dir)
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    return [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    created = create_shortcuts()
    for p in created:
        print("CREATED:", p)
