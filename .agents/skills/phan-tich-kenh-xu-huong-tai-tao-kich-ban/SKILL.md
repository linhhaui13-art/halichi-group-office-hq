---
name: phan-tich-kenh-xu-huong-tai-tao-kich-ban
description: >-
  Kỹ năng Phòng 1 (Minh Xu hướng Việt & Vân Xu hướng Ngoại) — Radar Kép săn xu hướng trên cả
  Page Reels Đối Thủ (Facebook Reels, TikTok, YouTube Shorts) VÀ Hội Nhóm Facebook (VN & US)
  qua Muse AI (Meta) + Facebook Connector. Tự lọc video đột biến (>=3x) & bài hội nhóm tranh luận
  cao, giải phẫu DNA kênh + 14 yếu tố triệu view, hợp lưu thành Concept Nguyên gốc 100% (xanh BKT)
  và xuất Brief 3 Hook trình Linh CEO (stage 0 -> 1), kèm chế độ gọi lẻ viết kịch bản chi tiết.
---

# Kỹ Năng Phòng 1: Radar Kép (Page Đối Thủ + Hội Nhóm) & Tái Tạo Kịch Bản Triệu View

Kỹ năng này vận hành **Radar Kép (Dual Radar)** cho **Phòng 1 — Nghiên cứu Xu hướng (`stage 0 → 1`)**:
- **Luồng A — Quét Page Đối Thủ (Reels/Video):** Bắt video đột biến view (`>= 3.0x` trung bình Page) để rút **Hook thị giác `0–3s`, Đạo cụ mỏ neo `0.0s`, Nhịp cắt & Hormone cảm xúc**.
- **Luồng B — Quét Hội Nhóm (Facebook Groups VN & US):** Bắt bài viết/tâm sự có **Comment tranh luận 2 chiều & Share bùng nổ** để rút **Cốt truyện đời thật, Mâu thuẫn dễ cãi nhau & Bình luận mồi tự nhiên**.
- **Hợp lưu (Fusion Engine):** Lấy **chất liệu mâu thuẫn từ Hội Nhóm** bọc vào **cấu trúc Hook 3s & nhịp dựng triệu view của Page Reels** → tái tạo **100% Original Content** chuẩn xanh BKT.

---

## 0. PHÂN LUỒNG 2 CHẾ ĐỘ VẬN HÀNH (CHỌN ĐÚNG TRƯỚC KHI CHẠY)

| Chế độ | Khi nào kích hoạt | Phạm vi thực thi | Cổng dừng |
|---|---|---|---|
| **CHẾ ĐỘ 1 — PIPELINE PHÒNG 1 (`AUTO` · Mặc định cho Minh & Vân)** | Khi chạy trong dây chuyền Văn phòng ảo (`stage 0 → 1`), xử lý dữ liệu từ `muse_meta_scout_bridge.py` / `nhap-dang-lam.json` hoặc lệnh `run --room 1` | Quét/Đọc dữ liệu thật (Page + Group) → Chấm điểm Radar (0–100, Hạng S/A/B/C) → Giải phẫu 14 yếu tố rút gọn → **Xuất Brief + 3 Phương án Hook `0–3s` trình Linh CEO**. **KHÔNG viết phân cảnh chi tiết** (nhường Phòng 2: Hạnh/Khôi/Vũ). | **KHÔNG dừng hỏi** — xuất thẳng Brief chuẩn nộp `stage 1`. |
| **CHẾ ĐỘ 2 — GỌI LẺ FULL SCRIPT (`MANUAL`)** | Khi người dùng chat trực tiếp gửi link kênh/video/nhóm và yêu cầu mổ xẻ hoặc viết kịch bản trọn gói | Chạy đủ **Giai đoạn 1 (Giải phẫu 2 tầng)** → **Giai đoạn 2 (3 Hướng chiến lược)** → Dừng chốt → **Giai đoạn 3 (Kịch bản chi tiết Khuôn A/B/C)**. | **Có cổng dừng** sau Giai đoạn 2 (trừ khi người dùng lệnh chạy gộp từ đầu). |

---

## 1. QUY TẮC BẤT KHẢ XÂM PHẠM

1. **Trung thực dữ liệu gốc (Zero Hallucination):**
   - Ưu tiên dữ liệu quét thật từ **Trạm Muse Meta** (`data/muse_skills/fb_dual_trend_scout.zip` + `backend/muse_meta_scout_bridge.py`) đổ về `bo-nho/rieng/minh/nhap-dang-lam.json` (VN) hoặc `bo-nho/rieng/van/nhap-dang-lam.json` (US), cấu hình nguồn tại `data/watchlist_radar.json`.
   - Khi quét trực tiếp URL kênh/nhóm bằng trình duyệt hoặc web search mà bị chặn login/CAPTCHA: **dừng thu thập tự động**, báo rõ để chạy qua Trạm Muse Meta hoặc nhận 3–5 mẫu thật từ người dùng. **Tuyệt đối không bịa link nguồn, không bịa số view/comment.**
2. **Phân vai thị trường tuyệt đối (Minh VN vs. Vân US):**
   - **Minh (`minh` — `vn-*`):** Quét Page Reels & Hội nhóm Việt Nam / Douyin Duanju (*gia đình, mẹ chồng nàng dâu, hào môn, hiếu thảo, lật mặt tay nghề*). Khóa văn hoá Việt thực tế, giọng Bắc Hà Nội.
   - **Vân (`van` — `us-*`):** Quét Page Reels/Shorts & Hội nhóm Bắc Mỹ (*ReelShort, DramaBox, Family Drama US, AITA, HOA, Prenup, Trust Fund, Black Amex, Hidden Billionaire*). Cấm dịch máy mô-típ phong kiến Á Đông sang kênh Mỹ.
   - **Loại trừ cứng:** Tuyệt đối không chạm vào `tin-nay-nghia-la-gi` (`@tinnaynghialagi`).
3. **100% Tái tạo Nguyên gốc (Rebuild, Not Copy):**
   - Giữ lại **Naked Engine** (cấu trúc xung đột, hormone cảm xúc, nhịp cắt, cơ chế giữ chân, mô hình Hook), nhưng **thay mới 100%** tên nhân vật, ngoại hình, bối cảnh cụ thể, đạo cụ mỏ neo và câu chữ lời thoại để đạt chuẩn *Original Content* trên Meta / TikTok / YouTube.

---

## 2. CHUẨN RADAR KÉP & THANG CHẤM ĐIỂM TÍN HIỆU (0–100 ĐIỂM)

Trước khi đưa tín hiệu vào giải phẫu, Phòng 1 lọc theo bộ tiêu chuẩn sau (được tính tự động trong `backend/muse_meta_scout_bridge.py`):

### Luồng A — Tiêu chuẩn Lọc Page Đối Thủ (Reels / Video)
- **Tỷ lệ Đột biến (Outlier Ratio):** `Lượt xem video / Trung bình 10 video gần nhất của Page >= 3.0x` (ưu tiên `>= 5.0x`).
- **Ngưỡng View tối thiểu:** `>= 50.000 views` (VN) hoặc `>= 100.000 views` (US) trong vòng `<= 14 ngày`.
- **Đủ 3 yếu tố tái chế sang Phim AI 9:16:** Có xung đột đối thoại rõ ở `0–3s`, có **Đạo cụ mỏ neo vật lý** đặt được ở vùng ngực–bụng (`Y: 850–1200px`), không phụ thuộc hiệu ứng cháy nổ/đông người phức tạp.

### Luồng B — Tiêu chuẩn Lọc Hội Nhóm Facebook (Groups VN & US)
- **Tỷ lệ Tranh luận (Debate Signal):** Bài viết/tâm sự có `>= 80 bình luận` (VN) hoặc `>= 100 bình luận` (US) VÀ `>= 20 lượt chia sẻ`, đặc biệt ưu tiên bài có tỷ lệ `Bình luận / Cảm xúc >= 15%` (dấu hiệu khán giả cãi nhau 2 phe mạnh).
- **Độ chuyển thể kịch tính (Drama Adaptability):** Rút ra được tối thiểu **1 nghịch lý vị thế**, **1 bằng chứng/đạo cụ lật mặt** và **1 câu hỏi mở 2 chiều** kéo bình luận tự nhiên.
- **Lọc rủi ro Hội nhóm:** Loại ngay bài chính trị, tôn giáo, bạo lực đẫm máu, 18+, công kích cá nhân có thật hoặc tin giả câu tương tác.

### Xếp hạng Tín hiệu Radar (`S / A / B / C`)
- **Hạng `S` (`85–100 điểm`):** Đẩy thẳng lên đầu hàng đợi `stage 0 → 1`, đề xuất làm **Series 3–5 tập** nếu có nhánh mở rộng.
- **Hạng `A` (`70–84 điểm`):** Đạt chuẩn sản xuất ngay 1 tập độc lập trình `Linh CEO`.
- **Hạng `B` (`55–69 điểm`):** Chỉ giữ ở bàn nháp (`nhap-dang-lam.json`) để ghép cặp (ví dụ: lấy cốt truyện Hội nhóm hạng B ghép với Hook Page Reels hạng S).
- **Hạng `C` (`< 55 điểm` hoặc vi phạm BKT):** Loại bỏ, ghi log tránh quét lặp.

### Lệnh vận hành Cầu nối Muse Meta (Phòng 1)
```powershell
# 1. Tạo prompt Radar Kép (Page + Group) từ data/watchlist_radar.json
python .\backend\muse_meta_scout_bridge.py build-prompt --market vn --mode both
python .\backend\muse_meta_scout_bridge.py build-prompt --market us --mode both

# 2. Chạy tự động qua Trạm Muse Meta (Chrome Extension + Facebook Connector) & đẩy về Văn phòng ảo
python .\backend\muse_meta_scout_bridge.py run-muse --market vn --mode both --auto-push
python .\backend\muse_meta_scout_bridge.py run-muse --market us --mode both --auto-push

# 3. Nạp thủ công kết quả copy từ web muse.ai (file .json hoặc .md) vào Phòng 1
python .\backend\muse_meta_scout_bridge.py ingest --market vn --input ".\output\muse_vn_raw.md" --auto-push

# 4. Đóng gói lại gói skill .zip nạp lên muse.ai sau khi chỉnh sửa
python .\backend\muse_meta_scout_bridge.py pack-skill
```

---

## 3. ĐẦU RA CHUẨN CHẾ ĐỘ 1 — BRIEF PHÒNG 1 TRÌNH LINH CEO (`stage 0 → 1`)

Khi chạy **Chế độ 1 (Pipeline Phòng 1)**, Minh & Vân bắt buộc xuất gọn, sắc, đủ **6 khối** sau (tuyệt đối không viết tràn sang phân cảnh 20 cảnh của Phòng 2):

1. **Hồ sơ Nguồn Thật & Xếp hạng Radar:**
   - Loại nguồn (`Page Reels` / `Facebook Group` / `Hợp lưu Page × Group`), tên Page/Nhóm, URL thật, ngày ghi nhận (`observed`), chỉ số thật (`Views / Baseline = X.Xx` hoặc `Comments / Shares / Reactions`), điểm Radar (`XX/100 · Hạng S/A`).
2. **Giải phẫu 14 Yếu tố (Bản rút gọn thực chiến cho Showrunner):**
   - Core Plot (1–2 câu) · Động cơ ngầm & Điểm yếu nhân vật · Hormone chủ đạo (`Adrenaline` / `Dopamine` / `Oxytocin`) · Cơ chế giữ chân (`Open Loop` → `Escalation` → `Twist`) · Tác nhân gây bình luận 2 chiều (từ comment thật ở Hội nhóm/Reels).
3. **Naked Engine (Công thức lõi trần trụi):**
   - 1 dòng công thức: `[Nhân vật A ở vị thế X] + [Biến cố/Nghịch lý Y trong 0–3s] + [Vật chứng/Leo thang Z] → [Cú lật hợp pháp/nhân văn W]`.
4. **3 Phương án Hook `0–3s` + Đạo cụ Mỏ neo `0.0s` (Bắt buộc đủ 3 phương án cho Linh CEO chọn):**
   - **Hook 1 (Vật lý cận mép rơi `0.0s`):** Mô tả hành động tay/đạo cụ vùng ngực–bụng + câu thoại mở đầu (`<= 14 từ`).
   - **Hook 2 (Nghịch lý địa vị / Con số sốc):** Câu thoại đâm thẳng vào nỗi đau/định kiến + phản ứng ánh mắt.
   - **Hook 3 (Tranh luận Hội nhóm 2 chiều):** Mở màn bằng tình huống "Ai đúng ai sai?" lấy từ tâm lý tranh cãi thật trong Group.
5. **Góc Tái tạo Original 100% & Đề xuất Page Đích:**
   - Bối cảnh mới, bộ 3 nhân vật mới (VN hoặc US bản địa), đạo cụ mỏ neo mới, Page đích (`vn-*` hoặc `us-*`), định hướng `1 tập đơn` hay `Series 3–5 tập`.
6. **Chốt 4 Lớp Xanh BKT (Monetization Gate):**
   - `[Originality 100%: PASS]` · `[Zero Engagement Bait: PASS]` · `[Resolution Rule 1/4–3/4: PASS]` · `[Linguistic & Visual Clean OCR/STT: PASS]`.

---

## 4. CHẾ ĐỘ 2 — GIẢI PHẪU SÂU & TÁI TẠO KỊCH BẢN TRỌN GÓI (GỌI LẺ MANUAL)

Áp dụng khi người dùng chat trực tiếp yêu cầu mổ xẻ 1 kênh/video/nhóm cụ thể và xuất kịch bản hoàn chỉnh.

### GIAI ĐOẠN 1: GIẢI PHẪU 2 TẦNG (8 CHỈ SỐ KÊNH/NHÓM + 14 YẾU TỐ)

#### PHẦN 1A — Giải Phẫu DNA Cấp Độ Kênh / Hội Nhóm (8 Chỉ Số)
1. **Định vị Ngách & Tệp Khán Giả (Niche & Audience Persona):** Quốc gia, độ tuổi, giới tính, nỗi đau/khát khao khiến họ dừng lướt hoặc nhảy vào tranh luận.
2. **Nhận diện Hình ảnh / Văn phong Thương hiệu (Visual & Tone Signature):** Mô hình nhân vật, trang phục, bối cảnh, ánh sáng, góc máy (nếu là Page) hoặc kiểu kể chuyện/giọng điệu tranh luận (nếu là Group).
3. **Giải mã Bài/Video Đột Biến (Outlier vs. Baseline Analysis):** Chỉ ra đúng **"Biến số kích nổ đề xuất" (Outlier Trigger)** giữa nhóm Top bài nổ view/comment và nhóm trung bình.
4. **Trụ cột Nội dung (Content Pillars):** 3–4 nhóm đề tài cốt lõi lặp đi lặp lại.
5. **Định dạng & Nhịp độ Chuẩn:** Thời lượng vàng (`15s` / `30s` / `60s` / `90s`), mật độ cắt cảnh, tỷ lệ Đối thoại vs. Hành động vật lý.
6. **Quy luật Khung hình `0.0s` / Mở bài Cản lướt:** Bố cục thị giác giây `0.0s` hoặc câu dẫn đầu tiên kéo dừng mắt.
7. **Động cơ Kích hoạt Bình luận & Chia sẻ Tự nhiên:** Chi tiết gây tranh luận 2 phe hoặc đồng cảm đời sống mà không cần xin tương tác.
8. **Mô hình Kiếm tiền & Điểm Rủi ro Chính sách:** Nguồn thu chính và các yếu tố nhạy cảm phải lọc bỏ khi tái tạo.

#### PHẦN 1B — Giải Phẫu Chuyên Sâu 14 Yếu Tố Công Thức Triệu View (Deep Viral Engine)
1. **Core Plot:** Bối cảnh → Trạng thái đầu → Biến cố → Leo thang → Climax/Twist.
2. **Character Mapping:** Main, Antagonist, Catalyst — Động cơ ngầm (*Hidden Motives*) & Điểm yếu chí mạng (*Fatal Flaw*).
3. **Thủ pháp điện ảnh:** Pacing, Camera Angle, Editing, Sound Design & Worldbuilding.
4. **Thông điệp & Giá trị cốt lõi:** Sợi dây cảm xúc giữ chân khán giả.
5. **Tử huyệt cảm xúc (Hormone):** Adrenaline / Dopamine / Oxytocin.
6. **Phẫu thuật Hook `0–3s`:** Visual Hook + Audio/Dialogue Hook + Text Hook.
7. **Retention Engine:** Open Loop, Escalation, Mini-Payoff, Cliffhanger / Loop Ending.
8. **Biểu đồ Cảm xúc:** `LOW/NORMAL → CURIOSITY → TENSION → PEAK → RELEASE → NEW HOOK/LOOP`.
9. **Cấu trúc Chapter / Beat:** 4–6 nhịp kèm chức năng và tỷ lệ thời lượng.
10. **Công thức Tiêu đề & Caption:** Kéo *Cold Traffic* & giữ *Returning Viewers*.
11. **Naked Engine:** Công thức kịch bản lõi đã gọt sạch tên riêng và bối cảnh cũ.
12. **Timeline Chuẩn theo Giây:** Phân bổ mốc giây chính xác (`00–03s`, `03–10s`, ...).
13. **Infinite Series Generator:** Hằng số cố định + biến số thay đổi để sinh 50–100 tập.
14. **Viral Core:** Đúng 3 gạch đầu dòng sắc nhất quyết định đề xuất thuật toán.

### GIAI ĐOẠN 2: ĐỀ XUẤT 3 HƯỚNG TÁI TẠO & CỔNG CHỐT (CHỈ ÁP DỤNG Ở CHẾ ĐỘ 2)
- **HƯỚNG 1 — TÁI TẠO CÙNG NGÁCH ORIGINAL 100%:** Giữ nguyên tệp, thời lượng, hormone; thay mới 100% nhân vật, bối cảnh, đạo cụ; đề xuất 3 ý tưởng mở màn.
- **HƯỚNG 2 — HỢP LƯU HỘI NHÓM × PAGE / ĐỔI THỊ TRƯỜNG (VN ↔ US):** Lấy Naked Engine của Page hoặc mâu thuẫn Hội nhóm bọc sang thị trường/ngách mới ít cạnh tranh hơn; đề xuất 3 ý tưởng mở màn.
- **HƯỚNG 3 — CHUỖI SERIES 5–10 TẬP NUÔI KÊNH:** Biến công thức thành chuỗi liên hoàn chung DNA nhân vật để kênh mới cắn đề xuất nhanh.

> **🛑 ĐIỂM DỪNG CHẾ ĐỘ 2 (KHÔNG DÙNG Ở CHẾ ĐỘ 1 PIPELINE PHÒNG 1):**
> Hỏi người dùng chốt: (1) Hướng `1 / 2 / 3`; (2) Thị trường `VN / US`; (3) Định dạng chia cảnh (`8s Veo 3` / `10s Muse` / `15s Shorts-Reels` / `30–60s POV`); (4) Số lượng kịch bản xuất ngay.

### GIAI ĐOẠN 3: BỘ LỌC XANH BKT & KHUÔN XUẤT KỊCH BẢN (CHỈ ÁP DỤNG Ở CHẾ ĐỘ 2)

#### Bộ Lọc Chính Sách Kiếm Tiền 4 Chốt Chặn (Monetization Safeguard)
1. **100% Originality:** Không bê tên riêng, địa danh, con số đặc thù hay lời thoại gốc.
2. **Zero Engagement Bait:** Cấm tuyệt đối *"like/share/comment/follow"* trong thoại, chữ trên hình và caption. Dùng câu hỏi mở đời sống.
3. **Resolution Rule (1/4 – 3/4):** Tối đa 25% đầu đặt mâu thuẫn; 75% sau phải là xử lý văn minh/hợp pháp, lật ngược bằng chứng hoặc thông điệp nhân văn.
4. **Linguistic DNA & Visual Cleanliness (Né OCR & STT):**
   - Trang phục thanh lịch, 100% vải che phủ kín đáo, không máu me hay bạo lực trực diện.
   - Chuyển từ nhạy cảm sang hành động điện ảnh an toàn:
     + *Bạo lực (tát, đánh, đâm, giết)* → giơ tay cản lại, ánh mắt sững sờ, làm rơi vỡ chiếc ly, bước lùi giữ khoảng cách.
     + *Tiêu cực cực đoan (tự tử, chết chóc)* → đêm dài thức trắng, khép lại quá khứ sang trang mới.
     + *Cam kết tiền/y tế quá đà* → khủng hoảng vận hành, thu hồi đặc quyền hợp tác, biên lai viện phí, kiên trì hồi phục.
     + *Chửi bới/18+* → lời nói lạnh lùng thiếu tôn trọng, mời rời phòng họp, chiếc khuyên tai lạ trên ghế phụ, hai tấm vé máy bay trùng chuyến.

#### Khuôn Xuất Kịch Bản Chi Tiết (Gọi lẻ)
- **Hồ sơ khóa đầu bài:** Định hướng & Thị trường | `CHAR-01`, `CHAR-02` (+ Voice Lock) | `LOC-01` & `PROP-01` (trục `180°`).
- **KHUÔN A (`8s / 10s / 15s` Micro-Drama):** Mỗi phân cảnh ghi rõ Mốc thời gian, Beat, Khóa Nhân vật & Tỷ lệ, Bối cảnh & Đạo cụ, Nhịp 1 / Nhịp 2 hành động + góc máy, Lời thoại + Khóa khẩu hình (chỉ 1 người mở miệng), First Frame Lock & Last Frame Lock.
- **KHUÔN B (`30s / 60s` POV / Voiceover):** Hook 3 lớp (`Visual` + `Text` + `Audio`) + Bảng phân cảnh theo giây + Prompt ảnh tham chiếu 8K (`9:16, 100% opaque Meta CMP-safe wardrobe, no text, no watermark`).
- **KHUÔN C (Series 5–10 tập):** Bảng quy hoạch 5–10 tập (`Tập | Pillar | Tên | Hook 0–3s | Xung đột | Resolution | Câu hỏi mở`) + chi tiết Tập 1.
- **Đóng gói cuối bài:** 3 tiêu đề/thumbnail + Caption 1 câu hỏi mở (`?`) + 4–5 Hashtag + 4 nhãn kiểm duyệt PASS.
