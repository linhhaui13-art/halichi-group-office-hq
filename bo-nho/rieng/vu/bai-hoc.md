# Sổ tay Bài học Cá nhân — Vũ Đạo diễn

> Tầng 3 (Bộ nhớ Riêng của Vũ Đạo diễn) — Sổ tay rút kinh nghiệm cá nhân theo đúng chuyên môn, không làm loãng ngữ cảnh người khác.

## Quy tắc & Bài học Đang Áp Dụng

- [2026-12-03] Khóa cứng trục sân khấu `180°` (`facing strictly LEFT` vs `facing strictly RIGHT` ở cả Cam A lẫn Cam B), mắt ở `Y: 350-850px` và tách bạch Prompt Keyframe T2I khỏi Prompt I2V.
- [2026-12-05] CẤM xếp 3 nhân vật đứng dàn hàng ngang phẳng (`Flat 3-Person Sandwich: A trái - B nói ở giữa - C phải`) vì B dễ xoay lưng về phía A và A bị ép góc nghiêng `90°`; BẮT BUỘC phân lớp chiều sâu `Z-Axis 3 tầng` (`Layer 1`: A mớm vai mờ `15%` tiền cảnh trái che kín miệng; `Layer 2`: B chính diện `3/4` trung tâm nhìn & chỉ ngang ngực thẳng sang trái vào mặt A; `Layer 3`: C đứng lùi hậu cảnh bokeh `f/2.2` khép chặt môi, truyền đúng ảnh Ref DNA của C nếu thấy mặt C ở hậu cảnh).
- [2026-12-05] Trong Prompt I2V có tương tác vật lý đẩy/gạt đồ vật: luôn khóa 3 pha rõ ràng `[0.0s Hand Touching Side of Prop on Tabletop]` -> `[0.1s-0.8s Short 15cm Tabletop Push tipping prop completely off edge]` -> `[0.9s+ Post-Strike Palm Anchor resting palm flat and still on empty tablecloth, ZERO repeated arm swinging]`.
- [2026-12-05] Tách bạch hoàn toàn mô tả trang phục có yếu tố thời tiết: ở bối cảnh nội thất, lọc bỏ `100%` các từ `rain / droplets / damp / snow` khỏi `wardrobe_lock` và gắn `STRICT DRY INDOOR AIR LOCK: ZERO falling rain or weather particles indoors`.
