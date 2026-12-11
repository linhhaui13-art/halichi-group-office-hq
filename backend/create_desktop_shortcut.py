# language: Python 3.11, file: backend/create_desktop_shortcut.py, target: Windows 11
"""Creates the branded HALICHI STUDIO shortcut on the user's real Desktop (incl. OneDrive) and Start Menu."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

HQ_ROOT = Path(__file__).resolve().parent.parent
ICO_PATH = HQ_ROOT / "public" / "halichi-icon.ico"
VBS_PATH = HQ_ROOT / "Mo-Halichi-Studio.vbs"


def ensure_icon() -> Path:
    if not ICO_PATH.is_file():
        try:
            sys.path.insert(0, str(HQ_ROOT / "backend"))
            import make_halichi_icon

            make_halichi_icon.generate_halichi_icon()
        except Exception:
            pass
    return ICO_PATH


def create_shortcuts() -> list[str]:
    ico = ensure_icon()
    ps_script = r"""
$ErrorActionPreference = 'Stop'
$WshShell = New-Object -ComObject WScript.Shell
$desktop = [Environment]::GetFolderPath('Desktop')
$startMenu = Join-Path ([Environment]::GetFolderPath('Programs')) 'HALICHI STUDIO.lnk'
$targets = @(
    (Join-Path $desktop 'HALICHI STUDIO.lnk'),
    $startMenu
)
$wscriptExe = Join-Path $env:SystemRoot 'System32\wscript.exe'
foreach ($lnkPath in $targets) {
    $sc = $WshShell.CreateShortcut($lnkPath)
    $sc.TargetPath = $wscriptExe
    $sc.Arguments = '"' + $env:HALICHI_VBS + '"'
    $sc.WorkingDirectory = $env:HALICHI_ROOT
    $sc.Description = 'HALICHI STUDIO - Van phong ao dieu hanh 15 Nhan su AI'
    if (Test-Path $env:HALICHI_ICO) {
        $sc.IconLocation = $env:HALICHI_ICO + ',0'
    }
    $sc.Save()
    Write-Output $lnkPath
}
"""
    env = os.environ.copy()
    env["HALICHI_VBS"] = str(VBS_PATH)
    env["HALICHI_ROOT"] = str(HQ_ROOT)
    env["HALICHI_ICO"] = str(ico)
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
