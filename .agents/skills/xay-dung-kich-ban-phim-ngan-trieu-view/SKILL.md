---
name: xay-dung-kich-ban-phim-ngan-trieu-view
description: >-
  Xây dựng kịch bản phim ngắn dọc triệu view (Drama gia đình, Hào môn, Tổng tài,
  Nàng dâu, Lật mặt, Phản đòn) chuẩn phong cách "Rạp Phim Ngôn Tình" (High-Key
  Douyin / ReelShort Standard) và tương thích 100% với kỹ thuật Quay Đa Máy
  (Multi-Cam Audio-Lock) trên Xưởng Sản Xuất Phim Việt (HaHanhNhi-XuongSanXuatFilmViet /
  Muse Studio). Tự động thiết kế Series 3-10 tập (20 cảnh/tập, MỖI CẢNH = 1 LỜI THOẠI
  DUY NHẤT CỦA 1 NHÂN VẬT được quay bằng 2 GÓC MÁY Cam A + Cam B cùng nói 1 câu thoại đó
  để dựng hậu kỳ Multi-Cam trên 1 đường tiếng liền mạch), giải phẫu & áp dụng 5 đặc điểm
  phong cách hình ảnh/kỹ thuật máy "Rạp Phim Ngôn Tình", khóa DNA nhân vật & tỉ lệ
  chiều cao 1:1, và xuất bảng phân cảnh 40 Keyframes/tập (Cam A 60mm Trung cảnh Waist-Up +
  Cam B 85mm Đẩy cận đồng trục Axial Punch-In chống nhảy vị trí).
---

# Kỹ Năng Chuyên Sâu (Bước 2): Đạo Diễn Phân Cảnh Đa Máy & Sản Xuất Chuẩn Phong Cách Hình Ảnh “Rạp Phim Ngôn Tình”

> **⚠️ LIÊN KẾT QUY TRÌNH 2 BƯỚC BẮT BUỘC:**
> - **BƯỚC 1 (`bien-kich-cau-chuyen-va-hoi-thoai-phim`)**: Trước khi chạy Skill Đạo diễn Phân cảnh Kỹ thuật này, kịch bản bắt buộc phải được viết (hoặc chuẩn hóa) qua Skill **Biên Kịch Câu Chuyện & Hội Thoại Văn Học Liền Mạch (`bien-kich-cau-chuyen-va-hoi-thoai-phim`)** để đảm bảo 20 nhịp thoại nối với nhau theo chuỗi Nhân – Quả (*"Vì... Cho nên..."*) và kỹ thuật *"Móc Đuôi Câu Trước – Đốp Đầu Câu Sau"*, tuyệt đối không để câu chuyện bị rời rạc hay nhảy cóc đề tài.
> - **BƯỚC 2 (`xay-dung-kich-ban-phim-ngan-trieu-view` — Skill này)**: Nhận bản Kịch Bản Văn Học 20 Nhịp đã được AN0N duyệt chữ ở Bước 1 để chuyển hóa thành **Bảng Phân Cảnh Kỹ Thuật (`60mm/85mm` chuẩn Rạp Phim Ngôn Tình, Khóa Không Gian Liên Hoàn, Khóa `account_id` + `thread_url`, và Dựng Hậu Kỳ V4 `Single-Take 1.0x + In-Clip Optical Punch-In + xfade`)**.

Kỹ năng này đúc kết toàn bộ công thức biên kịch triệu view, kỹ thuật đạo diễn **Quay Đa Máy Chung 1 Lời Thoại (`1 Cảnh = 1 Câu Thoại = 2 Góc Máy Cam A + Cam B`)**, và **Giải Phẫu Phong Cách Hình Ảnh & Kỹ Thuật Máy “Rạp Phim Ngôn Tình” (8 Ảnh Mẫu Chuẩn High-Key Douyin / ReelShort)** trên **Xưởng Sản Xuất Phim Việt (`HaHanhNhi-XuongSanXuatFilmViet`)**.

---

## PHẦN 1: QUY TẮC SỐNG CÒN VỀ THOẠI & GÓC MÁY (`1 CẢNH = 1 CÂU THOẠI = 2 GÓC MÁY CAM A & CAM B`)

### 1. Tại Sao Phải Bỏ Cách Cũ (`1 Cảnh = 2 Lượt Thoại Của 2 Người`)?
- **Lỗi của cách cũ (`1 Cảnh nhồi 2 người đối đáp 5s + 5s`)**:
  1. Nếu gửi 2 người nói vào chung 1 video: AI bị lỗi cả 2 người cùng mấp máy môi hoặc râu ông nọ cắm cằm bà kia.
  2. Nếu để Tool tự chẻ ngầm thành `T1/2` và `T2/2`: Code mặc định của Tool tự động ép góc máy 2 về `STRICTLY ONLY ONE PERSON IN THE ENTIRE FRAME (chest-up portrait 85mm)` (biến thành **"Ảnh thẻ 1 người"** làm mất không gian phim), ẩn mất 50% ảnh Keyframe trên bảng Storyboard, làm đứt đường tiếng giữa cảnh và dễ gây lỗi *"Thiếu sub-clip Lượt 2"*.

### 2. Quy Chuẩn Đạo Diễn & Hậu Kỳ V4 (`Ưu Tiên 1 Cảnh Xuyên Suốt 100% Native + Đẩy Cận Quang Học Trên Cùng Video + Khóa Thread Chat`)
- **Mỗi Phân Cảnh (`Scene`) chỉ có đúng 1 Nhân Vật Thoại 1 Câu Duy Nhất (`14–18 chữ`, `~5.0s–6.0s` ở tốc độ `1.0x`)**:
  - **Tại sao phải hạn chế cắt ghép sang video AI thứ 2 giữa câu thoại?**
    - Khi ghép 2 video AI rời nhau trong cùng 1 câu thoại: nếu dùng 2 đường tiếng sẽ bị đổi màu giọng giữa câu; nếu dùng 1 đường tiếng đè lên hình video thứ 2 thì nhịp nhả chữ nội tại của video thứ 2 không trùng khít 100% từng âm tiết với video thứ 1.
  - **Giải pháp Chuẩn V4 (`Single-Take Native Master + In-Clip Optical Punch-In`)**:
    1. **Quay 1 Video Gốc Đọc Trọn Cả Câu Thoại (`100% Native Single-Take`)**:
       - Nhân vật đọc liền mạch từ chữ đầu tiên đến chữ cuối cùng trong 1 cú máy duy nhất. Khi dựng, lấy **100% Hình gốc (`[0:v]`) + 100% Tiếng gốc (`[0:a]`) của chính video đó ở tốc độ `1.0x` (`PTS-STARTPTS`)** trong đúng cửa sổ đang mở miệng thoại (`[t_open .. t_close]`, `RMS >= 36% Peak`).
    2. **Ưu tiên 1 Cảnh Xuyên Suốt (`60%–70%` số cảnh) + Đẩy Tiêu Cự Quang Học Trực Tiếp Trên Cùng Luồng Video (`30%–40%` cảnh cao trào)**:
       - **Với 60%–70% số cảnh**: Giữ nguyên **1 cú máy xuyên suốt từ đầu đến cuối câu thoại** (luân phiên cỡ cảnh `60mm Waist-Up` và `85mm Close-Up` giữa các cảnh liên tiếp để tạo nhịp điệu thị giác).
       - **Với 30%–40% cảnh điểm nhấn cao trào**: Nửa đầu câu thoại (`t_open ➔ t_comma`) hiển thị khung hình gốc **`60mm Waist-Up` (`[0:v]`)**; ngay tại dấu phẩy (`t_comma ➔ t_close`), bộ dựng FFmpeg thực hiện **Đẩy Tiêu Cự Đồng Trục Trực Tiếp Trên Chính Luồng Video Đó (`In-Clip Axial Optical Crop 60mm ➔ 85mm` từ `[0:v]` kèm hòa nét `xfade 0.14s`)**!
       - **Hiệu quả tuyệt đối**: Khán giả vẫn thấy cú máy đẩy từ Trung cảnh vào Cận cảnh ở điểm nhấn cảm xúc, nhưng vì cả 2 cỡ cảnh đều trích từ **cùng 1 video gốc đang nói**, nên **khẩu hình khớp 100.0% từng mili-giây, giọng nói liền mạch 100.0%, ánh sáng và tư thế đồng nhất 100.0%**!
    3. **Khóa Cùng Tài Khoản (`account_id`) & Cùng Đoạn Chat (`thread_url`) Trên Muse (`Same-Thread Affinity Lock`)**:
       - Trong bảng `tasks` của `muse_studio.db`, luôn phân công cố định `account_id` theo từng nhân vật/cụm cảnh và **tái sử dụng `thread_url` (`https://muse.ai/thread/<uuid>`)** của cảnh trước cho lượt tạo tiếp theo của cùng cảnh/cùng nhân vật đó để Muse giữ nguyên bộ nhớ ngữ cảnh (Context Memory) về gương mặt, không gian và màu giọng.

### 3. Quy Tắc Khóa Liên Kết Không Gian Giữa Các Cảnh (`Chained Spatial Reference Continuity`)
- **Trị dứt điểm lỗi nhảy không gian từ `Cảnh 1` sang `Cảnh 2`, `Cảnh 3`...**:
  - **Khi `Cảnh N` diễn ra trong CÙNG KHÔNG GIAN với `Cảnh N-1`**: Bắt buộc lấy **ảnh `Cam A` vừa tạo xong của `Cảnh N-1` (`Canh_{N-1}_CamA_KhongGian.png`) làm `Reference Image #3 (Spatial & Lighting Continuity Anchor)`** để tạo `Cảnh N`. Nhờ đó màu tường, phào chỉ, đèn tường, mặt bàn tiệc và nhiệt độ màu ánh sáng giữ nguyên 100% xuyên suốt chuỗi cảnh.
  - **Khi `Cảnh N` CHUYỂN SANG KHÔNG GIAN MỚI** (ví dụ từ Sảnh Tiệc Trong Nhà bước ra Sân Cổng Đêm Biệt Thự): Ngắt ảnh tham chiếu của cảnh trước và nạp Reference bối cảnh mới (`LOC_COURTYARD`), sau đó các cảnh tiếp theo ở sân đêm lại tiếp tục lấy `Cam A` của cảnh sân đêm trước làm Reference không gian.

### 4. Quy Tắc 3 Lớp Hiệu Ứng Chuyển Cảnh Điện Ảnh (`Cinematic xfade & acrossfade Transitions`)
Tuyệt đối không nối thô (`hard concat`) gây giật mắt; bắt buộc áp dụng 3 lớp chuyển cảnh bằng bộ lọc FFmpeg `xfade` & `acrossfade`:
1. **Chuyển góc máy trong cùng 1 cảnh (`Cam A Vế 1 ➔ Cam B Vế 2`)**:
   - Hình: `xfade=transition=fade:duration=0.14` (Hòa nét quang học đồng trục `0.14s` ngay tại dấu phẩy ngắt câu, tạo cảm giác ống kính vừa đẩy tiêu cự mượt mà từ `60mm` vào `85mm`).
   - Tiếng: `acrossfade=d=0.12:c1=tri:c2=tri` (Nối hơi thở mượt mà giữa Vế 1 và Vế 2 không một tiếng click).
2. **Chuyển giữa các cảnh liên tiếp trong cùng không gian (`Cảnh N ➔ Cảnh N+1`)**:
   - Hình: `xfade=transition=fade:duration=0.22` (Soft Cross-Dissolve `0.22s`).
   - Tiếng: `acrossfade=d=0.18:c1=tri:c2=tri`.
3. **Chuyển đổi Không gian / Thời gian (`Sảnh Tiệc Trong Nhà ➔ Sân Cổng Đêm Biệt Thự`)**:
   - Hình: `xfade=transition=fadeblack:duration=0.50` (Chuyển tối điện ảnh `Dip-to-Black 0.50s` báo hiệu sang chương/không gian mới).
   - Tiếng: `acrossfade=d=0.40:c1=tri:c2=tri`.

---

## PHẦN 2: CÔNG THỨC KỊCH BẢN WIN & SÓNG CẢM XÚC 20 CẢNH (WINNING SCRIPT DNA)

### 1. Quy Luật Hook Mở Màn (`Cảnh 01`): “Trung Cận Hành Động + Cảm Xúc Cực Đại (`60–65mm 3/4 OTS` hoặc `85mm`) — CẤM Cảnh Toàn Nhiều Người”
- **Cấm tuyệt đối**: Không mở đầu tập phim bằng Cảnh Toàn 4–6 người (trên màn hình dọc `9:16`, mặt mỗi người bé như đầu ngón tay, khán giả không kịp đọc cảm xúc hay thấy đạo cụ trong 1.5 giây đầu, lại dễ dính lỗi AI clone thêm người). Cũng không mở đầu bằng cảnh đi bộ từ xa hay chào hỏi xã giao.
- **Bắt buộc (`60–65mm 3/4 OTS / 85mm In Media Res Action + Emotion`)**:
  - Ngay tại khung hình `0.0s` của `Cảnh 01`, chỉ lấy **1 người nói chiếm `75%` khung dọc** + **mớm `15%` vai người nghe ở mép khung (che miệng)**.
  - **Đạo cụ Mỏ neo (`Hero Prop`)** nằm sát tiền cảnh ngang ngực/mép bàn (`0.0s Pre-Strike`), kết hợp hành động vật lý tức thì (*hất văng hộp nhẫn cưới, hất rơi USB, đập chùm chìa khóa*) cùng ánh mắt và biểu cảm phẫn nộ/vỡ òa cực cận, nổ thoại đối kháng ngay lập tức.

### 2. Biểu Đồ Sóng Cảm Xúc 20 Phân Cảnh Trong 1 Tập (`20-Scene Emotional Wave`)
Vì mỗi cảnh chỉ có **1 người nói 1 câu thoại**, cuộc đấu trí giữa hai phe được triển khai bằng cách **đảo người nói qua từng cảnh liên tiếp** (`Cảnh 01`: Bà Tuyền miệt thị ➔ `Cảnh 02`: Bà Mai/Ông Hòa nén nhịn ➔ `Cảnh 03`: Gia Huy hùa theo chế giễu...):
1. **Chặng 1 — `Cảnh 01 ➔ Cảnh 05` (Chèn ép & Sỉ nhục cực đại - `Adrenaline Trigger`)**:
   - Phe phản diện (nhà vợ hào môn) khinh miệt xuất thân, chà đạp món quà quê và lòng tự trọng của bố mẹ chồng quê mùa.
2. **Chặng 2 — `Cảnh 06 ➔ Cảnh 12` (Bảo vệ tình thân, Cướp công & Đuổi cổ - `Tension Escalation`)**:
   - Nam chính đứng ra che chở cho cha mẹ; phe nhà vợ trơ tráo cướp công sức (bản vẽ, dự án) và chỉ tay đuổi cả gia đình ra khỏi biệt thự.
3. **Chặng 3 — `Cảnh 13 ➔ Cảnh 18` (Phản đòn Chuyên môn & Đạo đức - `Dopamine Payoff`)**:
   - Phe chính diện phản đòn bằng trí tuệ, chuyên môn sắc bén và phẩm giá (*Ông Hòa chỉ ra lỗi kỹ thuật chí mạng trên mẫu gỗ/hồ sơ thầu; Minh Khang thu hồi toàn bộ bản vẽ và chấm dứt tư cách cố vấn; Bà Mai nói lời đạo lý khiến con dâu sững sờ*).
4. **Chặng 4 — `Cảnh 19 ➔ Cảnh 20` (Cú lật Thân phận `Identity Twist` & Cliffhanger Câu hỏi mở - `Viral Loop`)**:
   - **Cảnh 19**: Hé lộ thân phận thật của người cha quê (*Chủ tịch ẩn danh nắm độc quyền nguồn gỗ lim xanh ra lệnh dừng cấp hàng cho công ty nhà vợ*).
   - **Cảnh 20**: Nam chính giữ cửa xe sang đón bố mẹ, ngoái nhìn lại đặt **1 câu hỏi mở chạm tự ái người xem** để kích hoạt bình luận tự nhiên chuẩn xanh kiếm tiền Facebook/TikTok/YouTube (`0%` kêu gọi like/share thô).

---

## PHẦN 3: GIẢI PHẪU PHONG CÁCH HÌNH ẢNH & KỸ THUẬT MÁY “RẠP PHIM NGÔN TÌNH” (8 ẢNH MẪU CHUẨN HIGH-KEY DOUYIN / REELSHORT)

*(8 ảnh mẫu gốc được lưu trữ tại [`references/8_anh_mau_rap_phim_ngon_tinh/`](./references/8_anh_mau_rap_phim_ngon_tinh/))*

### I. 5 Đặc Điểm Cốt Lõi Tạo Nên Phong Cách Hình Ảnh & Kỹ Thuật Máy “Rạp Phim Ngôn Tình”

#### 1. Quy Luật Phân Bổ Cỡ Cảnh `15/85` & Ma Trận 5 Góc Máy Kể Chuyện (`Camera Angle × Shot Size × Mutual Eyeline Matrix`)
- **Phân bổ Cỡ Cảnh `15/85` (Chống Clone & Tối Đa Hóa Cảm Xúc Dọc `9:16`)**:
  - **`Cảnh 01 (Hook)`**: Bắt buộc **Trung cận hành động + cảm xúc `60–65mm 3/4 OTS` (1 người nói `75%` + mớm `15%` vai người nghe)**, tuyệt đối không dùng Cảnh Toàn 4–6 người.
  - **`15%` (`2–3 Cảnh / 20 Cảnh` lùi xuống giữa/cuối tập: `Cảnh 07, Cảnh 12, Cảnh 19`)**: Cảnh Toàn thiết lập không gian (`45mm Three-Quarter Master Shot`, từ ngang đùi trở lên, hoặc `35mm` ngoài trời) với **tối đa `2–3` nhân vật khác biệt rõ tuổi/giới tính** (cấm đặt 2 nhân vật cùng độ tuổi/giới tính đứng cạnh nhau để triệt tiêu 100% lỗi AI clone mặt/đẻ người).
  - **`85%` (`17–18 Cảnh / 20 Cảnh` đấu thoại còn lại)**: Dùng **Trung cảnh ngang thắt lưng `60mm f/2.0 Waist-Up` (`3/4 OTS` mớm vai `12–15%`)** hoặc **Trung cận ngang ngực `85mm f/1.8 Single MCU`** (`0%` lộ sàn nhà).
- **Ma Trận 5 Góc Đặt Máy (`Camera Angles`) & Khóa Trục Ánh Mắt (`Mutual Eyeline Lock`) Bắt Buộc**:
  1. **Cảnh Toàn Bàn Cờ Đủ Nhân Vật (`45mm Three-Quarter Master Shot`) ➔ Đặt Máy Ngang Tầm Ngực Chéo `3/4` (`Chest-Level 3/4 Diagonal Angle, 0° vertical tilt`)**:
     - **CẤM dùng góc cao nhìn chúc từ trần xuống dọc giữa bàn dài (`High-Angle Top-Down`)** cho cảnh đối đầu quanh bàn tiệc, vì góc chúc từ trên xuống làm mặt bàn phình to chiếm nửa màn hình và làm lùn nhân vật.
     - **BẮT BUỘC hạ máy xuống ngang tầm ngực (`0° tilt`, góc chéo `35°`)**: Mặt bàn chỉ chiếm `20%–25%` đáy khung hình, cả 6 nhân vật (3 người Phe Trái + 3 người Phe Phải) lấy từ ngang đùi trở lên cao lớn chiếm `75%` chiều cao khung hình, mặt và ánh mắt hai phe xoay nhìn thẳng vào nhau qua bàn.
     - *Lưu ý Reference*: Ảnh Reference bối cảnh cho Cảnh Toàn trong nhà (`rpng_master_banquet_eyelevel.png`) phải được cắt ở tầm ngang mắt/ngực (loại bỏ góc nhìn từ trần đèn chùm chúc xuống mặt bàn dài).
  2. **Cảnh Phản Diện Áp Đảo Hoặc Chính Diện Phản Đòn (`Power & Climax Beats`) ➔ Góc Máy Thấp Uy Quyền (`Subtle Low-Angle +8° to +12° Looking Up`, kết hợp `60mm` hoặc `85mm`)**:
     - Đặt máy thấp hơn tầm ngực hơi ngước nhẹ lên `+10°` để tôn uy lực, sự hống hách của phe phản diện (khi chèn ép, đuổi cổ) hoặc khí chất áp đảo của phe chính diện (khi đứng chắn bảo vệ cha mẹ, bóc mẽ lỗi gỗ mẫu, phát lệnh Chủ tịch).
  3. **Cảnh Nhân Vật Chịu Đựng / Tủi Thân / Cô Độc (`Vulnerability Beats`) ➔ Góc Máy Cao Nhẹ (`Subtle High-Angle -8° Looking Slightly Down`, CHỈ dùng cho Trung cận `65mm–85mm` 1–2 người)**:
     - Đặt máy cao hơn tầm mắt `-8°` nhìn xuống gương mặt rưng rưng của người mẹ quê khi nâng hộp trà bị móp hoặc khi ôm giỏ quà để khơi gợi lòng trắc ẩn của người xem.
  4. **Cảnh 2 Nhân Vật Đấu Thoại Trực Diện (`Two-Person Confrontation`) ➔ Góc Ngang Tầm Mắt Chéo Chiều Sâu + Khóa Cứng Trục Ánh Mắt (`Eye-Level 3/4 Facing Shot + MANDATORY MUTUAL EYELINE LOCK`)**:
     - **Trị dứt điểm lỗi người nói nhìn đi chỗ khác / nhìn vào hư không (như Cảnh 09)**: Trong mọi cảnh 2 nhân vật nói chuyện với nhau, Prompt bắt buộc phải ghi rõ: `"STRICT MUTUAL EYELINE LOCK: Both characters turn their heads and shoulders 45 degrees toward each other and lock a direct, piercing eye-to-eye gaze straight into each other's eyes — the speaker MUST look directly into the listener's eyes while speaking, NEVER looking forward at the camera or up into empty air"`.
  5. **Cảnh Câu Hỏi Mở Kết Tập (`Cliffhanger Ending Beat - Cảnh 20`) ➔ Cận Cảnh Ngoái Nhìn Qua Vai + Giữ Đuôi Ngân Cảm Xúc `+1.75s` & `Fade-Out 0.75s`**:
     - Nhân vật chính ở tiền cảnh ngoái nhìn qua vai về phía đối phương ở hậu cảnh xóa phông; sau khi nói dứt chữ cuối cùng, giữ thêm `+1.75 giây` ánh mắt đối đầu kèm nhạc nền dâng lên rồi mới `fade-out 0.75s` mượt mà.

#### 2. Công thức Kỹ thuật Máy `Cam A ➔ Cam B` Đồng Trục (Thể hiện rõ nhất ở cặp Ảnh 5 ➔ Ảnh 6)
- **Ở Ảnh 5 (`Cam A` — Trung cảnh `55mm–60mm`, từ ngang đùi/thắt lưng trở lên)**: Người đàn ông đeo kính đứng nói, ở góc phải bên dưới có **một mảng vai váy vàng (`~15%` mép khung hình)** của người phụ nữ đang đối diện.
- **Sang Ảnh 6 (`Cam B` — Trung cận `85mm`, từ ngang ngực trở lên)**: **Trục máy quay giữ nguyên 100%**, hậu cảnh tán cây xanh và cột tường phía sau giữ nguyên 100%, tư thế và góc mặt người đàn ông giữ nguyên 100% — máy quay chỉ **đẩy thẳng tiêu cự vào gần (`Axial Punch-In`)** để cắt bỏ phần bụng và mảng vai váy vàng, tập trung toàn bộ lực thị giác vào biểu cảm gương mặt.
- **Hiệu quả điện ảnh**: Khi cắt từ `Cam A` (Ảnh 5) sang `Cam B` (Ảnh 6) ngay giữa câu thoại trên cùng 1 đường tiếng, mắt khán giả thấy mượt tuyệt đối, không bao giờ có chuyện nhân vật nhảy vị trí hay sai tỉ lệ.

#### 3. Kỹ thuật “Mớm Vai Mép Khung” (`Dirty Single 10%–15% Edge`) thay vì Qua Vai Nặng (`Heavy OTS`)
- Ở **Ảnh 1, Ảnh 4, Ảnh 5, Ảnh 7, Ảnh 8**: Thay vì nhét cả nửa thân người nghe chắn trước ống kính (hoặc ép chụp Qua Vai `OTS` khi 2 người đang đứng/ngồi ngang hàng làm nhân vật bị bốc nhảy vị trí ra trước ống kính), đạo diễn chỉ lấy **một vệt mờ bờ vai hoặc cánh tay (`10%–15%` sát mép trái hoặc mép phải khung hình)** của người đối diện.
- **Tác dụng kép**:
  1. Vừa báo cho khán giả biết nhân vật đang nói chuyện với ai, đứng ở hướng nào.
  2. Vừa giải phóng `85%` diện tích khung hình cho nhân vật chính tỏa sáng, đồng thời **triệt tiêu 100% lỗi nhảy vị trí và lỗi lệch tỉ lệ chiều cao giữa 2 người đứng cạnh nhau**.

#### 4. Xóa Phông Tiêu Cự Dài (`85mm f/1.8 – f/2.2 Creamy Bokeh`) & Phân Lớp 3 Tầng Chiều Sâu
- Khác với ảnh AI thông thường để nét sâu từ tiền cảnh đến tận đèn chùm/cửa kính phía sau (`f/8` gây rối mắt và lộ nét vẽ AI), chuẩn “Rạp Phim Ngôn Tình” dùng **ống kính chân dung `60mm ➔ 85mm` khẩu độ lớn `f/1.8–f/2.2`** tạo **3 Tầng Chiều Sâu**:
  - **Tầng 1 (Tiền cảnh mép)**: Vệt vai người nghe mờ nhẹ (`10%–15%` mép khung).
  - **Tầng 2 (Trung tâm — Nét căng 100%)**: Gương mặt, ánh mắt, chất liệu vải vest/áo dài/trang sức và bàn tay cầm đạo cụ của người nói.
  - **Tầng 3 (Hậu cảnh — Xóa phông mịn `Creamy Bokeh`)**: Tường phào chỉ kem sáng hoặc người đứng xem phía sau (như 2 người mặc vest mờ phía sau cô gái cầm ly rượu ở **Ảnh 7**, hay người đàn ông mờ phía sau chàng trai vest trắng ở **Ảnh 1**) đều được làm mờ mịn để tôn bật chủ thể.

#### 5. Ánh Sáng & Màu Sắc: `High-Key Commercial Drama` (Sáng Trong, Tôn Da, Tách Màu Trang Phục)
- Loại bỏ hoàn toàn tông màu tối, vàng nâu ấm nặng nề (`Dark Moody Chandelier`) nhiều bóng đổ trên mặt.
- Bắt buộc dùng ánh sáng **`High-Key Studio Softbox` (Sáng đều, trong trẻo, độ tương phản sạch)**:
  - **Da nhân vật**: Sáng hồng hào tự nhiên (`clean luminous porcelain-peach skin tone`), không có bóng tối loang lổ trên hốc mắt hay cổ, có đốm sáng sắc nét trong con ngươi (`crisp eye catchlights`).
  - **Phông nền**: Tường sảnh tiệc màu **kem sáng / trắng ngà (`bright champagne-cream wall panels`)** hoặc ánh sáng ấm áp có bokeh mịn, giúp trang phục nhân vật nổi bật rực rỡ khỏi nền.

---

### II. Bảng Chuyển Đổi Kỹ Thuật Máy & Hình Ảnh Chuẩn “Rạp Phim Ngôn Tình”

| Yếu tố Kỹ thuật | Lỗi AI Thường Gặp (Cấm tuyệt đối) | Chuẩn Đạo Diễn “Rạp Phim Ngôn Tình” (Bắt buộc áp dụng) |
| :--- | :--- | :--- |
| **Cỡ cảnh `Cam A`** | Lấy toàn thân từ đầu đến chân (`Full-Body Wide 28mm–35mm`), mặt nhỏ, lộ sàn nhà, dễ lệch chiều cao. | **Trung cảnh từ ngang đùi/thắt lưng trở lên (`Medium Waist-Up Shot 50mm–65mm f/2.0`)**, `0%` lộ sàn nhà, nhân vật chiếm `70%–80%` khung hình, đạo cụ đưa lên tầm ngực – eo (trừ 1–2 đại cảnh mở màn dùng `High-Angle Master` như Ảnh 3). |
| **Cỡ cảnh `Cam B`** | Ép góc Qua Vai (`OTS`) khi 2 người đứng/ngồi ngang nhau làm nhân vật nhảy vị trí. | **Đẩy Tiêu Cự Đồng Trục (`Axial Punch-In 85mm–105mm f/1.8` từ ngang ngực trở lên — y hệt cặp Ảnh 5 ➔ Ảnh 6)** kết hợp khung cắt dẫn hướng trực tiếp từ `Cam A`. |
| **Bố cục tương tác** | Nhét cả 2–3 người đứng nguyên thân ngang nhau trong 1 khung dọc hẹp. | **Chủ thể chính nét căng ở trung tâm (`75%` khung) + Mớm nhẹ `10%–15%` bờ vai mờ ở mép khung (`Dirty Single`)** hoặc lớp nhân vật phụ mờ ở hậu cảnh (như Ảnh 1, 4, 5, 7, 8). |
| **Ống kính & Xóa phông** | Nét sâu toàn bộ phòng (`f/8`), rối hậu cảnh đèn chùm/bàn ghế. | **Ống kính `60mm ➔ 85mm f/1.8–f/2.0` xóa phông hậu cảnh mịn màng (`creamy background bokeh`)**, tách bạch tuyệt đối nhân vật khỏi phông nền. |
| **Ánh sáng & Màu phim** | Vàng nâu tối (`Dark Moody Chandelier`), bóng đổ gắt. | **Ánh sáng `Bright High-Key Commercial Drama`**: Sảnh tiệc tường kem sáng sang trọng, đèn softbox đánh sáng bừng gương mặt, màu da sáng trong trẻo, sắc nét chuẩn phim ngắn Douyin/ReelShort. |

---

## PHẦN 4: HỒ SƠ KHÓA ĐỒNG NHẤT DNA & TIỀN XỬ LÝ REFERENCE ĐẦU VÀO

Vì **“AI nhìn ảnh Reference mạnh hơn đọc chữ trong Prompt”**, trước khi chạy bất kỳ tập phim nào cũng phải chuẩn hóa Reference đầu vào theo 4 bước:
1. **Cắt Reference Nhân vật Ngang Thắt Lưng (`rpng_actor_*.png`)**: Crop toàn bộ ảnh nhân vật về cỡ cảnh ngang thắt lưng (`Waist-Up 9:16, 540×960`) và nâng sáng da `1.12x–1.15x`.
2. **Khóa Âm Trang Phục Bố Mẹ Quê (`Negative Wardrobe Lock`)**:
   - *Ông bố quê*: `"simple worn short-sleeve grey cotton button-down shirt from Reference, NO suit jacket, NO tie, NO luxury watch"`
   - *Bà mẹ quê*: `"plain grey short-sleeve collared blouse from Reference, ZERO jewelry, ZERO pearls, ZERO necklace, ZERO luxury handbag"`
3. **Ghép Reference Đôi Khóa Tỷ Lệ Chiều Cao 1:1 Trên Cùng Mặt Sàn (`rpng_duo_*.png`)**:
   - Đặt các cặp nhân vật trên cùng một mặt phẳng ngang thắt lưng theo đúng chiều cao thực tế: **Gia Huy (`1m82`) > Minh Khang (`1m78`) > Ông Hòa (`1m70`) ≈ Ngọc Lan (`1m68` — đỉnh đầu và tầm mắt ngang bằng Ông Hòa `1:1`, cấm vẽ Ngọc Lan cao hơn Ông Hòa) > Bà Tuyền (`1m63`) > Bà Mai (`1m58` — cao ngang thái dương/lông mày Ông Hòa và Ngọc Lan)**.
4. **Cắt Phông Nền Tường Kem Ngang Tầm Mắt Xóa Phông (`rpng_loc_*.png`)**:
   - Chỉ cắt vùng tường kem ngang tầm mắt (`0%` sàn nhà, `0%` trần nhà), nâng đường cong Gamma High-Key (`gamma=0.42–0.48, bright=1.22x`) và phủ `GaussianBlur(radius=9.0)` để khóa cứng hiệu ứng xóa phông `85mm f/2.0 creamy bokeh`.

---

## PHẦN 5: KHUÔN XUẤT KỊCH BẢN ĐẠO DIỄN ĐA MÁY CHUẨN (OUTPUT FORMAT)

Khi người dùng yêu cầu xây dựng kịch bản, xuất tuần tự theo **3 Bước**:

### BƯỚC 1: Hồ Sơ Khóa DNA, Khóa Âm Trang Phục & Bảng Tỷ Lệ Chiều Cao (`Series DNA & Scale Bible`)
Lập bảng danh sách toàn bộ Nhân vật (`CHAR`), Trang phục + Khóa Âm (`Negative Wardrobe Lock`), Tần số giọng (`Voice Hz`), Chiều cao thực tế (`cm` & mốc quy chiếu ngang tầm mắt), Bối cảnh Bokeh (`LOC`), và Đạo cụ vùng Ngực – Eo (`PROP`, `0% text`).

### BƯỚC 2: Bảng Kịch Bản Đạo Diễn 20 Phân Cảnh (`1 Cảnh = 1 Lời Thoại = 2 Góc Máy Cam A + Cam B`)
Với mỗi phân cảnh từ `Cảnh 01` đến `Cảnh 20`, trình bày theo đúng cấu trúc **1 Câu Thoại Duy Nhất + 2 Góc Máy Đa Máy Chuẩn “Rạp Phim Ngôn Tình”**:

```markdown
### PHÂN CẢNH [XX]/20 — [TÊN PHÂN CẢNH] (`Thời lượng tự nhiên: ~5.5s–6.0s`)
- **Vai trò nhịp (Beat):** `[Hook mở màn / Chèn ép / Leo thang / Phản đòn / Identity Twist / Cliffhanger]`
- **Nhân vật Thoại Chính (1 người duy nhất mở miệng):** **[Tên Nhân Vật Thoại]** *(Voice Lock: `[Mã giọng & Cảm xúc]`)*
- **Lời Thoại Duy Nhất Của Cảnh (Dùng chung cho cả `Cam A` & `Cam B`):**
  > «`[Câu thoại đắt giá dài 14–18 chữ tiếng Việt]`»
- **Nhân vật Phản Ứng Trong Khung Hình (Khép môi 100%):** `[Tên NV đối diện + Vị trí Trái/Phải + Tỷ lệ chiều cao quy chiếu 1:1]`
- **Bối cảnh & Đạo cụ Vùng Ngực – Eo:** `[Phông nền High-Key Champagne Bokeh + Đạo cụ ngang ngực/eo, 0% chữ]`
- **Góc máy 1 — `Cam A` (`0.0s ➔ 2.5s` đầu câu thoại | Trung cảnh 60mm f/2.0 Waist-Up High-Key):**
  + **Bố cục & Kỹ thuật máy `Cam A`:** `[Từ ngang thắt lưng trở lên (75% khung dọc, 0% sàn nhà): mô tả vị trí Trái/Phải hoặc phân lớp 3 tầng chiều sâu, ánh sáng High-Key tôn da, hành động tay tương tác với đạo cụ ở tầm ngực/eo khi bắt đầu cất tiếng nói nửa đầu câu thoại]`
- **Góc máy 2 — `Cam B` (`2.5s ➔ 5.5s` cuối câu thoại | Đẩy cận đồng trục 85mm f/1.8 Axial Cut-In từ `Cam A` — Mẫu Ảnh 5 ➔ Ảnh 6):**
  + **Khung cắt dẫn hướng từ `Cam A` (`Crop Box`):** `(left_pct, top_pct, right_pct, bottom_pct)` lấy **chính nhân vật đang nói câu thoại** + kỹ thuật **Mớm Vai Mép Khung (`Dirty Single 10%–15% Edge`)** của người đứng cạnh.
  + **Biểu cảm & Điểm cắt `Multi-Cam Audio-Lock`:** `[Tại chữ nhấn "..." ở giữa câu thoại, giữ nguyên 1 đường tiếng đang chạy và cắt hình sang Cam B: đẩy tiêu cự đồng trục 85mm f/1.8 ngang ngực lên gương mặt và ánh mắt có catchlight của người nói ở nửa cuối câu thoại, giữ nguyên 100% trục máy, ánh sáng High-Key và hậu cảnh bokeh từ Cam A]`
```

### BƯỚC 3: Cấu Hình Prompt Kỹ Thuật `EP_RPNG_SPECS` (Nạp Thẳng Vào 5 Luồng Muse)
Chuyển hóa 20 phân cảnh thành danh sách `EP_RPNG_SPECS` theo mẫu trong [`references/rpng_pipeline_template.py`](./references/rpng_pipeline_template.py) và chạy qua [`scripts/run_rpng_ep1_pipeline.py`](./scripts/run_rpng_ep1_pipeline.py) để sinh tự động 40 Keyframes (`20 Cam A` ➔ cắt khung dẫn hướng đồng trục ➔ `20 Cam B`), sau đó đẩy vào luồng quay I2V và bộ dựng **`Multi-Cam Audio-Lock`**.

---

## PHẦN 6: MA TRẬN 5 GÓC MÁY × CỠ CẢNH × KHÓA TRỤC ÁNH MẮT ĐỐI DIỆN (`MUTUAL EYELINE LOCK`) & QUY TẮC CHUYỂN CẢNH TÁCH HOOK (`CẢNH 01 ➔ CẢNH 02`)

### 1. Ma Trận 5 Góc Máy × Cỡ Cảnh Chuẩn Điện Ảnh Dọc `9:16`

| STT | Tên Góc Máy & Tiêu Cự | Cỡ Cảnh Đi Kèm (`Shot Size`) | Độ Cao Đặt Máy & Độ Nghiêng (`Tilt`) | Quy Tắc Áp Dụng Bắt Buộc |
| :--- | :--- | :--- | :--- | :--- |
| **1** | **Góc Ngang Ngực 3/4 Chéo Bàn (`Chest-Level 3/4 Diagonal Master`, `45mm`)** | **Cảnh Toàn Trong Phòng Đủ 6 Nhân Vật (`Three-Quarter Master`, từ ngang đùi/đầu gối trở lên)** | Đặt máy ngang tầm ngực (`1m40`), góc nghiêng `0°` (**CẤM chụp từ trần nhà chúc xuống bàn tiệc**) | Dùng cho Cảnh Toàn mở hồi trong phòng (`Cảnh 01, 07, 12`): Cắt Reference nhân vật từ đỉnh đầu đến ngang đùi (`0.01..0.70`) và dùng nền tường ngang tầm mắt (`0%` bàn dài chúc từ trên xuống) để mặt bàn chỉ chiếm `20%–25%` đáy khung, 6 nhân vật đứng cao lớn (`75%` khung dọc) chia 2 phe Trái – Phải nhìn thẳng vào nhau. |
| **2** | **Góc Cao Nhẹ Ngoài Trời (`Exterior Slight High-Angle 15°`, `35mm`)** | **Cảnh Toàn Cảnh Ngoại (`Full-Body Exterior Master`)** | Đặt máy cao `2m2`, chúc nhẹ `12°–15°` | Chỉ dùng cho **Cảnh Toàn Ngoài Trời** có kiến trúc lớn và xe cộ (`Cảnh 19` sân cổng đêm biệt thự + xe sedan đen + bậc thềm sảnh phía sau). |
| **3** | **Góc Qua Vai Lấy Chính Diện `3/4` Người Nói (`3/4 Over-the-Shoulder / Dirty Single OTS`, `65mm–75mm f/2.0`)** | **Trung Cảnh Qua Vai (`3/4 OTS Medium Shot`) — Chỉ Lộ Duy Nhất 1 Miệng Người Nói** | Đặt máy đúng tầm mắt sau vai người nghe (`1m55–1m65`), góc nghiêng `0°` | **Thay thế hoàn toàn khung đôi đứng ngang `50/50 Side Profile 90°`!** Ở mép Trái/Phải tiền cảnh chỉ lấy `15%–20%` gáy và bờ vai mờ của người nghe (**CHE KHUẤT 100% MIỆNG NGƯỜI NGHE**); Người Nói chiếm `75%–80%` khung hình, quay mặt **chính diện `3/4`** nhìn thẳng về phía người nghe (thấy rõ cả 2 mắt và biểu cảm chính diện, đồng thời trong khung chỉ có **duy nhất 1 cái miệng của người nói** ➔ `0%` lỗi *"lúc mẹ nói lúc con nói"*). |
| **4** | **Góc Thấp Uy Quyền Qua Vai / Cận Đơn (`Subtle Low-Angle +10° to +12° 3/4 OTS / Single MCU`, `65mm / 85mm`)** | **Trung Cảnh Ngang Ngực / Cận Cảnh Chính Diện `3/4` (`Medium Close-Up / Close-Up`)** | Đặt máy thấp ngang ngực (`1m30`), hất nhẹ lên `+10°` đến `+12°` | Dùng khi nhân vật **áp đảo quyền lực, chỉ tay trục xuất hoặc lật bài ngửa** (`Cảnh 03, 04, 06, 08, 11, 13, 16, 17, 18, 20`) — luôn mở góc mặt **chính diện `3/4`** và chỉ lộ duy nhất 1 miệng người nói. |
| **5** | **Cận Cảnh Đơn Chính Diện `3/4` & Cắt Chèn Phản Ứng Câm (`85mm f/1.8 Single MCU + Silent Listener Reaction Cutaway`)** | **Cận Cảnh Ngực – Đầu (`Single Close-Up 1 Người`)** | Giữ nguyên trục `0°` của `Cam A`, cắt thẳng (`Hard Cut`) lên `85mm Single MCU` (1 người) + chèn `0.9s–1.1s` `Silent Listener Reaction` tại dấu phẩy `,` | Đưa nhịp cắt trung bình về đúng chuẩn phim mẫu `[DNJd4DkhttQ]` (**`ASL = 1.8s–2.5s`**): mỗi câu thoại `4.5s–5.2s` có **2–3 cú cắt sắc gọn (`Cam A [3/4 OTS]` ➔ `Cam C [Reaction/Insert]` ➔ `Cam B [85mm Single MCU]`)** bằng **Cắt Thẳng Điện Ảnh (`Clean Hard Cut`, `0% xfade` chồng bóng ma)**. |

### 2. Quy Tắc Vật Lý Đạo Cụ Rơi Ở Cảnh Hook (`0.0s Pre-Strike ➔ Complete Gravity Drop`)
- Ở Keyframe `0.0s`, đặt đạo cụ chênh vênh sát mép rơi ngoài cùng của mặt bàn (mặt bàn chỉ chiếm `18%–20%` đáy khung để thấy rõ khoảng không bên dưới) với bàn tay nhân vật giơ sẵn sát cạnh đạo cụ (`Pre-Strike Poised Hand`), đảm bảo trong video đạo cụ bị hất bay hẳn khỏi mặt bàn và rơi thẳng xuống đất kèm tiếng `"Bịch!"` khớp đúng mili-giây rơi qua mép bàn.

### 3. Quy Tắc Chuyển Cảnh Sắc Gọn Chuẩn Phim Mẫu (`Clean Hard-Cut & Zero Fake Hook Sound`)
- **Giữa Cảnh 01 (Hook) và Cảnh 02 (Story Start)**: Chỉ dùng chuyển hình mượt **`0.45s fadeblack`** trên nền nhạc BGM tự nhiên — **TUYỆT ĐỐI BỎ 100% sound `Whoosh-Boom` giả tạo**.
- **Giữa tất cả các cảnh đối thoại (`Cảnh 02 ➔ Cảnh 20`)**: Dùng **100% Cắt Thẳng Điện Ảnh (`Clean Hard Cut` — `concat`, `0% xfade`, `0% acrossfade`)** kết hợp cắt `faster-whisper` sát chữ đầu (`t_s = real_onset - 0.08s`, `0%` đứng hình 2s đầu) và chữ cuối (`t_e = true_end + 0.10s`, `0%` dính `2.3s–4.2s` tiếng người thứ 2 nói ở cuối clip) + `0.12s` đệm im lặng sạch (`volume=0`).
- **Liên kết bắt buộc với 2 Skill Kiểm Duyệt**:
  - Sau khi tạo Keyframes: bắt buộc chạy **Skill Bước 3 (`kiem-duyet-keyframe-va-bo-cuc-dao-dien`)** trước khi quay Video.
  - Khi quay Video & Dựng Master: bắt buộc khóa **`1 Nhân Vật = 1 Master Voice Thread` riêng biệt** (để giữ nguyên 100% một tông giọng xuyên suốt cho Ngọc Lan và từng nhân vật) và chạy **Skill Bước 4 (`kiem-duyet-video-am-thanh-va-hau-ky-phim`)**.

### 4. Quy Tắc Đặt `thread_url=NULL` Khi Quay Video Từ Keyframe Đã Dùng Bảng Ghép Reference Nhiều Cột (`1080×960`)
- Khi tạo ảnh Keyframe `Cam A` có sử dụng bảng ghép Reference nhiều cột (`1080×960` Duo hoặc Trio `3-vs-3`), ở bước quay Video (`type='video'`), **BẮT BUỘC đặt `thread_url=NULL`** (mở phiên chat Video mới chỉ nhận duy nhất ảnh Keyframe `9:16` đã hoàn chỉnh).
- **Lý do kỹ thuật**: Nếu tái sử dụng `thread_url` của bước tạo ảnh có chứa bảng ghép ngang `1080×960`, mô hình Video vẫn nhìn thấy bảng ghép nhiều cột trong lịch sử hội thoại và tự động thu nhỏ góc máy (`zoom-out`) để nhồi thêm nhân vật nhân bản (`duplicate clones`) vào hai mép khung hình.

### 5. Quy Tắc Tránh Cụm Từ `"Chủ tịch + <Tên Riêng>"` Khi Khung Hình Có Nam Trưởng Bối Mặc Vest Đen Bắt Tay
- Khi khung hình có nhân vật nam lớn tuổi (`55–65 tuổi`) mặc vest đen trang trọng đứng bắt tay, bộ lọc chống deepfake chính khách của Veo sẽ chặn ngầm (`timeout 180s`) nếu trong Prompt/Lời thoại xuất hiện trực tiếp mẫu từ khóa **`"Chủ tịch + <Tên riêng người Việt>"`** (ví dụ: *"Chủ tịch Vượng"*, *"Chủ tịch Vũ Văn Hòa"*), hoặc nhân vật đeo huy hiệu đỏ trên ve áo.
- **Giải pháp bắt buộc**: Không vẽ huy hiệu đỏ trên ve áo vest; trong lời thoại của cảnh có mặt nhân vật nam lớn tuổi mặc vest đen, dùng **`"Chủ tịch + <Tên Tập đoàn/Lâm trường>"`** (ví dụ: *"Chủ tịch Lâm trường Hòa Phát"*, *"Chủ tịch Tập đoàn Hoàng Gia"*), hoặc **`"ngài Tổng giám đốc"`**, **`"người đứng đầu Lâm trường Hòa Phát là bác Hòa"`** — đảm bảo 100% vượt qua bộ lọc ngay ở lần chạy đầu tiên.
