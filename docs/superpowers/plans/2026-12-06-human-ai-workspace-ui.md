# Human–AI Shared Workspace UI v3.0 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tái cấu trúc toàn bộ giao diện Web (`public/` đồng bộ sang `docs/`) thành **Một Mặt Bàn Dây Chuyền 6 Trạm Trái → Phải + Ngăn Làm Việc Chung Bên Phải**, chỉ giữ tương tác trực tiếp giữa Con người và 14 Nhân sự AI, rút 100% thành phần hạ tầng/hành chính xuống chạy ngầm ở Backend.

**Architecture:** Thay thế khung sidebar 14 mục + bản đồ 6 phòng lệch thứ tự + thanh 9 nút kỹ thuật bằng bố cục 1 màn hình (`public/index.html` + `public/style.css` + `public/v2-studio.css`): Thanh đỉnh tối giản (`Topbar`), Bảng 6 Trạm tuần tự gắn chip 14 Nhân sự AI trực tiếp trên đầu mỗi cột (`public/app.js`), và Ngăn trượt bên phải (`aside#drawer`) cho cả 4 tác vụ (Chi tiết tập phim & Duyệt 3 Cổng, Bàn nhân sự AI & Chat `@mention`, Giao phim mới, Kênh Page, Quét Radar). Thu gọn `public/v2-studio.js` thành cầu nối ngầm xử lý WebSocket thời gian thực, Hàng đợi Render (`/api/render-queue`) và đồng bộ phiên (`/api/server-access`) mà không chèn bất kỳ thanh kỹ thuật nào lên màn hình.

**Tech Stack:** HTML5, CSS3 Grid/Flexbox (`Be Vietnam Pro` local woff2), Vanilla ES2022 (`public/app.js`, `public/v2-studio.js`), Python 3.11 (`backend/sync_docs.py`, `verify/*.py`).

**Spec:** `docs/superpowers/specs/2026-12-06-human-ai-workspace-ui-design.md`

## Global Constraints

- **Backend Zero-Breakage:** Không sửa đổi schema SQLite hay bất kỳ route API nào trong `backend/app.py`.
- **Clutter Zero-Tolerance:** Tuyệt đối không render lên giao diện: `v2Telemetry`, `v2LearnedMount`, Bộ nhớ 3 Tầng (`memory/overview` editor), Đồ thị Wiki Obsidian, cấu hình Cloudflare Tunnel, Bot Telegram, đổi PIN Máy Chủ, Git Brain Sync, Lịch trực nền, Báo cáo cuối ngày (`EOD`), hồ sơ hành chính/thu chi (`kind === 'issue'`), họp Jitsi, chuông gõ cửa, nút hộp cát/mẫu (`sandbox` / `seed_room`), chỉnh tư thế thủ công, kho SOP/video tĩnh.
- **News Page Exclusion:** Loại trừ tuyệt đối `tin-nay-nghia-la-gi` (`@tinnaynghialagi`) khỏi mọi bộ lọc, danh sách Page và bảng dây chuyền.
- **3-Client Role Enforcement:** Giữ nguyên kiểm tra `sessionHumanRole` (`human_ceo`, `human_producer`, `human_qa`, `viewer`, `local_console`) trên bộ chọn vai trò và các nút Duyệt Cổng 1 (`Stage 1`), Cổng 2 (`Stage 3`), Cổng 3 (`Stage 6`).
- **Docs Mirror & Existing Tests:** Mọi chỉnh sửa ở `public/` bắt buộc chạy `python backend/sync_docs.py` và phải giữ xanh 100% `verify/test_task5_watchdog_and_ui_sync.py` cùng `verify/test_final_review_fixes.py`.

## Review Focus

1. **Đang gõ dở kịch bản/ghi chú hoặc đang xem tua Video `.mp4` trong Ngăn phải (`#drawer`) thì có sự kiện WebSocket `state_updated` bắn về:** Không được vẽ đè toàn bộ nội dung `#drawer` làm mất chữ đang gõ hoặc reset khung hình video về `0:00` — chỉ cập nhật bảng 6 cột bên trái và cập nhật nhẹ thanh tiến độ nếu đang ở chế độ chờ Render.
2. **Trạm 6 bị ứ đọng hàng trăm tập phim cũ đã chốt xong (`stage === 6 && Boolean(r.decision)`):** Ở bộ lọc mặc định `Đang chạy`, cột Trạm 6 chỉ hiển thị các tập đang đo `24h/72h` (`stage === 5`) hoặc đang chờ CEO chốt Series (`stage === 6 && !r.decision`); các tập đã chốt quyết định chuyển sang tab lọc `Đã xong`.
3. **Phân biệt rõ 2 trạng thái ở Trạm 4 (`Stage 3` — Kiểm Duyệt QA):** Khi `substep < 3`, thẻ hiển thị trạng thái `An & Linh Cute AI đang đo kiểm` (chưa giục người duyệt); khi `substep >= 3`, thẻ bật nhãn nổi bật `CỔNG 2 · Chờ Người xem MP4 & Duyệt` và tính vào bộ đếm `Cần tôi duyệt`.
4. **Máy Con 2 (`human_producer`) hoặc Máy Con 3 (`human_qa`) bấm nút đổi nhân sự góc phải:** Danh sách chuyển vai chỉ hiển thị các nhân sự thuộc phạm vi `ROLE_ALLOWED_ACTORS` của `sessionHumanRole` đó, không hiển thị các vai ngoài quyền gây lỗi `403`.
5. **Trả sửa ở Cổng 2 (`Stage 3 -> 2`) quên ghi nội dung lỗi:** Giữ nguyên kiểm tra bắt buộc nhập `feedback` (kèm 5 chip gắn nhãn nhanh `[Lỗi Biên kịch]`, `[Lỗi Phân cảnh]`, `[Lỗi Mỹ thuật]`, `[Lỗi Quay AI]`, `[Lỗi Hậu kỳ]`) trước khi gửi `action: "back"` để Backend định tuyến về đúng nhân sự và tự ghi bài học ngầm.

---

### Task 1: Bộ Kiểm Thử Chấp Nhận Kiến Trúc Giao Diện v3.0 (`verify/test_ui_v3_workspace.py`) & Khung HTML/CSS Mới

**Files:**
- Create: `verify/test_ui_v3_workspace.py`
- Modify: `public/index.html`
- Modify: `public/style.css`
- Modify: `public/v2-studio.css`

**Interfaces:**
- Produces DOM anchors in `public/index.html`:
  - `header#topbar`: `#pipeFilterTabs`, `#marketFilter`, `#pageFilter`, `#searchInput`, `#pagesDrawerBtn`, `#runShiftBtn`, `#newFilmBtn`, `#actorBtn`
  - `main#boardWrap > div#pipelineBoard` (6-column container)
  - `div#drawerBackdrop[hidden]` + `aside#drawer[hidden]` (`#drawerHead`, `#drawerBody`, `#drawerCloseBtn`)
  - `div#toast[role="status"]`
- Produces CSS classes in `public/style.css` & `public/v2-studio.css`:
  - `.topbar`, `.filter-seg`, `.board-wrap`, `.pipeline-board`, `.station-col`, `.station-col.is-human-gate`, `.station-head`, `.station-staff-row`, `.ai-chip`, `.ai-chip.working`, `.ai-chip.v2-speaking`, `.v2-live-speech-bubble`, `.station-cards`, `.film-card`, `.film-card.needs-human`, `.film-card.is-returned`, `.step-meter-5`, `.drawer-backdrop`, `.workspace-drawer`, `.drawer-video-box`, `.rework-chip-row`, `.chat-feed`, `.chat-form`.

- [ ] **Step 1: Viết bài kiểm thử tự động `verify/test_ui_v3_workspace.py`**
  Kiểm tra tĩnh & động qua `VirtualOfficeApp`:
  1. `public/index.html` có đủ `#topbar`, `#pipelineBoard`, `aside#drawer`, `#newFilmBtn`, `#pagesDrawerBtn`, `#actorBtn` và **không** còn `<aside>` menu trái cũ (`#nav`, `#rooms`, `#eodQuickBtn`, `#staffMgrBtn`, `#notifBtn`).
  2. Không tệp nào trong `public/` còn chứa các thành phần bị cấm hiển thị: `v2Telemetry`, `v2LearnedMount`, `renderMemoryWorkspace`, `openWikiIngestModal`, `openTunnelModal`, `openTelegramModal`, `openServerClusterModal`, `openEodModal`, `meet.jit.si`, `knock_room`, `seed_room`.
  3. `public/app.js` định nghĩa đủ 6 trạm tuần tự (`STATIONS` dài 6, khớp thứ tự room `[1, 0, 2, 3, 4, 5]`), kiểm tra `sessionHumanRole`, lọc bỏ `kind === 'issue'` và `tin-nay-nghia-la-gi`, phân biệt `substep >= 3` ở Cổng 2, và bảo toàn nội dung đang gõ trong `#drawer` khi `sync()` chạy nền.
  4. `public/v2-studio.js` tích hợp `/api/server-access`, `/api/render-queue`, `san-sang-dang`, WebSocket `/ws`, và đồng bộ khớp byte-for-byte với `docs/` qua `backend/sync_docs.py`.

- [ ] **Step 2: Chạy `python verify/test_ui_v3_workspace.py` để xác nhận FAIL trên giao diện cũ**
  Run: `python verify/test_ui_v3_workspace.py`
  Expected: FAIL (do `index.html`, `app.js`, `v2-studio.js` vẫn chứa sidebar cũ và `v2Telemetry`).

- [ ] **Step 3: Viết mới khung `public/index.html`, `public/style.css`, và `public/v2-studio.css`**
  Thiết kế giao diện Dark Emerald Studio gọn, sắc nét, giữ nguyên `@font-face "Be Vietnam Pro"` từ `./fonts/*.woff2`, bố cục 6 cột ngang cuộn dọc độc lập trong từng cột và ngăn phải `aside#drawer` rộng `min(520px, 100vw)`.

---

### Task 2: Thu Gọn `public/v2-studio.js` Thành Cầu Nối Hậu Trường Tĩnh Lặng (`Silent Realtime & Queue Bridge`)

**Files:**
- Modify: `public/v2-studio.js`
- Test: `verify/test_task5_watchdog_and_ui_sync.py`

**Interfaces:**
- Produces on `window.HalichiBridge`:
  - `state`: `{ wsConnected, sessionHumanRole, sessionRoleLabel, serverAccess, renderQueue }`
  - `ensureSession() -> Promise<string>` (đồng bộ token + đọc ngầm `/api/server-access` & `/api/render-queue`)
  - `enqueueRender(recordId: string, allowFallback?: boolean) -> Promise<object>` (`POST ./api/render-queue` với `{ action: 'enqueue', id: recordId, allowFallback }`)
  - `cancelRender(jobId: string) -> Promise<object>` (`POST ./api/render-queue` với `{ action: 'cancel', jobId }`)
  - `outboxHintForPage(pageSlug: string) -> string` (trả chuỗi đường dẫn `01-pages/<slug>/03-noi-dung/san-sang-dang/`)
  - WebSocket `/ws` tự gọi `window.halichiRefreshFromWs(msg)` và gắn bong bóng thoại 5 giây lên `.ai-chip[data-staff-key="<key>"]` khi nhận sự kiện `room_chat` hoặc `staff_handoff`.

- [ ] **Step 1: Viết lại `public/v2-studio.js` (~220 dòng sạch, 0 phần tử rác trên DOM)**
  Xóa sạch toàn bộ hàm vẽ Telemetry/Memory/Wiki/Tunnel/Telegram/PIN/Scheduler; giữ nguyên kết nối WebSocket tự động nối lại, đồng bộ ngầm `/api/server-access` & `/api/render-queue`, và bong bóng thoại trực tiếp trên chip nhân sự AI.

- [ ] **Step 2: Kiểm tra cú pháp JS bằng Node**
  Run: `node --check public/v2-studio.js`
  Expected: Exit code `0` (không lỗi cú pháp).

---

### Task 3: Xây Dựng Bộ Điều Khiển Dây Chuyền 6 Trạm & Ngăn Làm Việc Chung Trong `public/app.js`

**Files:**
- Modify: `public/app.js`
- Sync: `docs/*` (via `python backend/sync_docs.py`)
- Test: `verify/test_ui_v3_workspace.py`, `verify/test_task5_watchdog_and_ui_sync.py`, `verify/test_final_review_fixes.py`

**Interfaces:**
- Consumes `window.HalichiBridge` from `public/v2-studio.js` and Backend REST endpoints (`./api/state`, `./api/session`, `./api/write`, `./api/decision`, `./api/hub`, `./api/ai-staff/profiles`, `./api/ai-staff/run`, `./api/film-trigger`, `./api/radar-status`, `./api/radar-scan`).
- Produces in `public/app.js`:
  - `STATIONS`: 6 phần tử tuần tự `0..5` ứng với `[room 1, room 0, room 2, room 3, room 4, room 5]`.
  - `renderTopbar()`, `renderPipelineBoard()`, `renderDrawer()` (với cơ chế bảo vệ input/video đang mở khi `sync({ background: true })` chạy nền).
  - 5 chế độ của `aside#drawer`:
    1. `record`: Xem video `.mp4` nét gốc + thanh 5 khâu (Trạm 3) + nút Hàng đợi Quay Video + biểu mẫu thao tác đúng trạm & 3 Cổng Duyệt + 5 chip định tuyến trả sửa QA + bình luận & lịch sử thu gọn.
    2. `staff`: Thông tin Nhân sự AI, danh sách tập phim đang giữ, nút `Giao AI xử lý ngay`, nút mở `Radar Kép` (cho Minh/Vân), và khung Bộ đàm Chat `@Tên nhân sự` / `@Cả trạm` (`roomChats`).
    3. `new_film`: Biểu mẫu gọn tạo `Key phim mới` (loại bỏ tab `issue`).
    4. `pages`: Bảng danh sách Fanpage Phim AI (loại trừ `tin-nay-nghia-la-gi`) + biểu mẫu thêm/xóa Page.
    5. `radar`: Công cụ Quét Radar Kép Muse cho Trạm 1 (Minh VN / Vân US) ngay trong ngăn phải.
    6. `actor`: Chuyển đổi vai nhân sự theo đúng `ROLE_ALLOWED_ACTORS[sessionHumanRole]`.

- [ ] **Step 1: Triển khai trọn vẹn `public/app.js` theo kiến trúc 6 Trạm + Drawer**
  Đảm bảo giữ khả năng chạy độc lập `staticHostMode` (cho bản xem trước tĩnh trên `docs/`) lẫn chế độ kết nối trực tiếp Máy Chủ `http://localhost:8787`.

- [ ] **Step 2: Kiểm tra cú pháp JS & Đồng bộ sang `docs/`**
  Run: `node --check public/app.js && python backend/sync_docs.py`
  Expected: `Synced ... entries from public/ -> docs/` không báo lỗi.

- [ ] **Step 3: Chạy toàn bộ bộ kiểm thử tự động (Mới + Hồi quy)**
  Run: `python verify/test_ui_v3_workspace.py && python verify/test_task5_watchdog_and_ui_sync.py && python verify/test_final_review_fixes.py`
  Expected: Toàn bộ PASS 100%.

- [ ] **Step 4: Khởi chạy kiểm tra thực tế trên trình duyệt / HTTP cổng 8787**
  Kiểm tra HTTP `200` trên `/`, `/app.js`, `/v2-studio.js`, `/api/state` và tạo `walkthrough.md` tổng kết kết quả.
