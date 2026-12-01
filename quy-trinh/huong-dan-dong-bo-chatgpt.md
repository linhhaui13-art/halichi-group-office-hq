# HALICHI GROUP · Văn phòng ảo (Phiên bản Hoàn thiện)

## 1. Cách mở và sử dụng ngay trên máy tính (Không giới hạn lượt ChatGPT)
- **Cách nhanh nhất:** Nháy đúp vào file `Chay-Van-Phong-Ao.bat` trong thư mục dự án — trình duyệt sẽ tự động mở `http://localhost:8787/`.
- Dữ liệu hồ sơ, nhân sự và lịch sử bàn giao được lưu tự động tại `data/db.json`.

## 2. Các hạng mục đã hoàn thiện nốt theo đúng dữ liệu & yêu cầu cuối trên ChatGPT

1. **Sơ đồ 3D Xanh Mint Lấp Lánh không còn người thừa vẽ sẵn (`public/office.jpg`)**:
   - Dựng mới toàn bộ khung tòa nhà 3D kính ngọc lục bảo 6 phòng có biển **HALICHI GROUP**, mặt sàn thoáng sạch 100% để đặt đúng số bàn ghế theo nhân sự thực tế.
2. **Nhìn tổng quan biết ngay phòng nào Đang làm việc / phòng nào Đang chơi**:
   - Thanh tổng quan phía trên sơ đồ báo trực tiếp: **X phòng đang làm việc · Y phòng đang chơi** và bộ lọc 1 chạm (`Tất cả`, `Đang làm`, `Đang chơi`).
   - Nhãn từng phòng đổi màu trực quan: **🟢 Đang làm · X** (viền xanh ngọc phát sáng) hoặc **🟠 Đang chơi · 0** (viền vàng ấm).
3. **Tư thế nhân sự chuẩn xác theo công việc thực tế**:
   - **Người đang làm việc:** Ghế thẳng đứng, người hướng về bàn, **hai tay đặt lên bàn phím máy tính gõ bài**, màn hình laptop phát sáng kèm bong bóng tên công việc đang xử lý.
   - **Người đang chơi / rảnh:** Ghế **ngả lưng ra sau ~34°**, người **ngả lưng thư giãn ra ghế**, tay gác sau đầu, laptop gập nghỉ và có cốc cà phê trên bàn.
   - Ví dụ tại **Phòng Sản xuất (3 người: Hành, Tuân, Vũ)**: khi chỉ có **Hành** đang giữ 1 bài dựng, chỉ mình **Hành** để tay lên máy tính làm việc, còn **Tuân** và **Vũ** ngả lưng ra ghế chơi. Ngay khi Chị Linh duyệt thêm key mới giao cho **Tuân**, **Tuân** lập tức ngồi dậy đặt tay lên máy tính!
4. **Mỗi phòng chỉ hiển thị đúng số lượng người và tên từng người**:
   - **CEO & Điều phối (1 người):** Linh
   - **Nghiên cứu nội dung (2 người):** Linh, Vân *(tự động thêm bàn khi giao key cho nhân sự mới hoặc thêm trong nút `👥 Nhân sự phòng`)*
   - **Sản xuất nội dung (3 người):** Hành, Tuân, Vũ
   - **Kiểm duyệt (1 người):** Linh Cute
   - **Vận hành Page & Hội nhóm (2 người):** Thủy, Lan
   - **Dữ liệu & Báo cáo (1 người):** Thảo
5. **Nâng cấp bổ sung**:
   - **Trợ lý AI phòng ban (`/api/assistant`)** hoạt động 100% (không còn báo lỗi HTTP 503 *"Chưa kết nối mô hình AI"*), tự động gợi ý điều phối việc cho người đang rảnh ghế.
   - Sửa lỗi vỡ dấu tiếng Việt chữ `ồ` trên tiêu đề *"Luồng bàn giao"* và giữ đầy đủ thanh chọn 6 phòng ban trên điện thoại.
   - Giữ nguyên trọn vẹn 6 hồ sơ hiện có từ ChatGPT cùng video 57 giây `/luong-ban-giao.mp4`.

## 3. Đồng bộ ngược lên link `.chatgpt.site` (Khi ChatGPT hết giới hạn 5 giờ)
Nếu bạn muốn cập nhật giao diện này lên lại đường dẫn `https://halichi-group-office-hq.axialflask32.chatgpt.site/`, chỉ cần đính kèm ảnh `public/office.jpg` cùng 3 file `public/index.html`, `public/style.css`, `public/app.js` vào cuộc trò chuyện dự án trên ChatGPT và nhắn:
> *"Hãy cập nhật ảnh nền `office.jpg` và thay thế `index.html`, `style.css`, `app.js` bằng phiên bản đính kèm (giữ nguyên các endpoint `/api/records`, `/api/write`, `/api/decision`, `/api/roles` hiện tại và bổ sung `/api/state`, `/api/staff`, `/api/assistant`)."*
