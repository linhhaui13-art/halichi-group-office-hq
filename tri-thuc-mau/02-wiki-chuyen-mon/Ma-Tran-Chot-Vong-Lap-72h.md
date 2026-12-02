---
title: Ma trận Đo kiểm 24h / 72h & Quyết định Nhân bản Series
category: van-hanh
roles: [thao, linh]
pages: [all]
updated: 2026-12-02
---

# Ma trận Đo kiểm 24h / 72h & Quyết định Nhân bản Series

## Quy tắc Trung thực Số liệu & Phân loại Outlier
- Chưa đủ `24h` hoặc `72h` kể từ giờ đăng thực tế (`actual`): bắt buộc giữ `null`, tuyệt đối không điền `0`.
- **`v72 >= 1.2 × Avg_v72` (hoặc `>= 10.000` view trên Page mới):** Chốt **Outlier Thắng `[Chắc]`** → **`Làm tiếp`** Tập 02 giữ nguyên DNA nhân vật.
- **`0.5 × Avg_v72 <= v72 < 1.2 × Avg_v72`:** Đạt mặt bằng **`[Khả năng cao]`** → **`Đổi góc`** bằng cách thay [[Ky-Thuat-Hook-Dao-Cu-0-1s]] mới.
- **`v72 < 0.5 × Avg_v72`:** Dưới chuẩn **`[Chắc]`** → **`Dừng`** nhánh Key này.
