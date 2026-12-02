# language: PowerShell, file: backend/setup_env.ps1, target: Windows 11
# One-click environment setup for HALICHI GROUP Virtual Office HQ (team machines)
$ErrorActionPreference = "Continue"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$BackendDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RootDir    = Split-Path -Parent $BackendDir
$CfgPath    = Join-Path $RootDir "config.local.json"

Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host " HALICHI GROUP - CAI DAT MOI TRUONG VAN PHONG AO HQ  " -ForegroundColor Cyan
Write-Host "=====================================================" -ForegroundColor Cyan

function Find-RealPython {
    $cmds = Get-Command python -All -ErrorAction SilentlyContinue | Where-Object {
        $_.Source -and ($_.Source -notlike "*\WindowsApps\python.exe") -and (Test-Path $_.Source)
    }
    if ($cmds) { return @($cmds)[0].Source }
    $candidates = @(
        (Join-Path $RootDir "tools\python\python.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python312\python.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python311\python.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python310\python.exe"),
        "C:\Python312\python.exe",
        "C:\Python311\python.exe"
    )
    foreach ($c in $candidates) {
        if ($c -and (Test-Path $c)) { return $c }
    }
    return $null
}

function Find-Binary([string]$name, [string[]]$extra) {
    $cmd = Get-Command $name -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source -and (Test-Path $cmd.Source)) { return $cmd.Source }
    foreach ($c in $extra) {
        if ($c -and (Test-Path $c)) { return $c }
    }
    return $null
}

# 1. Python 3.11+
Write-Host "`n[1/4] Kiem tra Python 3.11+..." -ForegroundColor Yellow
$pyExe = Find-RealPython
if (-not $pyExe) {
    Write-Host "  -> Chua co Python that. Dang cai Python 3.11 qua winget..." -ForegroundColor White
    winget install --id Python.Python.3.11 -e --source winget --accept-package-agreements --accept-source-agreements
    Start-Sleep -Seconds 2
    $pyExe = Find-RealPython
}
if ($pyExe) {
    Write-Host "  [OK] Python: $pyExe" -ForegroundColor Green
    $ReqPath = Join-Path $RootDir "requirements.txt"
    Write-Host "  -> Dang cai/kiem tra thu vien pinned tu requirements.txt (aiohttp & Pillow)..." -ForegroundColor White
    & $pyExe -m pip install -r $ReqPath --quiet
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  [OK] aiohttp & Pillow da san sang." -ForegroundColor Green
    } else {
        Write-Host "  [WARN] Khong cai duoc tu dong, hay chay: `"$pyExe`" -m pip install -r `"$ReqPath`"" -ForegroundColor Red
    }
} else {
    Write-Host "  [ERR] Chua cai duoc Python. Hay cai thu cong Python 3.11+ (tich Add Python to PATH)." -ForegroundColor Red
}

# 2. FFmpeg & FFprobe
Write-Host "`n[2/4] Kiem tra FFmpeg / FFprobe..." -ForegroundColor Yellow
$ffmpegExtra = @(
    (Join-Path $RootDir "tools\ffmpeg\bin\ffmpeg.exe"),
    "C:\ffmpeg\bin\ffmpeg.exe"
)
$ffprobeExtra = @(
    (Join-Path $RootDir "tools\ffmpeg\bin\ffprobe.exe"),
    "C:\ffmpeg\bin\ffprobe.exe"
)
$ffmpegExe = Find-Binary "ffmpeg" $ffmpegExtra
if (-not $ffmpegExe) {
    Write-Host "  -> Chua co FFmpeg. Dang cai Gyan.FFmpeg qua winget..." -ForegroundColor White
    winget install --id Gyan.FFmpeg -e --source winget --accept-package-agreements --accept-source-agreements
    $env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")
    $ffmpegExe = Find-Binary "ffmpeg" $ffmpegExtra
    if (-not $ffmpegExe) {
        $wgMatch = Get-ChildItem -Path (Join-Path $env:LOCALAPPDATA "Microsoft\WinGet\Packages") -Filter "ffmpeg.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($wgMatch) { $ffmpegExe = $wgMatch.FullName }
    }
}
$ffprobeExe = Find-Binary "ffprobe" $ffprobeExtra
if (-not $ffprobeExe -and $ffmpegExe) {
    $probeNear = Join-Path (Split-Path -Parent $ffmpegExe) "ffprobe.exe"
    if (Test-Path $probeNear) { $ffprobeExe = $probeNear }
}
if ($ffmpegExe) { Write-Host "  [OK] FFmpeg:  $ffmpegExe" -ForegroundColor Green }
else { Write-Host "  [ERR] Chua tim thay ffmpeg.exe. Hay cai Gyan.FFmpeg hoac copy vao C:\ffmpeg\bin\ffmpeg.exe." -ForegroundColor Red }
if ($ffprobeExe) { Write-Host "  [OK] FFprobe: $ffprobeExe" -ForegroundColor Green }

# 3. Muse Studio (HaHanhNhi-XuongSanXuatFilmViet)
Write-Host "`n[3/4] Quet tim HaHanhNhi-XuongSanXuatFilmViet..." -ForegroundColor Yellow
$museCandidates = @(
    "C:\Tool Hani\HaHanhNhi-XuongSanXuatFilmViet",
    "C:\HaHanhNhi-XuongSanXuatFilmViet",
    (Join-Path $env:LOCALAPPDATA "HaHanhNhi-XuongSanXuatFilmViet"),
    (Join-Path $env:USERPROFILE "Desktop\HaHanhNhi-XuongSanXuatFilmViet"),
    (Join-Path $env:USERPROFILE "Downloads\HaHanhNhi-XuongSanXuatFilmViet")
)
$museDir = $null
foreach ($c in $museCandidates) {
    if ($c -and (Test-Path (Join-Path $c "HaHanhNhi-XuongSanXuatFilmViet.exe"))) {
        $museDir = $c
        break
    }
}
if (-not $museDir) {
    foreach ($drv in @("C", "D", "E", "F")) {
        if (-not (Test-Path "${drv}:\")) { continue }
        $globs = @(
            "${drv}:\HaHanhNhi-XuongSanXuatFilmViet",
            "${drv}:\*\HaHanhNhi-XuongSanXuatFilmViet",
            "${drv}:\*\*\HaHanhNhi-XuongSanXuatFilmViet"
        )
        foreach ($g in $globs) {
            $hit = Get-Item -Path $g -ErrorAction SilentlyContinue | Where-Object {
                Test-Path (Join-Path $_.FullName "HaHanhNhi-XuongSanXuatFilmViet.exe")
            } | Select-Object -First 1
            if ($hit) {
                $museDir = $hit.FullName
                break
            }
        }
        if ($museDir) { break }
    }
}
if ($museDir) {
    Write-Host "  [OK] Muse Studio: $museDir" -ForegroundColor Green
} else {
    Write-Host "  [WARN] Chua thay HaHanhNhi-XuongSanXuatFilmViet.exe tren may." -ForegroundColor Yellow
    Write-Host "         Hay copy thu muc tool tu may chinh vao C:\HaHanhNhi-XuongSanXuatFilmViet (hoac dien museToolDir vao config.local.json)." -ForegroundColor Gray
}

# 4. Write config.local.json
Write-Host "`n[4/4] Ghi cau hinh cuc bo config.local.json..." -ForegroundColor Yellow
$cfg = @{}
if (Test-Path $CfgPath) {
    try {
        $old = [System.IO.File]::ReadAllText($CfgPath, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
        foreach ($p in $old.PSObject.Properties) { $cfg[$p.Name] = $p.Value }
    } catch {}
}
if ($pyExe)      { $cfg["pythonExe"]   = $pyExe }
if ($ffmpegExe)  { $cfg["ffmpegExe"]   = $ffmpegExe }
if ($ffprobeExe) { $cfg["ffprobeExe"]  = $ffprobeExe }
if ($museDir)    { $cfg["museToolDir"] = $museDir }

$jsonOut = $cfg | ConvertTo-Json -Depth 10
[System.IO.File]::WriteAllText($CfgPath, $jsonOut, (New-Object System.Text.UTF8Encoding($false)))
Write-Host "  [OK] Da luu $CfgPath" -ForegroundColor Green
Write-Host "`nHoan tat! Bay gio co the mo Chay-Van-Phong-Ao.bat de chay he thong." -ForegroundColor Cyan
