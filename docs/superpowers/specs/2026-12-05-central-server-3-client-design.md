# Thiết Kế Hệ Thống: 1 Máy Chủ Trung Tâm + 3 Máy Con Điều Khiển Từ Xa (`HALICHI OFFICE HQ v2.3`)

- **Ngày lập**: `2026-12-05`
- **Chủ dự án**: **AN0N / Ethan (Phạm Tuấn Vũ)**
- **Quy mô vận hành**: `1 Máy Chủ Trung Tâm (PC để bàn chạy 24/7)` + `3 Máy Con từ xa (Team 3 người)`
- **Phạm vi**: Kiến trúc Máy Chủ — Máy Con, Đường truyền đa mạng (Văn phòng & Ở nhà), Điều khiển kép (Web + Cửa sổ Antigravity), Hàng đợi sản xuất video chống nghẽn, Phân quyền 3 Vai trò theo 3 Cổng Duyệt và Ngăn bàn giao tự động cho công cụ đăng bài sẵn có.

---

## 1. Tóm Tắt Dành Cho Chủ Dự Án (Không Dùng Thuật Ngữ Kỹ Thuật)

Hệ thống biến chiếc máy tính để bàn của bạn thành **Nhà Xưởng Trung Tâm chạy ngầm 24/24**, còn 3 máy tính cá nhân của 3 anh em trong team là **3 Bàn Điều Khiển Từ Xa**:

1. **Làm việc mọi nơi (Công ty & Về nhà)**: Cài phần mềm miễn phí **Tailscale** lên 1 Máy Chủ và 3 Máy Con (đăng nhập 1 lần trong 2 phút, không cần mua tên miền, không cần chỉnh cục phát Wi-Fi). Cả 3 máy con luôn nhìn thấy Máy Chủ qua một địa chỉ cố định duy nhất.
2. **Ra lệnh bằng cả 2 cách**: Trên mỗi Máy Con, thành viên vừa có thể mở **Trình duyệt Web** (xem bảng tiến độ, xem video nét gốc, bấm nút duyệt), vừa có thể mở **Cửa sổ Antigravity** để gõ lệnh bằng lời cho 14 nhân sự AI làm việc trực tiếp trên Máy Chủ (máy con không phải tải file nặng, không nóng máy).
3. **3 Cổng Duyệt Vàng — Khớp Đúng 3 Người**:
   - **Máy Con 1 — Tổng Chỉ Huy (Chủ dự án)**: Giữ **Cổng 1** (duyệt ý tưởng trước khi sản xuất để khỏi tốn công làm phim dở) và **Cổng 3** (xem báo cáo sau 72 giờ để chốt Làm tiếp tập sau / Đổi góc / Dừng). Có thể bấm duyệt ngay trên điện thoại qua Telegram.
   - **Máy Con 2 — Điều Phối Sản Xuất**: Chuyên ra lệnh săn xu hướng, nắn kịch bản/thoại trong Phòng 1–2 và bấm đẩy phim vào Hàng đợi quay dựng trên Máy Chủ. Không được tự duyệt bài của chính mình.
   - **Máy Con 3 — Kiểm Duyệt Video & Số Liệu**: Giữ cứng **Cổng 2** (xem và nghe kỹ video thành phẩm lần cuối ở Phòng 3). Bấm **Trả sửa** thì AI tự quay lại sửa đúng lỗi; bấm **Duyệt Xuất Bản** thì Máy Chủ tự động chuẩn hóa lịch Giờ vàng + Caption và thả thẳng gói thành phẩm sang **Ngăn Sẵn Sàng Đăng** để công cụ đăng bài tự động sẵn có của bạn tự bốc lên Page/Hội nhóm mà không cần ai duyệt thêm nữa.

---

## 2. Mục Tiêu, Phi Mục Tiêu & Điều Cấm Kỵ

### 2.1. Mục tiêu bắt buộc (Goals)
1. **Một nguồn dữ liệu duy nhất (`Single Source of Truth`)**: Chỉ Máy Chủ giữ `data/office.db`, `bo-nho/`, `tri-thuc/` và kho video `01-pages/`. Máy Con tuyệt đối không sinh kho dữ liệu cục bộ gây lệch phiên bản.
2. **Đường truyền xuyên mạng ổn định & dễ cài nhất**: Cho phép kết nối qua mạng riêng ảo **Tailscale (`100.64.0.0/10`)** + mạng LAN nội bộ (`192.168.x.x` / `10.x.x.x`) + giữ sẵn Cloudflare Quick/Named Tunnel làm đường phụ dự phòng khi mở trên thiết bị lạ.
3. **Điều khiển kép (`Web UI` + `Antigravity Window`)**:
   - Giao diện Web chạy mượt từ xa, phát trực tuyến video `.mp4` hỗ trợ tua nhanh (`HTTP Range 206`) để Máy Con 3 soi khẩu hình từng giây.
   - Cửa sổ Antigravity trên Máy Con gửi lệnh điều phối từ xa về API Máy Chủ thông qua cầu nối mỏng `backend/hq_remote_cli.py` và bộ kỹ năng `.agents/skills/dieu-hanh-nhan-su-van-phong-ao/SKILL.md`.
4. **3 Thẻ Định Danh (Role PINs) khóa cứng quyền hạn theo 3 Máy Con**: Mỗi thành viên đăng nhập bằng 1 Mã PIN 6 số riêng của vai trò đó, ngăn chặn việc nhân sự Sản xuất tự ý bấm duyệt Cổng 1, Cổng 2 hoặc Cổng 3.
5. **Hàng đợi Sản xuất Video tuần tự (`FIFO Render Queue`)**: Nhiều lệnh làm phim gửi tới cùng lúc được xếp hàng bền vững trong SQLite và chạy tuần tự từng phim (`max_concurrent = 1` cho `muse_film_worker.py`), tự chạy tiếp nếu Máy Chủ vừa khởi động lại sau sự cố mất điện.
6. **Chốt chặn Cổng 2 bắt buộc người thật & Tự động hóa Phòng 4**:
   - Ở `Stage 3`, AI (`An` + `Linh Cute`) chỉ kiểm tra tự động: nếu lỗi thì trả thẳng về `Stage 2` sửa ngay; nếu đạt (`PASS`) thì **bắt buộc dừng ở `Stage 3 · substep 3` chờ người thật (`Máy Con 3` hoặc `Máy Con 1`) bấm Duyệt**.
   - Ngay khi người thật bấm Duyệt tại Cổng 2 (`Stage 3 → 4`), Phòng 4 (`Thủy` / `Lan`) tự kích hoạt tức thì để chốt Giờ vàng + Caption + Pinned Comment và xuất gói `publish_manifest.json` kèm 4 file sạch sang ngăn đầu ra cho công cụ đăng bài tự động của Chủ dự án.
7. **Tự khởi động & Tự hồi phục 24/7 trên PC Chủ**: Có gói bật 1 chạm `Cai-Dat-May-Chu-24x7.bat` đăng ký Windows Scheduled Task / Startup + vòng lặp Watchdog tự bật lại server trong 5 giây nếu tiến trình bị văng.

### 2.2. Phi mục tiêu (Non-Goals)
- Không xây dựng mới module bắn API/trình duyệt đăng bài lên Facebook Page hay Hội nhóm (Chủ dự án đã có sẵn hệ thống tự động đăng bài riêng).
- Tuyệt đối không đưa kênh tin tức `tin-nay-nghia-la-gi` (`@tinnaynghialagi`) vào bất kỳ luồng xử lý, bộ nhớ hay ngăn xuất bản nào.

### 2.3. Điều cấm kỵ (Anti-Goals)
- Không yêu cầu Chủ dự án phải mở port trên modem nhà mạng (Port Forwarding) hay cấu hình tường lửa phức tạp bằng dòng lệnh.
- Không bắt 3 Máy Con phải cài Python nặng, FFmpeg, hay đồng bộ hàng chục GB video qua Git.
- Không để xảy ra tình trạng AI tự ý chuyển hồ sơ từ `Stage 3` sang `Stage 4` khi chưa có chữ ký duyệt của người thật ở Cổng 2.

---

## 3. Các Phương Án Đã Cân Nhắc & Lý Do Lựa Chọn

| Hạng mục | Phương án cân nhắc | Đánh đổi | Quyết định chốt |
|---|---|---|---|
| **Đường truyền Máy Con ↔ Máy Chủ** | **A. Tailscale VPN (`100.x.y.z`) + LAN**<br/>B. Mua tên miền + Cloudflare Named Tunnel<br/>C. Quick Tunnel (`trycloudflare.com`) | B tốn phí tên miền & bước trỏ DNS; C bị đổi địa chỉ mỗi khi mất điện làm đứt kết nối trong Antigravity; **A miễn phí 100%, địa chỉ cố định vĩnh viễn, chung Wi-Fi tự truyền tốc độ LAN cực nhanh, về nhà tự xuyên mạng**. | **Chọn A (Tailscale + LAN)** làm đường chính, giữ nguyên nút bật Cloudflare Tunnel sẵn có làm đường dự phòng xem nhanh. |
| **Cách kết nối Cửa sổ Antigravity trên Máy Con** | **A. Cầu nối HTTP mỏng (`hq_remote_cli.py` + `config.client.json`)**<br/>B. Remote SSH/RDP thẳng vào màn hình Máy Chủ | B làm giật màn hình Máy Chủ và chỉ 1 người điều khiển được 1 lúc; **A cho phép cả 3 người mở Antigravity trên máy riêng cùng lúc, gửi lệnh nhẹ vài KB về Máy Chủ xử lý**. | **Chọn A (`hq_remote_cli.py`)**. |
| **Xác thực 3 Máy Con** | **A. 3 Mã PIN 6 số theo Vai trò (`ceoPin`, `producerPin`, `qaPin`)**<br/>B. Hệ thống tài khoản/mật khẩu + JWT phức tạp | B rườm rà khi vận hành nội bộ 3 người; **A nhập 1 lần trên trình duyệt (lưu cookie 30 ngày) và lưu 1 lần vào `config.client.json` cho Antigravity, khóa chặt quyền từng vai**. | **Chọn A (3 Mã PIN Vai trò)**. |

---

## 4. Thiết Kế Chi Tiết Từng Phân Khu Kỹ Thuật

### 4.1. Phân quyền 3 Vai Trò & 3 Cổng Duyệt (`backend/core/auth_roles.py` & `backend/app.py`)

Cấu hình `rolePins` lưu cục bộ trong `config.local.json` trên Máy Chủ (tự sinh 3 mã 6 số khác nhau khi khởi chạy lần đầu nếu chưa có, hiển thị cho riêng `human_ceo` xem/đổi trên giao diện Web):

| Mã Vai Trò (`humanRole`) | Dành cho Máy Con | Nhân sự AI đại diện mặc định | Quyền thao tác hồ sơ & Cổng Duyệt | Quyền Hệ thống & Bộ nhớ |
|---|---|---|---|---|
| `human_ceo` | **Máy Con 1 (AN0N)** + Bot Telegram | `owner` (có thể chuyển xem góc nhìn mọi nhân sự) | **Toàn quyền**: Duyệt/Trả sửa **Cổng 1 (`Stage 1`)**, **Cổng 2 (`Stage 3`)**, **Cổng 3 (`Stage 6` chốt Series)**, đóng việc nóng CEO, tạo/sửa mọi hồ sơ. | Đổi PIN, bật/tắt lịch ca trực, cấu hình Telegram/Tunnel, ghi mọi tầng Bộ nhớ (`chung`, `pages`, `rieng`). |
| `human_producer` | **Máy Con 2 (Sản xuất)** | `hanh` (được chuyển vai trong nhóm Phòng 1–2: `minh`, `van`, `hanh`, `khoi`, `vu`, `nhi`, `tuan`, `chi`) | Tạo hồ sơ mới (`Stage 0`), đẩy đề xuất sang chờ duyệt Cổng 1 (`Stage 0 → 1`), soạn/sửa kịch bản & `filmPlan`, bấm xếp hàng Render (`Stage 2`), chạy AI Phòng 1 & Phòng 2. **Cấm bấm `forward`/`back` ở `Stage 1`, `Stage 3`, `Stage 6`**. | Ghi sổ tay `rieng` của nhân sự Phòng 1–2; chỉ đọc tầng `chung` và `pages`. |
| `human_qa` | **Máy Con 3 (Kiểm duyệt & Số liệu)** | `linhcute` (được chuyển vai trong nhóm Phòng 3–5: `an`, `linhcute`, `thuy`, `lan`, `thao`) | **Giữ Cổng 2 (`Stage 3 → 4` Duyệt Xuất Bản hoặc `Stage 3 → 2` Trả sửa kèm nhãn lỗi)**; nhập số liệu 24h/72h ở `Stage 5` và đẩy báo cáo trình CEO (`Stage 5 → 6`); chạy AI Phòng 3, 4, 5. **Cấm duyệt Cổng 1 (`Stage 1`) và Cổng 3 (`Stage 6`)**. | Ghi sổ tay `rieng` Phòng 3–5, ghi bài học QA trả sửa và sổ tay `pages`. |

**Luật bảo mật kết nối từ xa (Builder Call)**:
- Khi Máy Chủ chạy với cờ `--host 0.0.0.0` (chế độ Máy Chủ Trung Tâm):
  - `_is_allowed_host` và `_is_allowed_origin` chấp nhận: `localhost`, `127.0.0.1`, `::1`, dải IP Tailscale `100.64.0.0/10` (`ipaddress.ip_network("100.64.0.0/10")`), tên miền nội bộ Tailscale `*.ts.net`, dải LAN nội bộ RFC1918 (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`), và tên miền Cloudflare Tunnel khi đang bật.
  - Mọi truy cập từ trình duyệt hoặc CLI (trừ tiến trình con nội bộ cầm `self.worker_token`) đều phải xác thực bằng 1 trong 3 Mã PIN Vai trò (`X-Halichi-Role-Pin` header hoặc cookie `halichi_role_pin` 30 ngày).
  - Giao diện màn hình đăng nhập Mã PIN tự nhận diện đúng Mã PIN vừa nhập thuộc `human_ceo`, `human_producer` hay `human_qa` và gắn cứng `humanRole` vào phiên làm việc (`self.sessions[token]`), lưu bền vững bảng phiên vào SQLite (`sessions` table) để khi Máy Chủ khởi động lại, 3 Máy Con không bị văng phiên làm việc.
  - API `POST /api/session` kiểm tra `allowed_actors` theo `humanRole` của phiên, chặn triệt để việc Máy Con 2 tự đổi sang `"owner"` hay `"linhcute"`.

---

### 4.2. Dây Chuyền Tự Động Hóa Khép Kín Qua 3 Cổng Duyệt

```
[Phòng 1: Minh/Vân AI săn xu hướng & lên 3 Hook]
        │ (Tự động đẩy Stage 0 → 1 + Bắn tin nhắn Telegram cho AN0N)
        ▼
╔══════════════════════════════════════════════════════════════════╗
║ CỔNG DUYỆT 1 (Máy Con 1 - AN0N trên Web / Antigravity / Telegram)║
║  • Bấm Trả lại → Về Phòng 1 làm lại ý tưởng                      ║
║  • Bấm Duyệt   → Sang Phòng 2 (Stage 2) tự động viết kịch bản    ║
╚══════════════════════════════════════════════════════════════════╝
        │
        ▼
[Phòng 2: Hạnh/Khôi → Vũ → Nhi → Hàng đợi Render Muse/FFmpeg (Tuân/Chi)]
  (Máy Con 2 tinh chỉnh nếu cần, bấm Render → Xếp hàng chạy tuần tự trên PC Chủ)
        │ (Render xong 4 file sạch → Tự chuyển Stage 2 → 3)
        ▼
[Phòng 3 Bước 1: An AI & Linh Cute AI tự đo FFprobe 9:16, Âm thanh, Phụ đề, Luật BKT]
  ├── Nếu LỖI KỸ THUẬT / BKT → Tự động trả thẳng về đúng nhân sự Phòng 2 sửa ngay!
  └── Nếu ĐẠT CHUẨN (PASS)   → Dừng tại Stage 3 (substep 3) + Báo Máy Con 3!
        │
        ▼
╔══════════════════════════════════════════════════════════════════╗
║ CỔNG DUYỆT 2 (Máy Con 3 - QA xem & nghe kỹ Video MP4 lần cuối)   ║
║  • Bấm Trả sửa → Ghi nhãn lỗi, AI Phòng 2 tự sửa & render lại    ║
║  • Bấm Duyệt Xuất Bản → Lọt sang Phòng 4, KHÔNG DUYỆT THÊM NỮA!  ║
╚══════════════════════════════════════════════════════════════════╝
        │
        ▼
[Phòng 4 Tự Động 100%: Thủy/Lan chốt Giờ vàng + Caption + Xuất gói sang Ngăn Tự Động Đăng]
  (Công cụ đăng bài của AN0N tự bốc video đăng lên Page/Hội nhóm → Hồ sơ sang Phòng 5)
        │
        ▼
[Phòng 5: Nhập/đồng bộ số liệu 24h & 72h → Thảo AI phân tích trình Stage 6 + Báo Telegram]
        │
        ▼
╔══════════════════════════════════════════════════════════════════╗
║ CỔNG DUYỆT 3 (Máy Con 1 - AN0N chốt chiến lược sau 72 giờ)       ║
║  • Làm tiếp tập sau (tự đẻ hồ sơ Tập mới ở Phòng 1) / Đổi góc / Dừng ║
╚══════════════════════════════════════════════════════════════════╝
```

**Sửa đổi cốt lõi tại Cổng 1, Phòng 2, Phòng 3 & Phòng 4 (`backend/ai_staff_dispatcher.py` & `backend/app.py`)**:
1. **Luồng mặc định sau Cổng 1 (`Stage 1 → 2` — Chốt theo yêu cầu Chủ dự án)**:
   - Khi Chủ dự án bấm **Duyệt** ở Cổng 1 (trên Web, Antigravity, hoặc nút `approve1` trên Telegram), `backend/app.py` gọi `_trigger_room2_relay_bg(no_muse=True)` (đổi mặc định từ `no_muse=False` cũ sang `no_muse=True`).
   - Dàn AI Phòng 2 (`Hạnh/Khôi → Vũ → Nhi`) tự động soạn xong Kịch bản 5 nhịp + Shotlist 20 cảnh + DNA nhân vật, cập nhật trạng thái `autoJobStatus = "script_ready"` và **dừng chờ Máy Con 2 (`human_producer`) kiểm tra/chỉnh sửa lời thoại** trước khi chủ động bấm nút **"Đẩy vào Hàng đợi Quay Video"** (riêng `human_ceo` có thêm tùy chọn phụ `forceAutoRender=True` nếu muốn ép chạy thẳng lúc nhân sự nghỉ ca).
2. **Khóa cứng Cổng 2 ở `ai_staff_dispatcher.py`**: Trong `run_qa_linhcute`, bỏ hoàn toàn nhánh AI tự gọi `action="forward"` từ `Stage 3 → 4` dù chạy `--auto-ceo` hay ca trực tự động. Khi `An` và `Linh Cute` kiểm tra đạt 100%, hồ sơ luôn chuyển sang `substep = 3`, gắn cờ `aiQaPassed = True`, phát thông báo realtime lên Web + Telegram để **người thật ở Máy Con 3 (hoặc Máy Con 1)** xem video lần cuối và bấm nút **Duyệt Xuất Bản**.
3. **Kích hoạt tức thì Phòng 4 & Cấu trúc 3 Ngăn Riêng Cho Từng Page Trên Ổ Cứng (Chống Bốc File Lỗi & Chống Đăng Trùng BKT)**:
   - Mỗi Page trong `01-pages/<pageSlug>/03-noi-dung/` được chuẩn hóa thành **3 ngăn tách biệt**:
     - `cho-duyet/`: Đang chờ kiểm duyệt ở Cổng 2 (công cụ đăng bài **không quét ngăn này**).
     - `san-sang-dang/`: **Ngăn duy nhất để công cụ tự động đăng quét theo từng Page**.
     - `da-dang/`: Kho lưu trữ lịch sử các bài đã đăng xong.
   - Ngay khi người thật bấm `forward` chuyển `Stage 3 → 4` (Cổng 2): gắn dấu vết `humanApprovedBy`, `humanApprovedAt`, đồng thời kích hoạt ngay Phòng 4 (`Thủy` hoặc `Lan`) thực hiện tuần tự:
     1. Tính khung Giờ vàng kế tiếp không trùng lịch (`11:30 / 19:30 / 21:00` GMT+7 cho VN; `07:30 / 09:30 / 23:00` GMT+7 cho US) và chuẩn hóa Caption 2 dòng + Câu hỏi mở + Bình luận ghim (`pinnedComment`) + Hashtags.
     2. **Chép Nguyên Tử (`Atomic Staging` — Builder Call chống bốc nhầm file đang chép dở)**: Tạo thư mục ẩn tạm `.staging_<recordId>` ngay trong `01-pages/<pageSlug>/03-noi-dung/san-sang-dang/`, chép trọn vẹn 4 tệp chuẩn (`video-chinh.mp4`, `anh-bia.png`, `phu-de.srt`, `caption.txt`) kèm `publish_manifest.json`, sau khi ghi đĩa xong 100% mới dùng `os.replace` đổi tên tức thời sang `<YYYYMMDD>_<recordId>/` (nếu cấu hình thêm `autoPublishOutboxDir` ngoài thì đồng bộ tương tự theo thư mục con `<autoPublishOutboxDir>/<pageSlug>/<YYYYMMDD>_<recordId>/`).
     3. **Đặc tả chuẩn `publish_manifest.json` (Builder Call)**:
        ```json
        {
          "schemaVersion": "1.0",
          "recordId": "HL-XXXXXXXX",
          "title": "...",
          "market": "Việt Nam",
          "pageName": "VN Phim Gia Đình",
          "pageSlug": "vn-phim-gia-dinh",
          "scheduledGoldenHour": "2026-12-05T19:30:00+07:00",
          "captionText": "...",
          "pinnedComment": "...",
          "hashtags": ["#PhimGiaDinh", "#PhimNganViet"],
          "files": {
            "video": "video-chinh.mp4",
            "thumbnail": "anh-bia.png",
            "subtitles": "phu-de.srt",
            "caption": "caption.txt"
          },
          "approvedBy": "human_qa",
          "approvedAt": "2026-12-05T15:30:00+07:00"
        }
        ```
     4. **Tự động nhận diện Đã Đăng & Chuyển sang Phòng 5 (`Stage 4 → 5`)**:
        - Vòng lặp nhẹ trên Máy Chủ (quét mỗi 30 giây, `0` token AI) theo dõi thư mục `san-sang-dang/` của từng Page: ngay khi công cụ đăng bài tự động đăng xong và **dời thư mục bài từ `san-sang-dang/` sang `da-dang/`** (hoặc thả file `published_url.txt` chứa link bài đăng, hoặc gọi `POST /api/publish-webhook` kèm header `X-Halichi-Webhook-Secret` lưu trong `config.local.json`), Máy Chủ tự động cập nhật giờ đăng thực tế + link bài và chuyển hồ sơ sang `Stage 5` để chờ đo số liệu 24h/72h (kèm nút gạt `autoAdvanceStage4To5` trên Web nếu Chủ dự án muốn chuyển thẳng sang `Stage 5` ngay lúc thả vào `san-sang-dang/`).

---

### 4.3. Hàng Đợi Sản Xuất Video Bền Vững (`backend/core/render_queue.py`)

Giải quyết triệt để lỗi nghẽn PC Chủ khi Máy Con 2 bấm sản xuất liên tiếp nhiều tập phim:
- Tạo bảng `render_jobs` trong `data/office.db`:
  - Các trường: `job_id`, `record_id`, `allow_fallback`, `requested_by`, `status` (`queued` | `running` | `done` | `failed` | `cancelled`), `position`, `created_at`, `started_at`, `finished_at`, `error_msg`.
- Vòng lặp `RenderQueueWorker` chạy nền trong `VirtualOfficeApp`:
  - Giới hạn mặc định `max_concurrent_renders = 1` (đảm bảo 1 thời điểm chỉ 1 tiến trình `muse_film_worker.py` điều khiển cổng Muse `:28790` và `FFmpeg`, tránh xung đột 5 tài khoản Muse và tránh treo máy).
  - Khi có phim thứ 2, thứ 3 được bấm Render: hồ sơ hiện ngay trạng thái `"⏳ Đang xếp hàng chờ quay trên Máy Chủ (Vị trí #2)..."` trên cả 3 Máy Con qua WebSocket.
  - Khi Máy Chủ khởi động lại sau khi mất điện: mọi lệnh đang kẹt ở `running` hoặc `queued` tự động được khôi phục và chạy tiếp theo đúng thứ tự.
  - Cung cấp API xem hàng đợi & hủy/đẩy ưu tiên (`GET /api/render-queue`, `POST /api/render-queue/action` dành cho `human_ceo` và `human_producer`).

---

### 4.4. Cầu Nối Ra Lệnh Từ Cửa Sổ Antigravity Trên 3 Máy Con (`backend/hq_remote_cli.py`)

Để các thành viên mở cửa sổ Antigravity trên laptop cá nhân ở nhà mà vẫn điều khiển trực tiếp Máy Chủ mà không cần cài môi trường nặng:
1. **Tệp cấu hình nhẹ trên Máy Con (`config.client.json`, nằm trong `.gitignore`)**:
   ```json
   {
     "remoteServerUrl": "http://100.x.y.z:8787",
     "rolePin": "123456"
   }
   ```
2. **Tiện ích thiết lập 1 chạm cho Máy Con (`Ket-Noi-May-Con.bat`)**:
   - Thành viên trên Máy Con chỉ nhấp đúp file này 1 lần duy nhất → Nhập địa chỉ IP Tailscale của Máy Chủ (ví dụ `100.88.12.34`) và Mã PIN 6 số được cấp → Tự kiểm tra kết nối thành công, báo rõ *"Đã kết nối Máy Con với vai trò: Điều Phối Sản Xuất"* và tự mở luôn trình duyệt Web Văn phòng ảo.
3. **Công cụ dòng lệnh chuẩn `backend/hq_remote_cli.py` (chỉ dùng thư viện chuẩn `urllib` có sẵn của Python, `0` cài đặt thêm)**:
   - Hỗ trợ đầy đủ các lệnh để Antigravity trên Máy Con gọi thẳng về Máy Chủ:
     - `status` / `queue`: Xem tổng quan các phòng, các hồ sơ đang chờ ở Cổng 1, Cổng 2, Cổng 3 và Hàng đợi Render.
     - `create-key`: Tạo chủ đề/ý tưởng mới đẩy vào Phòng 1 trên Máy Chủ.
     - `chat --room <0..5> --msg "@minh ..."`: Nhắn tin / giao việc trực tiếp cho bất kỳ nhân sự AI nào trong Phòng Chat để Máy Chủ chạy `agy.exe` và trả lời lại.
     - `run-staff --person <ten> / --room <so>`: Kích hoạt ca trực nhân sự AI trên Máy Chủ.
     - `submit-plan --id <HL-...> --plan-file <json>`: Nộp kịch bản phân cảnh từ phiên biên kịch trên Antigravity Máy Con thẳng về Máy Chủ để xếp hàng quay video.
     - `approve --id <HL-...>` / `reject --id <HL-...> --reason "[Lỗi Hậu kỳ] ..."`: Duyệt hoặc trả sửa hồ sơ theo đúng quyền của Máy Con đó.
     - `metrics --id <HL-...> --v24 ... --v72 ...`: Nhập số liệu 24h/72h từ Máy Con 3.
4. **Nâng cấp `.agents/skills/dieu-hanh-nhan-su-van-phong-ao/SKILL.md` và `AGENTS.md`**:
   - Tự động kiểm tra: nếu máy đang mở có `config.client.json` (tức là Máy Con), Antigravity tự động dùng `hq_remote_cli.py` bắn mọi lệnh về Máy Chủ; nếu đang đứng trực tiếp trên Máy Chủ thì điều hành tại chỗ như cũ.

---

### 4.5. Chế Độ Máy Chủ 24/7 & Xem Video Mượt Từ Xa

1. **Gói chạy ngầm & Tự bật lại trên PC Chủ**:
   - Thêm `Chay-May-Chu-Trung-Tam.bat` (chạy `backend/server_watchdog.py` bọc ngoài `backend/app.py --host 0.0.0.0 --port 8787`): nếu `app.py` văng bất ngờ, Watchdog ghi log vào `data/watchdog.log` và tự khởi động lại sau 5 giây.
   - Thêm `Cai-Tu-Khoi-Dong-May-Chu.bat`: Tạo tác vụ tự chạy khi mở máy Windows + tắt chế độ tự ngủ đông (Sleep) của ổ cứng/mạng trên PC để bàn để Máy Chủ không bị "ngủ gật" khi đêm xuống.
2. **Phát Video Kiểm Duyệt Mượt Qua Mạng (`handle_media_pages`)**:
   - Đảm bảo endpoint `/media/pages/{tail:.*}` dùng `web.FileResponse` chuẩn của `aiohttp` (hỗ trợ sẵn `Range` / `206 Partial Content`) và bổ sung quyền truy cập đọc tệp từ cả thư mục `cho-duyet/`, `da-dang/` lẫn `_hang-doi-tu-dong-dang/` để Máy Con 3 xem trực tiếp video 1080×1920 và bấm tua từng giây trên Web mà không cần tải file về máy.
3. **Giao diện Bảng Quản Trị Máy Chủ & Thẻ Team trên Web (`public/` → đồng bộ `docs/`)**:
   - Thêm khu vực trực quan **"Trung Tâm Máy Chủ & 3 Máy Con"** ngay trên giao diện Web (chỉ hiện chi tiết mã PIN cho AN0N - Máy Con 1):
     - Hiện rõ địa chỉ kết nối Tailscale & LAN hiện tại của Máy Chủ (bấm 1 nút Copy gửi cho nhân viên).
     - Hiện 3 Thẻ Mã PIN của **Máy Con 1 (Tổng Chỉ Huy)**, **Máy Con 2 (Sản Xuất)**, **Máy Con 3 (Kiểm Duyệt)** kèm nút Đổi PIN nhanh.
     - Hiện danh sách **Hàng Đợi Quay Dựng Video** đang chạy/đang chờ trên PC Chủ.
     - Hiện ô cài đặt **Thư mục Ngăn Tự Động Đăng (`autoPublishOutboxDir`)** để AN0N dán đường dẫn thư mục mà tool đăng bài tự động đang lấy file.

---

## 5. Phần Để Lại Cho Khâu Lập Trình Chi Tiết (Left to Builder)

- Cấu trúc bảng SQLite chi tiết của `sessions` và `render_jobs` cùng hàm migration tự động không làm mất dữ liệu `office.db` cũ.
- Bố cục CSS chi tiết của hộp thoại nhập Mã PIN Vai trò và bảng trạng thái Hàng đợi Render trên `public/index.html` (tuân thủ bảng màu tối sang trọng hiện hữu của Văn phòng ảo và chạy `python backend/sync_docs.py` sau khi sửa).
- Các bài kiểm thử tự động (`pytest` / `unittest`) xác minh: khóa quyền 3 vai trò, chặn AI tự vượt Cổng 2 ở `Stage 3`, hàng đợi Render tuần tự, xuất `publish_manifest.json` ở `Stage 4`, và kết nối CLI từ xa `hq_remote_cli.py`.
