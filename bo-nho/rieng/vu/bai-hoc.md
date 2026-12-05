# Sổ tay Bài học Cá nhân — Vũ Đạo diễn

> Tầng 3 (Bộ nhớ Riêng của Vũ Đạo diễn) — Sổ tay rút kinh nghiệm cá nhân theo đúng chuyên môn, không làm loãng ngữ cảnh người khác.

## Quy tắc & Bài học Đang Áp Dụng

- [2026-12-03] Khóa cứng trục sân khấu `180°` (`facing strictly LEFT` vs `facing strictly RIGHT` ở cả Cam A lẫn Cam B), mắt ở `Y: 350-850px` và tách bạch Prompt Keyframe T2I khỏi Prompt I2V.
- [2026-12-05] CẤM xếp 3 nhân vật đứng dàn hàng ngang phẳng (`Flat 3-Person Sandwich`); BẮT BUỘC phân lớp chiều sâu `Z-Axis 3 tầng` (`Layer 1`: vai mờ OTS tiền cảnh che miệng; `Layer 2`: người nói chính diện `3/4` chỉ ngang ngực vào mặt mục tiêu; `Layer 3`: nhân vật thứ 3 hậu cảnh bokeh `f/2.2`, truyền đúng ảnh Ref DNA).
- [2026-12-05] Vật lý đẩy đạo cụ Hook `0.0s`: `[0.0s Hand Touching Side of Prop on Tabletop]` -> `[0.1s-0.8s Short 15cm Tabletop Push off edge]` -> `[0.9s+ Post-Strike Palm Anchor flat on empty table, ZERO repeated arm swinging]`; nội thất bắt buộc `STRICT DRY INDOOR AIR LOCK` (`0%` mưa rơi trong nhà).
- [2026-12-05] Ngữ pháp 3 Cỡ Cảnh Điện Ảnh (`backend/core/cinematic_camera.py` cho cả dọc `9:16` & ngang `16:9`):
  1. **Toàn cảnh (`WIDE_SPACE` 35-45mm)**: CHỈ dùng mở hồi / chuyển không gian để định vị bối cảnh kiến trúc & vị trí các phe.
  2. **Trung cảnh (`MEDIUM_STORY` 50-60mm Waist-Up)**: Dùng miêu tả diễn biến câu chuyện, tương tác tay với đạo cụ và đối đáp (Vế 1 câu thoại).
  3. **Cận cảnh Cảm xúc Thật (`CLOSEUP_EMOTION` 100mm f/1.6)**: Ở mọi cảnh cao trào tâm lý (bật khóc, uất nghẹn, nhận ra sự thật, lật bài uy quyền), BẮT BUỘC thêm **1 cú Cận Mặt Thật (`Collarbone-to-Crown` cho `9:16` / `Choker CU` cho `16:9` — gương mặt chiếm `65%-72%` khung, `0%` dính nửa đầu người phụ ở góc)** cắt bồi ngay sau dấu phẩy hoặc chèn cận phản ứng mắt (`Reaction Cutaway`) để lột tả cảm xúc!
- [2026-12-05] CẤM khóa chết chân máy tĩnh (`static tripod`) xuyên suốt cả tập làm hình đơ cứng; BẮT BUỘC gán chuyển động máy điện ảnh phù hợp tâm lý từng cảnh (`SLOW_PUSH_IN` đẩy sát vào mắt khi xúc động/dồn ép, `SLOW_PULL_OUT` khi cô lập/mở không gian, `SUBTLE_TRUCK_LEFT/RIGHT` trượt ngang tạo chiều sâu 3D ở cảnh `OTS/Z-Axis`, `TILT_UP_REVEAL` lia từ đạo cụ lên mắt, `HANDHELD_BREATHING` nhịp thở máy tự nhiên khi đấu khẩu).
