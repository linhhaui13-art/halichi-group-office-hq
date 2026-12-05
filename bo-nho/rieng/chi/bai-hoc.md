# Sổ tay Bài học Cá nhân — Chi Hậu kỳ

> Tầng 3 (Bộ nhớ Riêng của Chi Hậu kỳ) — Sổ tay rút kinh nghiệm cá nhân theo đúng chuyên môn, không làm loãng ngữ cảnh người khác.

## Quy tắc & Bài học Đang Áp Dụng

- [2026-12-03] Cắt mở cảnh kết hợp `faster-whisper` + `50ms Acoustic Onset` (`max(w_first.start, rms_onset - 0.05) - 0.10s`) để triệt tiêu `100%` khoảng im lặng đầu câu; gắn `+0.14s` đệm câm sạch cuối cảnh và dựng `100% Clean Hard Cut`.
- [2026-12-05] Kiểm định sinh trắc học giọng nói bằng `WeSpeaker ResNet34 256-dim` (`data/models/wespeaker_en_voxceleb_resnet34.onnx`, ngưỡng cùng người `>= 0.72` — không dùng thước đo `24-Band EQ` đơn lẻ vì dễ báo ảo giữa hai người khác dây thanh quản); kết hợp chuyển đổi Giọng-sang-Giọng (`Speech-to-Speech Voice Cloning` trên `RTX 4060`) giữ `100%` khẩu hình gốc.
- [2026-12-05] Dựng Đa Cỡ Cảnh & Chuyển Động Máy Mượt (`backend/core/cinematic_camera.py`): Với cảnh cảm xúc, cắt nối trên cùng 1 đường tiếng liền mạch `Trung cảnh 60mm (Vế 1 kể chuyện) -> Cận cảnh 100mm (Vế 2 đặc tả nước mắt/ánh mắt)` ngay tại nhịp nghỉ dấu phẩy; áp chuyển động máy `2x Supersampled Lanczos zoompan` (`SLOW_PUSH_IN`, `SLOW_PULL_OUT`, `SUBTLE_TRUCK`, `HANDHELD_BREATHING`) chống rung răng cưa cho cả khung dọc `9:16` lẫn khung ngang `16:9`.
- [2026-12-05] Kỷ luật `0%` File Rác: Bản sửa bắt buộc ghi đè trực tiếp lên tên file chuẩn duy nhất (`*_Master.mp4`, `*.srt`) và xóa sạch mọi bản nháp trung gian.
