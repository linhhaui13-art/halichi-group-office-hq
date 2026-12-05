---
name: dieu-hanh-nhan-su-van-phong-ao
description: >-
  Điều hành, phân việc và kích hoạt 14 Nhân sự AI độc lập trên 6 Phòng ban của Văn phòng ảo
  HALICHI GROUP v2.1 (Linh CEO, Minh Xu hướng Việt, Vân Xu hướng Ngoại, Hạnh Biên kịch Việt,
  Khôi Biên kịch Mỹ, Vũ Đạo diễn, Nhi Mỹ thuật, Tuân Quay AI, Chi Hậu kỳ, An Kiểm duyệt Kỹ thuật,
  Linh Cute Kiểm duyệt BKT, Thủy Page Việt, Lan Page Ngoại, Thảo Số liệu). Vận hành khép kín chuỗi
  Page Phim AI 9:16 (vn-*, us-*) kèm Não 4 Vùng, Wiki Obsidian 1-hop và tự động đồng bộ GitHub.
---

# Kỹ năng Điều hành 14 Nhân sự AI v2.1 — Văn phòng ảo HALICHI GROUP

Kỹ năng kết nối trực tiếp Antigravity với **14 Nhân sự AI** tại `http://localhost:8787/`, bám sát hồ sơ `nhan-su/*.md`, Sổ tay `bo-nho/` và Tủ sách Wiki Obsidian `tri-thuc/`.

## 1. Danh bạ 14 Nhân sự AI & Kỹ năng Chuyên ngành (`1 — 2 — 6 — 2 — 2 — 1`)

| Mã (`key`) | Tên + Vị trí | Phòng & Bước | Kỹ năng chuyên ngành gắn kèm | Hồ sơ chuẩn |
|---|---|---|---|---|
| `linh` | **Linh CEO** | Phòng 0 (`stage 1, 6`) | `dieu-hanh-nhan-su-van-phong-ao`, `phan-tich-retention-72h-nhan-ban-series` | `nhan-su/linh-ceo-showrunner.md` |
| `minh` | **Minh Xu hướng Việt** | Phòng 1 (`stage 0 → 1`) | `phan-tich-kenh-xu-huong-tai-tao-kich-ban` | `nhan-su/minh-xu-huong-viet.md` |
| `van` | **Vân Xu hướng Ngoại** | Phòng 1 (`stage 0 → 1`) | `phan-tich-kenh-xu-huong-tai-tao-kich-ban`, `bien-kich-ban-dia-hoa-phim-my-us` | `nhan-su/van-xu-huong-ngoai.md` |
| `hanh` | **Hạnh Biên kịch Việt** | Phòng 2 (`substep 0` · VN) | `bien-kich-cau-chuyen-va-hoi-thoai-phim` | `nhan-su/hanh-bien-kich-viet.md` |
| `khoi` | **Khôi Biên kịch Mỹ** | Phòng 2 (`substep 0` · US) | `bien-kich-ban-dia-hoa-phim-my-us` | `nhan-su/khoi-bien-kich-my.md` |
| `vu` | **Vũ Đạo diễn** | Phòng 2 (`substep 1`) | `xay-dung-kich-ban-phim-ngan-trieu-view` | `nhan-su/vu-dao-dien-phan-canh.md` |
| `nhi` | **Nhi Mỹ thuật** | Phòng 2 (`substep 2`) | `kiem-duyet-keyframe-va-bo-cuc-dao-dien` | `nhan-su/nhi-my-thuat-dna.md` |
| `tuan` | **Tuân Quay AI** | Phòng 2 (`substep 3`) | `kiem-duyet-keyframe-va-bo-cuc-dao-dien`, `kiem-duyet-video-am-thanh-va-hau-ky-phim` | `nhan-su/tuan-quay-ai-muse.md` |
| `chi` | **Chi Hậu kỳ** | Phòng 2 (`substep 4`) | `kiem-duyet-video-am-thanh-va-hau-ky-phim` | `nhan-su/chi-hau-ky-am-thanh.md` |
| `an` | **An Kiểm duyệt Kỹ thuật** | Phòng 3 (`stage 3` · Tech) | `kiem-duyet-keyframe-va-bo-cuc-dao-dien`, `kiem-duyet-video-am-thanh-va-hau-ky-phim` | `nhan-su/an-kiem-duyet-ky-thuat.md` |
| `linhcute` | **Linh Cute Kiểm duyệt BKT** | Phòng 3 (`stage 3` · BKT) | `kiem-duyet-video-am-thanh-va-hau-ky-phim`, `van-hanh-phat-hanh-page-gio-vang` | `nhan-su/linh-cute-kiem-duyet-bkt.md` |
| `thuy` | **Thủy Page Việt** | Phòng 4 (`stage 4 → 5` · VN) | `van-hanh-phat-hanh-page-gio-vang` | `nhan-su/thuy-page-viet.md` |
| `lan` | **Lan Page Ngoại** | Phòng 4 (`stage 4 → 5` · US) | `van-hanh-phat-hanh-page-gio-vang`, `bien-kich-ban-dia-hoa-phim-my-us` | `nhan-su/lan-page-ngoai.md` |
| `thao` | **Thảo Số liệu** | Phòng 5 (`stage 5 → 6`) | `phan-tich-retention-72h-nhan-ban-series` | `nhan-su/thao-so-lieu.md` |

## 2. Lệnh Điều phối Thực thi Chuẩn (Tự động nhận diện Máy Chủ vs Máy Con)

- **Kiểm tra chế độ máy đang mở**:
  - Nếu có tệp `config.client.json` ở thư mục gốc repo → Đang ngồi trên **Máy Con từ xa (Máy Con 1 / 2 / 3)**: **TUYỆT ĐỐI KHÔNG** bật `app.py` cục bộ hay gọi `localhost:8787`, mà dùng cầu nối `hq_remote_cli.py` bắn thẳng lệnh về Máy Chủ Trung Tâm:
    ```powershell
    # Xem tổng quan sàn Kanban, 3 Cổng Duyệt & Hàng đợi Quay trên Máy Chủ
    python .\backend\hq_remote_cli.py status

    # Tạo ý tưởng mới / Gửi tin nhắn @mention cho nhân sự AI trong Phòng Chat
    python .\backend\hq_remote_cli.py create-key --title "<tieu-de>" --market "Việt Nam" --page "VN Phim Gia Đình"
    python .\backend\hq_remote_cli.py chat --room 2 --msg "@Hạnh sửa lại câu thoại Cảnh 1 sắc hơn"

    # Kích hoạt nhân sự AI / Đẩy vào Hàng đợi Quay / Duyệt hoặc Trả sửa theo quyền Máy Con
    python .\backend\hq_remote_cli.py run-staff --person <ma-nhan-su> --no-muse
    python .\backend\hq_remote_cli.py enqueue-render --id <HL-XXXX>
    python .\backend\hq_remote_cli.py approve --id <HL-XXXX> --note "<ghi-chu>"
    python .\backend\hq_remote_cli.py reject --id <HL-XXXX> --reason "[Lỗi Hậu kỳ] <chi-tiet>"
    ```
  - Nếu **không có** `config.client.json` → Đang thao tác trực tiếp trên **Máy Chủ Trung Tâm**:

```powershell
# Kiểm tra trạng thái trực chiến 14 nhân sự AI
python .\backend\ai_staff_dispatcher.py status

# Chạy 1 nhân sự hoặc 1 phòng ban cụ thể (0..5)
python .\backend\ai_staff_dispatcher.py run --person <ma-nhan-su>
python .\backend\ai_staff_dispatcher.py run --room <0..5> --no-muse

# Kiểm duyệt lưới Safe Zone 1080x1920 cho thư mục Keyframe 9:16
python ..\02-tools\safe-zone-9x16\generate_safe_zones.py --qa "<thu-muc-keyframe>"
```

## 3. Cổng An Toàn Bắt Buộc
- Loại trừ cứng `tin-nay-nghia-la-gi` (`@tinnaynghialagi`) khỏi mọi luồng dữ liệu, sổ tay và Wiki.
- Khi trả sửa từ Phòng 3 (`stage 3 -> 2`), gắn đúng nhãn `[Lỗi Biên kịch]`, `[Lỗi Phân cảnh]`, `[Lỗi Mỹ thuật]`, `[Lỗi Quay AI]`, hoặc `[Lỗi Hậu kỳ]` để định tuyến thẳng về đúng `substep 0..4`.
