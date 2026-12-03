---
title: Bản đồ Tọa độ Pixel Safe Zone 1080×1920 & Công cụ Kiểm duyệt Keyframe
category: kiem-duyet
roles: [vu, nhi, chi, an, thuy, lan]
pages: [all]
updated: 2026-12-03
---

# Bản đồ Tọa độ Pixel Safe Zone 1080×1920 & Công cụ Kiểm duyệt Keyframe

## Khung An toàn Sạch Chung Đa Nền Tảng (Universal Safe Zone `1080 × 1920`)
- **Trục ngang an toàn:** `X = 120 px → 885 px` (né trọn cột nút Like/Comment chữ L của TikTok, Reels và Shorts).
- **Trục dọc an toàn:** `Y = 288 px → 1248 px`.

## Ba Dải Tọa độ Bắt buộc Khi Sinh Keyframe & Dựng Hậu kỳ
- **Vùng Khuôn mặt & Trục mắt:** `Y = 350 px → 850 px` (bám vạch `EYE-LINE 1/3 Y: 640px`, khoảng thở đỉnh đầu `12–18%`).
- **Vùng Đạo cụ & Cử chỉ tay:** `Y = 850 px → 1200 px`.
- **Đáy Phụ đề Tối đa:** **`Y <= 1200 px`** (tối đa 2 dòng, cách đáy màn hình ít nhất `720 px`).
- Công cụ thực thi chính quy: chạy `02-tools/safe-zone-9x16/generate_safe_zones.py --qa` trước Cổng QA Gate 2 của [[Bon-Cong-Kiem-Duyet-Ky-Thuat-QA]].
