# Công thức Hook & Kịch bản Đã Kiểm Chứng Nổ View

> Tầng 1 (Bộ nhớ Chung Công ty) — Cả 14 nhân sự AI bắt buộc đọc; chỉ Chủ dự án, CEO Linh và Linh Cute được quyền ghi.

## Quy tắc & Bài học Đang Áp Dụng

- [2026-12-02] Cảnh 01 phải nổ va chạm vật lý trên Đạo cụ Mỏ neo (Hero Prop) ngay đầu cảnh và câu thoại đối kháng khớp sát chữ đầu tiên (`0%` khung hình chết đầu câu).
- [2026-12-02] Kết nối 20 cảnh bằng quy luật Nhân-Quả (`Vì... Cho nên...`) và kỹ thuật `Móc Đuôi Câu Trước - Đốp Đầu Câu Sau` (`0` cảnh trùng người nói liên tiếp).
- [2026-12-02] Cuối caption luôn đặt 1 câu hỏi mở chạm vào tranh cãi đạo đức gia đình để kéo bình luận tự nhiên trong 2 giờ đầu.
- [2026-12-05] Cảnh quát mắng / đuổi cổ / ra lệnh: CẤM viết `pointing downward at the floor` làm nhân vật cúi gằm nhìn xuống đất lệch hướng đối phương; BẮT BUỘC dùng quy tắc `Mắt Khóa Mắt — Tay Chỉ Ngang Ngực/Mặt` (`speaker locks fierce horizontal eye-to-eye gaze straight at target's face while pointing index finger horizontally at chest level directly toward target`).
- [2026-12-05] Cảnh 01 Hook đẩy rơi đạo cụ khỏi bàn: (1) Ở Keyframe `0.0s` bàn tay phải CHẠM SÁT thành bên đạo cụ ngay sát mặt bàn (`Physical Side-Contact`, không treo lơ lửng trên không) và đạo cụ nhô `35%–40%` qua mép bàn; (2) Khớp đúng `100%` tay Trái/Phải giữa ảnh Keyframe và Prompt Video; (3) Dùng cú đẩy trượt ngắn `15cm` sát mặt bàn (`short crisp tabletop push`) kèm Điểm Neo Tay sau va chạm (`Post-Strike Palm Anchor` đặt phẳng lòng bàn tay lên mặt bàn trống hoặc hạ thẳng xuống đùi từ `0.9s` đến hết câu, `0%` vung tay lặp lại).
- [2026-12-05] Chống lỗi `Mưa rơi trong nhà` (`Semantic Weather Bleed` ở I2V): Khi nhân vật từ ngoài mưa bước vào phòng kín, sang bước quay Video I2V TUYỆT ĐỐI CẤM dùng từ `rain / rain droplets / damp` trong mô tả trang phục và bắt buộc khóa cứng `STRICT DRY INDOOR AIR LOCK: 100% dry indoor room atmosphere, ZERO falling rain, ZERO water droplets in the air`.
- [2026-12-05] Khóa đồng nhất giọng nói xuyên tập bằng Phễu 2 Tầng (`backend/core/voiceprint_gate.py`): Lưu Sổ cái giọng gốc Series tại `refs/voiceprints/`, quét tự động `20/20` cảnh (`Cosine >= 0.982`, `|ΔCentroid| <= 200Hz`, `|ΔF2| <= 150Hz`), tự bắn bù `3 Candidate Takes` cho mọi cảnh trượt ngưỡng và cân bằng phổ `8-Band Spectral Formant EQ` toàn tập.
