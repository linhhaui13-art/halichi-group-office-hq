---
title: Nhịp Dựng 15–30 CPM (Zero Dead Frames) & Chuẩn Âm thanh Loa Điện thoại -14 LUFS
category: kiem-duyet
roles: [chi, an, linhcute]
pages: [all]
updated: 2026-12-03
---

# Nhịp Dựng 15–30 CPM (Zero Dead Frames) & Chuẩn Âm thanh Loa Điện thoại -14 LUFS

## Nhịp Dựng Dọc Zero Dead Frames (`15–30+ cắt/phút`)
- Cắt bỏ hoàn toàn 1–2s đứng hình đầu clip AI bằng mốc `faster-whisper`: mở cảnh tại **`t_start = max(0, w_first.start - 0.10s)`**, đóng cảnh tại **`t_end = w_last.end + 0.14s`** kèm đệm im lặng sạch, nối bằng *Clean Hard Cut*.
- Giữ độ phân giải Native `1080×1920` (`Laplacian Sharpness >= 180.0`), cấm phóng kỹ thuật số quá `115%`.

## Kỹ thuật Mix Âm thanh Cho Loa Ngoài Điện thoại
- **Độ lớn chuẩn hóa:** **`-14 LUFS`** (`True Peak -1.0 dBTP`, `Peak RMS >= 900`, nén chặt `LRA 4–9 LU`).
- **EQ rõ chữ xuyên tiếng ồn:** Lọc bỏ trầm `< 80 Hz`, cắt ồm `200–400 Hz`, đẩy vùng rõ chữ **`2–4 kHz (+2.5 dB)`**, kiềm chói De-esser `5–8 kHz`.
- **Nhạc nền & SFX:** Gắn Foley dứt khoát cho từng va chạm vật lý; ép BGM xuống `-20..-24 LUFS` (Sidechain Ducking giảm `6–10 dB` khi có thoại). Kiểm định cuối tại [[Bon-Cong-Kiem-Duyet-Ky-Thuat-QA]].
