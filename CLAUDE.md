# CLAUDE.md — Quy tắc vận hành cho AI trên máy Team

Khi người dùng gõ **"cập nhật code"** (hoặc `cap nhat code`, `update code`, `pull code`), thực hiện tuần tự 3 bước sau tại thư mục gốc repo `halichi-group-office-hq`:

1. `git pull origin main`
2. `.\Cai-Dat-Moi-Truong.bat --auto`
3. Kiểm tra cổng `8787`: nếu chưa `Listen` thì chạy `.\Chay-Van-Phong-Ao.bat --auto`, nếu đã chạy thì chỉ cần mở `http://localhost:8787`.
4. Kiểm tra HTTP `200` từ `http://localhost:8787/` rồi báo hoàn tất.
