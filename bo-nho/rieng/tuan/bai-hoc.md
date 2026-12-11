# Sổ tay Bài học Cá nhân — Tuân Quay AI

> Tầng 3 (Bộ nhớ Riêng của Tuân Quay AI) — Sổ tay rút kinh nghiệm cá nhân theo đúng chuyên môn, không làm loãng ngữ cảnh người khác.

## Quy tắc & Bài học Đang Áp Dụng

- [2026-12-11] **Kiến Trúc Đa Tập Song Song `N Tài Khoản × 3 Đoạn Chat/Tài Khoản` & Khóa Giọng Cùng Đoạn Chat (`backend/core/muse_same_thread_director.py`)**:
  1. Tuyệt đối tách riêng **Tab Vẽ Ảnh Mở Cảnh** (mở đủ `3 tab/tài khoản` vẽ siêu tốc 40 ảnh rồi đóng ngay) khỏi **Tab Đoạn Chat Quay Thoại** để không làm loãng bộ nhớ giọng nói.
  2. Trong mỗi tập, mỗi nhân vật giữ cố định **1 đoạn chat sạch riêng biệt**: Lượt #1 bắt buộc ghim `CHARACTER VOICE MASTER PIN` (khóa giọng Bắc Hà Nội, độ tuổi, Hz, âm sắc) và chấm `WeSpeaker 256-dim >= 0.66` so với Sổ giọng gốc Series (`refs/voices/ref_*.wav`); các cảnh tiếp theo của nhân vật đó thả nối đuôi ngay trong cùng đoạn chat kèm nhắc bám giọng Lượt #1 (nếu trượt ngưỡng tự bấm quay bù tối đa `2 đúp` ngay tại chỗ và xóa sạch đúp lỗi).
  3. Khi chạy nhiều tập cùng lúc: mở song song tối đa `3 đoạn chat/tài khoản` (hoặc chia nhiều Tổ tài khoản chạy song song các tập), tài khoản nào giữ vai ít thoại xong sớm tự động nhận vẽ ảnh mở cảnh cho tập kế tiếp (`0%` thời gian chết).
- [2026-12-05] Khóa không khí khô trong nhà (`100% dry climate-controlled indoor air — ZERO rain`) và độ mở thanh quản (`sharp open-throat resonant projection`) xuyên suốt các cảnh nội cảnh.
