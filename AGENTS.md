# AGENTS.md — Quy tắc vận hành Văn phòng ảo HQ (`03-halichi-group-office-hq` · v4.0)

Chủ dự án: **Ethan (Phạm Tuấn Vũ)**.
- **Nguyên tắc giao tiếp bắt buộc với Chủ dự án:** Nói chuyện bằng ngôn ngữ đời thường, dễ hiểu tuyệt đối như với người không rành công nghệ. Chủ dự án chỉ đưa định hướng/yêu cầu; AI tự lo trọn gói 100% phần kỹ thuật phía sau, tuyệt đối không bắt Chủ dự án gõ lệnh phức tạp hay đọc thuật ngữ code (`API`, `endpoint`, `port`, `PID`, `PowerShell`...). **Khi nhắc đến tập phim hoặc ý tưởng, luôn gọi thẳng bằng Tên ý tưởng / Tên phim dễ hiểu, tuyệt đối không đọc mã kỹ thuật kiểu `HL-xxxxxxxx` khi nói chuyện với Chủ dự án.** Khi cần Chủ dự án bấm gì trên màn hình, chỉ dẫn bằng thao tác mắt thấy tay bấm đơn giản nhất. **Khi chưa rõ ý hoặc chưa chắc chắn vấn đề Chủ dự án nêu ra, bắt buộc hỏi lại để chốt đúng vấn đề trước — tuyệt đối không đoán mò/tự suy diễn; chỉ sau khi đã chắc vấn đề mới tìm nguyên nhân và đưa giải pháp.** Phản biện ngắn gọn, rõ ràng (`[Chắc]` / `[Khả năng cao]` / `[Giả thuyết]`), luôn kèm phương án làm sẵn.

---

## 1. Lệnh nhanh `"cập nhật code"` trên máy Team
Khi thành viên gõ **"cập nhật code"** (`cap nhat code`, `update code`, `pull code`), thực hiện tuần tự tại thư mục gốc repo này:

1. **Kéo code + Bộ nhớ & Wiki mới nhất từ Git**:
   ```powershell
   git pull --rebase --autostash origin main
   ```
2. **Cài đặt & đồng bộ môi trường Python (không chặn `pause`)**:
   ```powershell
   .\Cai-Dat-Moi-Truong.bat --auto
   ```
3. **Làm mới tiến trình Máy Chủ cổng `8787` (hoặc kiểm tra kết nối từ Máy Con)**:
   ```powershell
   if (Test-Path ".\config.client.json") {
       python .\backend\hq_remote_cli.py status
   } else {
       $oldConn = Get-NetTCPConnection -LocalPort 8787 -State Listen -ErrorAction SilentlyContinue
       if ($oldConn) {
           foreach ($pid8787 in ($oldConn | Select-Object -ExpandProperty OwningProcess -Unique)) {
               Stop-Process -Id $pid8787 -Force -ErrorAction SilentlyContinue
           }
           Start-Sleep -Milliseconds 1200
       }
       $stillUp = Get-NetTCPConnection -LocalPort 8787 -State Listen -ErrorAction SilentlyContinue
       if (-not $stillUp) {
           .\Chay-May-Chu-Trung-Tam.bat --background
           Start-Sleep -Milliseconds 1500
       }
       Start-Process "http://localhost:8787"
   }
   ```
4. Kiểm tra `http://localhost:8787/api/cloud-sync` (hoặc URL Máy Chủ từ `config.client.json`) trả về HTTP `200` và báo ngắn gọn kết quả.

---

## 2. Kiến trúc 6 Phòng × 14 Nhân sự AI Độc lập (`1 — 2 — 6 — 2 — 2 — 1`)
Tuyệt đối loại trừ kênh tin tức `tin-nay-nghia-la-gi` (`@tinnaynghialagi`) khỏi mọi luồng Phim AI, Bộ nhớ 3 Tầng và Tủ sách Wiki.

| Phòng | Nhân sự (`key` — Tên hiển thị) | Vai trò & Trạm (`stage` / `substep`) |
|---|---|---|
| **Phòng 0 — Điều hành** | `linh` (**Linh CEO** / Giao diện AI: **Trợ lý Điều phối AI**) | Tổng Đạo diễn · Phản biện Concept (`stage 1 → 2`) & Chốt Series 72h (`stage 6`) |
| **Phòng 1 — Nghiên cứu** | `minh` (**Minh Xu hướng Việt**), `van` (**Vân Xu hướng Ngoại**) | Giải phẫu 14 yếu tố & Lên Concept nguyên gốc 100% (`stage 0 → 1`) |
| **Phòng 2 — Sản xuất 9:16** | `hanh` (**Hạnh Biên kịch Việt** · `substep 0` VN)<br/>`khoi` (**Khôi Biên kịch Mỹ** · `substep 0` US)<br/>`vu` (**Đức Đạo diễn 180°** · `substep 1`)<br/>`nhi` (**Nhi Mỹ thuật** · `substep 2`)<br/>`tuan` (**Kiên Quay AI** · `substep 3`)<br/>`chi` (**Chi Hậu kỳ** · `substep 4`) | Dây chuyền 5 trạm tự động bàn giao & phản biện nội bộ (`stage 2`: Kịch bản 5 nhịp → Shotlist 20 cảnh trục `180°` → Khóa DNA & Safe Zone → Muse I2V & Giọng Hz → Dựng `-14 LUFS`) |
| **Phòng 3 — Kiểm duyệt** | `an` (**An Kiểm duyệt Kỹ thuật**), `linhcute` (**Linh Cute Kiểm duyệt BKT**) | Hội ý kiểm chéo 2 cổng: Kỹ thuật (`9:16`, Safe Zone, Audio RMS, SRT) + Chính sách xanh BKT (`stage 3 → 4` hoặc trả sửa đúng `substep 0..4`) |
| **Phòng 4 — Vận hành Page** | `thuy` (**Thủy Page Việt**), `lan` (**Lan Page Ngoại**) | Lên lịch Giờ vàng VN / US EST-PST & bàn giao thư mục `da-dang/` (`stage 4 → 5`) |
| **Phòng 5 — Số liệu** | `thao` (**Thảo Số liệu**) | Đo Retention 24h/72h (`3s Hook Rate`, `15s Drop-off`, `Completion Rate`) trình CEO (`stage 5 → 6`) |

---

## 3. Bản đồ Phân khu Kỹ thuật (v4.0 — Zalo Chat + Javis-OS Tool Hub + 4 Ghế Chỉ Huy)
- `backend/app.py`: Máy chủ trung tâm Python (`aiohttp` + SQLite WAL `data/office.db` + WebSocket `/ws` cổng `8787`).
- `backend/server_watchdog.py`: Trình giám sát bất tử `24/7` kèm tự động `hot-reload` khi code `backend/*.py` thay đổi sau `git pull`.
- `backend/ai_staff_dispatcher.py`: Bộ điều phối ca trực & chuyền trạm tự động 14 Nhân sự AI (`status`, `profiles`, `run --person / --room / --all`).
- `backend/core/`:
  - `rules.py`, `auth_roles.py` & `database.py`: Luật phân quyền 4 Ghế Chỉ Huy (`local_console`, `human_ceo`, `human_cto`, `human_producer`, `human_qa`), kho SQLite WAL và định tuyến trả sửa thông minh `resolve_qa_rework_target`.
  - `javis_chat_hub.py`: Bộ định tuyến hội thoại kiểu Javis-OS (`POST /api/chat/send`) thực thi công cụ thật (giao phim, đẩy quay, duyệt cổng, dạy Bộ nhớ, `/status`, `/pull`) và trả `actionCard` trực tuyến.
  - `memory_manager.py` & `wiki_vault.py`: Bộ nhớ Sống 3 Tầng (`bo-nho/`, FTS5) + Tủ sách Obsidian 1-hop (`tri-thuc/`).
  - `brain_sync.py`: Tự động `git pull` (5 phút/lần) và `git push` (debounce 30s) riêng 2 thư mục `bo-nho/` & `tri-thuc/` (`0` token AI).
  - `agy_engine.py`: Bộ gọi AI thuê bao `agy.exe` (`0đ` phí API lẻ), tự động tiêm kỹ năng từ `.agents/skills/*/SKILL.md`.
  - `room_bus.py`: Bộ đàm đối thoại `@mention` & hội ý đa nhân sự trong `roomChats` (khóa cứng tối đa `2 vòng` phản biện/lượt để chống lặp vô hạn).
  - `tunnel_manager.py`: Quản lý đường truyền Team Realtime qua Cloudflare Tunnel (`cloudflared`) kèm lớp bảo vệ **Mã PIN Văn phòng**.
  - `telegram_bridge.py`: Cầu nối Bot Telegram báo tin & duyệt bài 1 chạm từ điện thoại (`stage 1`, `stage 3`, `stage 6`), lưu khóa mật cục bộ tại `config.local.json` (`.gitignore`).
  - `voiceprint_gate.py`: Phễu kiểm duyệt tự động 2 tầng (`2-Stage Adaptive QA Funnel`), Sổ cái giọng gốc xuyên tập (`Series Voiceprint Registry`), đo trôi nền `LAB Drift` và cân bằng phổ `8-Band Spectral Formant EQ`.
- `.agents/skills/`: 9 bộ kỹ năng làm phim ngắn 9:16 đóng gói sẵn theo repo.
- `public/` & `docs/`: Giao diện Không gian Chat Điều Hành kiểu Zalo 3 cột + Bảng Dây Chuyền 6 Trạm + Ngăn Quản Trị Hệ Thống CTO. Mọi chỉnh sửa ở `public/` bắt buộc chạy `python backend/sync_docs.py` để đồng bộ sang `docs/`.

---

## 4. Điều phối Đa Nhân sự & Mô hình 1 Máy Chủ + 4 Ghế Chỉ Huy (v4.0)
1. Đọc skill `.agents/skills/dieu-hanh-nhan-su-van-phong-ao/SKILL.md` trước khi điều phối liên phòng.
2. **Phân biệt Máy Chủ vs Máy Con**:
   - **Trên Máy Con từ xa (có tệp `config.client.json` tạo bởi `Ket-Noi-May-Con.bat`)**: Không khởi chạy `app.py` cục bộ. Mọi lệnh từ cửa sổ Antigravity bắn thẳng về Máy Chủ Trung Tâm qua `python backend/hq_remote_cli.py` (`status`, `zalo`, `cto-ops`, `create-key`, `chat`, `run-staff`, `enqueue-render`, `approve`, `reject`, `metrics`, `decision-72h`), tuân thủ đúng quyền của 4 Mã PIN Vai trò (`ctoPin`: GĐ Công nghệ Vũ · Full Root từ xa, `ceoPin`: Linh CEO, `producerPin`: GĐ Sản xuất Tuân, `qaPin`: Kiểm duyệt & Vận hành).
   - **Trên Máy Chủ Trung Tâm (`Chay-May-Chu-Trung-Tam.bat`)**: Điều hành trực tiếp qua `http://localhost:8787/` (Ghế 1: Chủ tịch) hoặc CLI nội bộ (`python backend/ai_staff_dispatcher.py run --room 2 --no-muse`).

---

## 5. Vòng Lặp 5 Bước Tự Tiến Hóa Hệ Thống & Kỷ Luật `0%` File Rác (Bắt buộc)
Mỗi khi phát hiện bất kỳ lỗi nào trong sản xuất hoặc vận hành, tuyệt đối không vá tay một lần rồi bỏ qua mà bắt buộc khép kín đủ **5 bước**:
1. **Tìm nguyên nhân (`Telemetry`)**: Đo bằng số học thực tế (`Voiceprint Cosine`, `Centroid Hz`, `Formant F2/F3`, `RMS 50ms`, `LAB Drift`).
2. **Giải pháp (`Root Fix`)**: Triệt tiêu tận gốc cơ chế sinh lỗi ở Prompt / Bố cục / Hậu kỳ.
3. **Đúc kết kinh nghiệm (`Rule`)**: Lưu quy tắc kèm ngưỡng số cụ thể vào Bộ nhớ 3 Tầng (`bo-nho/chung/vong-lap-5-buoc-toi-uu.md` & `bo-nho/rieng/<ten>/bai-hoc.md`, chuẩn UTF-8 trực tiếp).
4. **Đưa vào triển khai thực tế (`Code Gate + Single Master`)**:
   - Nhúng thẳng thành cổng tự động trong `backend/core/` (như Phễu 2 Tầng `voiceprint_gate.py`: mặc định `3 đúp` cho `Cảnh 01 Hook` + cảnh mở giọng mới; quét tự động `20/20` cảnh, cảnh nào `< 0.982` tự bắn bù `3 đúp` + áp `8-Band Formant EQ` toàn tập).
   - **Cấm để file rác**: Bản sửa sau khi đạt QA bắt buộc ghi đè trực tiếp lên file chuẩn duy nhất (`*_Master.mp4`, `*.srt`) và xóa sạch `100%` bản lỗi cũ (`_v2`, `_v3`, `concat_no_bgm`, take ứng viên bị loại).
5. **Tiếp tục tối ưu (`Verify & Tighten`)**: Đối chiếu chỉ số `Trước vs Sau` và kế thừa Sổ cái `refs/voiceprints/` sang các tập kế tiếp.
