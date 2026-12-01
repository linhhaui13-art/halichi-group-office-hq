# 🏛️ HALICHI GROUP · Văn phòng ảo HQ (`03-halichi-group-office-hq`)

Hệ thống **Văn phòng ảo 3D & Đội ngũ 9 Nhân sự AI** vận hành khép kín chuỗi **Page Phim AI** (`vn-phim-*`, `vn-rap-phim-*`, `us-*`): từ săn & giải phẫu Key nội dung 14 yếu tố → Đạo diễn kịch bản & quay tự động trên 5 tài khoản Muse → Thanh tra QA 4 cổng kỹ thuật Page BKT → Xếp lịch Giờ vàng VN/US → Đối chiếu số liệu 24h/72h.

---

## 🗂️ Cấu trúc Phân khu Đã Chuẩn hóa

| Thư mục / Tệp | Vai trò |
|---|---|
| `Chay-Van-Phong-Ao.bat` | Nháy đúp khởi động ngay Văn phòng ảo tại `http://localhost:8787/` (hỗ trợ cờ `--auto`) |
| `Cai-Dat-Moi-Truong.bat` | Cài đặt tự động Python 3.11+, Pillow, FFmpeg và dò tìm Xưởng Phim cho máy thành viên |
| [`backend/`](backend/) | Toàn bộ lõi máy chủ & Worker AI: `server.ps1`, `setup_env.ps1`, `ai_staff_dispatcher.py`, `muse_film_worker.py`, `antigravity_director.py` |
| [`nhan-su/`](nhan-su/README.md) | Hồ sơ nhiệm vụ, kỹ năng và quyền hạn của **9 Nhân sự AI** (`Linh`, `Vân`, `Hành`, `Tuân`, `Vũ`, `Linh Cute`, `Thủy`, `Lan`, `Thảo`) |
| [`quy-trinh/`](quy-trinh/README.md) | Kho SOP vận hành liên phòng, đấu nối Xưởng Phim Muse và hướng dẫn đồng bộ |
| [`lich-tu-dong/`](lich-tu-dong/README.md) | Danh mục các lịch chạy tự động (Scheduled Tasks / Automations) |
| [`public/`](public/) & [`docs/`](docs/) | Giao diện Web 3D Xanh Mint tương tác trực tiếp (`public/` chạy local · `docs/` xuất bản GitHub Pages) |
| [`data/`](data/) | Cơ sở dữ liệu trung tâm `db.json` lưu thẻ Kanban, nhân sự, thông báo, phòng họp và báo cáo EOD |
| [`.agents/skills/`](.agents/skills/dieu-hanh-nhan-su-van-phong-ao/SKILL.md) | Kỹ năng tích hợp sẵn giúp Antigravity tự động nhận diện và điều phối 9 Nhân sự AI |

---

## 🚀 Cách Chạy Nhanh

### 1. Trên máy mới của Team (Lần đầu)
Nháy đúp **`Cai-Dat-Moi-Truong.bat`**, sau đó nháy đúp **`Chay-Van-Phong-Ao.bat`**.

### 2. Chạy hàng ngày hoặc qua dòng lệnh
```powershell
# Khởi động Web 3D & API tại http://localhost:8787/
.\Chay-Van-Phong-Ao.bat

# Xem trạng thái trực chiến của 9 Nhân sự AI
python .\backend\ai_staff_dispatcher.py status

# Chạy ca trực tự động toàn bộ 6 phòng ban
python .\backend\ai_staff_dispatcher.py run --all
```
