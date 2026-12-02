---
title: 4 Cổng Kiểm duyệt Kỹ thuật Tự động trước khi Lên lịch
category: kiem-duyet
roles: [linhcute, hanh, tuan, vu]
pages: [all]
updated: 2026-12-02
---

# 4 Cổng Kiểm duyệt Kỹ thuật Tự động trước khi Lên lịch

## Bộ Thông số Chuẩn Toàn Đội (Đã Đồng bộ Đạo diễn & QA)
1. **Cổng Hình & Codec:** Dọc `9:16` (`0.5625`), `H.264 + AAC`, thời lượng `>= 10s`, độ nét quang học `Laplacian Sharpness >= 180.0`, `0%` chữ rác/logo đè lên khung hình gốc.
2. **Cổng Âm thanh & Nhịp cắt:** Âm lượng thoại `Peak RMS >= 900`, cắt mở cảnh tại `w_first.start - 0.10s`, cắt đóng tại `w_last.end + 0.14s`.
3. **Cổng Phụ đề `.SRT` & Ngôn ngữ:** Mã UTF-8 sạch, mốc giờ không chồng chéo, kênh `vn-*` khớp tiếng Việt, kênh `us-*` khớp tiếng Anh.
4. **Cổng Đóng gói & BKT:** Đúng 4 tệp sạch (`video-chinh.mp4`, `anh-bia.png`, `phu-de.srt`, `caption.txt`) tuân thủ [[Luat-Xanh-Kiem-Tien-Facebook-Reels]].
