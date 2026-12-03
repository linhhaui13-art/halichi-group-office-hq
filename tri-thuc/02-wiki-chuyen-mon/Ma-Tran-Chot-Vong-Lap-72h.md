---
title: Ma trận Đo kiểm Retention 24h / 72h & Quyết định Nhân bản Series
category: van-hanh
roles: [thao, linh, minh, van]
pages: [all]
updated: 2026-12-03
---

# Ma trận Đo kiểm Retention 24h / 72h & Quyết định Nhân bản Series

## 3 Chỉ số Retention Sống còn & Quy tắc Trung thực Số liệu
- Chưa đủ `24h` hoặc `72h` kể từ giờ đăng thực tế (`actual`): bắt buộc giữ `null`, tuyệt đối không điền `0`.
- Soi đồng thời **`3s Hook Rate >= 65%`** (phản hồi về Biên kịch), **`15s Drop-off`** (phản hồi về Đạo diễn/Hậu kỳ) và **`Completion Rate`**.
- **`v72 >= 2.0 × Baseline` (hoặc `>= 10.000` view trên Page mới):** Chốt **Outlier Thắng `[Chắc]`** → **`Làm tiếp`** mở Series 5–10 tập giữ nguyên DNA nhân vật.
- **`0.5 × Baseline <= v72 < 2.0 × Baseline`:** Đạt mặt bằng **`[Khả năng cao]`** → **`Đổi góc`** bằng cách thay [[Ky-Thuat-Hook-Dao-Cu-0-1s]] mới.
- **`v72 < 0.5 × Baseline`:** Dưới chuẩn **`[Chắc]`** → **`Dừng`** nhánh Key này.
