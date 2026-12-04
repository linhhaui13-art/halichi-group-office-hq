# Hướng Dẫn Lệnh Chuẩn — Skill `fb_dual_trend_scout` (Radar Kép Phòng 1)

Skill này dùng cho **Trạm Muse AI (Meta)** để quét cùng lúc **Page Reels đối thủ** và **Hội Nhóm Facebook** cho **Minh (VN)** và **Vân (US)**, sau đó xuất block `HALICHI_RADAR_JSON_V1` nạp thẳng vào Văn phòng ảo HALICHI (`localhost:8787`).

---

## 1. Cách nạp Skill vào Muse AI (`muse.ai`)
1. **Tự động:** Chạy `python .\backend\muse_meta_scout_bridge.py run-muse --market vn --mode both --auto-push` (tự đính kèm `data/muse_skills/fb_dual_trend_scout.zip` và yêu cầu Muse cài vào `~/workspace/custom-skills/fb_dual_trend_scout/`).
2. **Thủ công trên web `muse.ai`:** Tải file `data/muse_skills/fb_dual_trend_scout.zip` lên ô chat Muse và gõ:
   > `Install this custom skill zip into ~/workspace/custom-skills/fb_dual_trend_scout/ and confirm it is active.`

---

## 2. Mẫu Lệnh Quét Chuẩn Thị Trường Việt Nam (`Minh — vn-*`)

```text
Sử dụng skill `fb_dual_trend_scout` chạy RADAR KÉP cho thị trường VIỆT NAM (`market = "vn"`):
- Chế độ quét: Cả Page Reels đối thủ VÀ Hội Nhóm Facebook (tuyệt đối bỏ qua `tin-nay-nghia-la-gi`).
- Danh sách Page theo dõi: {WATCHLIST_PAGES}
- Danh sách Hội Nhóm theo dõi: {WATCHLIST_GROUPS}
- Từ khóa mở rộng nếu danh sách trống: {DISCOVERY_KEYWORDS}
- Ngưỡng lọc:
  + Page Reels: đăng <= 14 ngày, views >= 50,000, tỷ lệ đột biến >= 3.0x trung bình Page.
  + Hội Nhóm: nhóm công khai >= 30,000 thành viên, bài đăng <= 14 ngày, >= 80 bình luận, >= 20 chia sẻ, có tranh luận 2 chiều mạnh.
- Yêu cầu đầu ra:
  1. Chọn tối đa 3 tín hiệu Page Reels + 3 tín hiệu Hội Nhóm chất lượng nhất (kèm 1 đề xuất Hợp lưu Page × Hội Nhóm nếu khớp).
  2. Tái tạo 100% Original Content chuẩn văn hoá Việt Nam, xanh sạch 4 lớp Meta CMP, đủ 3 phương án Hook 0–3s + Đạo cụ mỏ neo 0.0s.
  3. Xuất bảng tóm tắt ngắn tiếng Việt + ĐÚNG 1 khối JSON chuẩn `"schema": "HALICHI_RADAR_JSON_V1"` ở cuối phản hồi.
```

---

## 3. Mẫu Lệnh Quét Chuẩn Thị Trường Mỹ (`Vân — us-*`)

```text
Use skill `fb_dual_trend_scout` to run a DUAL-RADAR scan for the UNITED STATES market (`market = "us"`):
- Scan scope: BOTH competitor Facebook Pages (Reels/Shorts) AND public US Facebook Groups (Family Drama, AITA, HOA, Prenup, Inheritance Confessions).
- Watchlist Pages: {WATCHLIST_PAGES}
- Watchlist Groups: {WATCHLIST_GROUPS}
- Discovery keywords if watchlists are empty: {DISCOVERY_KEYWORDS}
- Filter thresholds:
  + Page Reels: posted <= 14 days ago, views >= 100,000, outlier ratio >= 3.0x Page baseline.
  + Facebook Groups: public US groups >= 30,000 members, posted <= 14 days ago, >= 100 comments, >= 20 shares, strong two-sided comment debate.
- Output requirements:
  1. Return up to 3 top Page Reels signals + 3 top Group debate signals (plus 1 Page × Group fusion concept).
  2. Rebuild every signal into 100% Original US Micro-Drama concepts using authentic American anchors (Prenup, Trust Fund, Black Amex, HOA, Boardroom Vote, Hospital Priority), strictly passing all 4 Meta CMP gates, with 3 distinct 0–3s Hooks + a 0.0s physical anchor prop.
  3. Provide a concise Vietnamese summary table for the HALICHI team, followed by EXACTLY ONE fenced JSON block with `"schema": "HALICHI_RADAR_JSON_V1"` at the end.
```

---

## 4. Nạp Kết Quả Vào Văn Phòng Ảo (`8787`)
Sau khi Muse trả kết quả (nếu chạy thủ công trên web), lưu nội dung trả lời vào 1 file `.md` hoặc `.json` rồi chạy:

```powershell
python .\backend\muse_meta_scout_bridge.py ingest --market vn --input ".\output\muse_vn_reply.md" --auto-push
python .\backend\ai_staff_dispatcher.py run --person minh
```
