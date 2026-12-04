# CLAUDE.md — Quy tắc vận hành Văn phòng ảo HQ (`03-halichi-group-office-hq` · v2.2)

1. Đọc và tuân thủ đầy đủ `AGENTS.md` tại thư mục gốc repo này.
2. Khi người dùng gõ **"cập nhật code"** (`cap nhat code`, `update code`, `pull code`):
   - `git pull --rebase --autostash origin main`
   - `.\Cai-Dat-Moi-Truong.bat --auto`
   - Kiểm tra cổng `8787`: nếu chưa `Listen` thì chạy `.\Chay-Van-Phong-Ao.bat --auto`, nếu đã chạy thì xác nhận HTTP `200` tại `http://localhost:8787/`.
3. Máy chủ chính chạy trên `backend/app.py` (Python `aiohttp` + SQLite WAL `data/office.db`), điều phối **14 Nhân sự AI độc lập** (`nhan-su/*.md`), **9 kỹ năng** (`.agents/skills/`), **Bộ nhớ 3 Tầng** (`bo-nho/`) và **Wiki Obsidian** (`tri-thuc/`).
4. Mọi thay đổi trong `public/` phải chạy `python backend/sync_docs.py` để giữ `docs/` đồng bộ 100%. Tuyệt đối không đưa kênh tin tức `tin-nay-nghia-la-gi` vào luồng Phim AI.
