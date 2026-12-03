---
name: phan-tich-retention-72h-nhan-ban-series
description: >-
  Đo kiểm số liệu thật mốc 24h và 72h cho chuỗi Page Phim AI 9:16, giải phẫu 3 chỉ số sống còn
  (3s Hook Rate, 15s Drop-off, Completion Rate), đối chiếu Đường chuẩn (Baseline) từng Page để
  phản hồi ngược về đúng khâu Biên kịch/Đạo diễn/Hậu kỳ và tham mưu quyết định mở Series 5-10 tập.
---

# Kỹ năng Phân tích Giữ chân Khán giả (Retention 24h/72h) & Nhân bản Series (`stage 5 → 6`)

## 1. Kỷ luật Trung thực Số liệu Tuyệt đối
- Chưa chạm đủ mốc `24h` hoặc `72h` tính từ giờ đăng thực tế (`actual`), hoặc chưa đo được số thật: **Bắt buộc giữ nguyên `null`**, tuyệt đối không điền số `0` sớm làm sai lệch trung bình Page.
- Chỉ so sánh hiệu suất bài mới với **Đường chuẩn (`Baseline`) của các bài cùng định dạng trên chính Fanpage đó**.

## 2. Chẩn đoán Điểm Nghẽn Theo 3 Mốc Giây & Phản hồi Ngược Đúng Khâu
1. **`3s Hook Rate < 50%` (Mục tiêu chuẩn `>= 65%`):** Khán giả vuốt bỏ ngay 3 giây đầu → Gửi phản hồi về **Phòng 1 (`Minh`/`Vân`)** và **Biên kịch (`Hạnh`/`Khôi`) + Mỹ thuật (`Nhi`)** để đổi hành động đạo cụ `0.0s` và `anh-bia.png`.
2. **Rơi gắt tại `10s – 15s` (`15s Drop-off`):** Mạch dẫn vào thân bài bị chùng → Gửi phản hồi về **`Vũ Đạo diễn`** và **`Chi Hậu kỳ`** để tăng nhịp cắt lên `20–30 CPM` và siết nối câu Nhân–Quả.
3. **`Completion Rate` cao & Bình luận đòi Phần 2 dồn dập:** Tín hiệu vàng để nhân bản Series dài tập.

## 3. Ma trận Ra Quyết định Tại Cổng `72h` (`stage 6`)
- **`v72 >= 2.0 × Baseline` (hoặc `>= 10.000` view trên Page mới):** Chốt **Outlier Thắng `[Chắc]` → `Làm tiếp`** mở Series `5–10 tập` giữ nguyên bộ DNA nhân vật `data/refs/` và giọng `Hz`.
- **`0.5 × Baseline <= v72 < 2.0 × Baseline`:** Đạt mặt bằng **`[Khả năng cao]` → `Đổi góc`** giữ nhân vật nhưng thay biến cố mở màn `0–3s` mới.
- **`v72 < 0.5 × Baseline`:** Dưới chuẩn **`[Chắc]` → `Dừng`** mô-típ này để tập trung nguồn lực cho nhánh thắng.
