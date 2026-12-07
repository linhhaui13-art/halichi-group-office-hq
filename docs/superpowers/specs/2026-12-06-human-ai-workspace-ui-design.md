# Thiết Kế Tái Cấu Trúc Giao Diện: Không Gian Làm Việc Chung Người & 14 Nhân Sự AI (`HALICHI STUDIO UI v3.0`)

- **Ngày lập**: `2026-12-06`
- **Chủ dự án**: **AN0N / Ethan (Phạm Tuấn Vũ)**
- **Phạm vi**: Tái cấu trúc toàn bộ tầng giao diện Web (`public/index.html`, `public/style.css`, `public/app.js`, `public/v2-studio.js`, `public/v2-studio.css`) và đồng bộ bản tĩnh `docs/` qua `backend/sync_docs.py`. Giữ nguyên 100% Backend API (`backend/app.py` và `backend/core/*`).

---

## 1. Mục Đích Cốt Lõi & Lý Do Tái Cấu Trúc (Intent & Why)

Giao diện cũ chồng ghép quá nhiều lớp tính năng qua các giai đoạn (14 mục menu bên trái, 9 viên thuốc kỹ thuật trên đỉnh, sơ đồ 6 phòng kính xếp lệch thứ tự vận hành, báo cáo hành chính EOD, thu/chi học viên, hộp cát thử nghiệm, trình sửa Bộ nhớ/Wiki/Tunnel/Telegram), khiến người điều hành mở màn hình lên bị "đứng giữa ngã tư", không nhìn ra luồng chạy của một tập phim từ đầu đến cuối.

**Kim chỉ nam duy nhất của giao diện mới:**
1. Giao diện app **chỉ là không gian làm việc chung giữa Con người và 14 Nhân sự AI** để làm phim ngắn 9:16.
2. Toàn bộ phần hạ tầng, đồng bộ, bộ nhớ tự học, kết nối mạng, cấu hình máy chủ **chạy ngầm 100% ở Backend**, tuyệt đối không bày lên màn hình làm việc.

---

## 2. Mục Tiêu, Phi Mục Tiêu & Điều Cấm Kỵ

### 2.1. Mục tiêu bắt buộc (Goals)
1. **Nhìn 3 giây hiểu ngay toàn bộ luồng vận hành**: Toàn màn hình tổ chức thành **1 Băng Chuyền 6 Trạm Trái → Phải** khớp 100% thứ tự đi của một tập phim:
   - `Trạm 1: Săn Xu Hướng` → `Trạm 2: Duyệt Concept (Cổng Người #1)` → `Trạm 3: Sản Xuất 5 Khâu` → `Trạm 4: Kiểm Duyệt QA (Cổng Người #2)` → `Trạm 5: Đăng Page Giờ Vàng` → `Trạm 6: Đo 72h & Mở Series (Cổng Người #3)`.
2. **Thấy rõ sự phối hợp Người ↔ Nhân sự AI ngay trên từng Trạm**:
   - Đầu mỗi cột Trạm gắn trực tiếp danh sách Nhân sự AI phụ trách trạm đó kèm trạng thái sống (`Đang làm` / `Rảnh`) và bong bóng phản hồi thời gian thực khi AI nhắn tin hoặc bàn giao việc.
   - Phân biệt rõ bằng thị giác **việc AI đang tự chạy** với **việc đang dừng chờ Con người bấm Duyệt** tại 3 Cổng Chốt (`Stage 1`, `Stage 3 · substep 3`, `Stage 6`).
3. **Thao tác không mất dấu toàn cảnh (Slide-over Workspace Drawer)**:
   - Bấm vào một **Thẻ Tập Phim** hoặc một **Nhân sự AI** sẽ trượt mở **Ngăn Làm Việc Chung bên phải** (rộng `500px` trên màn hình lớn) thay vì bật hộp thoại che kín bảng dây chuyền.
   - Trong ngăn này, Con người thực hiện trọn vẹn: xem Video `.mp4`, đọc/sửa kịch bản, bấm **Duyệt / Trả sửa đúng khâu**, xếp hàng Render video, và **chat `@Tên nhân sự AI`** để chỉ đạo trực tiếp.
4. **Thanh điều hướng đỉnh tối giản duy nhất (1 Top Bar, 0 Sidebar)**:
   - Xóa bỏ hoàn toàn cột menu 14 mục bên trái.
   - Thanh đỉnh chỉ chứa đúng các nút phục vụ công việc chung: Bộ lọc nhanh (`Đang chạy` / `Cần tôi duyệt` / `Hoàn tất`), Lọc theo Page/Thị trường, Quản lý danh sách Fanpage đích, Nút `Chạy Ca AI`, Nút `+ Giao Phim Mới`, và Nút Vai trò phiên làm việc (`sessionHumanRole`).

### 2.2. Phi mục tiêu (Non-Goals)
- Không sửa đổi cơ sở dữ liệu SQLite (`data/office.db`), không đổi cấu trúc API của `backend/app.py`, không thay đổi cầu nối CLI `backend/hq_remote_cli.py` hay cơ chế xác thực PIN của 3 Máy Con.
- Không xóa logic tự học Bộ nhớ 3 Tầng (`bo-nho/`), Wiki (`tri-thuc/`), Git Brain Sync, Cloudflare Tunnel hay Bot Telegram ở phía Python Backend — chúng vẫn hoạt động ngầm đầy đủ.

### 2.3. Điều cấm kỵ (Anti-Goals — Cấm xuất hiện trên UI mới)
- **Cấm bày bảng kỹ thuật hạ tầng lên mặt tiền**: Không thanh `v2Telemetry` 9 nút, không trình sửa Markdown Bộ nhớ 3 Tầng, không sơ đồ mạng nơ-ron Wiki Obsidian, không popup đổi PIN / Tunnel / Telegram / Git Sync / Lịch trực tự động, không thông báo hộp cát "vừa tự ghi bài học".
- **Cấm bày tính năng hành chính/giả lập ngoài luồng phim**: Không Báo cáo cuối ngày (EOD), không sổ Thu/Chi & Học viên (`kind: 'issue'`), không link họp Jitsi, không nút Gõ cửa kêu chuông, không nút nạp hồ sơ mẫu thử luồng (`seedroom`) hay nút chỉnh tay tư thế ngồi/ngả lưng, không kho SOP/video hướng dẫn tĩnh.
- **Cấm đưa kênh `tin-nay-nghia-la-gi`** xuất hiện ở bất kỳ danh sách chọn Page hay bộ lọc nào.

---

## 3. Các Phương Án Đã Cân Nhắc & Lý Do Lựa Chọn

| Phương án | Mô tả | Đánh đổi | Quyết định |
|---|---|---|---|
| **A. Dây Chuyền 6 Trạm Trái → Phải + Ngăn Làm Việc Chung (Đã chọn)** | Bỏ sidebar 14 mục; mặt bàn chính là 6 cột Trạm tuần tự `1 → 6` có gắn Nhân sự AI trên đầu mỗi trạm + Ngăn trượt bên phải để xem phim, duyệt cổng và chat `@AI`. | Viết lại khung HTML/CSS/JS của tầng hiển thị, nhưng luồng vận hành tự giải thích 100% trong 3 giây đầu tiên. | **CHỐT CHỌN (theo quyết định của AN0N)** |
| **B. Sơ Đồ 6 Phòng Hoạt Họa Làm Trung Tâm + Khay Đáy** | Giữ bản đồ phòng kính 2D/3D làm màn hình chính, xếp lại thứ tự phòng và đặt khay duyệt ở dưới đáy. | Giàu tính minh họa nhưng khó theo dõi chi tiết khi chạy song song 10–20 tập phim qua 5 khâu sản xuất. | Loại |
| **C. Hộp Thư Việc Cần Duyệt + Chat Đa Kênh (Kiểu Slack)** | Cột trái liệt kê 14 nhân sự AI, giữa là danh sách việc, phải là chat. | Gọn nhưng đánh mất cái nhìn bao quát về băng chuyền 6 trạm nối tiếp nhau. | Loại |

---

## 4. Kiến Trúc Màn Hình & Luồng Tương Tác Chi Tiết (Approach A)

### 4.1. Bố cục tổng thể (Viewport Layout)

```text
+----------------------------------------------------------------------------------------------------------+
| [H] HALICHI STUDIO   [Đang chạy (8) | Cần tôi duyệt (2) | Đã xong]  [Page: Tất cả v] [Tìm...]            |
|                                               [Kênh Page] [Chạy Ca AI] [+ Giao Phim Mới] [Chủ dự án v]   |
+----------------------------------------------------------------------------------------------------------+
| TRẠM 1          | TRẠM 2 (CỔNG 1) | TRẠM 3                 | TRẠM 4 (CỔNG 2) | TRẠM 5      | TRẠM 6      |
| SĂN XU HƯỚNG    | DUYỆT CONCEPT   | SẢN XUẤT 5 KHÂU        | KIỂM DUYỆT QA   | ĐĂNG PAGE   | SỐ LIỆU 72H |
| [Minh] [Vân]    | [Linh CEO]      | [Hạnh][Khôi][Vũ]       | [An][Linh Cute] | [Thủy][Lan] | [Thảo]      |
| [Radar Kép]     |                 | [Nhi][Tuân][Chi]       |                 |             |             |
|-----------------|-----------------|------------------------|-----------------|-------------|-------------|
| +-------------+ | +=============+ | +--------------------+ | +=============+ | +---------+ | +=========+ |
| | HL-108 · VN | | | ! CẦN DUYỆT | | | HL-105 · VN        | | | ! XEM & CHỐT| | | HL-102  | | | ! CỔNG 3| |
| | Mẹ chồng... | | | HL-107 · US | | | Khâu 4/5: Quay AI  | | | HL-104 · VN | | | 19:30   | | | HL-101  | |
| | Minh đang   | | | Trình 3 Hook| | | [======   ] 65%    | | | An & Linh   | | | Đã xuất | | | 72h:    | |
| | bóc tín hiệu| | | [Xem & Chốt]| | | Tuân đang quay     | | | Cute: ĐẠT   | | | san-sang| | | 185K xem| |
| +-------------+ | +=============+ | +--------------------+ | +=============+ | +---------+ | +=========+ |
+----------------------------------------------------------------------------------------------------------+
```

Khi bấm vào bất kỳ **Thẻ Tập Phim**, **Chip Nhân Sự AI**, hoặc nút **`+ Giao Phim Mới` / `Kênh Page`**, một **Ngăn Làm Việc Chung (`aside#drawer`)** trượt ra mượt mà ở cạnh phải (`width: min(520px, 96vw)`), giữ nguyên bảng 6 Trạm phía bên trái để dễ bấm chuyển nhanh sang thẻ khác.

---

### 4.2. Chi tiết 6 Cột Trạm & Sự Phối Hợp Người ↔ AI

Chỉ hiển thị các hồ sơ phim (`r.kind === 'key'`), loại bỏ hoàn toàn các bản ghi hành chính cũ (`r.kind === 'issue'`).

| Cột Trạm | Ánh xạ dữ liệu (`stage`) | Nhân sự AI trực trạm | Khi nào AI làm vs Khi nào Con người làm |
|---|---|---|---|
| **1. Săn Xu Hướng** | `stage === 0` (`room 1`) | **Minh** (VN), **Vân** (US) | **AI / Sản xuất**: Minh & Vân bóc tách nguồn, tín hiệu và 3 phương án Hook. Có nút gọn `Quét Radar` ngay đầu cột để mở công cụ quét Page đối thủ / Hội nhóm cho Minh hoặc Vân. Xong bước cuối bấm `Trình duyệt Concept →` chuyển sang Trạm 2. |
| **2. Duyệt Concept** *(Cổng Người #1)* | `stage === 1` (`room 0`) | **Linh CEO** + **Con người (`human_ceo`)** | **CỔNG CON NGƯỜI #1**: Thẻ phim có viền hổ phách nổi bật `Chờ duyệt Concept`. Tổng Chỉ Huy mở thẻ đọc góc đề xuất, chọn Page đích + thời lượng (`6 / 10 / 20 cảnh`) rồi bấm **`Duyệt & Giao Sản Xuất`** (sang Trạm 3) hoặc **`Trả lại làm thêm`** (về Trạm 1). |
| **3. Sản Xuất 5 Khâu** | `stage === 2` (`room 2`) | **Hạnh / Khôi** (`B1`) → **Vũ** (`B2`) → **Nhi** (`B3`) → **Tuân** (`B4`) → **Chi** (`B5`) | **Dây chuyền 5 khâu tự động + Điều phối SX**: Thẻ phim hiện rõ thanh 5 nấc (`Khâu 1/5: Kịch bản` … `Khâu 5/5: Hậu kỳ -14 LUFS`), tên nhân sự AI đang cầm khâu đó, và thanh tiến độ Hàng đợi Quay Video (`Đang quay X%` hoặc `Xếp hàng #N`). Con người có thể mở thẻ tinh chỉnh kịch bản, bấm **`Đẩy vào Hàng đợi Quay Video`** (`POST /api/render-queue`) hoặc hủy chờ, và gửi sang Kiểm duyệt. |
| **4. Kiểm Duyệt QA** *(Cổng Người #2)* | `stage === 3` (`room 3`) | **An** (Kỹ thuật), **Linh Cute** (BKT) + **Con người (`human_qa` / `human_ceo`)** | **2 bước rõ ràng**:<br/>• `substep < 3`: Thẻ hiện `AI đang đo kiểm kỹ thuật & BKT` (`An` / `Linh Cute` tự động trả về Trạm 3 nếu lỗi).<br/>• `substep === 3`: Thẻ sáng viền nổi bật **`AI Đã Đạt — Chờ Người Duyệt Xuất Bản`**. Con người mở ngăn phải xem trực tiếp Video `.mp4` (hỗ trợ tua từng giây), bấm **`Duyệt Xuất Bản`** (sang Trạm 5) hoặc chọn đúng chip khâu lỗi (`1. Biên kịch` .. `5. Hậu kỳ`) để **`Trả sửa đúng khâu`** (backend âm thầm ghi bài học cho AI đó). |
| **5. Đăng Page Giờ Vàng** | `stage === 4` (`room 4`) | **Thủy** (VN), **Lan** (US) | **Tự động đóng gói phát hành**: Thủy/Lan chốt Giờ vàng + Caption và xuất gói thành phẩm ra thư mục chuẩn `01-pages/<page>/03-noi-dung/san-sang-dang/`. Thẻ hiện rõ Page đích, lịch Giờ vàng dự kiến và trạng thái gói `san-sang-dang/`. Khi tool đăng bài đã đăng xong (hoặc người vận hành dán link thực tế & xác nhận), hồ sơ chuyển sang Trạm 6. |
| **6. Số Liệu 72h & Mở Series** *(Cổng Người #3)* | `stage === 5` & `stage === 6` (`room 5` & `room 0`) | **Thảo** (Số liệu) + **Con người (`human_ceo`)** | • Ở `stage === 5`: Theo dõi mốc `24h` & `72h` sau đăng; nhập số liệu hoặc đồng bộ để Thảo phân tích và bấm `Trình CEO chốt 72h`.<br/>• Ở `stage === 6 && !r.decision` (**CỔNG CON NGƯỜI #3**): Thẻ sáng viền `Chờ chốt Series 72h`. Tổng Chỉ Huy chọn **`Làm tiếp tập sau`** (tự sinh hồ sơ Tập mới quay về Trạm 1) / **`Đổi góc`** / **`Dừng`**. Tập đã chốt (`r.decision` có giá trị) chuyển vào bộ lọc `Đã xong`. |

---

### 4.3. Ba Chế Độ Của Ngăn Làm Việc Chung Bên Phải (`Right Workspace Drawer`)

Ngăn trượt bên phải chỉ hiển thị 1 nội dung sạch sẽ tùy theo thứ người dùng vừa bấm:

1. **Chế độ Chi Tiết Tập Phim (khi bấm vào 1 Thẻ Phim):**
   - **Đầu ngăn**: Mã tập, Tên tập phim, Thị trường (`VN` / `US`), Page đích, Trạm hiện tại & Tên nhân sự đang phụ trách.
   - **Trình xem thành phẩm (nếu đã có `draft` `.mp4`)**: Trình phát `<video controls>` xem trực tiếp + link mở phụ đề `.srt`.
   - **Khu vực Hành động chính của Trạm hiện tại**: Chỉ hiển thị đúng biểu mẫu và nút quyết định của trạm đó (ví dụ ở Trạm 2 là nút *Duyệt Concept / Trả lại*; ở Trạm 3 là tiến độ 5 khâu + *Xếp hàng Quay Video* + Kịch bản/Caption; ở Trạm 4 là *Duyệt Xuất Bản* hoặc *5 nút chọn khâu lỗi Trả sửa*; ở Trạm 6 là *Làm tiếp / Đổi góc / Dừng*).
   - **Trao đổi & Lịch sử rút gọn**: Ô bình luận nhanh trên tập phim (`recCommentForm`) và mục `<details>` thu gọn lịch sử bàn giao qua các trạm.

2. **Chế độ Bàn Nhân Sự AI & Bộ Đàm Trạm (khi bấm vào Chip Nhân Sự AI hoặc tiêu đề Trạm):**
   - **Thông tin nhân sự**: Tên, chuyên môn trong dây chuyền, trạng thái hiện tại (`Đang xử lý N tập` hoặc `Đang rảnh`), nút **`Giao AI [Tên] xử lý ngay`** (`POST /api/ai-staff/run`) và (riêng Minh/Vân Trạm 1) nút mở **Quét Radar Kép**.
   - **Danh sách tập phim đang trong tay nhân sự này** (bấm vào nhảy thẳng sang Chi tiết tập phim).
   - **Bộ đàm Hội ý trực tiếp (`roomChats` + WebSocket)**: Các nút gợi ý nhanh `@Cả trạm`, `@Tên nhân sự`, danh sách hội thoại trực tiếp (tin nhắn của Người và phản hồi của AI) và ô nhập lệnh chat trực tiếp.

3. **Chế độ Tác Vụ Nhanh (khi bấm `+ Giao Phim Mới` hoặc `Kênh Page` trên Thanh Đỉnh):**
   - `+ Giao Phim Mới`: Biểu mẫu gọn chỉ tạo `Key phim mới` (Tên ý tưởng, Thị trường VN/US, Nhân sự nghiên cứu Minh/Vân, Page nhận phim, Thời lượng `6/10/20 cảnh`, Link nguồn tham chiếu, Tóm tắt xung đột 3s đầu). Không còn tab `Điều phối CEO / Thu chi`.
   - `Kênh Page`: Danh sách gọn các Fanpage Phim AI (tự động loại trừ `tin-nay-nghia-la-gi`), số bài đang chờ / đã đăng tại từng Page, và biểu mẫu `+ Thêm Page mới`.

---

## 5. Phân Tầng File & Tương Thích Hệ Thống (Builder Calls)

Các quyết định kỹ thuật dưới đây do người thiết kế hệ thống chốt để giữ nguyên sự ổn định của Backend và toàn bộ bộ kiểm thử tự động `verify/`:

1. **Tái cấu trúc `public/v2-studio.js` thành Cầu Nối Hậu Trường Tĩnh Lặng (`Silent Realtime & Queue Bridge`)**:
   - Xóa toàn bộ hàm vẽ `v2Telemetry`, `v2LearnedMount`, `renderMemoryWorkspace`, `openWikiIngestModal`, `openTunnelModal`, `openTelegramModal`, `openServerClusterModal`, `v2SchedForm`.
   - Giữ nguyên kết nối `WebSocket (/ws)` để tự động cập nhật bảng dây chuyền khi AI làm xong việc (`state_updated`, `ai_staff_ran`, `film_progress`, `render_queue_updated`), hiển thị bong bóng thoại ngắn 5 giây ngay trên chip Nhân sự AI ở đầu cột khi có `room_chat` hoặc `staff_handoff`.
   - Giữ nguyên hàm đồng bộ ngầm phiên làm việc `ensureSessionToken()`, `/api/server-access` (chỉ đọc ngầm trạng thái quyền `sessionHumanRole`), `/api/render-queue` (nút xếp hàng quay & hủy chờ ở Trạm 3) và hiển thị đường dẫn `san-sang-dang` ở Trạm 5 — đảm bảo tương thích 100% với `verify/test_task5_watchdog_and_ui_sync.py` và `verify/test_final_review_fixes.py`.
2. **Bỏ hình nền văn phòng `office.jpg` trên màn hình chính, thay bằng Chip Trạng Thái Nhân Sự Sống trên đầu 6 Cột Trạm**:
   - Giúp màn hình nhẹ, sắc nét ở mọi độ phân giải (từ Laptop 13 inch đến màn rời 27 inch) và không bao giờ lệch thứ tự luồng `1 → 6`.
3. **Phân quyền hiển thị nút Duyệt theo đúng 3 Máy Con (`sessionHumanRole`)**:
   - Nút chuyển đổi vai trò ở góc phải Thanh Đỉnh chỉ liệt kê các vai nằm trong phạm vi quyền của Máy Con đang đăng nhập (Máy Con 1 Tổng Chỉ Huy thấy toàn quyền; Máy Con 2 Sản xuất chỉ thao tác Trạm 1 & 3; Máy Con 3 Kiểm duyệt thao tác Trạm 4, 5 & nhập số liệu Trạm 6). Các nút Duyệt Cổng 1, Cổng 2, Cổng 3 tự động khóa kèm chú thích rõ nếu vai hiện tại không có quyền duyệt cổng đó.
4. **Đồng bộ `docs/` tự động**:
   - Sau mọi thay đổi trên `public/`, bắt buộc chạy `python backend/sync_docs.py` để đồng bộ byte-for-byte sang `docs/` và chạy lại bộ test `verify/` để xác minh không gãy bất kỳ luồng nào.
