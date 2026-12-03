---
name: kiem-duyet-keyframe-va-bo-cuc-dao-dien
description: Bước 3 (Giám đốc Hình ảnh & Kiểm duyệt Tiền kỳ - Pre-Video Keyframe QA Gate): Kiểm duyệt tự động và trực quan toàn bộ Keyframes (Cam A, Cam B, Cam C Reaction/Insert) theo chuẩn phim ngắn triệu view [DNJd4DkhttQ] TRƯỚC KHI cho phép đẩy vào luồng quay Video (I2V). Chặn đứng 6 lỗi: (1) Lỗi đặt 2 nhân vật đứng ngang 90° Side Profile lộ cả 2 miệng (bắt buộc đổi sang Góc Qua Vai 3/4 OTS che miệng người nghe hoặc Cận Cảnh Đơn Chính Diện 3/4 Single MCU chỉ lộ duy nhất 1 miệng người nói và thấy rõ cả 2 mắt); (2) Lỗi nhân bản nhân vật (Clone) hoặc sai số người; (3) Lỗi ngược trục không gian 180° hoặc lệch trục ánh mắt đối thoại; (4) Lỗi góc máy Cảnh Toàn chụp từ trần nhà chúc xuống bàn (bắt buộc 45mm 0° Ngang Ngực); (5) Lỗi đạo cụ Cảnh 01 Hook không nằm sát mép rơi (0.0s Pre-Strike); (6) Lỗi chữ rác/logo hoặc phụ kiện chạm bộ lọc Veo (huy hiệu đỏ trên ve áo, kính lạ).
---

# GIÁM ĐỐC HÌNH ẢNH & KIỂM DUYỆT KEYFRAME TIỀN KỲ (`PRE-VIDEO KEYFRAME QA GATE`)

Skill này đóng vai trò là **Cổng Kiểm Duyệt Tiền Kỳ Bắt Buộc (Bước 3)** trong dây chuyền 4 Bước của Xưởng Sản Xuất Phim Ngắn Triệu View:
1. `bien-kich-cau-chuyen-va-hoi-thoai-phim` (Bước 1: Kịch bản văn học Nhân-Quả & 20 Nhịp thoại móc xích + Điểm cắt Reaction)
2. `xay-dung-kich-ban-phim-ngan-trieu-view` (Bước 2: Thiết kế Phân cảnh Đạo diễn `Shot-Reverse-Shot 3/4 OTS & Single MCU` + Sinh Keyframes)
3. **`kiem-duyet-keyframe-va-bo-cuc-dao-dien` (Bước 3 — SKILL NÀY: Kiểm duyệt 100% Keyframes đạt chuẩn trước khi quay Video)**
4. `kiem-duyet-video-am-thanh-va-hau-ky-phim` (Bước 4: Kiểm duyệt Video thô, Khóa đồng nhất Voice, Cắt `faster-whisper` & Dựng nhịp nhanh `ASL ~2.0s` bằng `Clean Hard-Cut`)

---

## PHẦN 1: 6 CỔNG KIỂM DUYỆT KEYFRAME BẮT BUỘC (`6 MANDATORY KEYFRAME QA GATES`)

Không một ảnh Keyframe nào được phép đưa vào luồng quay Video (`type='video'`) nếu chưa vượt qua cả **6 Cổng Kiểm Duyệt** dưới đây:

### CỔNG 1 — Cấm Khung Đôi Đứng Ngang `90° Side Profile` Lộ 2 Miệng & Bắt Buộc Góc Chính Diện `3/4` (`Single-Mouth & 3/4 Frontal Expression Gate`)
- **Bài học từ Phim Mẫu `[DNJd4DkhttQ]` (`54/54 cú máy`)**: Phim ngắn chuyên nghiệp có **`0.0%` cảnh thoại đặt 2 nhân vật đứng ngang mặt đối mặt `90°` (`50/50 Side Profile`)**.
- **Lý do kỹ thuật**:
  1. Góc nhìn ngang `90°` chỉ thấy 1 bên má nghiêng, làm mất 100% biểu cảm 2 mắt và cơ mặt chính diện của người nói.
  2. Khi cả 2 cái miệng của người nói và người nghe cùng lộ rõ ngang nhau trong 1 khung hình, mô hình AI Video sẽ tự động cho người thứ 2 mở miệng nói tiếp ở nửa cuối clip (gây lỗi nghiêm trọng *"lúc mẹ nói lúc con nói"*).
- **Tiêu chuẩn ĐẠT (`PASS`)**:
  - Trừ `15%` Cảnh Toàn mở hồi (`45mm 0° Chest-Level Master`), **100% các cảnh đối thoại (`85%` thời lượng tập phim)** bắt buộc chỉ dùng 1 trong 2 bố cục sau:
    1. **Góc Qua Vai Lấy Chính Diện `3/4` Người Nói (`3/4 Over-the-Shoulder / Dirty Single OTS 65mm–75mm f/2.0`)**:
       - Ở mép Trái hoặc mép Phải tiền cảnh chỉ lấy **`15%–20%` phần sau đầu / gáy / bờ vai mờ của người nghe (`TUYỆT ĐỐI KHÔNG LỘ MIỆNG NGƯỜI NGHE`)**.
       - **Người Nói (chiếm `75%–80%` khung hình)** quay mặt **chính diện `3/4` (`Three-Quarter Frontal View`)** về phía ống kính, nhìn thẳng vào mắt người nghe ở tiền cảnh — thấy rõ trọn vẹn **cả 2 mắt, đốm sáng con ngươi (`catchlights`) và biểu cảm gương mặt**.
    2. **Cận Cảnh Đơn Chính Diện `3/4` (`Single Medium Close-Up / Close-Up 85mm f/1.8`)**:
       - Trong khung hình **chỉ có DUY NHẤT 1 NHÂN VẬT** (người nói hoặc người phản ứng câm), lấy từ ngang ngực trở lên, gương mặt mở góc chính diện `3/4` sắc nét trên nền xóa phông `creamy bokeh`.
- **Điều kiện ĐÁNH TRƯỢT (`FAIL ➔ Tạo lại ngay`)**:
  - Bất kỳ ảnh Keyframe cảnh thoại đôi nào lộ rõ cả 2 gương mặt đứng ngang hàng nhìn nghiêng `90°` vào nhau (lộ cả 2 cái miệng).

---

### CỔNG 2 — Kiểm Duyệt Số Lượng Nhân Vật & Chống Nhân Bản (`Character Count & Anti-Clone Gate`)
- **Tiêu chuẩn ĐẠT (`PASS`)**:
  - Đếm chính xác số đầu người trong ảnh Keyframe khớp `1:1` với kịch bản của cảnh đó (`1 người` cho `Single MCU`, `1 người chính diện + 1 vai mờ tiền cảnh` cho `3/4 OTS`, tối đa `2–3 người` khác biệt rõ tuổi/giới tính cho Cảnh Toàn `45mm 0° Master` ở giữa/cuối tập).
  - Trong mọi cảnh đối thoại (bao gồm `Cảnh 01 Hook`), tối đa `2 người` theo bố cục `3/4 OTS` mớm vai và **cấm đặt 2 nhân vật cùng độ tuổi/giới tính đứng cạnh nhau**.
- **Điều kiện ĐÁNH TRƯỢT (`FAIL ➔ Tạo lại ngay`)**:
  - Có nhân vật nhân bản (`clone` 2 người giống hệt nhau đứng cạnh nhau, hoặc tự đẻ thêm người thứ 3/thứ 7 ở mép khung hình), hoặc dùng Cảnh Toàn 4–6 người ở `Cảnh 01 Hook`.

---

### CỔNG 3 — Kiểm Duyệt Trục Không Gian `180°` & Khóa Ánh Mắt Đảo Chiều (`180° Spatial Axis & Shot-Reverse-Shot Eyeline Gate`)
- **Quy tắc Bàn Cờ Không Gian từ Cảnh Toàn Mở Hồi**:
  - Giả sử ở Cảnh Toàn mở hồi: **Phe A đứng bên Trái** (nhìn sang Phải), **Phe B đứng bên Phải** (nhìn sang Trái).
  - **Khi Nhân vật Phe A (bên Trái) nói (`3/4 OTS` hoặc `Single MCU`)**:
    - Nhân vật Phe A đứng ở nửa Trái/Trung tâm khung hình, mặt chính diện `3/4` **hướng ánh mắt nhìn sang bên Phải** (về phía bờ vai mờ của người nghe Phe B đặt ở **mép Phải tiền cảnh**).
  - **Khi Nhân vật Phe B (bên Phải) đáp lời (`Reverse-Shot 3/4 OTS` hoặc `Single MCU`)**:
    - Nhân vật Phe B đứng ở nửa Phải/Trung tâm khung hình, mặt chính diện `3/4` **hướng ánh mắt nhìn sang bên Trái** (về phía bờ vai mờ của người nghe Phe A đặt ở **mép Trái tiền cảnh**).
- **Điều kiện ĐÁNH TRƯỢT (`FAIL`)**:
  - Hai cảnh đối đáp liên tiếp mà cả người hỏi lẫn người trả lời đều nhìn về cùng một phía (vi phạm trục `180°`), hoặc người nói ngước mắt nhìn bâng quơ lên trần nhà / nhìn thẳng vào tâm ống kính.

---

### CỔNG 4 — Kiểm Duyệt Cỡ Cảnh & Góc Máy Cảnh Toàn Ngang Ngực `0°` (`Shot Size & 0° Chest-Level Master Gate`)
- **Tiêu chuẩn ĐẠT (`PASS`)**:
  - **`Cảnh 01 (Hook mở màn)` BẮT BUỘC dùng Trung cận/Cận Hành động + Cảm xúc (`60–65mm 3/4 OTS` 1 người nói `75%` + mớm `15%` vai người nghe, hoặc `85mm`)**, tuyệt đối không dùng Cảnh Toàn 4–6 người.
  - Với 2–3 Cảnh Toàn lùi xuống giữa/cuối tập (`Cảnh 07, 12, 19`): Máy đặt ngang tầm ngực (`1m40`, `0°` tilt), tối đa `2–3` nhân vật khác biệt rõ tuổi/giới tính, lấy nhân vật từ **ngang đùi/đầu gối trở lên (`Three-Quarter Master Shot`, cao `75%` khung dọc)**, mặt bàn chỉ chiếm **tối đa `18%–22%` đáy khung hình**.
- **Điều kiện ĐÁNH TRƯỢT (`FAIL`)**:
  - `Cảnh 01 Hook` dùng Cảnh Toàn nhiều người làm mờ mặt/nhỏ cảm xúc, hoặc Cảnh Toàn giữa tập chụp từ trần nhà chúc xuống dọc bàn tiệc (`High-Angle Top-Down`) biến mặt bàn thành hình thang chiếm `40%–50%` khung hình.

---

### CỔNG 5 — Kiểm Duyệt Vị Trí Đạo Cụ Cảnh Hook (`0.0s Pre-Strike Edge Gate`)
- **Tiêu chuẩn ĐẠT (`PASS`)**:
  - Ở `Cảnh 01 (Hook mở màn)` có hành động hất rơi đạo cụ (giỏ quà quê, máy POS quẹt thẻ, hai nửa khúc gỗ giả bị cưa đôi): trong ảnh tĩnh `0.0s`, đạo cụ phải đặt **ngay sát mép rơi ngoài cùng của mặt bàn** (thấy rõ khoảng không phía dưới mép bàn để đạo cụ có chỗ rơi xuống) và bàn tay nhân vật giơ sẵn sát cạnh đạo cụ (`3cm–5cm`).
- **Điều kiện ĐÁNH TRƯỢT (`FAIL`)**:
  - Đạo cụ đặt tuốt sâu giữa bàn hoặc đã bị vẽ nghiêng dính chết vào khăn trải bàn.

---

### CỔNG 6 — Kiểm Duyệt Đồng Nhất DNA, Khóa Âm Trang Phục, Chống Chạm Bộ Lọc Veo & Không Chữ Rác (`DNA, Filter-Safe & Zero-Text Gate`)
- **Tiêu chuẩn ĐẠT (`PASS`)**:
  1. **Đồng nhất DNA & Trang phục**: Khuôn mặt, tuổi, kiểu tóc, màu áo khớp 100% bảng `Series DNA Bible` (Ông Hòa mặc áo sơ mi xám cũ không vest, Bà Mai mặc áo xám không trang sức).
  2. **Chống chạm bộ lọc chính khách của Veo (`Filter-Safe Executive Look`)**: Nhân vật nam lớn tuổi mặc vest đen (như Ông Trần Quốc Vượng) **tuyệt đối không đeo huy hiệu đỏ/cờ trên ve áo vest** và không tự mọc thêm kính gọng kim loại lạ làm giống chính khách có thật.
  3. **Zero-Text**: `0%` chữ viết, phụ đề, biển tên có chữ hay logo trên toàn bộ khung hình và đạo cụ.

---

## PHẦN 2: QUY TRÌNH THỰC THI KIỂM DUYỆT KEYFRAME (`EXECUTION WORKFLOW`)

1. **Bước 1 — Ghép Bảng Kiểm Duyệt Storyboard (`Storyboard Contact Sheet`)**:
   - Ngay sau khi sinh xong bộ Keyframe của tập phim (`20 Cam A [3/4 OTS / Master]` + `20 Cam B [85mm Single MCU]` + `Cam C [Silent Listener Reaction / Prop Insert]`), tự động ghép thành bảng `Bang_Kiem_Duyet_Keyframe_Tap_XX.jpg` và mở xem trực tiếp bằng `read_file`.
2. **Bước 2 — Chấm Điểm Từng Cảnh Qua 6 Cổng (`Scene-by-Scene 6-Gate Checklist`)**:
   - Lập bảng kiểm tra 20 cảnh: cảnh nào vi phạm bất kỳ cổng nào trong 6 cổng (ví dụ: lộ 2 miệng đứng ngang `90°`, nhân bản người ở mép, lệch hướng nhìn, có chữ rác) thì đánh dấu `FAIL`.
3. **Bước 3 — Sửa & Tạo Lại Tức Thì Trước Khi Quay Video**:
   - Tạo lại (hoặc crop chuẩn hóa) toàn bộ các Keyframe bị đánh dấu `FAIL` cho đến khi `20/20` cảnh đạt `100% PASS` trên cả 6 cổng, sau đó mới chuyển sang bước quay Video và **Skill Bước 4 (`kiem-duyet-video-am-thanh-va-hau-ky-phim`)**.
