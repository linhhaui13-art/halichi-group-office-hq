# HALICHI GROUP · Văn phòng ảo HQ v2.0 (`03-halichi-group-office-hq`)

![Văn phòng ảo v2.0](./public/office.jpg)

Hệ thống **Văn phòng ảo v2.0 (Python Async + SQLite WAL + WebSocket + Bộ nhớ Sống 3 Tầng + Não Thuê bao `agy.exe`)** điều phối **9 Nhân sự AI** vận hành khép kín chuỗi **Page Phim AI** (`vn-phim-*`, `vn-rap-phim-*`, `us-*`).

---

## Kiến trúc Nâng cấp v2.0 (Giai đoạn 1)

| Phân khu | Vai trò & Công nghệ |
|---|---|
| `Chay-Van-Phong-Ao.bat` | Khởi động ngay máy chủ v2.0 tại `http://localhost:8787/` (hỗ trợ `--auto` chạy ngầm và `--legacy-ps1` để lùi về bản cũ tức thì) |
| `backend/app.py` | Máy chủ bất đồng bộ `aiohttp` + **WebSocket `/ws`** đẩy trạng thái tức thì không cần tải lại trang |
| `backend/core/database.py` | Kho dữ liệu **SQLite WAL** (`data/office.db`, loại khỏi Git), tự tạo bản sao lưu cục bộ `data/db.backup.json`, xuất gương `data/db.mirror.json` và tự động nhập lại nếu phát hiện `data/db.json` mới hơn sau khi chạy `--legacy-ps1` |
| `backend/core/memory_manager.py` | **Bộ nhớ Sống 3 Tầng** khởi tạo từ khuôn `bo-nho-mau/` sang thư mục chạy `bo-nho/` (`chung/`, `pages/`, `rieng/<9-nhan-su>/`, loại khỏi Git để không vướng `git pull`) kèm chỉ mục **SQLite FTS5** |
| `backend/core/agy_engine.py` | **Bộ định tuyến AI Thuê bao (`agy.exe`)** — quét model trực tiếp từ `agy.exe models`, phân bổ model theo vai trò với **0 đồng phí API lẻ** |
| `public/` & `docs/` | Giao diện Văn phòng ảo + **Phòng Bộ nhớ 3 Tầng & AI** (`public/v2-studio.js`), đồng bộ tự động 100% qua `python backend/sync_docs.py` |

---

## Cách Chạy Nhanh (1 Câu Lệnh)

```powershell
# Khởi động máy chủ Python v2.0 + WebSocket tại http://localhost:8787/
python backend/app.py

# Hoặc nháy đúp file khởi động quen thuộc:
.\Chay-Van-Phong-Ao.bat
```

---

## Giới hạn Trung thực & Chế độ Dự phòng (Honest Limits)

- **Phụ thuộc phiên đăng nhập `agy.exe`:** Chế độ gọi AI thuê bao (`agy_cli`) yêu cầu công cụ Antigravity CLI (`agy.exe`) đã được cài đặt và đăng nhập sẵn trên máy chủ chạy `backend/app.py`. Khi máy mất kết nối mạng hoặc chưa đăng nhập `agy.exe`, hệ thống **không báo lỗi dừng** mà tự động chuyển sang chế độ tổng hợp quy tắc nội bộ kết hợp Bộ nhớ 3 Tầng (`offline_fallback`).
- **Phạm vi chuỗi kênh:** Hệ thống loại trừ cứng kênh tin tức `tin-nay-nghia-la-gi` khỏi toàn bộ luồng sản xuất phim và Bộ nhớ Page.
- **Đồng bộ nhiều máy:** Ở Giai đoạn 1, `data/office.db` chạy cục bộ trên máy chủ đang mở `backend/app.py`; đồng bộ đa máy qua Cloudflare Tunnel / VPS thuộc lộ trình Giai đoạn 2.
