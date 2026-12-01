# Đội ngũ 9 Nhân sự AI — Văn phòng ảo HALICHI GROUP (Chuyên trách Page Phim AI)

Hệ thống giữ nguyên **9 nhân vật chuẩn** trên sơ đồ Web 3D (`http://localhost:8787/`), phân bố vào **6 phòng ban (10 ghế làm việc — Linh kiêm nhiệm ghế CEO & ghế Key Việt)** và gắn trực tiếp bộ não thực thi qua `backend/ai_staff_dispatcher.py` + `backend/muse_film_worker.py`.

> **Phạm vi chuyên môn:** Tập trung 100% tối ưu chuỗi **Page Phim AI** (`vn-phim-gia-dinh`, `vn-rap-phim-hao-mon`, `us-family-drama-shorts`, và các kênh `vn-*` / `us-*`). Loại trừ cứng kênh tin tức `tin-nay-nghia-la-gi`.

## Sơ đồ Tổ chức & Ma trận Trách nhiệm

| STT | Nhân sự | Mã (`username` / `seatId`) | Phòng ban | Chuyên môn Phim AI cốt lõi | Hồ sơ chi tiết |
|---|---|---|---|---|---|
| 1 | **Linh** | `linh` (`s-ceo-linh`, `s-nc-linh`) | Phòng 0 (CEO) & Phòng 1 (Nghiên cứu) | Điều phối trung tâm, cân bằng tải Sản xuất, chốt vòng 72h & Săn Key Phim Việt | [linh-ceo-va-key-viet.md](linh-ceo-va-key-viet.md) |
| 2 | **Vân** | `van` (`s-nc-van`) | Phòng 1 — Nghiên cứu nội dung | Săn xu hướng ReelShort/Shorts quốc tế & Tái tạo Key Phim Ngoại (`US`) | [van-nghien-cuu-key-ngoai.md](van-nghien-cuu-key-ngoai.md) |
| 3 | **Hành** | `hanh` (`s-sx-hanh`) | Phòng 2 — Sản xuất nội dung | Tổng Đạo diễn Video chính: Phim Hào môn, Thương trường, Tập chuẩn 10–20 cảnh | [hanh-dao-dien-video-chinh.md](hanh-dao-dien-video-chinh.md) |
| 4 | **Tuân** | `tuan` (`s-sx-tuan`) | Phòng 2 — Sản xuất nội dung | Đạo diễn Video & Ảnh: Phim Gia đình Việt, Làng nghề, Tình thân & DNA Keyframe | [tuan-san-xuat-phim-viet.md](tuan-san-xuat-phim-viet.md) |
| 5 | **Vũ** | `vu` (`s-sx-vu`) | Phòng 2 — Sản xuất nội dung | Đạo diễn Video & Ảnh Quốc tế: `US Family Drama Shorts` (Thoại & SRT tiếng Anh Mỹ) | [vu-san-xuat-phim-ngoai.md](vu-san-xuat-phim-ngoai.md) |
| 6 | **Linh Cute** | `linhcute` (`s-kd-linhcute`) | Phòng 3 — Kiểm duyệt | Thanh tra QA 4 cổng kỹ thuật (`FFprobe`, `RMS Audio`, `SRT`, `An toàn Page BKT`) | [linh-cute-kiem-duyet-bkt.md](linh-cute-kiem-duyet-bkt.md) |
| 7 | **Thủy** | `thuy` (`s-vh-thuy`) | Phòng 4 — Page & Hội nhóm | Quản trị Page Phim Việt (`vn-*`), tối ưu Caption Việt & Xếp lịch Giờ vàng VN | [thuy-van-hanh-page-viet.md](thuy-van-hanh-page-viet.md) |
| 8 | **Lan** | `lan` (`s-vh-lan`) | Phòng 4 — Page & Hội nhóm | Quản trị Page Phim Ngoại (`us-*`), tối ưu Caption Anh & Quy đổi Giờ vàng Mỹ | [lan-van-hanh-page-ngoai.md](lan-van-hanh-page-ngoai.md) |
| 9 | **Thảo** | `thao` (`s-dl-thao`) | Phòng 5 — Dữ liệu & Báo cáo | Đo kiểm 24h/72h, phân tích Outlier vs. Baseline & Đề xuất `Làm tiếp / Đổi góc / Dừng` | [thao-du-lieu-bao-cao.md](thao-du-lieu-bao-cao.md) |

## Cách gọi Nhân sự AI làm việc

### 1. Bấm trực tiếp trên Giao diện Văn phòng ảo 3D (`http://localhost:8787/`)
- Bấm vào **bất kỳ nhân vật nào** trên Sơ đồ 3D → bấm **`⚡ Giao AI <Tên> xử lý việc ngay`** hoặc xem trực tiếp hồ sơ `.md` ngay trong cửa sổ nhân sự.
- Bấm **`🤖 Chạy AI Phòng này`** ở đầu mỗi Phòng ban hoặc **`🤖 Chạy Ca Trực 9 Nhân Sự AI`** trên Sơ đồ tổng quan.

### 2. Gọi qua Dòng lệnh / Lịch tự động (`/schedule`)
```powershell
# Xem bảng trực chiến hiện tại của 9 nhân sự AI
python "d:\Dự án Facebook\03-halichi-group-office-hq\backend\ai_staff_dispatcher.py" status

# Giao riêng 1 nhân sự xử lý toàn bộ hồ sơ đang giữ (VD: Vân, Linh Cute, Thủy, Thảo...)
python "d:\Dự án Facebook\03-halichi-group-office-hq\backend\ai_staff_dispatcher.py" run --person van
python "d:\Dự án Facebook\03-halichi-group-office-hq\backend\ai_staff_dispatcher.py" run --person linhcute

# Chạy ca trực liên hoàn toàn bộ 6 phòng ban (mặc định dừng ở cổng CEO chờ Ethan duyệt)
python "d:\Dự án Facebook\03-halichi-group-office-hq\backend\ai_staff_dispatcher.py" run --all

# Yêu cầu cả 9 nhân sự tổng hợp và nộp Báo cáo cuối ngày (EOD)
python "d:\Dự án Facebook\03-halichi-group-office-hq\backend\ai_staff_dispatcher.py" eod --person all
```
