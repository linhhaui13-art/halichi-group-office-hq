# Sổ Vắc-xin Hệ Thống (Tự học sau mọi sự cố · Khang Kỹ Thuật duy trì)

> Mọi sự cố kỹ thuật hoặc trục trặc dây chuyền sau khi khắc phục thành công đều được Khang Kỹ Thuật tự động ghi lại tại đây theo mẫu: **Triệu chứng → Nguyên nhân gốc → Cách xử lý chuẩn**, giúp toàn xưởng không vấp lại cùng một lỗi lần thứ 2.

- **[Vắc-xin 2026-12-08 · Radar Muse]** *Triệu chứng:* Chrome Trạm Muse mở ra dán lệnh rồi tự đóng sau ~50 giây, không trả về danh sách bài. → *Nguyên nhân:* (1) Tài khoản Muse chưa bật kết nối Facebook Connector; (2) Bộ chờ cũ ngắt ngay sau câu mở đầu *"Đang quét..."* của Muse. → *Cách xử lý:* Khóa bộ chờ đợi đủ khối `HALICHI_RADAR_JSON_V1` (tối đa 420s) và báo Thẻ Đỏ kèm nút mở Chrome Trạm Muse nếu phát hiện chữ `"Facebook chưa kết nối"`.
- **[Vắc-xin 2026-12-08 · Khóa trình duyệt Chrome]** *Triệu chứng:* Trình duyệt Chrome riêng báo đang bị sử dụng hoặc treo khi khởi động. → *Nguyên nhân:* Tệp khóa phiên cũ (`SingletonLock` / `SingletonCookie`) còn sót sau lần tắt đột ngột. → *Cách xử lý:* Khang tự dọn sạch các tệp khóa `Singleton*` trong thư mục profile rồi khởi động lại an toàn (tối đa 2 vòng).
