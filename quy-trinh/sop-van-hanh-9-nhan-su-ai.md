# SOP Liên Phòng: Vận hành Đội ngũ 9 Nhân sự AI trên Văn phòng ảo

## 1. Nguyên tắc Tổ chức
- Giữ nguyên **9 nhân sự chuẩn** trên sơ đồ 3D (`Linh`, `Vân`, `Hành`, `Tuân`, `Vũ`, `Linh Cute`, `Thủy`, `Lan`, `Thảo`) trải trên **6 phòng ban (10 ghế ngồi)** để theo dõi trực quan bằng mắt thường: ai đang gõ máy (`💻 Đang làm`) và ai đang rảnh ghế (`🪑 Đang chơi`).
- Tập trung 100% nguồn lực cho chuỗi **Page Phim AI** (`vn-phim-gia-dinh`, `vn-rap-phim-hao-mon`, `us-family-drama-shorts`, và các kênh `vn-*` / `us-*`). Không đưa kênh tin tức `tin-nay-nghia-la-gi` vào luồng này.

## 2. Chu trình Bàn giao Tự động 6 Phòng × 9 Nhân sự

1. **Phòng 1 — Nghiên cứu (`Linh` [Việt] · `Vân` [Ngoại]) — `stage 0 → 1`:**
   - Tự động chuẩn hóa tên hồ sơ (`[Việt/Ngoại] | [Phim ngắn/Drama] | <Tên Key> | Tập 01`), phân tuyến Page phù hợp, giải phẫu 14 yếu tố & góc tái tạo nguyên gốc 100%, lưu phiếu vào `01-pages/<slug>/02-market-audit/key-<id>.md` và trình lên bàn CEO.
2. **Phòng 0 — CEO & Điều phối (`Linh`) — `stage 1 → 2`:**
   - Mặc định chạy chế độ **Co-Pilot**: tự động thẩm định Key, quét ghế trống ở Phòng 2 để phân công đúng người đúng sở trường (`Hành`: Hào môn/Tập chuẩn · `Tuân`: Gia đình/Làng nghề Việt · `Vũ`: Phim Ngoại US tiếng Anh) và ghi sẵn định hướng đạo diễn chờ Chủ dự án Ethan bấm duyệt (hoặc chạy tự động nếu bật `--auto-ceo`).
3. **Phòng 2 — Sản xuất Phim AI (`Hành` · `Tuân` · `Vũ`) — `stage 2 → 3`:**
   - Biên kịch hội thoại móc xích (tiếng Việt chuẩn giọng Bắc cho `vn-*`; tiếng Anh bản địa Mỹ cho `us-*`), bật `HaHanhNhi-XuongSanXuatFilmViet` trên 5 tài khoản Muse, dựng hậu kỳ FFmpeg, đóng gói đúng **4 file sạch** (`video-chinh.mp4`, `anh-bia.png`, `phu-de.srt`, `caption.txt`) vào `01-pages/<slug>/03-noi-dung/cho-duyet/` và tự đẩy sang Phòng Kiểm duyệt.
4. **Phòng 3 — Kiểm duyệt QA BKT (`Linh Cute`) — `stage 3 → 4` (hoặc trả sửa `3 → 2`):**
   - Kiểm định tự động bằng `ffprobe` / `ffmpeg`: khung dọc `9:16`, thời lượng `>= 6s`, sóng âm thoại `Peak RMS >= 900`, phụ đề `.srt` khớp ngôn ngữ thị trường, `caption.txt` không dính từ khóa nhạy cảm BKT.
   - Đạt `4/4` cổng → đóng dấu `[QA PASS]` chuyển thẳng sang Phòng Page; trượt bất kỳ cổng nào → đóng dấu `[QA TRẢ SỬA]` trả ngược về đúng Đạo diễn phụ trách ở Phòng 2.
5. **Phòng 4 — Vận hành Page (`Thủy` [Việt] · `Lan` [Ngoại]) — `stage 4 → 5`:**
   - Tối ưu Caption + Hashtag, tự động xếp lịch **Khung Giờ Vàng** không trùng lặp trên cùng Page (`Thủy`: `11:30 / 19:30 / 21:00` GMT+7; `Lan`: `07:30 / 09:30 / 23:00` GMT+7 theo giờ vàng Mỹ), ghi kế hoạch vào `01-pages/<slug>/04-van-hanh/lich-dang.md`.
   - Dừng chờ link bài đăng Facebook thực tế; ngay khi xác nhận đăng thật, hệ thống tự động dời gói 4 file từ `cho-duyet/` sang `da-dang/` và chuyển cho Thảo.
6. **Phòng 5 — Dữ liệu & Báo cáo (`Thảo`) — `stage 5 → 6 → Vòng mới`:**
   - Giữ trống (`null`) khi chưa chạm mốc `24h`/`72h` thực tế; khi có số liệu 72h, tự động đối chiếu trung bình Page (`Outlier vs. Baseline`), lưu báo cáo vào `01-pages/<slug>/05-so-lieu/bao-cao-24h-72h.md` và trình đề xuất (`Làm tiếp` / `Đổi góc` / `Dừng`) về bàn CEO Linh.

## 3. Thao tác Vận hành Hàng ngày
- **Trên Web (`http://localhost:8787/`):** Bấm `🤖 Chạy Ca Trực 9 Nhân Sự AI` trên sơ đồ tổng quan, hoặc bấm vào từng nhân vật chọn `⚡ Giao AI <Tên> xử lý việc ngay`. Cuối ngày vào mục KPI bấm `🤖 9 Nhân sự AI tự nộp EOD`.
- **Qua CLI:**
  ```powershell
  python "d:\Dự án Facebook\03-halichi-group-office-hq\backend\ai_staff_dispatcher.py" run --all
  ```
