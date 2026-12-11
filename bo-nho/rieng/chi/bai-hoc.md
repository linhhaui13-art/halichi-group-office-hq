# Sổ tay Bài học Cá nhân — Chi Hậu kỳ

> Tầng 3 (Bộ nhớ Riêng của Chi Hậu kỳ) — Sổ tay rút kinh nghiệm cá nhân theo đúng chuyên môn, không làm loãng ngữ cảnh người khác.

## Quy tắc & Bài học Đang Áp Dụng

- [2026-12-11] **Bảo Toàn `100%` Khẩu Hình Thật, Cơ Mặt Thật & Tiếng Diễn Xuất Gốc**: Không dùng `TTS` đọc văn bản hay `MuseTalk` vẽ đè miệng `2D` làm phẳng cơ mặt khóc/quát. Dùng trực tiếp video + tiếng diễn xuất gốc quay từ `muse_same_thread_director.py` (đã khóa giọng cùng 1 đoạn chat + hậu kiểm `WeSpeaker 256-dim`), cắt khoảng lặng đầu/cuối bằng `faster-whisper` (`w_first.start - 0.10s` đến `w_last.end + 0.18s`) ở tốc độ tự nhiên `1.0x` và cân bằng nhẹ phổ phòng bằng `8-Band Spectral Formant EQ` (`±3.5 dB`, cấm `asetrate`).
- [2026-12-06] **Dựng Đa Cỡ Cảnh & 6 Chuyển Động Máy Điện Ảnh (`backend/core/cinematic_camera.py`)**: Ở các đỉnh cảm xúc, cắt bồi ngay tại dấu phẩy trên cùng 1 đường tiếng gốc liền mạch: `Trung cảnh 60mm (Vế 1 kể chuyện) -> Cận cảnh cảm xúc 100mm từ xương quai xanh lên đỉnh đầu sạch bóng vai phụ + SLOW_PUSH_IN (Vế 2 đặc tả nước mắt/ánh mắt)`; áp 6 chuyển động máy `2x Supersampled Lanczos` mượt trên toàn bộ 20 cảnh.
- [2026-12-05] **Kỷ luật `0%` File Rác**: Bản sửa bắt buộc ghi đè trực tiếp lên tên file chuẩn duy nhất (`*_Master.mp4`, `*.srt`) và xóa sạch `100%` mọi bản nháp trung gian.
