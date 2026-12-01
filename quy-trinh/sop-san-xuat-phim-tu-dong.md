# SOP Liên Page: Đấu nối Tự động Phòng Sản xuất (Văn phòng ảo ↔ Antigravity ↔ Xưởng Sản Xuất Phim Việt)

## 1. Phạm vi áp dụng
- Áp dụng cho toàn bộ các **Page Phim AI** (tiền tố `vn-phim-...`, `vn-rap-phim-...`, `us-...`) trong `01-pages/`.
- **Loại trừ hoàn toàn** `01-pages/tin-nay-nghia-la-gi/` (kênh tin tức nằm ngoài phạm vi tool sản xuất phim).

## 2. Quy trình 4 chặng tự động khép kín (Góc nhìn Chủ dự án)
1. **Tạo Key & Chọn Page nhận phim (`stage 0 → 1`):**
   - Chọn Page có sẵn trong danh sách hoặc gõ thẳng tên Page mới (hệ thống tự động nhân bản từ khuôn `01-pages/_mau-page/` và tạo sẵn 2 ngăn `cho-duyet/`, `da-dang/`).
   - Chọn thời lượng phim: `Ngắn (~30s · 6 cảnh)`, `Vừa (~1p · 10 cảnh)`, hoặc `Tập chuẩn (~2p · 20 cảnh)`.
2. **CEO Bấm "🎬 Duyệt Key & Tự động sản xuất 100%" (`stage 1 → 2`):**
   - **Chế độ 1 — Antigravity AI đạo diễn chuẩn 4 Skill (Mặc định):** Hồ sơ vào hàng đợi `/api/film-queue`. Agent trên Antigravity đọc đề bài, viết kịch bản văn học móc xích + chia cảnh + mô tả giọng nói/nhân vật, nộp vào `/api/film-plan` ➔ hệ thống tự bật `HaHanhNhi-XuongSanXuatFilmViet.exe` (cổng `127.0.0.1:28790`) chạy 5 tài khoản Muse song song.
   - **Chế độ 2 — Tự sinh kịch bản nhanh & chạy thẳng ngay:** Bỏ qua bước chờ Antigravity, tự sinh khung kịch bản và bật Xưởng Phim quay ngay lập tức.
3. **Đóng gói 4 file sạch & Tự đẩy sang Phòng Kiểm duyệt (`stage 2 → 3`):**
   - Toàn bộ ảnh nháp và clip cảnh lẻ giữ tại kho tạm `D:\Tool khác\Tool Hani\HaHanhNhi-XuongSanXuatFilmViet\data\auto_office_temp\` (không làm rác dự án).
   - Chỉ lưu **4 file sạch** vào `01-pages/<slug>/03-noi-dung/cho-duyet/<ngay_ma-bai_ten>/`:
     - `video-chinh.mp4`
     - `anh-bia.png`
     - `phu-de.srt`
     - `caption.txt`
   - Hồ sơ **tự động nhảy sang Phòng Kiểm duyệt (`stage 3`)**, có sẵn khung xem video trực tiếp ngay trong cửa sổ hồ sơ trên web `http://localhost:8787/`.
4. **Xác nhận Đã đăng ➔ Tự dời kho sang `da-dang/` (`stage 4 → 5`):**
   - Khi nhân sự Phòng Page điền link bài đăng Facebook và bấm **"Xác nhận đã đăng"**, hệ thống tự động di chuyển thư mục bài đó từ `cho-duyet/` sang `da-dang/` và cập nhật lại đường dẫn phát video.

## 3. Lệnh dành cho AI Agent trên Antigravity
Khi nhận yêu cầu *"chạy phòng sản xuất"* hoặc chạy theo lịch tự động `/schedule`:

```powershell
# Bước 1: Kiểm tra các hồ sơ đang chờ AI viết kịch bản (status = waiting_ai_script)
python "d:\Dự án Facebook\03-halichi-group-office-hq\backend\antigravity_director.py" list

# Bước 2: Sau khi dùng bộ 4 Skill biên kịch xuất file JSON filmPlan, nộp vào Văn phòng ảo để tự quay & dựng
python "d:\Dự án Facebook\03-halichi-group-office-hq\backend\antigravity_director.py" submit --id <MA_HO_SO> --plan-file <DUONG_DAN_JSON>
```
