# AGENTS.md — Quy tắc vận hành cho AI trên máy Team

Khi người dùng gõ **"cập nhật code"** (hoặc `cap nhat code`, `update code`, `pull code`), AI **bắt buộc** thực hiện tuần tự 3 bước sau trong thư mục repo `halichi-group-office-hq`:

1. **Kéo code mới nhất từ Git**:
   ```powershell
   git pull origin main
   ```
2. **Chạy cài đặt & đồng bộ môi trường (không chặn `pause`)**:
   ```powershell
   .\Cai-Dat-Moi-Truong.bat --auto
   ```
3. **Khởi động Văn phòng ảo (nếu cổng `8787` chưa chạy, chạy nền không chặn terminal)**:
   ```powershell
   $listening = Get-NetTCPConnection -LocalPort 8787 -State Listen -ErrorAction SilentlyContinue
   if (-not $listening) {
       .\Chay-Van-Phong-Ao.bat --auto
   } else {
       Start-Process "http://localhost:8787"
   }
   ```
4. Xác nhận `http://localhost:8787/` trả về HTTP 200 và báo ngắn gọn kết quả cho người dùng.
