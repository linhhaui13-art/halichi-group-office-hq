# Đội ngũ 14 Nhân sự AI v2.1 — Văn phòng ảo HALICHI GROUP (Đoàn Làm Phim AI 9:16 + Não 4 Vùng)

Hệ thống điều phối **14 nhân sự AI chuyên biệt độc lập 100% (`0` người kiêm nhiệm chồng phòng)** trên **6 phòng ban** tại `http://localhost:8787/`, vận hành trên nền **SQLite WAL (`data/office.db`) + WebSocket `/ws` + Động cơ thuê bao `agy.exe` (`0đ` phí API lẻ) + Tủ sách Wiki Obsidian (`tri-thuc/`)**.

> **Phạm vi tuyệt đối:** Chỉ phục vụ chuỗi **Page Phim AI** (`vn-phim-gia-dinh`, `vn-rap-phim-hao-mon`, `us-family-drama-shorts`, `vn-*`, `us-*`). Loại trừ cứng kênh tin tức `tin-nay-nghia-la-gi` (`@tinnaynghialagi`) ở mọi tầng dữ liệu, sổ tay và thư viện Wiki.

---

## Sơ đồ Tổ chức & Ma trận Phân quyền 14 Nhân sự AI (`1 — 2 — 6 — 2 — 2 — 1`)

| STT | Tên + Vị trí | Mã (`key` / `seatId`) | Phòng & Cổng / Bước | Mô hình `agy.exe` | Quyền ghi Bộ nhớ & Wiki | Hồ sơ chuẩn v2.1 |
|---|---|---|---|---|---|---|
| 1 | **Linh CEO** | `linh` (`s-ceo-linh`) | Phòng 0 — Điều hành (`stage 1, 6`) | `gemini-4-carbon-high` | `chung`, `pages`, `rieng/linh`, `tri-thuc` | [linh-ceo-showrunner.md](linh-ceo-showrunner.md) |
| 2 | **Minh Xu hướng Việt** | `minh` (`s-nc-minh`) | Phòng 1 — Nghiên cứu (`stage 0 → 1`) | `gemini-4-hydrogen-medium` | `rieng/minh` | [minh-xu-huong-viet.md](minh-xu-huong-viet.md) |
| 3 | **Vân Xu hướng Ngoại** | `van` (`s-nc-van`) | Phòng 1 — Nghiên cứu (`stage 0 → 1`) | `gemini-4-hydrogen-medium` | `rieng/van` | [van-xu-huong-ngoai.md](van-xu-huong-ngoai.md) |
| 4 | **Hạnh Biên kịch Việt** | `hanh_bk` (`s-sx-hanh-bk`) | Phòng 2 — Sản xuất (`substep 0` · VN) | `gemini-4-carbon-high` | `rieng/hanh_bk` | [hanh-bien-kich-viet.md](hanh-bien-kich-viet.md) |
| 5 | **Hành Biên kịch Mỹ** | `hanh` (`s-sx-hanh`) | Phòng 2 — Sản xuất (`substep 0` · US) | `gemini-4-carbon-high` | `rieng/hanh` | [hanh-bien-kich-my.md](hanh-bien-kich-my.md) |
| 6 | **Vũ Đạo diễn** | `vu` (`s-sx-vu`) | Phòng 2 — Sản xuất (`substep 1` · Shotlist 180°) | `gemini-4-carbon-high` | `rieng/vu` | [vu-dao-dien-phan-canh.md](vu-dao-dien-phan-canh.md) |
| 7 | **Nhi Mỹ thuật** | `nhi` (`s-sx-nhi`) | Phòng 2 — Sản xuất (`substep 2` · DNA & Keyframe) | `gemini-4-hydrogen-medium` | `rieng/nhi` | [nhi-my-thuat-dna.md](nhi-my-thuat-dna.md) |
| 8 | **Tuân Quay AI** | `tuan` (`s-sx-tuan`) | Phòng 2 — Sản xuất (`substep 3` · Muse I2V & Hz) | `gemini-4-hydrogen-medium` | `rieng/tuan` | [tuan-quay-ai-muse.md](tuan-quay-ai-muse.md) |
| 9 | **Chi Hậu kỳ** | `chi` (`s-sx-chi`) | Phòng 2 — Sản xuất (`substep 4` · 15-30CPM & -14LUFS) | `gemini-4-hydrogen-medium` | `rieng/chi` | [chi-hau-ky-am-thanh.md](chi-hau-ky-am-thanh.md) |
| 10 | **An Kiểm duyệt Kỹ thuật** | `an` (`s-kd-an`) | Phòng 3 — Kiểm duyệt (`stage 3` · Gates 2, 3, 4 Tech) | `gemini-4-hydrogen-medium` | `chung`, `rieng/an`, trả sửa đúng khâu & `tri-thuc` | [an-kiem-duyet-ky-thuat.md](an-kiem-duyet-ky-thuat.md) |
| 11 | **Linh Cute Kiểm duyệt BKT** | `linhcute` (`s-kd-linhcute`) | Phòng 3 — Kiểm duyệt (`stage 3` · Gate 4 BKT & 3s) | `gemini-4-hydrogen-medium` | `chung`, `rieng/linhcute`, trả sửa & `tri-thuc` | [linh-cute-kiem-duyet-bkt.md](linh-cute-kiem-duyet-bkt.md) |
| 12 | **Thủy Page Việt** | `thuy` (`s-vh-thuy`) | Phòng 4 — Phát hành (`stage 4 → 5` · VN) | `gemini-4-hydrogen-medium` | `pages/vn-*`, `rieng/thuy` | [thuy-page-viet.md](thuy-page-viet.md) |
| 13 | **Lan Page Ngoại** | `lan` (`s-vh-lan`) | Phòng 4 — Phát hành (`stage 4 → 5` · US) | `gemini-4-hydrogen-medium` | `pages/us-*`, `rieng/lan` | [lan-page-ngoai.md](lan-page-ngoai.md) |
| 14 | **Thảo Số liệu** | `thao` (`s-dl-thao`) | Phòng 5 — Dữ liệu (`stage 5 → 6` · Retention) | `gemini-4-hydrogen-medium` | `pages/*`, `rieng/thao` | [thao-so-lieu.md](thao-so-lieu.md) |

---

## Cơ chế "Trả sửa Đúng Người — Đúng Khâu (`Smart Substep Rework`)"

Khi Phòng 3 (`An Kiểm duyệt Kỹ thuật` hoặc `Linh Cute Kiểm duyệt BKT`) phát hiện lỗi ở `stage 3`, hồ sơ không bị đập làm lại từ đầu mà tự động nhảy thẳng về đúng bước con (`substep 0..4`) của người chịu trách nhiệm và ghi bài học vào đúng sổ riêng của người đó:
- `substep 0` (**Hạnh Biên kịch Việt** / **Hành Biên kịch Mỹ**): Lỗi cốt truyện, câu thoại quá `18 từ` hoặc vi phạm chính sách BKT.
- `substep 1` (**Vũ Đạo diễn**): Lỗi ngược trục `180°`, sai cỡ cảnh hoặc thiếu đạo cụ mỏ neo `0.0s`.
- `substep 2` (**Nhi Mỹ thuật**): Lỗi trôi mặt DNA, tràn lưới Safe Zone `1080×1920`, chữ rác hoặc ảnh bìa kém.
- `substep 3` (**Tuân Quay AI**): Lỗi nhảy miệng, lệch giọng `Hz`, quên `thread_url = NULL` ở cảnh Trio hoặc biến dạng chuyển động.
- `substep 4` (**Chi Hậu kỳ**): Lỗi đứng hình đầu cảnh, nhỏ tiếng (`RMS < 900` / lệch `-14 LUFS`), lệch phụ đề `.srt` hoặc mờ nét (`Laplacian < 180`).
