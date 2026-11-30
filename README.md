# 🏛️ HALICHI GROUP · Văn phòng ảo (AI Virtual Office HQ)

Hệ thống **Văn phòng ảo 3D & Điều phối nội dung 6 phòng ban** của **HALICHI GROUP**, hỗ trợ quản lý trọn vẹn chu trình từ nghiên cứu key nội dung (Việt Nam & Nước ngoài) đến sản xuất video/Muse, kiểm duyệt bản quyền Page BKT, lên lịch đăng Page/hội nhóm và đối chiếu số liệu 24h/72h khép kín.

---

## ✨ Tính năng nổi bật

- **🏢 Sơ đồ Văn phòng 3D Xanh Mint Tương tác:**
  - Hiển thị trực quan phòng nào **🟢 Đang làm việc** và phòng nào **🟠 Đang chơi / Rảnh**.
  - Hiển thị chính xác số lượng và tên nhân sự từng phòng:
    - **CEO & Điều phối (1):** Linh
    - **Nghiên cứu nội dung (2):** Linh, Vân
    - **Sản xuất nội dung (3):** Hành, Tuân, Vũ
    - **Kiểm duyệt (1):** Linh Cute
    - **Vận hành Page & Hội nhóm (2):** Thủy, Lan
    - **Dữ liệu & Báo cáo (1):** Thảo
  - Tư thế nhân vật đổi tự động theo công việc thực tế: **hai tay đặt lên máy tính gõ bài** khi đang có hồ sơ xử lý, và **ngả lưng ra ghế nghỉ ngơi** khi đang rảnh.
- **🔄 Bảng Luồng Kanban 4 Bước riêng cho từng phòng:**
  - Đầu vào → 4 bước xử lý nội bộ → Checklist kiểm chuẩn → Đầu ra bàn giao tự động sang phòng kế tiếp.
- **🔔 Gõ cửa & 🎥 Phòng họp trực tuyến tách biệt 6 phòng:**
  - Gõ cửa phát chuông báo riêng từng phòng, bật/tắt trạng thái `🎙 Đang họp` ngay trên sơ đồ 3D.
- **📊 Bảng KPI 9 Nhân sự, Báo cáo cuối ngày (EOD) & Hệ thống Page BKT:**
  - Tự động thống kê KPI cá nhân, quản lý danh bạ Page/hội nhóm, kho tài liệu SOP nội bộ và 9 tài khoản phân quyền.

---

## 🚀 Cách chạy ứng dụng

### Cách 1: Chạy trực tiếp trên Windows (Đầy đủ Backend lưu file `data/db.json`)
Nháy đúp vào tệp **`Chay-Van-Phong-Ao.bat`** (hoặc chạy lệnh sau bằng PowerShell):
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\server.ps1 -Port 8787
```
Sau đó mở trình duyệt tại: `http://localhost:8787/`

### Cách 2: Chạy trực tuyến qua GitHub Pages
Kho mã nguồn đã tích hợp sẵn GitHub Actions (`.github/workflows/pages.yml`). Chỉ cần vào **Settings → Pages → Build and deployment → Source: GitHub Actions**, trang web sẽ tự động xuất bản thành đường link trực tuyến dùng ngay trên mọi thiết bị.
