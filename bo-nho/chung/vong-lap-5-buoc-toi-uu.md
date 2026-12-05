# Vòng Lặp 5 Bước Tự Tiến Hóa Hệ Thống (Chuẩn Vận Hành Ethan — HALICHI HQ)

> Tầng 1 (Bộ nhớ Chung Công ty) — Giao thức bắt buộc cho toàn bộ 14 Nhân sự AI và mọi dây chuyền sản xuất Phim ngắn 9:16.

## 1. Năm Bước Bắt Buộc Khi Phát Hiện Bất Kỳ Lỗi Nào
Mọi lỗi sai (hình ảnh, vật lý đạo cụ, ánh mắt, thời tiết, lệch giọng, cắt chữ, file thừa) tuyệt đối **không được sửa tay một lần rồi bỏ qua**, mà bắt buộc đi trọn 5 bước khép kín:

1. **Tìm nguyên nhân (`Root-Cause Telemetry`)**: Đo bằng số học thực tế (`Voiceprint Cosine`, `Centroid Hz`, `Formant F1/F2/F3`, `RMS 50ms`, `LAB Drift`, khung thời gian video) — cấm đoán cảm tính.
2. **Giải pháp (`Engineering Fix`)**: Xử lý tận gốc cơ chế sinh lỗi thay vì che đậy bề mặt (tách từ khóa thời tiết I2V, bố cục chiều sâu `Z-Axis 3 lớp`, `Side-Contact 0.0s` + neo lòng bàn tay, Phễu `Voiceprint 2 Tầng` + `8-Band Formant EQ`).
3. **Đúc kết kinh nghiệm (`Quantified Rule`)**: Chuyển hóa bài học thành quy tắc ngắn gọn kèm ngưỡng số cụ thể lưu vào `bo-nho/chung/` và `bo-nho/rieng/<nhan-su>/bai-hoc.md` (luôn ghi chuẩn UTF-8 trực tiếp, cấm truyền chuỗi tiếng Việt qua stdin PowerShell gây vỡ dấu).
4. **Đưa vào triển khai thực tế (`Automated Code Gate & Single Canonical Output`)**:
   - Nhúng thẳng thành hàm kiểm duyệt tự động trong `backend/core/` (ví dụ `backend/core/voiceprint_gate.py`) và `SKILL.md`.
   - Khi sửa lại bất kỳ tập phim nào, **ghi đè trực tiếp lên tên file chuẩn duy nhất (`*_Master.mp4`, `*.srt`) và xóa sạch 100% file nháp/bản cũ (`_v2`, `_v3`, `concat_no_bgm`, take loại)** — không bao giờ để file rác trong thư mục sản phẩm.
5. **Tiếp tục tối ưu (`Post-Fix Verification & Threshold Tightening`)**: Đo đối chiếu chỉ số `Trước vs Sau` khi sửa, lưu `Master Voiceprint` xuyên tập vào `refs/voiceprints/seriesXX_voiceprints.json` để các tập tiếp theo tự động kế thừa chuẩn cao hơn.

## 2. Cơ Chế Phễu Lọc Tự Động 2 Tầng (`2-Stage Adaptive QA Funnel`) Cho `Candidate Takes`
- **Tầng 1 — Trước khi quay (`Pre-Shoot`)**: Chỉ bắn mặc định `3 Candidate Takes` cho:
  1. `Cảnh 01 (Hook 3s đầu)` có tương tác vật lý đạo cụ rơi/va chạm.
  2. Cảnh xuất hiện đầu tiên của nhân vật mới chưa có mẫu giọng trong `refs/voiceprints/`.
- **Tầng 2 — Sau lượt quay đầu (`Post-Shoot Auto-Gate` phủ `100%` cả 20 cảnh)**:
  - Chạy `backend/core/voiceprint_gate.py` chấm tự động toàn bộ `20/20 cảnh` theo 4 ngưỡng:
    - `Voiceprint Cosine Similarity >= 0.982` so với Sổ cái giọng gốc Series.
    - `|ΔCentroid| <= 200 Hz` và `|ΔFormant F2| <= 150 Hz`.
    - `Whisper Word Coverage >= 85%` (đủ cả 2 vế qua dấu phẩy) + khớp khởi âm `50ms Acoustic Onset`.
    - `Visual LAB Background Drift <= 26.0` so với Keyframe gốc `0.0s`.
  - Cảnh nào trượt tự động bắn bù `3 Candidate Takes` song song trên 5 tài khoản Muse -> chấm chọn đúp cao nhất -> xóa ngay 2 đúp loại -> áp `8-Band Spectral Formant EQ` (`±4.2 dB`, cấm `asetrate`) đồng bộ toàn tập.
