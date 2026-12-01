# AGENTS.md — Quy tắc vận hành Văn phòng ảo HQ (`03-halichi-group-office-hq`)

## 1. Lệnh nhanh "cập nhật code" trên máy Team
Khi người dùng gõ **"cập nhật code"** (hoặc `cap nhat code`, `update code`, `pull code`), AI **bắt buộc** thực hiện tuần tự tại thư mục gốc repo này:

1. **Kéo code mới nhất từ Git**:
   ```powershell
   git pull origin main
   ```
2. **Cài đặt & đồng bộ môi trường (không chặn `pause`)**:
   ```powershell
   .\Cai-Dat-Moi-Truong.bat --auto
   ```
3. **Khởi động Văn phòng ảo (hoặc khởi động lại nếu `backend/server.ps1` vừa thay đổi)**:
   ```powershell
   $listening = Get-NetTCPConnection -LocalPort 8787 -State Listen -ErrorAction SilentlyContinue
   if (-not $listening) {
       .\Chay-Van-Phong-Ao.bat --auto
   } else {
       Start-Process "http://localhost:8787"
   }
   ```
4. Xác nhận `http://localhost:8787/` trả về HTTP `200` và báo ngắn gọn kết quả.

## 2. Bản đồ Phân khu Nội bộ
- `backend/server.ps1`: HTTP Server cổng `8787` (lưu ý luôn giữ mã hóa **UTF-8 with BOM** để tương thích Windows PowerShell 5.1).
- `backend/ai_staff_dispatcher.py`: Bộ điều phối 9 Nhân sự AI (`Linh`, `Vân`, `Hành`, `Tuân`, `Vũ`, `Linh Cute`, `Thủy`, `Lan`, `Thảo`).
- `backend/muse_film_worker.py` & `backend/antigravity_director.py`: Cầu nối sản xuất phim tự động với `HaHanhNhi-XuongSanXuatFilmViet`.
- `nhan-su/`: Hồ sơ chi tiết từng nhân sự AI (`.md`).
- `quy-trinh/`: SOP liên phòng ban.
- `public/` & `docs/`: Khi sửa `public/app.js`, `index.html`, `style.css`, luôn đồng bộ bản sao sang `docs/` để giữ GitHub Pages khớp 100%.
