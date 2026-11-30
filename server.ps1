param(
    [int]$Port = 8787
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$RootDir   = Split-Path -Parent $MyInvocation.MyCommand.Path
$PublicDir = Join-Path $RootDir "public"
$DataFile  = Join-Path (Join-Path $RootDir "data") "db.json"

function Load-Db {
    $raw = [System.IO.File]::ReadAllText($DataFile, [System.Text.Encoding]::UTF8)
    return ($raw | ConvertFrom-Json)
}

function Save-Db($db) {
    $json = $db | ConvertTo-Json -Depth 20
    [System.IO.File]::WriteAllText($DataFile, $json, (New-Object System.Text.UTF8Encoding($false)))
}

function Get-MimeType([string]$ext) {
    switch ($ext.ToLowerInvariant()) {
        ".html" { return "text/html; charset=utf-8" }
        ".css"  { return "text/css; charset=utf-8" }
        ".js"   { return "text/javascript; charset=utf-8" }
        ".json" { return "application/json; charset=utf-8" }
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
    $json = $obj | ConvertTo-Json -Depth 20 -Compress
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
                       "• Trạng thái: $(if ($r.closed) { 'Đã xử lý xong' } else { 'Đang chờ Linh xử lý' })`n" +
                       "• Khuyến nghị AI: Kiểm tra chứng từ/nguồn đính kèm, xác nhận người chịu trách nhiệm thực thi và chốt hướng xử lý dứt điểm trong ngày để tránh tồn đọng tại bàn CEO."
            }
            $stageIdx = [int]$r.stage
            $mkt = if ($r.market) { $r.market } else { "Việt Nam" }
            switch ($stageIdx) {
                0 {
                    return "🔎 TRỢ LÝ AI NGHIÊN CỨU — [$($r.id)] $($r.title)`n" +
                           "• Thị trường: $mkt | Người nghiên cứu: $($r.researcher)`n" +
                           "• Đánh giá tín hiệu: $(if ($r.notes) { $r.notes } else { 'Chưa ghi chi tiết tín hiệu xu hướng — nên bổ sung lý do bài gốc thu hút bình luận/chia sẻ.' })`n" +
                           "• Góc triển khai nguyên gốc đề xuất:`n" +
                           "  1. Hook 3 giây đầu: Đặt tình huống đời thực sát với khán giả $mkt thay vì copy cấu trúc bài mẫu.`n" +
                           "  2. Tư liệu: Ưu tiên cảnh tự quay / hình ảnh tự tạo để Linh Cute duyệt bản quyền nhanh.`n" +
                           "  3. Hành động tiếp theo: Bổ sung đủ link nguồn tham chiếu và bấm 'Gửi Linh chốt key'."
                }
                1 {
                    $sxStaff = @($staffRooms[2])
                    $idleSx = @($sxStaff | Where-Object {
                        $nm = $_.name
                        -not ($records | Where-Object { $_.kind -ne 'issue' -and [int]$_.stage -eq 2 -and $_.producer -eq $nm })
                    } | ForEach-Object { $_.name })
                    $suggestProducer = if ($idleSx.Count -gt 0) { "Ưu tiên giao cho $($idleSx -join ' hoặc ') (hiện đang rảnh ghế tại phòng Sản xuất)" } else { "Giao cho Hành (video chính) hoặc điều phối theo tiến độ" }
                    return "👑 TRỢ LÝ AI CHỐT KEY CHO LINH — [$($r.id)] $($r.title)`n" +
                           "• Nguồn nghiên cứu: $($r.researcher) ($mkt) | Ngày ghi nhận: $($r.observed)`n" +
                           "• Điều phối nhân sự tối ưu: $suggestProducer.`n" +
                           "• Gợi ý yêu cầu đầu ra khi giao việc: Nêu rõ thời lượng (45–60s), tỷ lệ khung hình (9:16 hoặc 16:9), số lượng cảnh minh họa và thông điệp kết bài trước khi bấm 'Linh duyệt và giao sản xuất'."
                }
                2 {
                    return "🎬 TRỢ LÝ AI SẢN XUẤT — [$($r.id)] $($r.title)`n" +
                           "• Phụ trách: $($r.producer) | Thị trường: $mkt`n" +
                           "• Khung kịch bản 4 phân cảnh gợi ý:`n" +
                           "  - Cảnh 1 (0–3s): Câu hỏi/hình ảnh mở đầu gây tò mò trực diện về '$($r.title)'.`n" +
                           "  - Cảnh 2 (3–18s): Diễn biến chi tiết / quá trình thực tế góc nhìn cận cảnh.`n" +
                           "  - Cảnh 3 (18–40s): Điểm nhấn cảm xúc hoặc phát hiện thú vị nhất.`n" +
                           "  - Cảnh 4 (40–50s): Kết mở gợi bình luận tự nhiên cho Page $mkt.`n" +
                           "• Checklist trước khi gửi Linh Cute: $(if ($r.draft) {'✓ Đã có bản dựng'} else {'⚠ Thiếu link bản dựng'}), $(if ($r.caption) {'✓ Đã có caption'} else {'⚠ Thiếu caption'}), $(if ($r.rights) {'✓ Đã ghi nguồn tư liệu'} else {'⚠ Cần ghi rõ quyền sử dụng tư liệu'})."
                }
                3 {
                    return "🛡️ TRỢ LÝ AI KIỂM DUYỆT — [$($r.id)] $($r.title)`n" +
                           "• Đối chiếu hồ sơ: $(if ($r.draft) {'Đã đính kèm bản dựng'} else {'Chưa có link bản dựng'}) | Số phiên bản đã nộp: $(@($r.versions).Count)`n" +
                           "• Điểm cần Linh Cute rà kỹ:`n" +
                           "  1. Phụ đề 5 giây đầu có khớp âm thanh và không sai chính tả không.`n" +
                           "  2. Tư liệu ($($r.rights)) có đảm bảo nguyên gốc, không dính watermark nền tảng khác không.`n" +
                           "  3. Nếu trả sửa, hãy ghi rõ mốc giây (VD: 00:08–00:14) để $($r.producer) xử lý nhanh trong 1 vòng."
                }
                4 {
                    $who = if ($mkt -eq "Việt Nam") { "Thủy" } else { "Lan" }
                    return "📣 TRỢ LÝ AI VẬN HÀNH PAGE — [$($r.id)] $($r.title)`n" +
                           "• Phụ trách đăng: $who ($mkt)`n" +
                           "• Khung giờ vàng đề xuất: $(if ($mkt -eq 'Việt Nam') {'11:30–12:30 hoặc 19:30–21:00 (giờ VN)'} else {'20:00–22:30 theo múi giờ tệp khán giả mục tiêu'}).`n" +
                           "• Lưu ý bàn giao sang Thảo: Ngay sau khi đăng bài thực tế, nhớ điền đủ 'Link bài đã đăng' và 'Giờ đăng thực tế' để hệ thống tự tính mốc đo 24h & 72h chính xác."
                }
                default {
                    return "📊 TRỢ LÝ AI DỮ LIỆU 24H/72H — [$($r.id)] $($r.title)`n" +
                           "• Mốc 24h: $(if ($null -ne $r.v24) {"$($r.v24) xem / $($r.e24) tương tác"} else {'Chưa nhập số liệu'})`n" +
                           "• Mốc 72h: $(if ($null -ne $r.v72) {"$($r.v72) xem / $($r.e72) tương tác"} else {'Chưa nhập số liệu'})`n" +
                           "• Khuyến nghị cho Linh & Thảo: Đối chiếu tỷ lệ tương tác/lượt xem với trung bình cùng Page. Nếu đà tăng trưởng 24h→72h > 35%, đề xuất 'Làm tiếp Bài 02' để khai thác chuỗi key."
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
           "• Bức tranh luồng công việc toàn văn phòng hiện tại:`n" +
           "  - Nghiên cứu: $s0 key | Chờ Linh duyệt: $($s1 + $s6) hồ sơ | Sản xuất: $s2 bài`n" +
           "  - Kiểm duyệt: $s3 bài | Lên lịch Page: $s4 bài | Đo 24h/72h: $s5 bài`n" +
           "• Nhận định điểm nghẽn & điều phối:`n" +
           "  1. $(if ($s1 + $s6 -gt 0) {"Có $($s1 + $s6) hồ sơ đang chờ Chị Linh phê duyệt để đẩy sang Sản xuất / Nghiên cứu vòng mới."} else {"Bàn CEO hiện thông thoáng, không có hồ sơ tồn đọng chờ duyệt."})`n" +
           "  2. $(if ($s3 -eq 0 -and $s4 -eq 0 -and $s5 -eq 0) {"Các phòng Kiểm duyệt, Page & Hội nhóm, Dữ liệu đang rảnh ghế — nên ưu tiên chốt nhanh các key ở Nghiên cứu & Sản xuất để lấp đầy đường ống đăng bài."} else {"Đường ống hạ nguồn (Kiểm duyệt → Đăng bài → Đo lường) đang vận hành tích cực."})"
}

$listener = New-Object System.Net.HttpListener
$prefix = "http://localhost:$Port/"
$listener.Prefixes.Add($prefix)
$listener.Start()

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  HALICHI GROUP - VAN PHONG AO DANG CHAY TAI:" -ForegroundColor Green
Write-Host "  $prefix" -ForegroundColor Yellow
Write-Host "==========================================================" -ForegroundColor Cyan

try {
    while ($listener.IsListening) {
        $ctx = $listener.GetContext()
        $req = $ctx.Request
        $res = $ctx.Response
        try {
            $path = $req.Url.AbsolutePath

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
                    Send-Json $res @{
                        records       = @($db.records)
                        staff         = @($db.staff)
                        roles         = $db.roles
                        strictAuth    = [bool]$db.strictAuth
                        accounts      = if ($db.accounts) { @($db.accounts) } else { @() }
                        pages         = if ($db.pages) { @($db.pages) } else { @() }
                        meetings      = if ($db.meetings) { @($db.meetings) } else { @() }
                        eodReports    = if ($db.eodReports) { @($db.eodReports) } else { @() }
                        docs          = if ($db.docs) { @($db.docs) } else { @() }
                        roomChats     = if ($db.roomChats) { $db.roomChats } else { @{} }
                        notifications = if ($db.notifications) { @($db.notifications) } else { @() }
                    }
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
                            "Việt | Video | Câu chuyện học viên xây Page từ con số 0 | Bài 01",
                            "Ngoại | Reel | Mẹo dọn nhà thông minh kiểu Nhật | Bài 01",
                            "Việt | Video | Hậu trường một ngày quay dựng bằng Muse | Bài 01",
                            "Việt | Video | Bí quyết giữ chân người xem 3 giây đầu | Bài 01",
                            "Ngoại | Video | Hành trình giải cứu mèo hoang cảm động | Bài 01",
                            "Việt | Video | Làng nghề làm nón lá truyền thống | Bài 01"
                        )
                        $mkt = if ($targetRoom -in @(1, 4)) { "Nước ngoài" } else { "Việt Nam" }
                        $resWho = if ($mkt -eq "Việt Nam") { "Linh" } else { "Vân" }
                        $seedRec = [PSCustomObject]@{
                            id         = $seedId
                            sample     = $true
                            kind       = "key"
                            rev        = 1
                            stage      = $st
                            substep    = 0
                            title      = $titlesByRoom[$targetRoom]
                            market     = $mkt
                            researcher = $resWho
                            producer   = if ($targetRoom -eq 2) { "Tuân" } else { "Hành" }
                            source     = "https://example.com/nguon-tham-chieu"
                            observed   = $vnDate
                            notes      = "Hồ sơ mẫu tạo nhanh để chạy thử luồng nội bộ của " + @(
                                "Phòng CEO & Điều phối",
                                "Phòng Nghiên cứu",
                                "Phòng Sản xuất",
                                "Phòng Kiểm duyệt",
                                "Phòng Page & Hội nhóm",
                                "Phòng Dữ liệu & Báo cáo"
                            )[$targetRoom] + "."
                            script     = if ($st -ge 2) { "Cảnh 1: Hook câu hỏi mở đầu (0-3s)`nCảnh 2: Minh họa thực tế cận cảnh (3-25s)`nCảnh 3: Kết bài & kêu gọi bình luận (25-45s)" } else { "" }
                            draft      = if ($st -ge 3) { "https://example.com/ban-dung-v1.mp4" } else { "" }
                            subs       = if ($st -ge 3) { "https://example.com/phu-de-v1.srt" } else { "" }
                            caption    = if ($st -ge 3) { "Bạn ấn tượng nhất với khoảnh khắc nào trong video này? Chia sẻ cùng tụi mình nhé!" } else { "" }
                            rights     = if ($st -ge 3) { "Tư liệu tự quay kết hợp hình minh họa Muse nguyên gốc 100%" } else { "" }
                            page       = if ($st -ge 5) { "Halichi Stories VN" } else { "" }
                            format     = "Video"
                            link       = if ($st -ge 5) { "https://example.com/bai-da-dang-tren-page" } else { "" }
                            actual     = if ($st -ge 5) { $vnDateTime } else { "" }
                            versions   = if ($st -ge 3) { @([PSCustomObject]@{ t = $nowIso; producer = "Hành"; draft = "https://example.com/ban-dung-v1.mp4"; subs = "https://example.com/phu-de-v1.srt"; caption = "Bản dựng v1" }) } else { @() }
                            history    = @([PSCustomObject]@{ t = $nowIso; msg = "Khởi tạo hồ sơ chạy thử trực tiếp tại phòng" })
                        }
                        $recs.Insert(0, $seedRec)
                        $db.records = @($recs)
                        Save-Db $db
                        Send-Json $res @{ id = $seedId; ok = $true }
                        continue
                    }

                    if (-not $id) {
                        $newId = "HL-" + [guid]::NewGuid().ToString("N").Substring(0,8)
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
                            $newRec = [PSCustomObject]@{
                                id         = $newId
                                kind       = "key"
                                rev        = 1
                                stage      = 0
                                title      = ([string]$data.title).Trim()
                                market     = $mkt
                                researcher = $resName
                                producer   = "Hành"
                                source     = [string]$data.source
                                observed   = [string]$data.observed
                                notes      = [string]$data.notes
                                deadline   = [string]$data.deadline
                                versions   = @()
                                history    = @([PSCustomObject]@{ t = $nowIso; msg = "Tạo hồ sơ key tại phòng Nghiên cứu ($resName)" })
                            }
                            # Auto-add new researcher to Room 1 if not present yet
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

                    $hist = [System.Collections.ArrayList]@($target.history)
                    $curStage = if ($target.kind -eq "issue") { 0 } else { [int]$target.stage }
                    $logMsg = "Cập nhật hồ sơ"

                    if ($action -eq "substep") {
                        $stepLabel = if ($data.stepName) { [string]$data.stepName } else { "Bước tiếp theo" }
                        $logMsg = "Chuyển bước trong phòng → $stepLabel"
                    } elseif ($action -eq "close") {
                        Set-Prop $target "closed" $true
                        $logMsg = "Linh đánh dấu đã xử lý"
                    } elseif ($action -eq "forward") {
                        Set-Prop $target "substep" 0
                        Set-Prop $target "returned" $false
                        switch ($curStage) {
                            0 {
                                Set-Prop $target "stage" 1
                                $logMsg = "$($target.researcher) gửi Linh chốt key"
                            }
                            1 {
                                Set-Prop $target "stage" 2
                                $logMsg = "Linh duyệt key và giao sản xuất cho $($target.producer)"
                            }
                            2 {
                                $vers = [System.Collections.ArrayList]@($target.versions)
                                [void]$vers.Add([PSCustomObject]@{
                                    t        = $nowIso
                                    producer = $target.producer
                                    muse     = $target.muse
                                    draft    = $target.draft
                                    subs     = $target.subs
                                    caption  = $target.caption
                                    rights   = $target.rights
                                })
                                Set-Prop $target "versions" @($vers)
                                Set-Prop $target "stage" 3
                                $logMsg = "$($target.producer) lưu phiên bản $($vers.Count) và gửi Kiểm duyệt"
                            }
                            3 {
                                Set-Prop $target "stage" 4
                                $logMsg = "Linh Cute duyệt nội dung chuyển sang Lên lịch đăng"
                            }
                            4 {
                                if (-not $target.actual) {
                                    $vnNow = [TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([DateTime]::UtcNow, "SE Asia Standard Time")
                                    Set-Prop $target "actual" $vnNow.ToString("yyyy-MM-ddTHH:mm")
                                }
                                Set-Prop $target "stage" 5
                                $who = if ($target.market -eq "Việt Nam") { "Thủy" } else { "Lan" }
                                $logMsg = "$who xác nhận đã đăng bài trên $($target.page)"
                            }
                            5 {
                                Set-Prop $target "stage" 6
                                $logMsg = "Thảo hoàn tất số liệu 72h và gửi báo cáo cho Linh"
                            }
                        }
                    } elseif ($action -eq "back") {
                        Set-Prop $target "substep" 0
                        Set-Prop $target "returned" $true
                        if ($curStage -eq 1) {
                            Set-Prop $target "stage" 0
                            $logMsg = "Linh yêu cầu $($target.researcher) bổ sung nghiên cứu"
                        } elseif ($curStage -eq 3) {
                            Set-Prop $target "stage" 2
                            $logMsg = "Linh Cute trả bản dựng cho $($target.producer) chỉnh sửa"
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
                    [void]$hist.Add([PSCustomObject]@{ t = $nowIso; msg = "Linh chốt hướng sau 72h: $dec" })

                    if ($dec -in @("Làm tiếp", "Đổi góc") -and -not $target.childId) {
                        $childId = "HL-" + [guid]::NewGuid().ToString("N").Substring(0,8)
                        $mkt = if ($target.market) { $target.market } else { "Việt Nam" }
                        $resPerson = if ($mkt -eq "Việt Nam") { "Linh" } else { "Vân" }
                        $childRec = [PSCustomObject]@{
                            id         = $childId
                            parentId   = $target.id
                            kind       = "key"
                            rev        = 1
                            stage      = 0
                            title      = if ($newTitle) { $newTitle } else { "$($target.title) | Bài tiếp" }
                            market     = $mkt
                            researcher = $resPerson
                            producer   = if ($target.producer) { $target.producer } else { "Hành" }
                            source     = $target.link
                            observed   = [DateTime]::Now.ToString("yyyy-MM-dd")
                            notes      = "Từ báo cáo 72h [$($target.id)] ($dec): $dir"
                            versions   = @()
                            history    = @([PSCustomObject]@{ t = $nowIso; msg = "Khởi tạo bài mới từ quyết định '$dec' của Linh" })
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
                        $caller = if ($bodyObj.caller) { [string]$bodyObj.caller } else { "Linh" }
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
                        $caller = if ($bodyObj.caller) { [string]$bodyObj.caller } else { "Linh" }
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
                        $pList = [System.Collections.ArrayList]@($db.pages)
                        $pList.Insert(0, [PSCustomObject]@{
                            id     = "pg-" + [guid]::NewGuid().ToString("N").Substring(0,6)
                            name   = ([string]$bodyObj.name).Trim()
                            kind   = [string]$bodyObj.kind
                            market = [string]$bodyObj.market
                            owner  = [string]$bodyObj.owner
                            status = [string]$bodyObj.status
                            url    = [string]$bodyObj.url
                        })
                        Set-Prop $db "pages" @($pList)
                        Save-Db $db
                        Send-Json $res @{ ok = $true }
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
                            text = "📋 $author vừa nộp Báo cáo cuối ngày chờ Linh xem."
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

            $ext = [System.IO.Path]::GetExtension($fullPath)
            $res.ContentType = Get-MimeType $ext
            $fileInfo = New-Object System.IO.FileInfo($fullPath)
            $totalLen = $fileInfo.Length
            $res.Headers["Accept-Ranges"] = "bytes"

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
        } catch {
            try { Send-Text $res ("Lỗi máy chủ: " + $_.Exception.Message) 500 } catch {}
        }
    }
} finally {
    $listener.Stop()
    $listener.Close()
}
