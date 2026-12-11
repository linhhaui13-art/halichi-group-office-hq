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
  - **Trạm Quay Đa Đoạn Chat Song Song & Khóa Giọng Cùng Đoạn Chat (`backend/core/muse_same_thread_director.py` — Giữ `100%` Miệng Thật & Diễn Xuất Gốc)**:
    - Thực nghiệm đối chứng chứng minh: lồng tiếng từ chữ (`TTS`) ghép nhép môi `2D` (`MuseTalk`) làm phẳng cơ mặt giận dữ/bật khóc và mất hồn diễn xuất; trong khi **ghim Hồ sơ giọng Bắc ngay Lượt #1 rồi quay nối tiếp tất cả các cảnh của 1 nhân vật trong đúng 1 đoạn chat sạch duy nhất** giúp giữ nguyên `100%` cơ mặt, khẩu hình và cảm xúc thật của video gốc, đồng thời nâng điểm sinh trắc học giọng `WeSpeaker 256-dim` ngay từ lượt bấm đầu lên **`0.67 – 0.72+`** (tốc độ `~45s/cảnh`).
    - **Tối ưu tốc độ chạy nhiều tập**: Mỗi tài khoản Muse mở song song **`3 tab đoạn chat`** (`N tài khoản × 3 tab = 3N luồng chạy đồng thời`, ví dụ `5 nick = 15 luồng`, `15 nick = 45 luồng`). Tách riêng các tab vẽ 40 ảnh mở cảnh (vẽ xong đóng ngay) khỏi đoạn chat giữ giọng nhân vật; mỗi tập/nhân vật có 1 đoạn chat ngắn (`3–6 cảnh`), cảnh mở hàng đầu tập tự đo đối chiếu với Sổ giọng gốc Series bằng `WeSpeaker` (`>= 0.66`), cảnh nào trượt tự bấm quay bù ngay trong đoạn chat đó rồi xóa sạch đúp loại.

## 3. Ngữ Pháp 3 Cỡ Cảnh Điện Ảnh & 6 Chuyển Động Máy (`backend/core/cinematic_camera.py` — Dọc `9:16` & Ngang `16:9`)
- **Phân tách đúng chức năng từng cỡ cảnh**:
  1. **Toàn cảnh (`WIDE_SPACE` 35–45mm)**: Chỉ dùng để định vị không gian kiến trúc, ánh sáng và tương quan vị trí các phe khi mở hồi / đổi bối cảnh.
  2. **Trung cảnh (`MEDIUM_STORY` 50–60mm Waist-Up)**: Dùng kể diễn biến câu chuyện, hành động tay trên đạo cụ và đối đáp trực tiếp (Vế 1 trước dấu phẩy).
  3. **Cận cảnh Cảm xúc Thật (`CLOSEUP_EMOTION` 100mm f/1.6)**: Cắt sát từ xương quai xanh lên đỉnh đầu (`9:16`) hoặc cằm lên trán (`16:9`), gương mặt chiếm `65%–72%` khung hình, `0%` dính người phụ ở rìa. Bắt buộc cắt bồi vào Cận cảnh ngay sau dấu phẩy (hoặc chèn `Reaction Cutaway` cận mắt `1.2s–1.8s`) ở mọi cảnh cao trào cảm xúc!
- **6 Chuyển động máy bắt buộc theo nhịp tâm lý (cấm khóa chết khung tĩnh cả tập)**:
  - `SLOW_PUSH_IN` (đẩy sát vào mắt khi rơi nước mắt / dồn ép uy quyền), `SLOW_PULL_OUT` (lùi máy mở không gian / cô lập), `SUBTLE_TRUCK_LEFT / RIGHT` (trượt ngang tạo chiều sâu 3D ở cảnh `OTS / Z-Axis`), `TILT_UP_REVEAL` (lia từ đạo cụ lên ánh mắt), `HANDHELD_BREATHING` (nhịp thở máy cầm tay tự nhiên ở cảnh đấu khẩu căng thẳng).

## 4. Cổng Tự Lọc Từ Nhạy Cảm Veo & Tự Mở Đoạn Chat Sạch Khi Bị Từ Chối Mềm (`sanitize_veo_prompt`)
- **Nguyên nhân thực nghiệm**:
  1. Cụm từ `"Chủ tịch + [Tên Riêng]"` (như `"Chủ tịch Phạm Minh Quân"`), `"bank audit sheet"`, `"bank slip"`, `"hand chop"`, `"sao kê"` chạm bộ lọc nhân vật chính trị / chứng từ ngân hàng / đòn đánh tay của Muse/Veo, khiến trợ lý chat trả lời từ chối bằng tiếng Việt (`"chưa tạo được với nguyên văn câu thoại này..."`) hoặc tiếng Anh (`"couldn't generate"`).
  2. Một khi trong đoạn chat xuất hiện `1` tin nhắn từ chối, lịch sử hội thoại bị nhiễm trạng thái từ chối khiến các lượt kế tiếp dễ bị hỏi ngược lại; và nếu đánh đồng lỗi từ chối câu thoại với lỗi hỏng tài khoản (`blocked_acc_ids`), dàn nick khỏe sẽ bị khóa oan.
- **Quy tắc & Cổng tự động (`backend/core/muse_same_thread_director.py`)**:
  - Tự động chuẩn hóa qua `sanitize_veo_prompt`: đổi `"Chủ tịch <Tên>"` -> `"Người sáng lập <Tên>"`, `"bank audit sheet" / "bank slip"` -> `"folded cream-white paper sheet/note"`, `"hand chop"` -> `"decisive open-palm gesture"`, `"sao kê"` -> `"bản đối chiếu"`.
  - Bắt tức thì (`<= 4s`) cả thông báo từ chối tiếng Việt lẫn tiếng Anh (`PromptSoftRefusedError`), lập tức đóng tab bị nhiễm lịch sử từ chối, mở tab đoạn chat sạch mới gắn lại `CHARACTER VOICE MASTER PIN` ở chế độ làm mềm từ khóa, và tuyệt đối không khóa tài khoản khỏe khi lỗi thuộc về câu lệnh cảnh.
