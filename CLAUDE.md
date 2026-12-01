# CLAUDE.md — Quy tắc vận hành Văn phòng ảo HQ (`03-halichi-group-office-hq`)

1. Khi người dùng gõ **"cập nhật code"** (hoặc `cap nhat code`, `update code`, `pull code`), thực hiện tuần tự tại thư mục gốc repo:
   - `git pull origin main`
   - `.\Cai-Dat-Moi-Truong.bat --auto`
   - Kiểm tra cổng `8787`: nếu chưa `Listen` thì chạy `.\Chay-Van-Phong-Ao.bat --auto`, nếu đã chạy thì mở `http://localhost:8787`.
   - Kiểm tra HTTP `200` từ `http://localhost:8787/` rồi báo hoàn tất.
2. Mã nguồn máy chủ và các worker Python đặt trong `backend/` (`server.ps1`, `setup_env.ps1`, `ai_staff_dispatcher.py`, `muse_film_worker.py`, `antigravity_director.py`).
3. Hồ sơ 9 nhân sự AI đặt trong `nhan-su/`, SOP đặt trong `quy-trinh/`, lịch tự động đặt trong `lich-tu-dong/`.
