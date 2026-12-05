# Sổ tay Bài học Cá nhân — Chi Hậu kỳ

> Tầng 3 (Bộ nhớ Riêng của Chi Hậu kỳ) — Sổ tay rút kinh nghiệm cá nhân theo đúng chuyên môn, không làm loãng ngữ cảnh người khác.

## Quy tắc & Bài học Đang Áp Dụng

- [2026-12-03] Cắt mở cảnh kết hợp `faster-whisper` + `50ms Acoustic Onset` (`max(w_first.start, rms_onset - 0.05) - 0.10s`) để triệt tiêu `100%` khoảng im lặng đầu câu mà Whisper nhận nhầm; gắn `+0.14s` đệm câm sạch cuối cảnh và dựng `100% Clean Hard Cut`.
- [2026-12-05] Khóa đồng bộ màu giọng hậu kỳ bằng `8-Band Parametric Spectral Formant EQ` (`build_8band_formant_eq_filter` trong `backend/core/voiceprint_gate.py`, giới hạn `±4.2 dB`, CẤM TUYỆT ĐỐI `asetrate/atempo` làm méo Formant), kết hợp `sidechaincompress` nhạc nền và chuẩn hóa `-14 LUFS`.
- [2026-12-05] Kỷ luật 0% File Rác: Khi xuất bản sửa của bất kỳ tập nào, bắt buộc ghi đè trực tiếp vào tên file chuẩn duy nhất (`*_Master.mp4`, `*.srt`) và xóa sạch toàn bộ file trung gian (`_Master_v2/v3`, `master_concat_no_bgm*`, `concat_list.txt`, các take ứng viên bị loại).
