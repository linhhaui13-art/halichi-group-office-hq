# Sổ tay Bài học Cá nhân — Tuân Quay AI

> Tầng 3 (Bộ nhớ Riêng của Tuân Quay AI) — Sổ tay rút kinh nghiệm cá nhân theo đúng chuyên môn, không làm loãng ngữ cảnh người khác.

## Quy tắc & Bài học Đang Áp Dụng

- [2026-12-03] Gán cố định `1 account_id` Muse cho `1 nhân vật`, bắt buộc `thread_url = NULL` cho toàn bộ task Video I2V để chống nhân bản người (`anti-clone`) và khóa ngữ âm Bắc Bộ Hà Nội + khởi thoại `0.08s`.
- [2026-12-05] Thực thi Phễu Lọc `Candidate Takes` 2 Tầng (`backend/core/voiceprint_gate.py`): Tầng 1 bắn mặc định `3 đúp` cho `Cảnh 01 Hook` + cảnh mở giọng nhân vật mới; Tầng 2 tự động chấm `20/20` cảnh sau lượt quay đầu (`Voiceprint Cosine >= 0.982`, `|ΔCentroid| <= 200Hz`, `|ΔF2| <= 150Hz`, `LAB Drift <= 26.0`), chỉ tự bắn bù `3 đúp` cho đúng các cảnh trượt cổng rồi xóa ngay các đúp loại.
- [2026-12-05] Khóa đồng nhất độ mở thanh quản trong Prompt I2V cho nhân vật quyền uy (`sharp open-throat bright resonant projection — NEVER muffled or nasal`) để tránh AI tự hạ tông trầm đục ở các cảnh đứng tĩnh cầm đạo cụ.
