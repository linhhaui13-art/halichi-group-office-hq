---
name: kiem-duyet-video-am-thanh-va-hau-ky-phim
description: Bước 4 (Đạo diễn Hậu kỳ & Kiểm duyệt Video/Âm thanh/Master - Video, Voice & Edit QA Gate): Kiểm duyệt toàn bộ 20 Video thô và lắp ráp bản Master Full HD theo chuẩn phim ngắn triệu view [DNJd4DkhttQ]. Thực thi 6 cổng kiểm duyệt bắt buộc: (1) Hệ thống Khóa Đồng Bộ Giọng Nói Tuyệt Đối 3 Lớp (Voiceprint Cosine Similarity >= 0.975 + faster-whisper Northern Phonetic Gate + Quay Đa Phương Án Multi-Candidate + 8-Band Spectral Formant EQ Matching, cấm tuyệt đối asetrate làm méo Formant); (2) Dùng faster-whisper lấy dấu thời gian chữ đầu tiên để cắt mở cảnh (t_s = w_first.start - 0.10s, triệt tiêu 100% lỗi đứng hình 2 giây đầu); (3) Dùng faster-whisper cắt đúng chữ cuối cùng của câu thoại 2 vế (t_e = w_last.end + 0.14s, giữ trọn cả 2 vế qua dấu phẩy) + gắn +0.14s đệm im lặng sạch (volume=0) + dựng bằng Cắt Thẳng Điện Ảnh (Clean Hard Cut); (4) Khóa Độ Nét Quang Học 100% Native Full-Frame (Laplacian Sharpness >= 180.0, cas=0.65 + unsharp, cấm cắt phóng kỹ thuật số 50% làm mờ hình và cấm Jump-Cut giữa câu); (5) Kiểm duyệt 5 khung hình/cảnh chống lỗi nhảy miệng (0% 'lúc mẹ nói lúc con nói'); (6) Kiểm duyệt 4 khung hình quỹ đạo đạo cụ rơi ở Cảnh 01 Hook & tự động cắt sạch phụ đề rác.
---

# ĐẠO DIỄN HẬU KỲ & KIỂM DUYỆT VIDEO, ĐỒNG NHẤT VOICE, BẢN DỰNG MASTER (`VIDEO, VOICE & MASTER EDIT QA GATE`)

Skill này đóng vai trò là **Phòng Đạo Diễn Hậu Kỳ & Cổng Kiểm Duyệt Cuối Cùng (Bước 4)** trong dây chuyền 4 Bước của Xưởng Sản Xuất Phim Ngắn Triệu View:
1. `bien-kich-cau-chuyen-va-hoi-thoai-phim` (Bước 1: Kịch bản văn học Nhân-Quả & 20 Nhịp thoại móc xích + Điểm cắt Reaction)
2. `xay-dung-kich-ban-phim-ngan-trieu-view` (Bước 2: Thiết kế Phân cảnh Đạo diễn `Shot-Reverse-Shot 3/4 OTS & Single MCU`)
3. `kiem-duyet-keyframe-va-bo-cuc-dao-dien` (Bước 3: Kiểm duyệt 100% Keyframes đạt 6 cổng trước khi quay Video)
4. **`kiem-duyet-video-am-thanh-va-hau-ky-phim` (Bước 4 — SKILL NÀY: Kiểm duyệt Video thô, Khóa đồng nhất Voice 3 Lớp, Cắt `faster-whisper` & Dựng `100% Native Full-Frame Sharpness` bằng `Clean Hard-Cut`)**

---

## PHẦN 1: 6 CỔNG KIỂM DUYỆT VIDEO, ÂM THANH & HẬU KỲ BẮT BUỘC (`6 MANDATORY VIDEO & EDIT QA GATES`)

### CỔNG 1 — Hệ Thống Khóa Đồng Bộ Giọng Nói Tuyệt Đối 3 Lớp (`3-Layer Zero-Voice-Drift Architecture: Voiceprint Cosine Similarity + Northern Phonetic Audit + 8-Band Spectral Formant EQ Lock`)
- **Nguyên nhân gốc rễ làm giọng nhân vật (ví dụ Ngọc Lan ở Cảnh 05 Tập 2) bị biến đổi so với các cảnh khác**:
  1. **Đặc tính ngẫu nhiên của mô hình tạo video (Veo / Muse)**: Mỗi task video mở một phiên sinh âm thanh mới; khoảng `15%–20%` số lần quay, AI tự động lấy mẫu trúng một hạt giống giọng khác vùng miền hoặc khác cấu trúc âm sắc (ví dụ ở Cảnh 05 Tập 2, AI phát âm lệch sang giọng miền Nam: *"Tiền mặt quỹ"* ➔ *"Tuyện mặt quỷ"*, *"tài khoản"* ➔ *"tài khoảng"*, đồng thời tần số cộng hưởng sáng `Formant F3` tụt từ `2750 Hz` xuống `2648 Hz` và biên độ ngữ điệu `F0_IQR` bị phẳng còn `53.6 Hz`).
  2. **Tác hại của việc ép cao độ bằng `asetrate + atempo`**: Khi dùng `asetrate` để kéo tần số cơ bản `F0 (Hz)` xuống/lên `6%–7%`, bộ lọc làm co giãn toàn bộ trục tần số dẫn đến **làm biến dạng các đỉnh cộng hưởng họng – miệng (`Formants F1, F2, F3`)**, khiến giọng nhân vật bị trầm đục như người khác hoặc méo tiếng.
  3. **Hạn chế của phép đo `F0 (Hz)` đơn thuần**: Hai người có giọng hoàn toàn khác nhau (hoặc một giọng Bắc, một giọng Nam) vẫn có thể có cùng tần số trung vị `F0 ~ 250 Hz`. Do đó chỉ đo `F0` sẽ bỏ lọt lỗi nhảy giọng!
- **Phương Án Khóa Đồng Bộ Giọng Nói Tuyệt Đối 3 Lớp (`3-Layer Permanent Voice Consistency Solution`)**:
  1. **Lớp 1 — Khóa Từ Vựng Ngữ Âm Bắc Bộ & Tần Số Cộng Hưởng Ngay Trong Prompt Quay (`Explicit Phonetic & Formant Prompt Lock`)**:
     - Trong prompt video của nhân vật, bắt buộc khóa rõ các từ có dấu hỏi/ngã và âm cuối (`-n/-ng`, `-t/-c`) trong câu thoại để chặn mô hình trượt sang giọng miền Nam (ví dụ: `"STRICT 100% STANDARD HANOI NORTHERN VIETNAMESE ACCENT, 265Hz bright soprano resonance, phát âm chuẩn xác 'Tiền mặt quỹ công ty', 'tài khoản', TUYỆT ĐỐI KHÔNG phát âm lệch thành 'quỷ' hay 'tài khoảng'"`).
  2. **Lớp 2 — Cổng Kiểm Duyệt Tự Động `Voiceprint Cosine Similarity (24-Band Cepstral + Formant F1/F2/F3)` + `faster-whisper Phonetic Gate` & Quay Đa Phương Án (`Multi-Candidate Auto-Selection`)**:
     - Xây dựng **`Master Voiceprint`** cho từng nhân vật từ các cảnh chuẩn đã nghiệm thu (vector đặc trưng 24 dải tần `24-Band Log-Spectral CMS Vector` + `Master F0` + `Master Formant F3`).
     - Với mọi clip mới sinh ra, tự động chấm điểm bằng hàm `score_candidate_voice`:
       - Đo độ tương đồng âm sắc **`Voiceprint Cosine Similarity`** so với `Master Voiceprint` (bắt buộc **`>= 0.975`**).
       - Đo độ lệch đỉnh cộng hưởng sáng **`|F3 - Master_F3|`** (bắt buộc **`<= 60 Hz`**) và độ mở ngữ điệu **`F0_IQR >= 58 Hz`**.
       - Dùng **`faster-whisper`** kiểm tra văn bản phát âm: nếu xuất hiện các âm tiết biến âm vùng miền (`"tuyện"`, `"quỷ"`, `"khoảng"`, `"dụng"`...) thì tự động trừ điểm nặng và đánh dấu **`VOICE_DRIFT_REJECTED`**.
     - Khi một cảnh bị đánh dấu `VOICE_DRIFT_REJECTED` (hoặc với các cảnh cận mặt quan trọng của nhân vật chính), tự động bắn **2–3 Candidate Takes song song** trên các worker và dùng thuật toán chấm điểm chọn ra Take có `Voiceprint Score` cao nhất!
  3. **Lớp 3 — Cân Bằng Phổ Âm Sắc 8 Dải Tần Không Biến Dạng (`Zero-Phase 8-Band Spectral Formant EQ Matching — CẤM TUYỆT ĐỐI asetrate/atempo`)**:
     - **CẤM TUYỆT ĐỐI** dùng `asetrate + atempo` trên giọng thoại con người (để bảo toàn 100% cấu trúc Formant vòm họng tự nhiên).
     - Áp dụng bộ lọc **`8-Band Parametric Spectral Formant Matcher`** (`equalizer` tại 8 tâm tần số giọng nói `220, 380, 650, 1100, 1850, 2800, 4000, 5200 Hz`, giới hạn mượt `±4.2 dB`) để khớp đường bao phổ năng lượng (`Spectral Envelope`) của từng cảnh về đúng `Master Voiceprint` của nhân vật đó (`VoiceprintSim >= 0.985`) + cân bằng độ lớn `dynaudnorm`.

---

### CỔNG 2 — Cắt Bỏ 100% Khoảng Đứng Hình Đầu Cảnh (`Whisper First-Word & Motion Onset Gate`)
- **Nguyên nhân lỗi đứng hình 2 giây đầu**:
  - Trong video thô `8s–10s` của Muse, nhân vật thường đứng bất động từ `0.0s` đến `1.2s–2.1s` rồi mới bắt đầu cử động và mở miệng phát âm.
- **Cơ chế Cắt Tự Động**:
  - Chạy **`faster-whisper` (`word_timestamps=True`)** kết hợp biên độ sóng âm (`RMS > max(1800, peak * 0.22)`) trên từng video thô để tìm chính xác thời điểm bắt đầu âm tiết đầu tiên `real_onset`.
  - Đặt điểm mở cảnh **`t_s = max(0.0, real_onset - 0.08s)`** (riêng Cảnh 01 Hook có hành động vung tay hất đạo cụ ngay trước câu thoại thì lấy điểm bắt đầu chuyển động tay `t_motion_onset`, tối đa không quá `0.35s` trước âm tiết đầu tiên).
  - **Tuyệt đối CẤM ép cố định `t_s = 0.20s` khi `real_onset >= 0.90s`** — đảm bảo vừa vào cảnh `0.08s` là nhân vật hành động và mở miệng nói ngay lập tức (`0%` đứng hình chết!).

---

### CỔNG 3 — Cắt Dứt Điểm Đuôi Câu Thoại Bằng `faster-whisper` Word-Alignment & Triệt Tiêu 100% Lỗi Cắt Cụt Vế Sau / Dính Âm (`Whisper First-to-Last Word Alignment + Clean Silence Tail Gate`)
- **Nguyên nhân lỗi cắt cụt câu thoại ở dấu phẩy hoặc dính âm cảnh trước sang cảnh sau**:
  - Một câu thoại kịch bản văn học `26–32 chữ` tiếng Việt luôn có 2 vế ngăn cách bởi dấu phẩy (ví dụ: `Vế 1 [2.5s–3.5s] -> nhịp nghỉ lấy hơi ở dấu phẩy [0.40s–0.75s] -> Vế 2 [2.0s–3.0s]`), tổng thời lượng thoại tự nhiên là **`5.5s – 7.8s`**.
  - **CẤM TUYỆT ĐỐI** dùng bộ dò khoảng lặng RMS đơn thuần (`pause >= 0.40s` sau `3.0s`) để cắt kết thúc câu, vì bộ dò RMS sẽ nhận nhầm **nhịp nghỉ lấy hơi ở dấu phẩy giữa câu (`~4.2s`)** là hết câu và **cắt cụt mất toàn bộ Vế 2 của câu thoại**!
- **Cơ chế Cắt Tự Động Chính Xác Từng Từ Bằng `faster-whisper` (`Word-Level Alignment`)**:
  1. **Lớp 1 (`faster_whisper.WhisperModel('base', word_timestamps=True)`)**:
     - Lấy danh sách toàn bộ các từ được nhận diện kèm dấu thời gian `w.start` và `w.end`.
     - Điểm mở cảnh: **`t_s = max(0.0, w_first.start - 0.10s)`** (kết hợp tinh chỉnh `20ms RMS` quanh `w_first.start`), loại bỏ **100%** khoảng đứng hình `1.0s–2.3s` ở đầu clip ngay cả khi đầu clip có tiếng gõ bàn hay tạp âm!
     - Điểm kết thúc câu thoại: Duyệt qua các từ của câu thoại khớp với số lượng từ kịch bản (`exp_words`); **bỏ qua mọi nhịp nghỉ dấu phẩy `< 1.15s` giữa Vế 1 và Vế 2**, chỉ ngắt nếu xuất hiện khoảng trống `>= 1.15s` sau khi đã nói đủ câu (người thứ hai nói xen vào) hoặc khi đã hết chữ cuối cùng của câu kịch bản (`w_last.end`).
  2. **Lớp 2 (`20ms RMS Tail Refinement & +0.14s Clean Mute Tail`)**:
     - Đặt điểm cắt đóng thoại: **`t_e = min(clip_dur, w_last.end + 0.14s)`** để giữ trọn vẹn 100% âm tiết cuối cùng của Vế 2 mà không bao giờ bị cụt chữ.
     - Gắn thêm **`+0.14s` đệm im lặng tuyệt đối (`apad=pad_dur=0.14`, `volume=0`)** ở cuối mỗi cảnh (riêng Cảnh 20 kết tập giữ `+1.50s` hình ảnh phản ứng câm + `fade-out 0.75s`) trước khi nối sang cảnh tiếp theo bằng **`100% Clean Hard Cuts`** — đảm bảo **0.0% âm thanh hoặc bóng hình của cảnh trước tràn sang cảnh sau**!

---

### CỔNG 4 — Khóa Độ Nét Quang Học `100% Native Full-Frame` (`Laplacian Sharpness >= 180.0`) & Cấm Cắt Phóng Kỹ Thuật Số Làm Mờ Hình (`Anti-Digital-Crop Blur & Anti-Jump-Cut Gate`)
- **Nguyên nhân làm video bị mờ nhòe (`Laplacian Sharpness` tụt xuống `11–22`) và giật hình (`Edit tệ`)**:
  - Video thô từ Veo có độ phân giải `704×1248` hoặc `720×1280`. Nếu dùng `ffmpeg crop` cắt lấy `50%` chiều ngang (`374×664` pixel) rồi phóng lên `720×1280` để "giả lập cận cảnh", video sẽ bị **mất 73% số điểm ảnh**, khiến độ nét `OpenCV Laplacian Variance` tụt từ `100–200` xuống còn `11–22` (mặt nhân vật mờ đặc, vỡ hạt).
  - Nếu cắt đôi cùng 1 luồng video (`concat=n=2`) ngay giữa câu thoại để nhảy sang khung phóng to (`Digital Jump-Cut`) hoặc chèn ảnh tĩnh PNG rung lắc đè lên cảnh nhân vật đang nói, hình ảnh sẽ bị giật cục (`stutter/jump-cut`) rất phản cảm.
- **Quy tắc Bắt Buộc Để Đạt Chuẩn Hình Ảnh Thương Mại Sắc Nét (`Laplacian >= 180.0`)**:
  1. **CẤM Cắt Phóng Kỹ Thuật Số (`0% Destructive Digital Crop`)**:
     - Mọi góc máy **`3/4 Over-the-Shoulder (3/4 OTS)`**, **`85mm Single MCU`**, **`60mm Eye-Lock`** và **`45mm 0° Chest-Level Master`** phải được render gốc từ Keyframe `9:16` thật và **giữ nguyên 100% khung hình gốc (`100% Native Full-Frame`, không crop nhỏ hơn `92%` khung hình)** trong suốt câu thoại!
  2. **CẤM Jump-Cut Giữa Câu Trên Cùng 1 Góc Máy & CẤM Chèn Ảnh Tĩnh PNG Đè Lên Thoại**:
     - Mỗi cảnh thoại đơn (`1 câu thoại = 1 file video gốc`) phải chạy mượt mà, liền mạch 100% trên khung hình thật từ chữ đầu tiên đến chữ cuối cùng (`0%` cắt đôi nhảy bậc giữa câu, `0%` chèn ảnh tĩnh rung lắc).
  3. **Bộ Lọc Tăng Cường Độ Nét Quang Học (`Contrast Adaptive Sharpening + Fine Unsharp Mask`)**:
     - Áp dụng chuỗi filter chuẩn phòng dựng:
       `scale=720:1280:flags=lanczos,cas=0.65,unsharp=5:5:0.75:3:3:0.0,setsar=1,fps=30` (`CRF 16`).
     - Kiểm tra tự động bằng OpenCV `cv2.Laplacian(gray, cv2.CV_64F).var()` trên từng cảnh sau khi xuất: **Bắt buộc độ nét trung bình toàn tập đạt `>= 180.0` (không có bất kỳ cảnh nào `< 120.0`)**!
  4. **Chuyển cảnh Chuẩn Điện Ảnh (`100% Clean Hard Cuts`)**:
     - Giữa Hook (`Cảnh 01`) và `Cảnh 02`: dùng `0.18s fade-out` sạch ở đuôi tĩnh của `Cảnh 01`, **TUYỆT ĐỐI KHÔNG chèn sound `Whoosh-Boom` giả tạo**.
     - Giữa `Cảnh 02 ➔ Cảnh 20`: dùng **100% Cắt Thẳng Điện Ảnh (`Clean Hard Cut` — `concat`)** trên các góc máy thật (`Master -> Two-Shot -> 3/4 OTS -> 3/4 OTS Reverse`), `0%` dùng `xfade` chồng bóng ma, `0%` dùng `acrossfade` dính tiếng!

---

### CỔNG 5 — Kiểm Duyệt 5 Khung Hình/Cảnh Chống Nhảy Miệng (`5-Frame Single-Speaker Mouth Audit`)
- Với mỗi cảnh sau khi đã cắt gọn (`Canh_XX_LitV4_Merged.mp4`), trích xuất **5 khung hình trải đều từ đầu đến cuối cảnh (`15%, 35%, 55%, 75%, 92%` thời lượng)**:
  - Kiểm tra: trong suốt 5 khung hình đó, chỉ có duy nhất nhân vật thoại mở miệng (hoặc ở nhịp `Reaction Cutaway` thì người nghe khép môi 100%).
  - Nếu phát hiện bất kỳ khung hình nào có người thứ hai mở miệng nói xen vào ➔ tự động cắt ngắn trước điểm đó hoặc chuyển toàn bộ nửa sau sang khung `85mm Single MCU` (chỉ có 1 mình người nói trong khung) / `Silent Reaction Cutaway`.

---

### CỔNG 6 — Kiểm Duyệt 4 Khung Hình Vật Lý Đạo Cụ Rơi Ở Cảnh Hook & Quét Cắt Sạch Phụ Đề Rác Đáy Video (`Hook Fall & Zero-Subtitle Gate`)
1. **Kiểm duyệt 4 mốc thời gian Cảnh 01 Hook (`0.2s, 1.0s, 2.0s, 3.2s`)**:
   - Bắt buộc thấy rõ đạo cụ (giỏ quà quê / máy POS quẹt thẻ / hai nửa khúc gỗ giả) bị vung tay hất bay khỏi mép bàn và rơi thẳng xuống sàn nhà (đến mốc `2.5s–3.2s` đạo cụ đã biến mất khỏi mặt bàn vì rơi xuống đất, kèm tiếng `"Bịch!"` khớp đúng mili-giây đạo cụ rơi qua mép bàn).
2. **Quét & Cắt Sạch Phụ Đề Rác Đáy Video (`Bottom-Subtitle Auto-Crop`)**:
   - Kiểm tra vùng `12%` đáy khung hình của cả 20 clip; nếu clip nào bị AI tự vẽ chữ phụ đề ở đáy thì tự động crop `y = 0.0..0.88` và scale `720×1280` trước khi đóng gói bản Master.
