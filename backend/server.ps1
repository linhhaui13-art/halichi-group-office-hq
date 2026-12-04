param(
    [int]$Port = 8787
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$BackendDir      = Split-Path -Parent $MyInvocation.MyCommand.Path
$RootDir         = Split-Path -Parent $BackendDir
$PublicDir       = Join-Path $RootDir "public"
$DataDir         = Join-Path $RootDir "data"
$DataFile        = Join-Path $DataDir "db.json"
$LocalConfigFile = Join-Path $RootDir "config.local.json"
$WorkerScript    = Join-Path $BackendDir "muse_film_worker.py"
$StaffDispatcher = Join-Path $BackendDir "ai_staff_dispatcher.py"
$RadarBridge     = Join-Path $BackendDir "muse_meta_scout_bridge.py"
$NhanSuDir       = Join-Path $RootDir "nhan-su"
$ProjectRoot     = Split-Path -Parent $RootDir

function Get-LocalConfig {
    if (Test-Path $LocalConfigFile) {
        try {
            return ([System.IO.File]::ReadAllText($LocalConfigFile, [System.Text.Encoding]::UTF8) | ConvertFrom-Json)
        } catch {}
    }
    return $null
}

function Resolve-PagesRoot {
    if ($env:HALICHI_PAGES_ROOT -and $env:HALICHI_PAGES_ROOT.Trim()) { return $env:HALICHI_PAGES_ROOT.Trim() }
    $cfg = Get-LocalConfig
    if ($cfg -and $cfg.pagesRoot -and ("" + $cfg.pagesRoot).Trim()) { return ("" + $cfg.pagesRoot).Trim() }
    $parentPages = Join-Path $ProjectRoot "01-pages"
    if (Test-Path $parentPages) { return $parentPages }
    $grandPages = Join-Path (Split-Path -Parent $ProjectRoot) "01-pages"
    if (Test-Path $grandPages) { return $grandPages }
    $localPages = Join-Path (Join-Path $RootDir "output") "01-pages"
    if (-not (Test-Path $localPages)) { New-Item -ItemType Directory -Force -Path $localPages | Out-Null }
    return $localPages
}

function Resolve-PythonExe {
    $cfg = Get-LocalConfig
    if ($cfg -and $cfg.pythonExe -and (Test-Path ([string]$cfg.pythonExe))) { return [string]$cfg.pythonExe }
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
    $pyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        try {
            $p = (& py -3 -c "import sys; print(sys.executable)" 2>$null | Select-Object -First 1).Trim()
            if ($p -and (Test-Path $p)) { return $p }
        } catch {}
    }
    throw "Khong tim thay Python 3.11+ tren may. Hay chay Cai-Dat-Moi-Truong.bat truoc."
}

$PagesRoot       = Resolve-PagesRoot
$TemplatePageDir = Join-Path $PagesRoot "_mau-page"
$ExcludedSlugs   = @("tin-nay-nghia-la-gi")

function Load-Db {
    $raw = [System.IO.File]::ReadAllText($DataFile, [System.Text.Encoding]::UTF8)
    return ($raw | ConvertFrom-Json)
}

function Save-Db($db) {
    $json = $db | ConvertTo-Json -Depth 25
    [System.IO.File]::WriteAllText($DataFile, $json, (New-Object System.Text.UTF8Encoding($false)))
}

function Remove-ViDiacritics([string]$text) {
    if (-not $text) { return "" }
    $s = $text.Replace([char]0x0110, 'D').Replace([char]0x0111, 'd')
    $norm = $s.Normalize([System.Text.NormalizationForm]::FormD)
    $sb = New-Object System.Text.StringBuilder
    foreach ($ch in $norm.ToCharArray()) {
        $cat = [System.Globalization.CharUnicodeInfo]::GetUnicodeCategory($ch)
        if ($cat -ne [System.Globalization.UnicodeCategory]::NonSpacingMark) {
            [void]$sb.Append($ch)
        }
    }
    $clean = ($sb.ToString().ToLowerInvariant() -replace '[^a-z0-9]+', '-').Trim('-')
    return $clean
}

function Get-FilmPageSlug([string]$pageName, [string]$market = "Việt Nam") {
    $raw = Remove-ViDiacritics $pageName
    if (-not $raw) { $raw = "phim-gia-dinh" }
    if ($ExcludedSlugs -contains $raw -or $raw -like "*tin-nay-nghia-la-gi*") {
        return $null
    }
    $mktRaw = Remove-ViDiacritics $market
    $prefix = if ($mktRaw -in @("nuoc-ngoai", "us", "global")) { "us-" } else { "vn-" }
    if ($raw.StartsWith("vn-") -or $raw.StartsWith("us-")) {
        return $raw
    }
    if ($prefix -eq "vn-" -and $raw -notlike "*phim*") {
        return "vn-phim-$raw"
    }
    return "$prefix$raw"
}

function Ensure-FilmPageStructure([string]$pageName, [string]$market = "Việt Nam") {
    $slug = Get-FilmPageSlug $pageName $market
    if (-not $slug) { return $null }
    if (-not (Test-Path $PagesRoot)) {
        New-Item -ItemType Directory -Path $PagesRoot -Force | Out-Null
    }
    $pageDir = Join-Path $PagesRoot $slug
    if (-not (Test-Path $pageDir)) {
        if (Test-Path $TemplatePageDir) {
            Copy-Item -Path $TemplatePageDir -Destination $pageDir -Recurse -Force
        } else {
            New-Item -ItemType Directory -Path $pageDir -Force | Out-Null
        }
        $pagesReadme = Join-Path $PagesRoot "README.md"
        if (Test-Path $pagesReadme) {
            $rdContent = [System.IO.File]::ReadAllText($pagesReadme, [System.Text.Encoding]::UTF8)
            if ($rdContent -notmatch [regex]::Escape($slug + "/")) {
                $bt = [char]96
                $appendLine = "`n| $bt$slug/$bt | $pageName | Đang vận hành (Phim AI) |"
                [System.IO.File]::AppendAllText($pagesReadme, $appendLine, (New-Object System.Text.UTF8Encoding($false)))
            }
        }
    }
    $choDuyet = Join-Path (Join-Path $pageDir "03-noi-dung") "cho-duyet"
    $daDang   = Join-Path (Join-Path $pageDir "03-noi-dung") "da-dang"
    if (-not (Test-Path $choDuyet)) { New-Item -ItemType Directory -Path $choDuyet -Force | Out-Null }
    if (-not (Test-Path $daDang))   { New-Item -ItemType Directory -Path $daDang -Force | Out-Null }
    return $slug
}

function Get-PageInventory([string]$slug) {
    if (-not $slug -or ($ExcludedSlugs -contains $slug)) {
        return @{ choDuyet = 0; daDang = 0 }
    }
    $choDir = Join-Path (Join-Path (Join-Path $PagesRoot $slug) "03-noi-dung") "cho-duyet"
    $daDir  = Join-Path (Join-Path (Join-Path $PagesRoot $slug) "03-noi-dung") "da-dang"
    $c1 = if (Test-Path $choDir) { @(Get-ChildItem -Path $choDir -Directory -ErrorAction SilentlyContinue).Count } else { 0 }
    $c2 = if (Test-Path $daDir)  { @(Get-ChildItem -Path $daDir -Directory -ErrorAction SilentlyContinue).Count } else { 0 }
    return @{ choDuyet = $c1; daDang = $c2 }
}

function Start-MuseFilmWorker([string]$recId, [bool]$allowFallback = $false) {
    if (-not (Test-Path $WorkerScript)) { return }
    $pyExe = Resolve-PythonExe
    $logOut = Join-Path $DataDir ("worker_" + $recId + ".log")
    $logErr = Join-Path $DataDir ("worker_" + $recId + ".err.log")
    $argList = @("`"$WorkerScript`"", "--record-id", "`"$recId`"")
    if ($allowFallback) { $argList += "--allow-fallback" }
    Start-Process -FilePath $pyExe -ArgumentList $argList -WorkingDirectory $RootDir -WindowStyle Hidden -RedirectStandardOutput $logOut -RedirectStandardError $logErr | Out-Null
}

function Get-MimeType([string]$ext) {
    switch ($ext.ToLowerInvariant()) {
        ".html" { return "text/html; charset=utf-8" }
        ".css"  { return "text/css; charset=utf-8" }
        ".js"   { return "text/javascript; charset=utf-8" }
        ".json" { return "application/json; charset=utf-8" }
        ".srt"  { return "text/plain; charset=utf-8" }
        ".txt"  { return "text/plain; charset=utf-8" }
        ".md"   { return "text/markdown; charset=utf-8" }
        ".png"  { return "image/png" }
        ".jpg"  { return "image/jpeg" }
        ".jpeg" { return "image/jpeg" }
        ".webp" { return "image/webp" }
        ".svg"  { return "image/svg+xml" }
        ".mp4"  { return "video/mp4" }
        default { return "application/octet-stream" }
    }
}

function Send-Json($res, $obj, [int]$status = 200) {
    $res.StatusCode = $status
    $res.ContentType = "application/json; charset=utf-8"
    $res.Headers["Cache-Control"] = "no-store"
    $json = $obj | ConvertTo-Json -Depth 25 -Compress
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($json)
    $res.ContentLength64 = $bytes.Length
    $res.OutputStream.Write($bytes, 0, $bytes.Length)
    $res.OutputStream.Close()
}

function Send-Text($res, [string]$text, [int]$status = 400) {
    $res.StatusCode = $status
    $res.ContentType = "text/plain; charset=utf-8"
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($text)
    $res.ContentLength64 = $bytes.Length
    $res.OutputStream.Write($bytes, 0, $bytes.Length)
    $res.OutputStream.Close()
}

function Send-StaticOrMediaFile($req, $res, [string]$fullPath) {
    $ext = [System.IO.Path]::GetExtension($fullPath)
    $res.ContentType = Get-MimeType $ext
    $fileInfo = New-Object System.IO.FileInfo($fullPath)
    $totalLen = $fileInfo.Length
    $res.Headers["Accept-Ranges"] = "bytes"
    $res.Headers["Access-Control-Allow-Origin"] = "*"

    $rangeHeader = $req.Headers["Range"]
    if ($rangeHeader -and $rangeHeader -match "^bytes=(\d*)-(\d*)$") {
        $start = if ($Matches[1] -ne "") { [int64]$Matches[1] } else { 0 }
        $end   = if ($Matches[2] -ne "") { [int64]$Matches[2] } else { $totalLen - 1 }
        if ($end -ge $totalLen) { $end = $totalLen - 1 }
        $chunkLen = $end - $start + 1

        $res.StatusCode = 206
        $res.Headers["Content-Range"] = "bytes $start-$end/$totalLen"
        $res.ContentLength64 = $chunkLen

        $fs = [System.IO.File]::Open($fullPath, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
        try {
            [void]$fs.Seek($start, [System.IO.SeekOrigin]::Begin)
            $buf = New-Object byte[] 65536
            $rem = $chunkLen
            while ($rem -gt 0) {
                $toRead = [int][Math]::Min($buf.Length, $rem)
                $read = $fs.Read($buf, 0, $toRead)
                if ($read -le 0) { break }
                $res.OutputStream.Write($buf, 0, $read)
                $rem -= $read
            }
        } finally {
            $fs.Close()
        }
        $res.OutputStream.Close()
    } else {
        $res.StatusCode = 200
        $bytes = [System.IO.File]::ReadAllBytes($fullPath)
        $res.ContentLength64 = $bytes.Length
        $res.OutputStream.Write($bytes, 0, $bytes.Length)
        $res.OutputStream.Close()
    }
}

function Set-Prop($obj, [string]$name, $val) {
    if ($null -eq $obj.PSObject.Properties[$name]) {
        $obj | Add-Member -NotePropertyName $name -NotePropertyValue $val -Force
    } else {
        $obj.$name = $val
    }
}

function Parse-OptionalNum($val) {
    if ($null -eq $val) { return $null }
    $s = [string]$val
    if ($s.Trim() -eq "") { return $null }
    $n = 0.0
    if ([double]::TryParse($s, [System.Globalization.NumberStyles]::Any, [System.Globalization.CultureInfo]::InvariantCulture, [ref]$n)) {
        if ($n -eq [math]::Floor($n)) { return [int64]$n }
        return $n
    }
    return $null
}

function Build-AiAnswer($db, [int]$room, [string]$recId) {
    $roomNames = @(
        "Phòng CEO và Điều phối",
        "Phòng Nghiên cứu nội dung",
        "Phòng Sản xuất nội dung",
        "Phòng Kiểm duyệt",
        "Phòng Vận hành Page và Hội nhóm",
        "Phòng Dữ liệu và Báo cáo"
    )
    $records = @($db.records)
    $staffRooms = @($db.staff)
    $roomStaff = if ($room -ge 0 -and $room -lt $staffRooms.Count) { @($staffRooms[$room] | ForEach-Object { $_ }) } else { @() }
    $roomStaffCount = ($roomStaff | Measure-Object).Count

    if ($recId) {
        $r = $records | Where-Object { $_.id -eq $recId } | Select-Object -First 1
        if ($r) {
            if ($r.kind -eq "issue") {
                return "📋 PHÂN TÍCH HỒ SƠ ĐIỀU PHỐI [$($r.id)] — $($r.title)`n" +
                       "• Phân loại: $($r.category) | Giá trị: $([int64]($r.amount) | ForEach-Object { $_.ToString('N0') }) đ`n" +
                       "• Trạng thái: $(if ($r.closed) { 'Đã xử lý xong' } else { 'Đang chờ CEO xử lý' })`n" +
                       "• Khuyến nghị AI: Kiểm tra chứng từ/nguồn đính kèm và chốt hướng xử lý dứt điểm trong ngày."
            }
            $stageIdx = [int]$r.stage
            $mkt = if ($r.market) { $r.market } else { "Việt Nam" }
            switch ($stageIdx) {
                0 {
                    return "🔎 TRỢ LÝ AI NGHIÊN CỨU — [$($r.id)] $($r.title)`n" +
                           "• Thị trường: $mkt | Page dự kiến: $(if ($r.page) {$r.page} else {'Chưa chọn'})`n" +
                           "• Đánh giá tín hiệu: $(if ($r.notes) { $r.notes } else { 'Nên bổ sung mô típ xung đột mở màn 3s đầu để AI đạo diễn kịch bản sát tệp khán giả.' })`n" +
                           "• Hành động tiếp theo: Chọn Page nhận phim và bấm 'Gửi Linh chốt key'."
                }
                1 {
                    $sxStaff = @($staffRooms[2])
                    $idleSx = @($sxStaff | Where-Object {
                        $nm = $_.name
                        -not ($records | Where-Object { $_.kind -ne 'issue' -and [int]$_.stage -eq 2 -and $_.producer -eq $nm })
                    } | ForEach-Object { $_.name })
                    $suggestProducer = if ($idleSx.Count -gt 0) { "Ưu tiên giao cho $($idleSx -join ' hoặc ') (đang rảnh ghế)" } else { "Giao cho Hành hoặc điều phối theo tiến độ" }
                    return "👑 TRỢ LÝ AI CHỐT KEY — [$($r.id)] $($r.title)`n" +
                           "• Điều phối nhân sự: $suggestProducer.`n" +
                           "• Luồng tự động khép kín 100%: Ngay khi bấm Duyệt, Phòng Sản xuất sẽ tự động tạo kịch bản + bật Xưởng Sản Xuất Phim Việt (5 tài khoản Muse) quay dựng video, lưu sạch vào 01-pages/<page>/03-noi-dung/cho-duyet/ và đẩy thẳng sang Kiểm duyệt."
                }
                2 {
                    return "🎬 TRỢ LÝ AI XƯỞNG PHIM TỰ ĐỘNG — [$($r.id)] $($r.title)`n" +
                           "• Phụ trách: $($r.producer) | Page đích: $(if ($r.page) {$r.page} else {'Tự động phân tuyến'})`n" +
                           "• Trạng thái tự động: $(if ($r.autoJobMsg) {$r.autoJobMsg} else {'Đang sẵn sàng chạy Xưởng Phim Muse'})`n" +
                           "• Đầu ra tiêu chuẩn: video-chinh.mp4 + anh-bia.png + phu-de.srt + caption.txt (file nháp tách riêng ngoài dự án)."
                }
                3 {
                    return "🛡️ TRỢ LÝ AI KIỂM DUYỆT — [$($r.id)] $($r.title)`n" +
                           "• Bạn có thể bấm Play xem trực tiếp video bản dựng ngay trong cửa sổ hồ sơ này.`n" +
                           "• Điểm cần rà kỹ: Hook 3 giây đầu, khớp khẩu hình nhân vật, phụ đề và tính nguyên gốc 100% trước khi bấm 'Duyệt để lên lịch'."
                }
                4 {
                    return "📣 TRỢ LÝ AI VẬN HÀNH PAGE — [$($r.id)] $($r.title)`n" +
                           "• Page đăng: $($r.page) ($mkt)`n" +
                           "• Tự động dọn kho: Ngay khi điền Link bài đã đăng và bấm 'Xác nhận đã đăng', hệ thống sẽ tự động dời thư mục phim từ ngăn `cho-duyet/` sang `da-dang/`."
                }
                default {
                    return "📊 TRỢ LÝ AI DỮ LIỆU 24H/72H — [$($r.id)] $($r.title)`n" +
                           "• Mốc 24h: $(if ($null -ne $r.v24) {"$($r.v24) xem / $($r.e24) tương tác"} else {'Chưa nhập số liệu'})`n" +
                           "• Mốc 72h: $(if ($null -ne $r.v72) {"$($r.v72) xem / $($r.e72) tương tác"} else {'Chưa nhập số liệu'})"
                }
            }
        }
    }

    $activeKeys = @($records | Where-Object { $_.kind -ne "issue" -and ([int]$_.stage -lt 6 -or -not $_.decision) })
    $s0 = @($activeKeys | Where-Object { [int]$_.stage -eq 0 }).Count
    $s1 = @($activeKeys | Where-Object { [int]$_.stage -eq 1 }).Count
    $s2 = @($activeKeys | Where-Object { [int]$_.stage -eq 2 }).Count
    $s3 = @($activeKeys | Where-Object { [int]$_.stage -eq 3 }).Count
    $s4 = @($activeKeys | Where-Object { [int]$_.stage -eq 4 }).Count
    $s5 = @($activeKeys | Where-Object { [int]$_.stage -eq 5 }).Count
    $s6 = @($activeKeys | Where-Object { [int]$_.stage -eq 6 -and -not $_.decision }).Count

    return "✨ BÁO CÁO ĐIỀU HÀNH AI — $($roomNames[$room].ToUpper())`n" +
           "• Nhân sự phòng ($roomStaffCount người): $(($roomStaff | ForEach-Object { $_.name }) -join ', ').`n" +
           "• Luồng toàn văn phòng: Nghiên cứu $s0 | Chờ CEO duyệt $($s1 + $s6) | Đang sản xuất phim $s2 | Chờ kiểm duyệt $s3 | Chờ đăng Page $s4 | Đo 24h/72h $s5."
}

$listener = New-Object System.Net.HttpListener
$prefix = "http://localhost:$Port/"
$listener.Prefixes.Add($prefix)
$listener.Start()

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  VAN PHONG AO & XUONG PHIM AI DANG CHAY TAI:" -ForegroundColor Green
Write-Host "  $prefix" -ForegroundColor Yellow
Write-Host "==========================================================" -ForegroundColor Cyan

try {
    while ($listener.IsListening) {
        $ctx = $listener.GetContext()
        $req = $ctx.Request
        $res = $ctx.Response
        try {
            $path = [System.Uri]::UnescapeDataString($req.Url.AbsolutePath)

            # Stream clean deliverables directly from 01-pages/<slug>/03-noi-dung/<cho-duyet|da-dang>/<item>/<file>
            if ($path.StartsWith("/media/pages/")) {
                $relMedia = $path.Substring("/media/pages/".Length).TrimStart("/")
                $parts = $relMedia -split "/"
                if ($parts.Count -lt 4) {
                    Send-Text $res "Đường dẫn media không hợp lệ" 400
                    continue
                }
                $pSlug   = $parts[0]
                $pState  = $parts[1]
                $pFolder = $parts[2]
                $pFile   = ($parts[3..($parts.Count - 1)] -join "\")

                if (($ExcludedSlugs -contains $pSlug) -or ($pState -notin @("cho-duyet", "da-dang"))) {
                    Send-Text $res "Page hoặc thư mục nằm ngoài phạm vi tool phim" 403
                    continue
                }

                $targetMedia = [System.IO.Path]::GetFullPath((Join-Path (Join-Path (Join-Path (Join-Path $PagesRoot $pSlug) "03-noi-dung") $pState) (Join-Path $pFolder $pFile)))
                $pagesRootFull = [System.IO.Path]::GetFullPath($PagesRoot)
                if (-not $targetMedia.StartsWith($pagesRootFull) -or -not (Test-Path $targetMedia -PathType Leaf)) {
                    Send-Text $res "Không tìm thấy file media" 404
                    continue
                }
                Send-StaticOrMediaFile $req $res $targetMedia
                continue
            }

            if ($path.StartsWith("/api/")) {
                $db = Load-Db
                $bodyObj = $null
                if ($req.HttpMethod -eq "POST") {
                    $reader = New-Object System.IO.StreamReader($req.InputStream, [System.Text.Encoding]::UTF8)
                    $bodyText = $reader.ReadToEnd()
                    $reader.Close()
                    if ($bodyText) {
                        $bodyObj = $bodyText | ConvertFrom-Json
                    }
                }

                if ($path -eq "/api/records" -and $req.HttpMethod -eq "GET") {
                    Send-Json $res @($db.records)
                    continue
                }

                if ($path -eq "/api/state" -and $req.HttpMethod -eq "GET") {
                    $cleanPages = [System.Collections.ArrayList]@()
                    foreach ($pg in @($db.pages)) {
                        if (-not $pg) { continue }
                        $slug = if ($pg.slug) { [string]$pg.slug } else { Get-FilmPageSlug ([string]$pg.name) ([string]$pg.market) }
                        if (-not $slug -or ($ExcludedSlugs -contains $slug)) { continue }
                        Set-Prop $pg "slug" $slug
                        Set-Prop $pg "folderRel" "01-pages/$slug"
                        $inv = Get-PageInventory $slug
                        Set-Prop $pg "choDuyetCount" $inv.choDuyet
                        Set-Prop $pg "daDangCount" $inv.daDang
                        [void]$cleanPages.Add($pg)
                    }
                    Send-Json $res @{
                        records       = @($db.records)
                        staff         = @($db.staff)
                        roles         = $db.roles
                        strictAuth    = [bool]$db.strictAuth
                        accounts      = if ($db.accounts) { @($db.accounts) } else { @() }
                        pages         = @($cleanPages)
                        meetings      = if ($db.meetings) { @($db.meetings) } else { @() }
                        eodReports    = if ($db.eodReports) { @($db.eodReports) } else { @() }
                        docs          = if ($db.docs) { @($db.docs) } else { @() }
                        roomChats     = if ($db.roomChats) { $db.roomChats } else { @{} }
                        notifications = if ($db.notifications) { @($db.notifications) } else { @() }
                    }
                    continue
                }

                # Serve 9 AI Staff Profiles directly from 03-van-phong-ao/nhan-su/*.md
                if ($path -eq "/api/ai-staff/profiles" -and $req.HttpMethod -eq "GET") {
                    $rosterMap = @(
                        @{ key = "linh";     name = "Linh";      file = "linh-ceo-va-key-viet.md";      summary = "CEO Điều phối trung tâm, cân bằng tải Sản xuất, chốt vòng 72h & Săn Key Phim Việt"; skills = @("phan-tich-kenh-xu-huong-tai-tao-kich-ban") }
                        @{ key = "van";      name = "Vân";       file = "van-nghien-cuu-key-ngoai.md";   summary = "Săn xu hướng ReelShort/Shorts Mỹ & Tái tạo Key Phim Ngoại (US)"; skills = @("phan-tich-kenh-xu-huong-tai-tao-kich-ban") }
                        @{ key = "hanh";     name = "Hành";      file = "hanh-dao-dien-video-chinh.md";  summary = "Tổng Đạo diễn Phim Hào môn, Thương trường & Tập chuẩn 10–20 cảnh"; skills = @("bien-kich-cau-chuyen-va-hoi-thoai-phim","xay-dung-kich-ban-phim-ngan-trieu-view","kiem-duyet-keyframe-va-bo-cuc-dao-dien","kiem-duyet-video-am-thanh-va-hau-ky-phim") }
                        @{ key = "tuan";     name = "Tuân";      file = "tuan-san-xuat-phim-viet.md";    summary = "Đạo diễn Phim Gia đình Việt, Làng nghề, Tình thân & DNA Keyframe"; skills = @("bien-kich-cau-chuyen-va-hoi-thoai-phim","xay-dung-kich-ban-phim-ngan-trieu-view","kiem-duyet-keyframe-va-bo-cuc-dao-dien","kiem-duyet-video-am-thanh-va-hau-ky-phim") }
                        @{ key = "vu";       name = "Vũ";        file = "vu-san-xuat-phim-ngoai.md";     summary = "Đạo diễn US Family Drama Shorts (Thoại & Phụ đề tiếng Anh Mỹ)"; skills = @("bien-kich-cau-chuyen-va-hoi-thoai-phim","xay-dung-kich-ban-phim-ngan-trieu-view","kiem-duyet-keyframe-va-bo-cuc-dao-dien","kiem-duyet-video-am-thanh-va-hau-ky-phim") }
                        @{ key = "linhcute"; name = "Linh Cute"; file = "linh-cute-kiem-duyet-bkt.md";   summary = "Thanh tra QA 4 cổng kỹ thuật (FFprobe, RMS Audio, SRT, An toàn Page BKT)"; skills = @("kiem-duyet-keyframe-va-bo-cuc-dao-dien","kiem-duyet-video-am-thanh-va-hau-ky-phim") }
                        @{ key = "thuy";     name = "Thủy";      file = "thuy-van-hanh-page-viet.md";    summary = "Quản trị Page Phim Việt (vn-*), tối ưu Caption & Lịch Giờ vàng VN"; skills = @("dieu-hanh-nhan-su-van-phong-ao") }
                        @{ key = "lan";      name = "Lan";       file = "lan-van-hanh-page-ngoai.md";    summary = "Quản trị Page Phim Ngoại (us-*), tối ưu Caption Anh & Giờ vàng Mỹ"; skills = @("dieu-hanh-nhan-su-van-phong-ao") }
                        @{ key = "thao";     name = "Thảo";      file = "thao-du-lieu-bao-cao.md";       summary = "Đo kiểm 24h/72h, đối chiếu Outlier vs. Baseline & Đề xuất Series"; skills = @("phan-tich-kenh-xu-huong-tai-tao-kich-ban") }
                    )
                    $profDict = @{}
                    foreach ($item in $rosterMap) {
                        $fp = Join-Path $NhanSuDir $item.file
                        $md = if (Test-Path $fp) { [System.IO.File]::ReadAllText($fp, [System.Text.Encoding]::UTF8) } else { "" }
                        $profDict[$item.key] = @{
                            username       = $item.key
                            name           = $item.name
                            summary        = $item.summary
                            skills         = $item.skills
                            profileRelPath = "nhan-su/" + $item.file
                            markdown       = $md
                        }
                    }
                    Send-Json $res @{ ok = $true; profiles = $profDict }
                    continue
                }

                # Execute AI Staff Dispatcher (single person, single room, full shift, or auto-EOD)
                if ($path -eq "/api/ai-staff/run" -and $req.HttpMethod -eq "POST") {
                    if (-not (Test-Path $StaffDispatcher)) {
                        Send-Text $res "Chưa tìm thấy ai_staff_dispatcher.py" 500
                        continue
                    }
                    $runType  = if ($bodyObj.mode) { [string]$bodyObj.mode } else { "person" }
                    $pyArgs   = @($StaffDispatcher, "--direct-db")
                    if ($runType -eq "eod") {
                        $who = if ($bodyObj.person) { [string]$bodyObj.person } else { "all" }
                        $pyArgs += @("eod", "--person", $who)
                    } else {
                        $pyArgs += "run"
                        if ($runType -eq "person" -and $bodyObj.person) {
                            $pyArgs += @("--person", ([string]$bodyObj.person))
                        } elseif ($runType -eq "room" -and $null -ne $bodyObj.room) {
                            $pyArgs += @("--room", ([string]([int]$bodyObj.room)))
                        } else {
                            $pyArgs += "--all"
                        }
                        if ($bodyObj.autoCeo) { $pyArgs += "--auto-ceo" }
                        if ($bodyObj.noMuse)  { $pyArgs += "--no-muse" }
                    }

                    $psi = New-Object System.Diagnostics.ProcessStartInfo
                    $psi.FileName = (Resolve-PythonExe)
                    $psi.Arguments = ($pyArgs | ForEach-Object { '"' + (([string]$_) -replace '"', '\"') + '"' }) -join " "
                    $psi.WorkingDirectory = $RootDir
                    $psi.UseShellExecute = $false
                    $psi.CreateNoWindow = $true
                    $psi.RedirectStandardOutput = $true
                    $psi.RedirectStandardError = $true
                    $psi.StandardOutputEncoding = [System.Text.Encoding]::UTF8
                    $psi.StandardErrorEncoding = [System.Text.Encoding]::UTF8

                    $proc = [System.Diagnostics.Process]::Start($psi)
                    $stdOut = $proc.StandardOutput.ReadToEnd()
                    $stdErr = $proc.StandardError.ReadToEnd()
                    $proc.WaitForExit()

                    if ($proc.ExitCode -ne 0) {
                        Send-Text $res ("Lỗi chạy AI Nhân sự: " + ($stdErr + " " + $stdOut).Trim()) 500
                        continue
                    }
                    $parsedOut = $stdOut | ConvertFrom-Json
                    Send-Json $res $parsedOut
                    continue
                }

                # Dual-Radar Muse Meta status (Room 1: Page Reels + Facebook Groups)
                if ($path -eq "/api/radar-status" -and $req.HttpMethod -eq "GET") {
                    if (-not (Test-Path $RadarBridge)) {
                        Send-Text $res "Chưa tìm thấy muse_meta_scout_bridge.py" 500
                        continue
                    }
                    $psi = New-Object System.Diagnostics.ProcessStartInfo
                    $psi.FileName = (Resolve-PythonExe)
                    $psi.Arguments = '"' + $RadarBridge + '" status'
                    $psi.WorkingDirectory = $RootDir
                    $psi.UseShellExecute = $false
                    $psi.CreateNoWindow = $true
                    $psi.RedirectStandardOutput = $true
                    $psi.RedirectStandardError = $true
                    $psi.StandardOutputEncoding = [System.Text.Encoding]::UTF8
                    $psi.StandardErrorEncoding = [System.Text.Encoding]::UTF8
                    $proc = [System.Diagnostics.Process]::Start($psi)
                    $stdOut = $proc.StandardOutput.ReadToEnd()
                    $stdErr = $proc.StandardError.ReadToEnd()
                    $proc.WaitForExit()
                    if ($proc.ExitCode -ne 0) {
                        Send-Text $res ("Lỗi kiểm tra Radar Muse: " + ($stdErr + " " + $stdOut).Trim()) 500
                        continue
                    }
                    Send-Json $res ($stdOut | ConvertFrom-Json)
                    continue
                }

                # Dual-Radar Muse Meta trigger (setup-browser / build-prompt / background live scan)
                if ($path -eq "/api/radar-scan" -and $req.HttpMethod -eq "POST") {
                    if (-not (Test-Path $RadarBridge)) {
                        Send-Text $res "Chưa tìm thấy muse_meta_scout_bridge.py" 500
                        continue
                    }
                    $rAction = if ($bodyObj.action) { ([string]$bodyObj.action).Trim().ToLower() } else { "setup" }
                    $rMarket = if ($bodyObj.market -and ([string]$bodyObj.market).Trim().ToLower() -eq "us") { "us" } else { "vn" }
                    $rMode   = if ($bodyObj.mode -in @("both","pages","groups")) { [string]$bodyObj.mode } else { "both" }

                    if ($rAction -eq "setup") {
                        $psi = New-Object System.Diagnostics.ProcessStartInfo
                        $psi.FileName = (Resolve-PythonExe)
                        $psi.Arguments = '"' + $RadarBridge + '" setup-browser'
                        $psi.WorkingDirectory = $RootDir
                        $psi.UseShellExecute = $false
                        $psi.CreateNoWindow = $true
                        $psi.RedirectStandardOutput = $true
                        $psi.RedirectStandardError = $true
                        $psi.StandardOutputEncoding = [System.Text.Encoding]::UTF8
                        $psi.StandardErrorEncoding = [System.Text.Encoding]::UTF8
                        $proc = [System.Diagnostics.Process]::Start($psi)
                        $stdOut = $proc.StandardOutput.ReadToEnd()
                        $stdErr = $proc.StandardError.ReadToEnd()
                        $proc.WaitForExit()
                        if ($proc.ExitCode -ne 0) {
                            Send-Text $res ("Lỗi mở Chrome Trạm Muse: " + ($stdErr + " " + $stdOut).Trim()) 500
                            continue
                        }
                        Send-Json $res ($stdOut | ConvertFrom-Json)
                        continue
                    }

                    if ($rAction -eq "prompt") {
                        $psi = New-Object System.Diagnostics.ProcessStartInfo
                        $psi.FileName = (Resolve-PythonExe)
                        $psi.Arguments = '"' + $RadarBridge + '" build-prompt --market ' + $rMarket + ' --mode ' + $rMode
                        $psi.WorkingDirectory = $RootDir
                        $psi.UseShellExecute = $false
                        $psi.CreateNoWindow = $true
                        $psi.RedirectStandardOutput = $true
                        $psi.RedirectStandardError = $true
                        $psi.StandardOutputEncoding = [System.Text.Encoding]::UTF8
                        $psi.StandardErrorEncoding = [System.Text.Encoding]::UTF8
                        $proc = [System.Diagnostics.Process]::Start($psi)
                        $stdOut = $proc.StandardOutput.ReadToEnd()
                        $stdErr = $proc.StandardError.ReadToEnd()
                        $proc.WaitForExit()
                        if ($proc.ExitCode -ne 0) {
                            Send-Text $res ("Lỗi sinh lệnh Radar: " + ($stdErr + " " + $stdOut).Trim()) 500
                            continue
                        }
                        Send-Json $res @{ ok = $true; market = $rMarket; mode = $rMode; prompt = $stdOut.Trim() }
                        continue
                    }

                    # Background live scan on Muse Meta -> auto push stage 0 -> run Minh/Van
                    $logDir = Join-Path (Join-Path $RootDir "output") "radar_scans"
                    if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Force -Path $logDir | Out-Null }
                    $logFile = Join-Path $logDir ("live_" + $rMarket + "_" + [DateTime]::Now.ToString("yyyyMMdd_HHmmss") + ".log")
                    $pyExe = (Resolve-PythonExe)
                    $argLine = 'run-muse --market ' + $rMarket + ' --mode ' + $rMode + ' --auto-push --run-staff'
                    Start-Process -FilePath $pyExe -ArgumentList ('"' + $RadarBridge + '" ' + $argLine) -WorkingDirectory $RootDir -WindowStyle Minimized -RedirectStandardOutput $logFile -RedirectStandardError ($logFile + ".err") | Out-Null

                    $staffLabel = if ($rMarket -eq "us") { "Vân Xu hướng Ngoại" } else { "Minh Xu hướng Việt" }
                    $modeLabel  = if ($rMode -eq "pages") { "Page Reels đối thủ" } elseif ($rMode -eq "groups") { "Hội Nhóm Facebook" } else { "Cả Page Reels + Hội Nhóm" }
                    Send-Json $res @{
                        ok = $true
                        started = $true
                        market = $rMarket
                        mode = $rMode
                        staff = $staffLabel
                        logFile = $logFile
                        message = "Đã kích hoạt Trạm Muse Meta quét Radar Kép ($modeLabel) cho $staffLabel! Cửa sổ Chrome sẽ tự mở — nếu chưa đăng nhập Muse/FB thì hãy đăng nhập ngay trên cửa sổ đó."
                    }
                    continue
                }

                # Queue endpoint for Antigravity AI Director
                if ($path -eq "/api/film-queue" -and $req.HttpMethod -eq "GET") {
                    $queueItems = @($db.records | Where-Object {
                        $_.kind -eq "key" -and [int]$_.stage -eq 2
                    } | ForEach-Object {
                        [PSCustomObject]@{
                            id           = $_.id
                            title        = $_.title
                            market       = $_.market
                            page         = $_.page
                            producer     = $_.producer
                            filmDuration = if ($_.filmDuration) { $_.filmDuration } else { "short_6" }
                            scriptMode   = if ($_.scriptMode) { $_.scriptMode } else { "antigravity_ai" }
                            notes        = $_.notes
                            feedback     = $_.feedback
                            source       = $_.source
                            autoJobStatus= $_.autoJobStatus
                            autoJobPct   = $_.autoJobPct
                            autoJobMsg   = $_.autoJobMsg
                        }
                    })
                    Send-Json $res @{ ok = $true; count = $queueItems.Count; items = $queueItems }
                    continue
                }

                # Receive AI-authored filmPlan from Antigravity and immediately launch Muse Film Worker
                if ($path -eq "/api/film-plan" -and $req.HttpMethod -eq "POST") {
                    $nowIso = [DateTime]::UtcNow.ToString("yyyy-MM-ddTHH:mm:ss.fffZ")
                    $recId = [string]$bodyObj.id
                    $planObj = $bodyObj.filmPlan
                    $recs = [System.Collections.ArrayList]@($db.records)
                    $target = $recs | Where-Object { $_.id -eq $recId } | Select-Object -First 1
                    if (-not $target) {
                        Send-Text $res "Không tìm thấy hồ sơ $recId" 404
                        continue
                    }
                    Set-Prop $target "filmPlan" $planObj
                    if ($planObj.caption) { Set-Prop $target "caption" ([string]$planObj.caption) }
                    if ($planObj.scenes) {
                        $lines = @($planObj.scenes | ForEach-Object { "Cảnh $([int]$_.idx) ($($_.speaker)): $($_.dialogue)" })
                        Set-Prop $target "script" ($lines -join "`n")
                    }
                    Set-Prop $target "stage" 2
                    Set-Prop $target "substep" 0
                    Set-Prop $target "autoJobStatus" "running"
                    Set-Prop $target "autoJobPct" 8
                    Set-Prop $target "autoJobMsg" "🎬 Đã nhận kịch bản từ Antigravity AI — đang bật Xưởng Phim Muse quay tự động..."

                    $hist = [System.Collections.ArrayList]@($target.history)
                    [void]$hist.Add([PSCustomObject]@{ t = $nowIso; msg = "Antigravity AI hoàn tất kịch bản phân cảnh & kích hoạt Xưởng Phim Muse" })
                    Set-Prop $target "history" @($hist)
                    Set-Prop $target "rev" ([int]$target.rev + 1)

                    $db.records = @($recs)
                    Save-Db $db
                    Start-MuseFilmWorker $recId $false
                    Send-Json $res @{ ok = $true; id = $recId; status = "running" }
                    continue
                }

                # Manual or retry trigger from UI
                if ($path -eq "/api/film-trigger" -and $req.HttpMethod -eq "POST") {
                    $nowIso = [DateTime]::UtcNow.ToString("yyyy-MM-ddTHH:mm:ss.fffZ")
                    $recId = [string]$bodyObj.id
                    $mode  = if ($bodyObj.mode) { [string]$bodyObj.mode } else { "fallback" }
                    $recs = [System.Collections.ArrayList]@($db.records)
                    $target = $recs | Where-Object { $_.id -eq $recId } | Select-Object -First 1
                    if (-not $target) {
                        Send-Text $res "Không tìm thấy hồ sơ $recId" 404
                        continue
                    }
                    if ($target.page) {
                        $ensuredSlug = Ensure-FilmPageStructure ([string]$target.page) ([string]$target.market)
                        if ($ensuredSlug) { Set-Prop $target "pageSlug" $ensuredSlug }
                    }
                    Set-Prop $target "autoJobStatus" "running"
                    Set-Prop $target "autoJobPct" 6
                    Set-Prop $target "autoJobMsg" "🚀 Đang khởi động Xưởng Sản Xuất Phim Việt (5 nick Muse)..."
                    $hist = [System.Collections.ArrayList]@($target.history)
                    [void]$hist.Add([PSCustomObject]@{ t = $nowIso; msg = "Kích hoạt chạy Xưởng Phim tự động ($mode)" })
                    Set-Prop $target "history" @($hist)
                    $db.records = @($recs)
                    Save-Db $db

                    Start-MuseFilmWorker $recId ($mode -eq "fallback")
                    Send-Json $res @{ ok = $true; id = $recId }
                    continue
                }

                # Live progress callback from muse_film_worker.py
                if ($path -eq "/api/film-progress" -and $req.HttpMethod -eq "POST") {
                    $recId = [string]$bodyObj.id
                    $recs = [System.Collections.ArrayList]@($db.records)
                    $target = $recs | Where-Object { $_.id -eq $recId } | Select-Object -First 1
                    if ($target) {
                        if ($null -ne $bodyObj.substep) { Set-Prop $target "substep" ([int]$bodyObj.substep) }
                        if ($null -ne $bodyObj.pct)     { Set-Prop $target "autoJobPct" ([int]$bodyObj.pct) }
                        if ($bodyObj.msg)               { Set-Prop $target "autoJobMsg" ([string]$bodyObj.msg) }
                        if ($bodyObj.status)            { Set-Prop $target "autoJobStatus" ([string]$bodyObj.status) }
                        $db.records = @($recs)
                        Save-Db $db
                    }
                    Send-Json $res @{ ok = $true }
                    continue
                }

                # Completion callback from muse_film_worker.py -> auto-forward Stage 2 -> Stage 3 (Kiểm duyệt)
                if ($path -eq "/api/film-complete" -and $req.HttpMethod -eq "POST") {
                    $nowIso = [DateTime]::UtcNow.ToString("yyyy-MM-ddTHH:mm:ss.fffZ")
                    $recId = [string]$bodyObj.id
                    $recs = [System.Collections.ArrayList]@($db.records)
                    $target = $recs | Where-Object { $_.id -eq $recId } | Select-Object -First 1
                    if (-not $target) {
                        Send-Text $res "Không tìm thấy hồ sơ $recId" 404
                        continue
                    }

                    Set-Prop $target "pageSlug"   ([string]$bodyObj.pageSlug)
                    Set-Prop $target "itemFolder" ([string]$bodyObj.itemFolder)
                    Set-Prop $target "folderState" "cho-duyet"
                    Set-Prop $target "draft"      ([string]$bodyObj.draft)
                    Set-Prop $target "subs"       ([string]$bodyObj.subs)
                    Set-Prop $target "thumb"      ([string]$bodyObj.thumb)
                    Set-Prop $target "muse"       ([string]$bodyObj.muse)
                    if ($bodyObj.script)  { Set-Prop $target "script"  ([string]$bodyObj.script) }
                    if ($bodyObj.caption) { Set-Prop $target "caption" ([string]$bodyObj.caption) }
                    if ($bodyObj.rights)  { Set-Prop $target "rights"  ([string]$bodyObj.rights) }
                    Set-Prop $target "format" "Video"
                    Set-Prop $target "autoJobStatus" "done"
                    Set-Prop $target "autoJobPct" 100
                    Set-Prop $target "autoJobMsg" "✅ Đã xuất bộ 4 file sạch vào 01-pages/$($bodyObj.pageSlug)/03-noi-dung/cho-duyet/ & chuyển thẳng sang Phòng Kiểm duyệt!"

                    $vers = [System.Collections.ArrayList]@($target.versions)
                    [void]$vers.Add([PSCustomObject]@{
                        t        = $nowIso
                        producer = $target.producer
                        muse     = $target.muse
                        draft    = $target.draft
                        subs     = $target.subs
                        thumb    = $target.thumb
                        caption  = $target.caption
                        rights   = $target.rights
                    })
                    Set-Prop $target "versions" @($vers)
                    Set-Prop $target "substep" 0
                    Set-Prop $target "returned" $false
                    Set-Prop $target "stage" 3

                    $hist = [System.Collections.ArrayList]@($target.history)
                    [void]$hist.Add([PSCustomObject]@{
                        t   = $nowIso
                        msg = "🎬 Xưởng Phim hoàn tất bản dựng v$($vers.Count) ($($bodyObj.durationSec)s) → Lưu vào 01-pages/$($bodyObj.pageSlug)/03-noi-dung/cho-duyet/ & tự đẩy sang Kiểm duyệt"
                    })
                    Set-Prop $target "history" @($hist)
                    Set-Prop $target "rev" ([int]$target.rev + 1)

                    $nList = [System.Collections.ArrayList]@($db.notifications)
                    $nList.Insert(0, [PSCustomObject]@{
                        id   = "nt-" + [guid]::NewGuid().ToString("N").Substring(0,7)
                        text = "🎬 Phim [$($target.id)] $($target.title) đã quay & dựng xong tự động — chờ Phòng Kiểm duyệt xem duyệt!"
                        room = 3
                        read = $false
                        t    = $nowIso
                    })
                    Set-Prop $db "notifications" @($nList | Select-Object -First 30)

                    $db.records = @($recs)
                    Save-Db $db
                    Send-Json $res @{ ok = $true; id = $recId; stage = 3 }
                    continue
                }

                if ($path -eq "/api/roles" -and $req.HttpMethod -eq "POST") {
                    Set-Prop $db.roles "reviewer" ([string]$bodyObj.reviewer)
                    Save-Db $db
                    Send-Json $res @{ ok = $true; roles = $db.roles }
                    continue
                }

                if ($path -eq "/api/staff" -and $req.HttpMethod -eq "POST") {
                    $subAction = [string]$bodyObj.action
                    $roomIdx = [int]$bodyObj.room
                    $staffList = [System.Collections.ArrayList]@()
                    foreach ($rm in $db.staff) {
                        $arr = [System.Collections.ArrayList]@()
                        foreach ($p in $rm) { [void]$arr.Add($p) }
                        [void]$staffList.Add($arr)
                    }

                    if ($subAction -eq "mode") {
                        $personId = [string]$bodyObj.personId
                        $newMode  = [string]$bodyObj.mode
                        foreach ($rm in $staffList) {
                            foreach ($p in $rm) {
                                if ($p.id -eq $personId) {
                                    Set-Prop $p "mode" $newMode
                                }
                            }
                        }
                    } elseif ($subAction -eq "add" -and $roomIdx -ge 0 -and $roomIdx -lt 6) {
                        $nm = ([string]$bodyObj.name).Trim()
                        if ($nm) {
                            $colors = @("#e5c58e","#cca2fa","#83cabc","#7dd3fc","#f5a9cb","#86efac","#fcd34d")
                            $newP = [PSCustomObject]@{
                                id     = "s-" + [guid]::NewGuid().ToString("N").Substring(0,8)
                                name   = $nm
                                role   = if ($bodyObj.role) { ([string]$bodyObj.role).Trim() } else { "Thành viên" }
                                gender = if ($bodyObj.gender -eq "m") { "m" } else { "f" }
                                color  = $colors[(Get-Random -Minimum 0 -Maximum $colors.Count)]
                                mode   = "auto"
                            }
                            [void]$staffList[$roomIdx].Add($newP)
                        }
                    } elseif ($subAction -eq "remove" -and $roomIdx -ge 0 -and $roomIdx -lt 6) {
                        $personId = [string]$bodyObj.personId
                        $filtered = [System.Collections.ArrayList]@()
                        foreach ($p in $staffList[$roomIdx]) {
                            if ($p.id -ne $personId) { [void]$filtered.Add($p) }
                        }
                        $staffList[$roomIdx] = $filtered
                    } elseif ($subAction -eq "update" -and $roomIdx -ge 0 -and $roomIdx -lt 6) {
                        $personId = [string]$bodyObj.personId
                        foreach ($p in $staffList[$roomIdx]) {
                            if ($p.id -eq $personId) {
                                if ($bodyObj.name) { Set-Prop $p "name" ([string]$bodyObj.name).Trim() }
                                if ($null -ne $bodyObj.role) { Set-Prop $p "role" ([string]$bodyObj.role).Trim() }
                                if ($bodyObj.gender) { Set-Prop $p "gender" ([string]$bodyObj.gender) }
                            }
                        }
                    }

                    $db.staff = @($staffList | ForEach-Object { ,(@($_)) })
                    Save-Db $db
                    Send-Json $res @{ ok = $true; staff = $db.staff }
                    continue
                }

                if ($path -eq "/api/write" -and $req.HttpMethod -eq "POST") {
                    $nowIso = [DateTime]::UtcNow.ToString("yyyy-MM-ddTHH:mm:ss.fffZ")
                    $id     = [string]$bodyObj.id
                    $action = [string]$bodyObj.action
                    $data   = $bodyObj.data
                    $recs   = [System.Collections.ArrayList]@($db.records)

                    if ($action -eq "delete" -and $id) {
                        $kept = [System.Collections.ArrayList]@()
                        foreach ($item in $recs) {
                            if ($item.id -ne $id) { [void]$kept.Add($item) }
                        }
                        $db.records = @($kept)
                        Save-Db $db
                        Send-Json $res @{ ok = $true; deleted = $id }
                        continue
                    }

                    if ($action -eq "seed_room") {
                        $targetRoom = [int]$data.room
                        $seedId = "THU-P" + $targetRoom + "-" + [guid]::NewGuid().ToString("N").Substring(0,4).ToUpper()
                        $vnDate = [DateTime]::Now.ToString("yyyy-MM-dd")
                        $vnDateTime = [DateTime]::Now.AddHours(-26).ToString("yyyy-MM-ddTHH:mm")
                        $stageByRoom = @(1, 0, 2, 3, 4, 5)
                        $st = $stageByRoom[$targetRoom]
                        $titlesByRoom = @(
                            "Việt | Phim ngắn | Bố mẹ quê mang giỏ quà lên biệt thự hào môn | Tập 01",
                            "Ngoại | Drama | Người gác cổng ẩn danh là Chủ tịch tập đoàn | Tập 01",
                            "Việt | Phim ngắn | Nàng dâu khinh chồng nghèo và cú lật hợp đồng | Tập 01",
                            "Việt | Phim ngắn | Đừng bao giờ coi thường đôi tay người thợ mộc | Tập 01",
                            "Ngoại | Drama | Cuộc hội ngộ sau 10 năm trước cổng tòa cao ốc | Tập 01",
                            "Việt | Phim ngắn | Bữa cơm tất niên và bí mật chiếc hộp gỗ cũ | Tập 01"
                        )
                        $mkt = if ($targetRoom -in @(1, 4)) { "Nước ngoài" } else { "Việt Nam" }
                        $resWho = if ($mkt -eq "Việt Nam") { "Linh" } else { "Vân" }
                        $defaultPage = if ($mkt -eq "Việt Nam") { "VN Phim Gia Đình" } else { "US Family Drama Shorts" }
                        $seedSlug = Ensure-FilmPageStructure $defaultPage $mkt

                        $seedRec = [PSCustomObject]@{
                            id           = $seedId
                            sample       = $true
                            kind         = "key"
                            rev          = 1
                            stage        = $st
                            substep      = 0
                            title        = $titlesByRoom[$targetRoom]
                            market       = $mkt
                            page         = $defaultPage
                            pageSlug     = $seedSlug
                            filmDuration = "short_6"
                            scriptMode   = "antigravity_ai"
                            researcher   = $resWho
                            producer     = if ($targetRoom -eq 2) { "Tuân" } else { "Hành" }
                            source       = "https://facebook.com"
                            observed     = $vnDate
                            notes        = "Hồ sơ mẫu tạo nhanh để kiểm tra luồng phòng ban."
                            script       = ""
                            draft        = ""
                            subs         = ""
                            caption      = ""
                            rights       = ""
                            format       = "Video"
                            link         = if ($st -ge 5) { "https://facebook.com" } else { "" }
                            actual       = if ($st -ge 5) { $vnDateTime } else { "" }
                            versions     = @()
                            history      = @([PSCustomObject]@{ t = $nowIso; msg = "Khởi tạo hồ sơ chạy thử tại phòng" })
                        }
                        $recs.Insert(0, $seedRec)
                        $db.records = @($recs)
                        Save-Db $db
                        Send-Json $res @{ id = $seedId; ok = $true }
                        continue
                    }

                    if (-not $id) {
                        $newId = "HL-" + [guid]::NewGuid().ToString("N").Substring(0,8).ToUpper()
                        $kind  = if ($bodyObj.kind -eq "issue") { "issue" } else { "key" }
                        if ($kind -eq "issue") {
                            $newRec = [PSCustomObject]@{
                                id       = $newId
                                kind     = "issue"
                                rev      = 1
                                title    = ([string]$data.title).Trim()
                                category = [string]$data.category
                                amount   = Parse-OptionalNum $data.amount
                                source   = [string]$data.source
                                notes    = [string]$data.notes
                                deadline = [string]$data.deadline
                                closed   = $false
                                history  = @([PSCustomObject]@{ t = $nowIso; msg = "Tạo hồ sơ điều phối CEO" })
                            }
                        } else {
                            $mkt = if ($data.market) { [string]$data.market } else { "Việt Nam" }
                            $resName = if ($data.researcher) { ([string]$data.researcher).Trim() } else { if ($mkt -eq "Việt Nam") { "Linh" } else { "Vân" } }
                            $pgName = if ($data.page) { ([string]$data.page).Trim() } else { "" }
                            $pgSlug = ""
                            if ($pgName) {
                                $pgSlug = Ensure-FilmPageStructure $pgName $mkt
                                if (-not $pgSlug) {
                                    Send-Text $res "Page '$pgName' là kênh tin tức nằm ngoài phạm vi tool sản xuất phim. Vui lòng chọn Page phim khác." 400
                                    continue
                                }
                                $existsPg = @($db.pages) | Where-Object { $_.slug -eq $pgSlug -or $_.name -eq $pgName } | Select-Object -First 1
                                if (-not $existsPg) {
                                    $pList = [System.Collections.ArrayList]@($db.pages)
                                    $pList.Insert(0, [PSCustomObject]@{
                                        id     = "pg-" + [guid]::NewGuid().ToString("N").Substring(0,6)
                                        name   = $pgName
                                        slug   = $pgSlug
                                        kind   = "Page BKT"
                                        market = $mkt
                                        owner  = if ($mkt -eq "Việt Nam") { "Thủy" } else { "Lan" }
                                        status = "Đang vận hành"
                                        url    = "https://facebook.com"
                                    })
                                    Set-Prop $db "pages" @($pList)
                                }
                            }
                            $fDur = if ($data.filmDuration) { [string]$data.filmDuration } else { "short_6" }
                            $newRec = [PSCustomObject]@{
                                id           = $newId
                                kind         = "key"
                                rev          = 1
                                stage        = 0
                                title        = ([string]$data.title).Trim()
                                market       = $mkt
                                page         = $pgName
                                pageSlug     = $pgSlug
                                filmDuration = $fDur
                                scriptMode   = "antigravity_ai"
                                researcher   = $resName
                                producer     = "Hành"
                                source       = [string]$data.source
                                observed     = [string]$data.observed
                                notes        = [string]$data.notes
                                deadline     = [string]$data.deadline
                                format       = "Video"
                                versions     = @()
                                history      = @([PSCustomObject]@{ t = $nowIso; msg = "Tạo hồ sơ key tại phòng Nghiên cứu ($resName)" })
                            }
                            $r1 = @($db.staff[1])
                            if ($resName -and -not ($r1 | Where-Object { $_.name -eq $resName })) {
                                $staffArr = [System.Collections.ArrayList]@()
                                foreach ($rm in $db.staff) {
                                    $inner = [System.Collections.ArrayList]@()
                                    foreach ($p in $rm) { [void]$inner.Add($p) }
                                    [void]$staffArr.Add($inner)
                                }
                                [void]$staffArr[1].Add([PSCustomObject]@{
                                    id = "s-" + [guid]::NewGuid().ToString("N").Substring(0,8)
                                    name = $resName
                                    role = "Nghiên cứu key"
                                    gender = "f"
                                    color = "#a7f3d0"
                                    mode = "auto"
                                })
                                $db.staff = @($staffArr | ForEach-Object { ,(@($_)) })
                            }
                        }
                        $recs.Insert(0, $newRec)
                        $db.records = @($recs)
                        Save-Db $db
                        Send-Json $res @{ id = $newId; ok = $true }
                        continue
                    }

                    $target = $recs | Where-Object { $_.id -eq $id } | Select-Object -First 1
                    if (-not $target) {
                        Send-Text $res "Không tìm thấy hồ sơ $id" 404
                        continue
                    }

                    if ($null -ne $data) {
                        foreach ($prop in $data.PSObject.Properties) {
                            $k = $prop.Name
                            $v = $prop.Value
                            if ($k -in @("v24","e24","v72","e72","amount","substep")) {
                                Set-Prop $target $k (Parse-OptionalNum $v)
                            } else {
                                Set-Prop $target $k ([string]$v)
                            }
                        }
                    }

                    if ($target.page) {
                        $ensured = Ensure-FilmPageStructure ([string]$target.page) ([string]$target.market)
                        if (-not $ensured) {
                            Send-Text $res "Page '$($target.page)' nằm ngoài phạm vi tool sản xuất phim. Hãy chọn Page phim khác." 400
                            continue
                        }
                        Set-Prop $target "pageSlug" $ensured
                        $existsPg2 = @($db.pages) | Where-Object { $_.slug -eq $ensured -or $_.name -eq $target.page } | Select-Object -First 1
                        if (-not $existsPg2) {
                            $pList2 = [System.Collections.ArrayList]@($db.pages)
                            $pList2.Insert(0, [PSCustomObject]@{
                                id     = "pg-" + [guid]::NewGuid().ToString("N").Substring(0,6)
                                name   = [string]$target.page
                                slug   = $ensured
                                kind   = "Page BKT"
                                market = if ($target.market) { [string]$target.market } else { "Việt Nam" }
                                owner  = if ($target.market -eq "Nước ngoài") { "Lan" } else { "Thủy" }
                                status = "Đang vận hành"
                                url    = "https://facebook.com"
                            })
                            Set-Prop $db "pages" @($pList2)
                        }
                    }

                    $hist = [System.Collections.ArrayList]@($target.history)
                    $curStage = if ($target.kind -eq "issue") { 0 } else { [int]$target.stage }
                    $logMsg = "Cập nhật hồ sơ"
                    $shouldLaunchFilmWorker = $false
                    $launchAllowFallback = $false

                    if ($action -eq "substep") {
                        $stepLabel = if ($data.stepName) { [string]$data.stepName } else { "Bước tiếp theo" }
                        $logMsg = "Chuyển bước trong phòng → $stepLabel"
                    } elseif ($action -eq "close") {
                        Set-Prop $target "closed" $true
                        $logMsg = "CEO đánh dấu đã xử lý"
                    } elseif ($action -eq "forward") {
                        Set-Prop $target "substep" 0
                        Set-Prop $target "returned" $false
                        switch ($curStage) {
                            0 {
                                Set-Prop $target "stage" 1
                                $logMsg = "$($target.researcher) gửi CEO chốt key"
                            }
                            1 {
                                if (-not $target.page) {
                                    $defPg = if ($target.market -eq "Nước ngoài") { "US Family Drama Shorts" } else { "VN Phim Gia Đình" }
                                    Set-Prop $target "page" $defPg
                                    Set-Prop $target "pageSlug" (Ensure-FilmPageStructure $defPg ([string]$target.market))
                                }
                                Set-Prop $target "stage" 2
                                $scMode = if ($target.scriptMode) { [string]$target.scriptMode } else { "antigravity_ai" }
                                $launchAllowFallback = ($scMode -eq "instant_auto")
                                Set-Prop $target "autoJobPct" 5
                                if ($launchAllowFallback -or $target.filmPlan -or ($target.script -and ([string]$target.script).Contains(":"))) {
                                    Set-Prop $target "autoJobStatus" "running"
                                    Set-Prop $target "autoJobMsg" "🎬 Đang khởi chạy tự động Xưởng Sản Xuất Phim Việt (5 tài khoản Muse)..."
                                } else {
                                    Set-Prop $target "autoJobStatus" "waiting_ai_script"
                                    Set-Prop $target "autoJobMsg" "🤖 Đã vào hàng đợi — chờ Antigravity AI viết kịch bản chuẩn 4 Skill & tự quay trên Muse..."
                                }
                                $shouldLaunchFilmWorker = $true
                                $logMsg = "CEO duyệt key → Kích hoạt sản xuất phim tự động 100% cho $($target.producer) (Page: $($target.page))"
                            }
                            2 {
                                $vers = [System.Collections.ArrayList]@($target.versions)
                                [void]$vers.Add([PSCustomObject]@{
                                    t        = $nowIso
                                    producer = $target.producer
                                    muse     = $target.muse
                                    draft    = $target.draft
                                    subs     = $target.subs
                                    thumb    = $target.thumb
                                    caption  = $target.caption
                                    rights   = $target.rights
                                })
                                Set-Prop $target "versions" @($vers)
                                Set-Prop $target "stage" 3
                                $logMsg = "$($target.producer) lưu phiên bản $($vers.Count) và gửi Kiểm duyệt"
                            }
                            3 {
                                Set-Prop $target "stage" 4
                                $logMsg = "Kiểm duyệt đạt chuẩn → chuyển sang Phòng Page lên lịch đăng"
                            }
                            4 {
                                if (-not $target.actual) {
                                    $vnNow = [TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([DateTime]::UtcNow, "SE Asia Standard Time")
                                    Set-Prop $target "actual" $vnNow.ToString("yyyy-MM-ddTHH:mm")
                                }
                                # Auto-move clean folder from cho-duyet/ -> da-dang/ upon publishing!
                                if ($target.pageSlug -and $target.itemFolder) {
                                    $srcFolder = Join-Path (Join-Path (Join-Path (Join-Path $PagesRoot $target.pageSlug) "03-noi-dung") "cho-duyet") $target.itemFolder
                                    $dstParent = Join-Path (Join-Path (Join-Path $PagesRoot $target.pageSlug) "03-noi-dung") "da-dang"
                                    $dstFolder = Join-Path $dstParent $target.itemFolder
                                    if (Test-Path $srcFolder) {
                                        if (-not (Test-Path $dstParent)) { New-Item -ItemType Directory -Path $dstParent -Force | Out-Null }
                                        if (Test-Path $dstFolder) { Remove-Item -Recurse -Force $dstFolder }
                                        Move-Item -Path $srcFolder -Destination $dstFolder -Force
                                        Set-Prop $target "folderState" "da-dang"
                                        foreach ($urlField in @("draft", "subs", "thumb")) {
                                            if ($target.$urlField) {
                                                Set-Prop $target $urlField (([string]$target.$urlField) -replace "/cho-duyet/", "/da-dang/")
                                            }
                                        }
                                        foreach ($verItem in @($target.versions)) {
                                            foreach ($urlField in @("draft", "subs", "thumb")) {
                                                if ($verItem -and $verItem.PSObject.Properties[$urlField] -and $verItem.$urlField) {
                                                    Set-Prop $verItem $urlField (([string]$verItem.$urlField) -replace "/cho-duyet/", "/da-dang/")
                                                }
                                            }
                                        }
                                    }
                                }
                                Set-Prop $target "stage" 5
                                $who = if ($target.market -eq "Việt Nam") { "Thủy" } else { "Lan" }
                                $logMsg = "$who xác nhận đã đăng bài trên $($target.page) (đã tự dời thư mục sang ngăn da-dang/)"
                            }
                            5 {
                                Set-Prop $target "stage" 6
                                $logMsg = "Thảo hoàn tất số liệu 72h và gửi báo cáo cho CEO"
                            }
                        }
                    } elseif ($action -eq "back") {
                        Set-Prop $target "substep" 0
                        Set-Prop $target "returned" $true
                        if ($curStage -eq 1) {
                            Set-Prop $target "stage" 0
                            $logMsg = "CEO yêu cầu $($target.researcher) bổ sung nghiên cứu"
                        } elseif ($curStage -eq 3) {
                            Set-Prop $target "stage" 2
                            Set-Prop $target "autoJobStatus" "returned"
                            Set-Prop $target "autoJobMsg" "⚠ Phòng Kiểm duyệt trả sửa: $($target.feedback)"
                            $logMsg = "Phòng Kiểm duyệt trả bản dựng cho $($target.producer) chỉnh sửa"
                        }
                    } elseif ($action -eq "save") {
                        if ($curStage -eq 4) { $logMsg = "Lưu lịch đăng dự kiến" }
                        elseif ($curStage -ge 5) { $logMsg = "Thảo cập nhật số liệu theo dõi" }
                    }

                    [void]$hist.Add([PSCustomObject]@{ t = $nowIso; msg = $logMsg })
                    Set-Prop $target "history" @($hist)
                    Set-Prop $target "rev" ([int]$target.rev + 1)

                    $db.records = @($recs)
                    Save-Db $db

                    if ($shouldLaunchFilmWorker) {
                        Start-MuseFilmWorker $target.id $launchAllowFallback
                    }

                    Send-Json $res @{ id = $target.id; ok = $true }
                    continue
                }

                if ($path -eq "/api/decision" -and $req.HttpMethod -eq "POST") {
                    $nowIso = [DateTime]::UtcNow.ToString("yyyy-MM-ddTHH:mm:ss.fffZ")
                    $id     = [string]$bodyObj.id
                    $data   = $bodyObj.data
                    $recs   = [System.Collections.ArrayList]@($db.records)
                    $target = $recs | Where-Object { $_.id -eq $id } | Select-Object -First 1
                    if (-not $target) {
                        Send-Text $res "Không tìm thấy hồ sơ" 404
                        continue
                    }

                    $dec = [string]$data.decision
                    $dir = [string]$data.direction
                    $newTitle = ([string]$data.title).Trim()
                    Set-Prop $target "decision" $dec
                    Set-Prop $target "direction" $dir

                    $hist = [System.Collections.ArrayList]@($target.history)
                    [void]$hist.Add([PSCustomObject]@{ t = $nowIso; msg = "CEO chốt hướng sau 72h: $dec" })

                    if ($dec -in @("Làm tiếp", "Đổi góc") -and -not $target.childId) {
                        $childId = "HL-" + [guid]::NewGuid().ToString("N").Substring(0,8).ToUpper()
                        $mkt = if ($target.market) { $target.market } else { "Việt Nam" }
                        $resPerson = if ($mkt -eq "Việt Nam") { "Linh" } else { "Vân" }
                        $childRec = [PSCustomObject]@{
                            id           = $childId
                            parentId     = $target.id
                            kind         = "key"
                            rev          = 1
                            stage        = 0
                            title        = if ($newTitle) { $newTitle } else { "$($target.title) | Tập tiếp" }
                            market       = $mkt
                            page         = $target.page
                            pageSlug     = $target.pageSlug
                            filmDuration = if ($target.filmDuration) { $target.filmDuration } else { "short_6" }
                            scriptMode   = if ($target.scriptMode) { $target.scriptMode } else { "antigravity_ai" }
                            researcher   = $resPerson
                            producer     = if ($target.producer) { $target.producer } else { "Hành" }
                            source       = $target.link
                            observed     = [DateTime]::Now.ToString("yyyy-MM-dd")
                            notes        = "Từ báo cáo 72h [$($target.id)] ($dec): $dir"
                            format       = "Video"
                            versions     = @()
                            history      = @([PSCustomObject]@{ t = $nowIso; msg = "Khởi tạo tập tiếp từ quyết định '$dec'" })
                        }
                        Set-Prop $target "childId" $childId
                        $recs.Insert(0, $childRec)
                    }

                    Set-Prop $target "history" @($hist)
                    Set-Prop $target "rev" ([int]$target.rev + 1)
                    $db.records = @($recs)
                    Save-Db $db
                    Send-Json $res @{ id = $target.id; childId = $target.childId; ok = $true }
                    continue
                }

                if ($path -eq "/api/assistant" -and $req.HttpMethod -eq "POST") {
                    $rm  = [int]$bodyObj.room
                    $fid = [string]$bodyObj.id
                    $ans = Build-AiAnswer $db $rm $fid
                    Send-Json $res @{ answer = $ans }
                    continue
                }

                if ($path -eq "/api/hub" -and $req.HttpMethod -eq "POST") {
                    $nowIso = [DateTime]::UtcNow.ToString("yyyy-MM-ddTHH:mm:ss.fffZ")
                    $act = [string]$bodyObj.action

                    if ($act -eq "toggle_strict_auth") {
                        Set-Prop $db "strictAuth" ([bool]$bodyObj.strictAuth)
                        Save-Db $db
                        Send-Json $res @{ ok = $true; strictAuth = $db.strictAuth }
                        continue
                    }

                    if ($act -eq "knock_room") {
                        $rm = [int]$bodyObj.room
                        $caller = if ($bodyObj.caller) { [string]$bodyObj.caller } else { "CEO" }
                        $rmNames = @("CEO & Điều phối","Nghiên cứu","Sản xuất","Kiểm duyệt","Page & Hội nhóm","Dữ liệu & Báo cáo")
                        foreach ($m in $db.meetings) {
                            if ([int]$m.room -eq $rm) { Set-Prop $m "lastKnock" $nowIso }
                        }
                        $nList = [System.Collections.ArrayList]@($db.notifications)
                        $nList.Insert(0, [PSCustomObject]@{
                            id   = "nt-" + [guid]::NewGuid().ToString("N").Substring(0,7)
                            text = "🔔 $caller vừa gõ cửa gọi Phòng $($rmNames[$rm])!"
                            room = $rm
                            read = $false
                            t    = $nowIso
                        })
                        Set-Prop $db "notifications" @($nList | Select-Object -First 30)
                        Save-Db $db
                        Send-Json $res @{ ok = $true }
                        continue
                    }

                    if ($act -eq "toggle_meeting") {
                        $rm = [int]$bodyObj.room
                        $caller = if ($bodyObj.caller) { [string]$bodyObj.caller } else { "CEO" }
                        $rmNames = @("CEO & Điều phối","Nghiên cứu","Sản xuất","Kiểm duyệt","Page & Hội nhóm","Dữ liệu & Báo cáo")
                        $newState = $false
                        foreach ($m in $db.meetings) {
                            if ([int]$m.room -eq $rm) {
                                $newState = -not [bool]$m.active
                                Set-Prop $m "active" $newState
                            }
                        }
                        $nList = [System.Collections.ArrayList]@($db.notifications)
                        $nList.Insert(0, [PSCustomObject]@{
                            id   = "nt-" + [guid]::NewGuid().ToString("N").Substring(0,7)
                            text = if ($newState) { "🎙 $caller đã bật phòng họp trực tuyến tại Phòng $($rmNames[$rm])." } else { "Phòng họp tại Phòng $($rmNames[$rm]) đã kết thúc." }
                            room = $rm
                            read = $false
                            t    = $nowIso
                        })
                        Set-Prop $db "notifications" @($nList | Select-Object -First 30)
                        Save-Db $db
                        Send-Json $res @{ ok = $true; active = $newState }
                        continue
                    }

                    if ($act -eq "save_meeting_link") {
                        $rm = [int]$bodyObj.room
                        foreach ($m in $db.meetings) {
                            if ([int]$m.room -eq $rm) {
                                Set-Prop $m "link" ([string]$bodyObj.link).Trim()
                                if ($bodyObj.topic) { Set-Prop $m "topic" ([string]$bodyObj.topic).Trim() }
                            }
                        }
                        Save-Db $db
                        Send-Json $res @{ ok = $true }
                        continue
                    }

                    if ($act -eq "add_chat") {
                        $rmKey = [string]$bodyObj.room
                        $by = if ($bodyObj.by) { [string]$bodyObj.by } else { "Linh" }
                        $txt = ([string]$bodyObj.text).Trim()
                        if ($txt) {
                            if (-not $db.roomChats) { Set-Prop $db "roomChats" ([PSCustomObject]@{}) }
                            $existing = if ($db.roomChats.PSObject.Properties[$rmKey]) { @($db.roomChats.$rmKey) } else { @() }
                            $cList = [System.Collections.ArrayList]@($existing)
                            [void]$cList.Add([PSCustomObject]@{ by = $by; text = $txt; t = $nowIso })
                            Set-Prop $db.roomChats $rmKey @($cList | Select-Object -Last 40)
                            Save-Db $db
                        }
                        Send-Json $res @{ ok = $true }
                        continue
                    }

                    if ($act -eq "add_comment") {
                        $recId = [string]$bodyObj.recordId
                        $by = if ($bodyObj.by) { [string]$bodyObj.by } else { "Linh" }
                        $txt = ([string]$bodyObj.text).Trim()
                        $rec = @($db.records) | Where-Object { $_.id -eq $recId } | Select-Object -First 1
                        if ($rec -and $txt) {
                            $cmts = [System.Collections.ArrayList]@($rec.comments)
                            [void]$cmts.Add([PSCustomObject]@{ by = $by; text = $txt; t = $nowIso })
                            Set-Prop $rec "comments" @($cmts)
                            Save-Db $db
                        }
                        Send-Json $res @{ ok = $true }
                        continue
                    }

                    if ($act -eq "add_page") {
                        $pgName = ([string]$bodyObj.name).Trim()
                        $pgMkt  = if ($bodyObj.market) { [string]$bodyObj.market } else { "Việt Nam" }
                        $slug   = Ensure-FilmPageStructure $pgName $pgMkt
                        if (-not $slug) {
                            Send-Text $res "Page '$pgName' là kênh tin tức nằm ngoài phạm vi tool sản xuất phim." 400
                            continue
                        }
                        $pList = [System.Collections.ArrayList]@($db.pages)
                        $pList.Insert(0, [PSCustomObject]@{
                            id     = "pg-" + [guid]::NewGuid().ToString("N").Substring(0,6)
                            name   = $pgName
                            slug   = $slug
                            kind   = [string]$bodyObj.kind
                            market = $pgMkt
                            owner  = [string]$bodyObj.owner
                            status = [string]$bodyObj.status
                            url    = [string]$bodyObj.url
                        })
                        Set-Prop $db "pages" @($pList)
                        Save-Db $db
                        Send-Json $res @{ ok = $true; slug = $slug }
                        continue
                    }

                    if ($act -eq "del_page") {
                        $pid = [string]$bodyObj.id
                        Set-Prop $db "pages" @(@($db.pages) | Where-Object { $_.id -ne $pid })
                        Save-Db $db
                        Send-Json $res @{ ok = $true }
                        continue
                    }

                    if ($act -eq "add_eod") {
                        $eList = [System.Collections.ArrayList]@($db.eodReports)
                        $author = [string]$bodyObj.author
                        $eList.Insert(0, [PSCustomObject]@{
                            id       = "eod-" + [guid]::NewGuid().ToString("N").Substring(0,6)
                            author   = $author
                            room     = [int]$bodyObj.room
                            date     = [DateTime]::Now.ToString("yyyy-MM-dd")
                            done     = ([string]$bodyObj.done).Trim()
                            blockers = ([string]$bodyObj.blockers).Trim()
                            plan     = ([string]$bodyObj.plan).Trim()
                            ack      = $false
                            t        = $nowIso
                        })
                        Set-Prop $db "eodReports" @($eList)
                        $nList = [System.Collections.ArrayList]@($db.notifications)
                        $nList.Insert(0, [PSCustomObject]@{
                            id   = "nt-" + [guid]::NewGuid().ToString("N").Substring(0,7)
                            text = "📋 $author vừa nộp Báo cáo cuối ngày chờ CEO xem."
                            room = 0
                            read = $false
                            t    = $nowIso
                        })
                        Set-Prop $db "notifications" @($nList | Select-Object -First 30)
                        Save-Db $db
                        Send-Json $res @{ ok = $true }
                        continue
                    }

                    if ($act -eq "ack_eod") {
                        $eid = [string]$bodyObj.id
                        foreach ($er in $db.eodReports) {
                            if ($er.id -eq $eid) { Set-Prop $er "ack" $true }
                        }
                        Save-Db $db
                        Send-Json $res @{ ok = $true }
                        continue
                    }

                    if ($act -eq "add_doc") {
                        $dList = [System.Collections.ArrayList]@($db.docs)
                        $dList.Insert(0, [PSCustomObject]@{
                            id       = "doc-" + [guid]::NewGuid().ToString("N").Substring(0,6)
                            category = ([string]$bodyObj.category).Trim()
                            title    = ([string]$bodyObj.title).Trim()
                            content  = ([string]$bodyObj.content).Trim()
                        })
                        Set-Prop $db "docs" @($dList)
                        Save-Db $db
                        Send-Json $res @{ ok = $true }
                        continue
                    }

                    if ($act -eq "del_doc") {
                        $did = [string]$bodyObj.id
                        Set-Prop $db "docs" @(@($db.docs) | Where-Object { $_.id -ne $did })
                        Save-Db $db
                        Send-Json $res @{ ok = $true }
                        continue
                    }

                    if ($act -eq "mark_notifs_read") {
                        foreach ($nt in $db.notifications) {
                            Set-Prop $nt "read" $true
                        }
                        Save-Db $db
                        Send-Json $res @{ ok = $true }
                        continue
                    }
                }

                Send-Text $res "API không tồn tại" 404
                continue
            }

            # Static files
            $relPath = if ($path -eq "/" -or $path -eq "") { "index.html" } else { $path.TrimStart("/") }
            $relPath = $relPath -replace "/", "\"
            if ($relPath -eq "office.webp") { $relPath = "office.jpg" }
            if ($relPath -eq "luong-ban-giao.webp") { $relPath = "luong-ban-giao.png" }

            $fullPath = [System.IO.Path]::GetFullPath((Join-Path $PublicDir $relPath))
            if (-not $fullPath.StartsWith([System.IO.Path]::GetFullPath($PublicDir)) -or -not (Test-Path $fullPath -PathType Leaf)) {
                Send-Text $res "404 Not Found" 404
                continue
            }
            Send-StaticOrMediaFile $req $res $fullPath
        } catch {
            try { Send-Text $res ("Lỗi máy chủ: " + $_.Exception.Message) 500 } catch {}
        }
    }
} finally {
    $listener.Stop()
    $listener.Close()
}
