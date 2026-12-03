---
title: Khóa Đồng nhất Nhân vật 4 Tầng trên Muse Studio (Zero-Drift Architecture)
category: kiem-duyet
roles: [nhi, tuan, vu, an]
pages: [all]
updated: 2026-12-03
---

# Khóa Đồng nhất Nhân vật 4 Tầng trên Muse Studio (Zero-Drift Architecture)

## Tầng 1 & 2 — Character Bible 3 Góc & Phân lớp `data/refs/`
- Tuyệt đối không dùng từ mơ hồ (`beautiful, handsome`); khóa 5 mốc hình học trong **Text Anchor bất biến** và loại bỏ **phụ kiện sát thủ** (áo in chữ/logo, vải kẻ caro mịn gây moiré, khuyên tai chùm dài, huy hiệu đỏ chạm bộ lọc).
- Tách 3 lớp tham chiếu trong `data/refs/`: `rpng_loc_*.png` (phòng trống `0°` ngang ngực `4500K`), `rpng_actor_*.png` (miệng khép kín sẵn), `rpng_3q_*_trio.png` (chỉ dùng ở bước ảnh, cấm đưa thẳng vào Video).

## Quy tắc Vàng `account_id` & `thread_url` trên Muse 5 Luồng
- **Gán cứng `1 account_id / 1 nhân vật`** xuyên suốt 20 cảnh để giữ ổn định ngữ cảnh và chất giọng.
- **Cảnh đơn / `3/4 OTS`:** Kế thừa `thread_url` từ tác vụ Keyframe sang Video.
- **Cảnh tạo từ ảnh ghép `Trio`:** **BẮT BUỘC đặt `thread_url = NULL`** khi gọi `type='video'` và chỉ đính 1 ảnh `0.0s Exact First Frame` để triệt tiêu lỗi tách khung hoặc đẻ người thừa; giới hạn góc quay đầu `<= 35°`. Kết hợp tiếp với [[Khoa-Giong-Hz-Va-LipSync-Tieng-Viet]].
