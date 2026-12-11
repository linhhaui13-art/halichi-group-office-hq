---
name: kiem-duyet-video-am-thanh-va-hau-ky-phim
description: Bước 4 (Đạo diễn Hậu kỳ & Kiểm duyệt Video/Âm thanh/Master - Video, Voice & Edit QA Gate): Kiểm duyệt toàn bộ 20 Video thô và lắp ráp bản Master Full HD theo chuẩn phim ngắn triệu view [DNJd4DkhttQ]. Thực thi 6 cổng kiểm duyệt bắt buộc: (1) Hệ thống Khóa Đồng Bộ Giọng Nói Tuyệt Đối (VieNeu-TTS v3 Turbo 48kHz Zero-Shot Voice Cloning Bản A + 4-Word Video Time-Warp <35ms + WeSpeaker ResNet34 256-dim >= 0.72 + Voiceprint Funnel); (2) Dùng faster-whisper lấy dấu thời gian chữ đầu tiên để cắt mở cảnh (t_s = w_first.start - 0.10s, triệt tiêu 100% lỗi đứng hình 2 giây đầu); (3) Dùng faster-whisper giữ trọn cả 2 vế câu qua dấu phẩy + gắn +0.16s đệm cuối câu + dựng bằng Cắt Thẳng Điện Ảnh (Clean Hard Cut); (4) Ngữ pháp 3 Cỡ Cảnh Điện Ảnh (Toàn cảnh không gian / Trung cảnh diễn biến / Cận cảnh cảm xúc 100mm cắt bồi ngay dấu phẩy) + 6 Chuyển động máy điện ảnh 2x Supersampled Lanczos (9:16 & 16:9); (5) Kiểm duyệt 5 khung hình/cảnh chống lỗi nhảy miệng (0% 'lúc mẹ nói lúc con nói'); (6) Kiểm duyệt quỹ đạo đạo cụ rơi ở Cảnh 01 Hook & tự động cắt sạch phụ đề rác.
---

# ĐẠO DIỄN HẬU KỲ & KIỂM DUYỆT VIDEO, ĐỒNG NHẤT VOICE, BẢN DỰNG MASTER (`VIDEO, VOICE & MASTER EDIT QA GATE`)

Skill này đóng vai trò là **Phòng Đạo Diễn Hậu Kỳ & Cổng Kiểm Duyệt Cuối Cùng (Bước 4)** trong dây chuyền 4 Bước của Xưởng Sản Xuất Phim Ngắn Triệu View:
1. `bien-kich-cau-chuyen-va-hoi-thoai-phim` (Bước 1: Kịch bản văn học Nhân-Quả & 20 Nhịp thoại móc xích + Điểm cắt Reaction)
2. `xay-dung-kich-ban-phim-ngan-trieu-view` (Bước 2: Thiết kế Phân cảnh Đạo diễn `3-Tier Shot Scale Grammar` & `3/4 OTS / Single MCU / 100mm Emotional CU`)
3. `kiem-duyet-keyframe-va-bo-cuc-dao-dien` (Bước 3: Kiểm duyệt 100% Keyframes đạt 6 cổng trước khi quay Video)
4. **`kiem-duyet-video-am-thanh-va-hau-ky-phim` (Bước 4 — SKILL NÀY: Lồng tiếng chuẩn 100% cùng 1 giọng `VieNeu-TTS v3 Turbo 48kHz` + `4-Word Sync <35ms`, Cắt bồi Cận cảnh cảm xúc `100mm`, Phủ 6 Chuyển động máy & Kiểm định `WeSpeaker 256-dim`)**

---

## PHẦN 1: 6 CỔNG KIỂM DUYỆT VIDEO, ÂM THANH & HẬU KỲ BẮT BUỘC (`6 MANDATORY VIDEO & EDIT QA GATES`)

### CỔNG 1 — Trạm Lồng Tiếng Nhân Bản Giọng Gốc `VieNeu-TTS v3 Turbo (48 kHz)` + `4-Word Video Time-Warp (<35ms)` + Kiểm Định Sinh Trắc Học `WeSpeaker 256-dim`
- **Nguyên nhân gốc rễ làm giọng nhân vật bị lệch giữa các cảnh (đã chứng minh bằng thực nghiệm)**:
  1. **Nền tảng `muse.ai` hoàn toàn không truyền điều kiện âm thanh qua các lượt (`Zero Audio-Conditioning`)**: Dù sinh 2 cảnh liên tiếp ngay trong cùng 1 đoạn chat (`thread_url`), điểm sinh trắc học giọng nói `WeSpeaker ResNet34 256-dim` giữa 2 cảnh vẫn tụt xuống **`0.4571`** (hai con người khác hẳn nhau).
  2. **Dương tính giả của phép đo phổ 24 dải tần đơn thuần**: Hai diễn viên nam khác nhau vẫn có thể đạt `Spectral Envelope Cosine ~ 0.98`. Vì vậy thước đo cuối cùng bắt buộc dùng mạng sinh trắc học người nói **`WeSpeaker ResNet34 256-dim`** (`data/models/wespeaker_en_voxceleb_resnet34.onnx`, ngưỡng cùng người thật **`>= 0.72`**).
  3. **Tác hại của `asetrate` / kéo giãn tiếng `atempo`**: Làm méo Formant vòm họng hoặc trôi nhịp khẩu hình ở giữa câu (`160ms–970ms`).
- **Giải Pháp Chuẩn Sản Xuất Đang Vận Hành (`backend/core/vieneu_dub_engine.py`)**:
  1. **Bản A — `VieNeu-TTS v3 Turbo` (`48 kHz` Zero-Shot Voice Cloning)**:
     - Trích xuất mẫu giọng diễn xuất gốc sắc nét nhất (`5.0s–5.8s`, chuẩn Bắc Hà Nội, chưa dính nhạc nền) của từng nhân vật lưu cố định tại `refs/voices/ref_<ten>.wav` (toàn bộ cache mô hình đặt tại `tools/hf_cache` trên ổ `D:\` để giữ sạch ổ `C:\`).
     - Tách bỏ 100% đường tiếng ngẫu nhiên của Muse, sinh toàn bộ 20 câu thoại từ cùng 1 hồ sơ giọng nhân bản của từng nhân vật -> cam kết **100% một giọng duy nhất xuyên suốt toàn bộ tập và cả Series**.
  2. **Thuật Toán Khớp Khẩu Hình Từng Cụm 4 Chữ (`4-Word Video Time-Warp < 35ms`)**:
     - Giữ nguyên `1.0x` tốc độ nói tự nhiên của `VieNeu-TTS`, tuyệt đối không bóp méo âm thanh.
     - Dùng `faster-whisper` (`word_timestamps=True`) lấy dấu thời gian từng chữ trên cả video gốc và file tiếng `VieNeu`, đặt mốc neo mỗi `4 chữ` và điều biến mượt `setpts` từng chặng video khớp khít từng cụm âm tiết (sai số khớp môi trung vị **`~30ms`**, nhỏ hơn 1 khung hình ở `30fps`).
  3. **Hậu Kiểm Tự Động `WeSpeaker 256-dim` & Kỷ Luật `0%` File Rác**:
     - Đo `WeSpeaker Cosine` trên cả 20 cảnh sau lồng tiếng; ghi đè trực tiếp lên file chuẩn duy nhất (`*_Master.mp4`, `*.srt`) và xóa sạch `100%` file nháp trung gian (`_v2`, `_v3`, `nobgm`, `.wav` tạm).

---

### CỔNG 2 — Cắt Bỏ 100% Khoảng Đứng Hình Đầu Cảnh (`Whisper First-Word & Motion Onset Gate`)
- Trong video thô `8s–10s` của Muse, nhân vật thường đứng bất động `1.0s–2.0s` đầu.
- Hàm `dub_and_sync_scene` tự động neo điểm mở cảnh tại `max(0.05s, v_words[0].start - 0.08s)` để vừa vào cảnh `0.08s` là nhân vật hành động và mở miệng khớp tiếng ngay lập tức (`0%` khung hình chết đầu cảnh).

---

### CỔNG 3 — Bảo Toàn Trọn Vẹn Câu Thoại 2 Vế & Đệm Cuối Câu Sạch (`Full Two-Clause Preservation + Clean Tail Hold`)
- Mỗi câu thoại `22–30 chữ` luôn gồm 2 vế ngăn cách bởi dấu phẩy; giữ trọn vẹn từ chữ đầu tiên đến chữ cuối cùng kèm `+0.16s` hình ảnh khép môi tự nhiên ở cuối câu (riêng Cảnh 20 kết tập giữ `+1.45s` ánh mắt kết màn + `fade-out 0.75s`) trước khi nối bằng **`100% Clean Hard Cuts`**.

---

### CỔNG 4 — Ngữ Pháp 3 Cỡ Cảnh Điện Ảnh (`3-Tier Shot Scale Grammar`) & 6 Chuyển Động Máy `2x Supersampled Lanczos` (`backend/core/cinematic_camera.py`)
1. **Phân vai đúng 3 Cỡ Cảnh Điện Ảnh (hỗ trợ cả dọc `9:16` `1080x1920` và ngang `16:9` `1920x1080`)**:
   - **Toàn cảnh (`WIDE_SPACE` — `35mm–45mm`)**: Miêu tả không gian, bối cảnh và tương quan vị trí quyền lực 3 lớp sâu Z-Axis.
   - **Trung cảnh (`MEDIUM_STORY` — `60mm` từ thắt lưng trở lên)**: Miêu tả diễn biến câu chuyện, đối đáp và tương tác đạo cụ.
   - **Cận cảnh Cảm xúc (`CLOSEUP_EMOTION` — `100mm f/1.6` từ xương quai xanh lên đỉnh đầu)**: Bắt buộc có mặt ở các đỉnh cao trào cảm xúc (rơi nước mắt, uất nghẹn, thức tỉnh, ra lệnh tối thượng). Dùng `dub_and_sync_emotional_comma_cut` để cắt bồi mượt mà ngay tại nhịp nghỉ dấu phẩy: **`Vế 1 (Trung cảnh diễn biến) ➔ Vế 2 (Cận cảnh cảm xúc 100mm sạch bóng vai phụ + Dolly Push-In nhẹ vào đôi mắt)`** trên cùng 1 đường tiếng liền mạch.
2. **6 Chuyển Động Máy Điện Ảnh Mượt Chuẩn Gimbal (`2x Supersampled Lanczos` chống rung bậc thang)**:
   - `SLOW_PUSH_IN` (đẩy sát cảm xúc/uy quyền), `SLOW_PULL_OUT` (lùi máy cô lập/mở rộng), `SUBTLE_TRUCK_LEFT` / `SUBTLE_TRUCK_RIGHT` (trượt ray ngang tạo parallax 3D trên cảnh OTS & Z-Axis), `TILT_UP_REVEAL` (lia dọc từ đạo cụ lên ánh mắt), `HANDHELD_BREATHING` (nhịp thở máy cầm tay tự nhiên cho cảnh xung đột căng thẳng), kết hợp lọc nét quang học `cas=0.65,unsharp=5:5:0.75:3:3:0.0` (`CRF 16`).

---

### CỔNG 5 — Kiểm Duyệt Chống Nhảy Miệng & Xóa Vai Phụ Rác Ở Cận Cảnh Cảm Xúc
- Trong mọi cảnh đối thoại nhiều người, chỉ duy nhất nhân vật thoại mở miệng; người nghe khép môi `100%`.
- Ở Vế 2 của các cảnh `CLOSEUP_EMOTION`, khung cắt từ xương quai xanh lên đỉnh đầu phải loại bỏ `100%` đầu/vai người phụ lấp ló ở rìa khung hình để toàn bộ thị giác tập trung vào đôi mắt và giọt nước mắt của nhân vật chính.

---

### CỔNG 6 — Kiểm Duyệt Vật Lý Đạo Cụ Rơi Ở Cảnh Hook & Sạch Phụ Đề Rác (`0% Text`)
- Kiểm duyệt 5 khung hình Cảnh 01 Hook đảm bảo đạo cụ tiếp xúc vật lý ngang mép bàn (`0.0s`), rơi dứt khoát khỏi đáy khung hình và bàn tay hạ neo tự nhiên (`0%` quơ tay lặp vô nghĩa), đồng thời `0%` chữ phụ đề rác trên toàn bộ 20 cảnh.
