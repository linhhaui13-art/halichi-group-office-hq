# Đội ngũ 9 Nhân sự AI v2.0 — Văn phòng ảo HALICHI GROUP (Não 4 Vùng + Wiki Obsidian)

Hệ thống điều phối **9 nhân sự AI chuyên biệt** trên **6 phòng ban (10 ghế trực — Linh kiêm nhiệm ghế CEO & ghế Nghiên cứu Key Việt)** tại `http://localhost:8787/`, vận hành trên nền **SQLite WAL (`data/office.db`) + WebSocket `/ws` + Động cơ thuê bao `agy.exe` (`0đ` phí API lẻ)**.

> **Phạm vi tuyệt đối:** Chỉ phục vụ chuỗi **Page Phim AI** (`vn-phim-gia-dinh`, `vn-rap-phim-hao-mon`, `us-family-drama-shorts`, và các kênh `vn-*` / `us-*`). Loại trừ cứng kênh tin tức `tin-nay-nghia-la-gi` (`@tinnaynghialagi`) ở mọi tầng dữ liệu, sổ tay và thư viện Wiki.

---

## Kiến trúc "Não 4 Vùng" của mỗi Nhân sự AI

1. **Vùng 1 — Bản năng nghề (`nhan-su/*.md`):** Hồ sơ vai trò chuẩn hoá (nạp trọn vẹn tới `6.500` ký tự vào mỗi phiên `agy.exe`).
2. **Vùng 2 — Sổ tay Va vấp 3 Tầng (`bo-nho/{chung,pages,rieng}/`):** Quy tắc gạch đầu dòng ngắn gọn, chỉ đạo mới của Chủ dự án, bài học tự ghi khi QA trả sửa (`stage 3 → 2`) và đúc kết sau `72h` (`stage 6`).
3. **Vùng 3 — Tủ sách Tri thức Wiki Obsidian (`tri-thuc/`):** Kho giáo trình sâu, tâm lý khán giả và kịch bản mẫu nối nhau bằng **`[[Wikilinks]]`** + **`MOC`**, hỗ trợ tìm kiếm **SQLite FTS5 kèm nhảy liên tưởng 1 nhịp (`1-hop graph traversal`)**.
4. **Vùng 4 — Bàn nháp Đang làm (`bo-nho/rieng/<key>/nhap-dang-lam.json`):** Trạng thái tập phim đang xử lý dở tay.

---

## Sơ đồ Tổ chức & Ma trận Phân quyền 9 Nhân sự AI

| STT | Nhân sự | Mã (`key` / `seatId`) | Phòng & Cổng | Mô hình `agy.exe` ưu tiên | Quyền ghi Bộ nhớ & Wiki | Hồ sơ chuẩn v2.0 |
|---|---|---|---|---|---|---|
| 1 | **Linh** | `linh` (`s-ceo-linh`, `s-nc-linh`) | Phòng 0 (`stage 1, 6`) & Phòng 1 (`stage 0`) | `gemini-4-carbon-high` | Ghi `chung`, `pages`, `rieng/linh`, `tri-thuc` | [linh-ceo-va-key-viet.md](linh-ceo-va-key-viet.md) |
| 2 | **Vân** | `van` (`s-nc-van`) | Phòng 1 — Nghiên cứu (`stage 0 → 1`) | `gemini-4-hydrogen-medium` | Ghi `rieng/van` | [van-nghien-cuu-key-ngoai.md](van-nghien-cuu-key-ngoai.md) |
| 3 | **Hành** | `hanh` (`s-sx-hanh`) | Phòng 2 — Sản xuất (`stage 2 → 3`) | `gemini-4-carbon-high` | Ghi `rieng/hanh` | [hanh-dao-dien-video-chinh.md](hanh-dao-dien-video-chinh.md) |
| 4 | **Tuân** | `tuan` (`s-sx-tuan`) | Phòng 2 — Sản xuất (`stage 2 → 3`) | `gemini-4-carbon-high` | Ghi `rieng/tuan` | [tuan-san-xuat-phim-viet.md](tuan-san-xuat-phim-viet.md) |
| 5 | **Vũ** | `vu` (`s-sx-vu`) | Phòng 2 — Sản xuất US (`stage 2 → 3`) | `gemini-4-carbon-high` | Ghi `rieng/vu` | [vu-san-xuat-phim-ngoai.md](vu-san-xuat-phim-ngoai.md) |
| 6 | **Linh Cute** | `linhcute` (`s-kd-linhcute`) | Phòng 3 — Kiểm duyệt (`stage 3 → 4 / 2`) | `gemini-4-hydrogen-medium` | Ghi `chung`, `rieng/linhcute`, kích hoạt bài học trả sửa & `tri-thuc` | [linh-cute-kiem-duyet-bkt.md](linh-cute-kiem-duyet-bkt.md) |
| 7 | **Thủy** | `thuy` (`s-vh-thuy`) | Phòng 4 — Page Việt (`stage 4 → 5`) | `gemini-4-hydrogen-medium` | Ghi `pages/vn-*`, `rieng/thuy` | [thuy-van-hanh-page-viet.md](thuy-van-hanh-page-viet.md) |
| 8 | **Lan** | `lan` (`s-vh-lan`) | Phòng 4 — Page Ngoại (`stage 4 → 5`) | `gemini-4-hydrogen-medium` | Ghi `pages/us-*`, `rieng/lan` | [lan-van-hanh-page-ngoai.md](lan-van-hanh-page-ngoai.md) |
| 9 | **Thảo** | `thao` (`s-dl-thao`) | Phòng 5 — Số liệu (`stage 5 → 6`) | `gemini-4-hydrogen-medium` | Ghi `pages/*`, `rieng/thao` | [thao-du-lieu-bao-cao.md](thao-du-lieu-bao-cao.md) |

---

## Thước đo Kỹ thuật Thống nhất Toàn Đội (Đạo diễn ↔ Kiểm duyệt QA)

- **Khung hình & Codec:** Video dọc `9:16` (tỉ lệ `0.5625`, chuẩn `720×1280` hoặc `1080×1920`), codec `H.264 + AAC`, thời lượng `>= 10s`, độ nét quang học `Laplacian Sharpness >= 180.0`, `0%` chữ/logo/phụ đề cứng đè lên khung hình gốc.
- **Âm thanh & Khẩu hình:** Mỗi cảnh đúng **1 nhân vật mở miệng nói 1 câu duy nhất** (`14–22 chữ` tiếng Việt cho kênh `vn-*`; `12–18 words` tiếng Anh Mỹ cho kênh `us-*`), người nghe khép môi `100%`; ngưỡng âm lượng `Peak RMS >= 900`.
- **Đóng gói Bàn giao:** Đúng **4 tệp sạch** (`video-chinh.mp4`, `anh-bia.png`, `phu-de.srt` mã UTF-8 khớp ngôn ngữ thị trường, `caption.txt` có câu hỏi mở cuối bài) đặt trong `01-pages/<page-slug>/03-noi-dung/cho-duyet/<ngay_id_slug>/`.
