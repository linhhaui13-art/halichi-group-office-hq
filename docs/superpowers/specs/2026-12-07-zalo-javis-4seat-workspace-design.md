# Đặc Tả Kiến Trúc v4.0: Không Gian Chat Điều Hành Kiểu Zalo + Lõi Tool Hub Javis OS + 4 Ghế Chỉ Huy

- **Ngày lập**: `2026-12-07`
- **Kiến trúc sư trưởng / Chủ dự án**: **AN0N / Ethan (Phạm Tuấn Vũ)**
- **Phạm vi**: Nâng cấp đồng bộ Backend (`backend/core/auth_roles.py`, `backend/core/rules.py`, `backend/core/javis_chat_hub.py`, `backend/app.py`) và Frontend (`public/*` đồng bộ `docs/*`).

---

## 1. Bốn Ghế Chỉ Huy Con Người (3 Người Thật × 4 Máy Tính) & Tách Biệt Tên Nhân Sự AI

| Ghế | Mã vai trò (`humanRole`) | Người thật | Giao diện | Quyền hạn |
|---|---|---|---|---|
| **1. Chủ tịch** | `local_console` | **Anh Vũ** (tại PC Máy Chủ) | Zalo Chat + Bảng 6 Trạm + **Nút `Quản Trị Hệ Thống`** | `isRootArchitect = True`: Toàn quyền 3 Cổng + Toàn quyền can thiệp/cập nhật hệ thống (`/api/cto-ops`, `/sys`). |
| **2. Linh CEO** | `human_ceo` (`ceoPin`) | **Chị Linh** (Người thật) | Zalo Chat + Bảng 6 Trạm **(Sạch 100%, 0% nút hạ tầng)** | Toàn quyền giao việc AI, duyệt cả 3 Cổng (Concept, Video xuất bản, Series 72h), quản lý Fanpage (`isRootArchitect = False`). |
| **3. Giám đốc Công nghệ (`CTO`)** | `human_cto` (`ctoPin`) | **Anh Vũ** (từ máy cá nhân online) | Zalo Chat + Bảng 6 Trạm + **Nút `Quản Trị Hệ Thống`** | `isRootArchitect = True`: Ngang quyền Máy Chủ 100% từ xa (duyệt mọi cổng, điều khiển mọi AI, sửa Bộ nhớ Markdown, đổi Model/PIN, `git pull` cập nhật hệ thống từ xa). |
| **4. Giám đốc Sản xuất** | `human_producer` (`producerPin`) | **Anh Tuân** (Người thật) | Zalo Chat + Bảng 6 Trạm **(Sạch 100%, 0% nút hạ tầng)** | Chỉ huy toàn bộ AI Săn Trend + Xưởng Sản Xuất 5 khâu, tạo phim mới, sửa kịch bản, điều khiển Hàng đợi Quay Video trên Máy Chủ (`isRootArchitect = False`). |

*(Giữ tương thích ngược mã `human_qa` và `viewer` cho bộ kiểm thử hiện có).*

**Chuẩn hóa tên hiển thị Đội Nhân Sự AI (không trùng tên 3 lãnh đạo Vũ — Linh — Tuân, giữ nguyên khóa DB nội bộ):**
- `linh` → **Trợ lý Điều phối AI** (Thư ký tổng hợp tại Sảnh Chung)
- `vu` → **Đức Đạo diễn 180°** (nhận cả `@Đức` và `@Vũ`)
- `tuan` → **Kiên Quay AI** (nhận cả `@Kiên` và `@Tuân`)
- Các chuyên viên AI khác giữ nguyên: `Minh VN`, `Vân US`, `Hạnh VN`, `Khôi US`, `Nhi DNA`, `Chi Mix`, `An QA`, `Linh Cute BKT`, `Thủy VN`, `Lan US`, `Thảo 72h`.

---

## 2. Lõi Điều Phối `Javis-OS Chat Router + Tool Hub` (`backend/core/javis_chat_hub.py`)

Mọi tin nhắn gửi vào `POST /api/chat/send` (kênh `"hq"` Sảnh Điều Hành Chung, kênh tổ `"1".."5"`, hoặc chat riêng `"dm:<staffKey>"`) đi qua bộ định tuyến ý định có kiểm soát quyền và ghi `audit_log`:

1. **`create_film_brief`**: Nhắn giao ý tưởng mới (VD: `@Minh lên ý tưởng ... cho page ...`) → Tạo thật bản ghi `HL-XXXX` trong SQLite (chặn `tin-nay-nghia-la-gi`), điền tóm tắt Hook và đính kèm `actionCard` ngay trong tin nhắn trả lời của AI.
2. **`teach_memory`**: Nhắn dạy quy tắc mới (VD: `@Hạnh ghi nhớ từ nay ...`) → Ghi thật vào `bo-nho/rieng/<staff>/` qua `MemoryManager` + đồng bộ FTS5.
3. **`enqueue_render`**: Nhắn yêu cầu quay video (VD: `@Kiên quay video HL-XXXX`) → Xếp hàng thật vào `RenderJobQueue` trên Máy Chủ.
4. **`update_script_note`**: Nhắn yêu cầu sửa thoại/ghi chú cho mã `HL-XXXX` → Ghi nhận chỉ đạo và cập nhật hồ sơ `HL-XXXX`.
5. **`gate_approve_or_rework`**: Nhắn `duyệt HL-XXXX` hoặc bấm nút **`[Duyệt]` / `[Trả sửa]`** ngay trên Thẻ Hành Động trong bong bóng chat → Kiểm tra `check_gate_permission`, chuyển trạm thật và đẩy thông báo bàn giao vào Sảnh Chung.
6. **`cto_system_command` (`/status`, `/pull`, `/sync-brain`) & `POST /api/cto-ops`**: Khóa cứng chỉ cho `isRootArchitect == True` (Ghế Chủ tịch & Ghế CTO Vũ) thực thi từ xa.

---

## 3. Giao Diện Zalo Điều Hành Nội Bộ 3 Cột + Chuyển Đổi Bảng 6 Trạm (`public/*`)

1. **Thanh Đỉnh Gọn:** Chuyển đổi 1 chạm giữa **`Chat Điều Hành (Zalo)`** (mặc định) và **`Bảng Dây Chuyền 6 Trạm`**; nút `+ Giao Phim Mới`, `Kênh Page`, nút **`Quản Trị Hệ Thống (CTO)`** *(chỉ hiện với Chủ tịch & CTO Vũ)*, và huy hiệu Ghế đang ngồi.
2. **Bố cục 3 cột chuẩn Zalo PC (ở chế độ Chat Điều Hành):**
   - **Cột trái (`270px` — Danh bạ Zalo):** Ghim đầu bảng **`Sảnh Điều Hành Chung`** (4 Ghế Chỉ Huy + Đội AI), tiếp theo là **5 Nhóm Tổ Chuyên Môn** và **Danh sách Chat 1-1 từng Nhân sự AI** kèm trạng thái sống.
   - **Cột giữa (Luồng Chat Sống & Thẻ Phê Duyệt Nội Tuyến):** Hiển thị hội thoại thời gian thực, thanh gợi ý lệnh nhanh & `@Tag AI`, trình phát `<video>` `.mp4` và các nút **`[Duyệt ngay]` / `[Trả sửa]` / `[Quay Video]`** nằm gọn ngay trong bong bóng tin nhắn của AI.
   - **Cột phải (`320px` — Bảng Ghim Việc Đang Chạy):** Liệt kê gọn các tập **Cần Sếp Duyệt** và **Đang Chạy Trong Xưởng**; bấm vào tập nào mở ngăn chi tiết để chỉnh sâu nếu cần.
