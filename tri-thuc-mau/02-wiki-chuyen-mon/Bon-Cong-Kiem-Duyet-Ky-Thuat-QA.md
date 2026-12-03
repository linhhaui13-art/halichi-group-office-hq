---
title: 4 Cổng Kiểm duyệt Chất lượng (QA Gates 1–4) & Định tuyến Trả sửa Đúng Người
category: kiem-duyet
roles: [an, linhcute, vu, nhi, tuan, chi]
pages: [all]
updated: 2026-12-03
---

# 4 Cổng Kiểm duyệt Chất lượng (QA Gates 1–4) & Định tuyến Trả sửa Đúng Người

## 4 Cổng Gác Chất lượng Không Đổ Lỗi Chéo (RACI)
1. **QA Gate 1 — Kịch bản & Shotlist (`Vũ Đạo diễn`):** Đạt Hard Hook `0–3s`, đủ 5 nhịp, `10–18 từ/cảnh`, khóa trục `180°`, `0%` cảnh 2 miệng ngang.
2. **QA Gate 2 — Keyframe 9:16 & Safe Zone (`Nhi Mỹ thuật` → `An`):** Khớp 100% Character Bible, lọt [[Ban-Do-Safe-Zone-1080x1920-Da-Nen-Tang]], `0%` chữ rác.
3. **QA Gate 3 — Video I2V & Giọng nói (`Tuân Quay AI` → `An`):** `0%` nhảy miệng, khớp `faster-whisper` + `Voiceprint >= 0.975` theo [[Khoa-Giong-Hz-Va-LipSync-Tieng-Viet]].
4. **QA Gate 4 — Master & Luật Xanh BKT (`Chi Hậu kỳ` → `An` & `Linh Cute`):** `1080×1920`, `Laplacian >= 180.0`, `-14 LUFS`, `Peak RMS >= 900` ([[Am-Thanh-Loa-Dien-Thoai-14LUFS-Va-Nhip-15-30CPM]]), vượt bài test tắt tiếng 5s đầu và [[Luat-Xanh-Kiem-Tien-Facebook-Reels]].

## Nhãn Định tuyến Trả sửa Đúng Khâu (`Smart Substep Rework`)
- `[Lỗi Biên kịch]` → `substep 0` (`Hạnh`/`Hành`) · `[Lỗi Phân cảnh]` → `substep 1` (`Vũ`) · `[Lỗi Mỹ thuật]` → `substep 2` (`Nhi`) · `[Lỗi Quay AI]` → `substep 3` (`Tuân`) · `[Lỗi Hậu kỳ]` → `substep 4` (`Chi`).
