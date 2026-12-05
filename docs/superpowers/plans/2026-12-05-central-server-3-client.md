# Central Master Server & 3-Client Remote Operations Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Nâng cấp `03-halichi-group-office-hq` thành kiến trúc **1 Máy Chủ Trung Tâm chạy 24/7 + 3 Máy Con điều khiển từ xa** (Tailscale/LAN, điều khiển kép Web + Antigravity, phân quyền cứng 3 Mã PIN Vai trò khớp 3 Cổng Duyệt, Hàng đợi Render tuần tự chống nghẽn và Ngăn bàn giao tự động 3 thư mục cho từng Page).

**Architecture:** Mở rộng máy chủ `aiohttp` + SQLite WAL hiện hữu bằng 3 module độc lập trong `backend/core/` (`auth_roles.py` quản lý 3 Role PIN & phiên bền vững SQLite, `render_queue.py` xếp hàng FIFO cho `muse_film_worker.py`, `outbox_publisher.py` chép nguyên tử sang `san-sang-dang/` và tự canh dời sang `da-dang/`). Phía Máy Con dùng cầu nối không phụ thuộc ngoài `backend/hq_remote_cli.py` + `Ket-Noi-May-Con.bat` đọc `config.client.json`, kết hợp bảng quản trị trực quan trên `public/v2-studio.js` và bộ Watchdog chạy ngầm 24/7 trên PC Chủ.

**Tech Stack:** Python 3.11 (`aiohttp`, `sqlite3` WAL, `ipaddress`, `urllib.request`), Vanilla ES2022 (`public/v2-studio.js`), Windows Batch / PowerShell Task Scheduler.

**Spec:** `docs/superpowers/specs/2026-12-05-central-server-3-client-design.md`

## Global Constraints

- **Target Runtime:** Python 3.11+, Windows 11, chỉ dùng thư viện có sẵn (`aiohttp`, `sqlite3`, thư viện chuẩn Python), `0` thư viện mới bắt Máy Con phải cài đặt.
- **News Page Exclusion:** Tuyệt đối loại trừ `tin-nay-nghia-la-gi` (`@tinnaynghialagi`) khỏi mọi luồng dữ liệu, hàng đợi Render, Bộ nhớ và ngăn `san-sang-dang/`.
- **Backward Compatibility:** Giữ nguyên `engineVersion == "2.2-phase2-relay-tunnel-tg"` (thêm trường mới `"centralServerVersion": "2.3-central-3client"`) và giữ hành vi loopback `127.0.0.1` + legacy `tunnel.accessPin` để toàn bộ bài test cũ (`verify/check_office_rules.py`, `verify/test_phase1_proofs.py`, `verify/test_phase2_proofs.py`) PASS 100%.
- **Docs Mirror Rule:** Mọi thay đổi trong `public/` bắt buộc chạy `python backend/sync_docs.py` để đồng bộ sang `docs/`.
- **Git Safety:** `config.local.json` và `config.client.json` bắt buộc nằm trong `.gitignore`, không bao giờ lộ Mã PIN lên Git.

## Review Focus

1. **Trùng Mã PIN giữa 3 vai trò hoặc trùng `tunnel.accessPin`:** Khi khởi tạo hoặc khi Chủ dự án đổi PIN trên Web (`update_role_pins`), nếu 2 vai trò trùng mã 6 số thì phải báo lỗi `ValueError` ngay, không để nhập 1 mã nhận nhầm vai trò.
2. **Máy Chủ mất điện đúng lúc đang chép dở file video nặng sang `san-sang-dang/`:** Nhờ cơ chế `.staging_<recordId>` + `os.replace`, thư mục ẩn `.staging_*` cũ phải được tự dọn sạch khi chạy lại và công cụ đăng bài quét `san-sang-dang/` bỏ qua mọi mục bắt đầu bằng dấu chấm `.`.
3. **Bấm nút Render đúp 3 lần liên tiếp cho cùng 1 mã hồ sơ `HL-XXXX`:** `RenderJobQueue.enqueue(record_id)` phải chống trùng (`idempotent`): nếu `record_id` đang ở trạng thái `queued` hoặc `running`, trả lại đúng `job` hiện hữu thay vì nhân bản 3 lượt quay tốn tài nguyên.
4. **Truy cập từ IP lạ trên Internet không thuộc Tailscale/LAN/Tunnel hợp lệ:** `_is_allowed_host` chỉ mở cho `127.0.0.1`/`localhost`, Tailscale CGNAT `100.64.0.0/10`, `*.ts.net`, RFC1918 LAN (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`) và domain Cloudflare Tunnel đang bật; tên miền lạ bên ngoài vẫn bị chặn `403` chống DNS-Rebinding.
5. **Máy Con 2 (`human_producer`) cố gọi thẳng REST API `POST /api/write` (`action="forward"`) ở `Stage 1` hoặc `Stage 3`, hoặc `POST /api/decision` ở `Stage 6`:** Server chặn cứng `403 Forbidden` ở tầng backend bất kể giao diện gửi lên thế nào.

---

### Task 1: Phân quyền 3 Vai Trò (`RoleAuthManager`), Mở mạng Tailscale/LAN & Lưu phiên bền vững SQLite

**Files:**
- Create: `backend/core/auth_roles.py`
- Modify: `backend/core/database.py`
- Modify: `backend/app.py`
- Modify: `.gitignore`
- Test: `verify/test_task1_auth_network.py`

**Interfaces:**
- Produces in `backend/core/auth_roles.py`:
  - `HUMAN_ROLES = ("human_ceo", "human_producer", "human_qa", "viewer")`
  - `ROLE_DEFAULT_ACTOR: dict[str, str]` (`{"human_ceo": "owner", "human_producer": "hanh", "human_qa": "linhcute", "viewer": "viewer"}`)
  - `ROLE_ALLOWED_ACTORS: dict[str, frozenset[str]]`
  - `is_trusted_lan_or_tailscale_host(hostname: str) -> bool` (kiểm tra `100.64.0.0/10`, `*.ts.net`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`)
  - `detect_local_network_urls(port: int) -> dict[str, list[str]]` (trả `{"tailscaleUrls": [...], "lanUrls": [...]}`)
  - `class RoleAuthManager(hq_root: str)`:
    - `verify_role_pin(pin: str) -> str | None` → trả `"human_ceo"` | `"human_producer"` | `"human_qa"` | `None`
    - `update_role_pins(ceo_pin: str | None = None, producer_pin: str | None = None, qa_pin: str | None = None) -> dict` (ném `ValueError` nếu bất kỳ 2 PIN nào trùng nhau hoặc `< 4` ký tự)
    - `can_switch_actor(human_role: str, target_actor: str) -> bool`
    - `check_gate_permission(human_role: str, stage: int, action: str, kind: str = "key") -> tuple[bool, str]`
    - `get_public_summary(include_pins: bool = False, port: int = 8787) -> dict`
- Produces in `backend/core/database.py`:
  - Bảng `sessions (token TEXT PRIMARY KEY, actor TEXT NOT NULL, human_role TEXT NOT NULL, issued_at TEXT NOT NULL)` kèm `save_session`, `get_session`, `list_sessions`.
- Produces in `backend/app.py`:
  - Routes `GET /api/server-access` & `POST /api/server-access` (chỉ `human_ceo` / loopback `owner` đổi được Role PINs).
  - Cổng xác thực nhận diện cả 3 Role PINs qua `/?pin=...`, `POST /api/tunnel/auth`, cookie `halichi_pin`, hoặc header `X-Halichi-Pin` / `X-Halichi-Role-Pin`, gắn đúng `human_role` và `ROLE_DEFAULT_ACTOR` cho phiên từ xa (trên Tailscale, LAN, và Tunnel).

- [ ] **Step 1: Viết bài kiểm thử thất bại `verify/test_task1_auth_network.py`**
  Kiểm tra đủ 6 điều kiện: (1) `is_trusted_lan_or_tailscale_host` nhận `100.88.1.2`, `pc-chu.tail123.ts.net`, `192.168.1.50` và chặn `evil.example.com`; (2) `update_role_pins` ném `ValueError` khi 2 vai trò trùng PIN; (3) Máy Con 2 đăng nhập bằng `producerPin` từ IP Tailscale `100.90.1.5` được gắn `humanRole == "human_producer"`, đổi được sang `vu`, nhưng bị chặn `403` khi cố đổi sang `owner` hoặc cố bấm `forward` ở `Stage 1` và `Stage 3`; (4) Máy Con 3 đăng nhập bằng `qaPin` duyệt được `Stage 3 -> 4` nhưng bị chặn `403` ở `Stage 1` và `POST /api/decision` (`Stage 6`); (5) Phiên lưu trong SQLite vẫn sống khi khởi tạo lại `VirtualOfficeApp`; (6) `verify/test_phase2_proofs.py` vẫn PASS.

- [ ] **Step 2: Chạy test xác nhận FAIL**
  Run: `python verify/test_task1_auth_network.py`
  Expected: FAIL (`ModuleNotFoundError: No module named 'core.auth_roles'`)

- [ ] **Step 3: Triển khai `backend/core/auth_roles.py`, lưu phiên SQLite trong `backend/core/database.py`, tích hợp middleware & endpoints vào `backend/app.py`, thêm `config.client.json` vào `.gitignore`**
  Đảm bảo loopback `127.0.0.1` không có `X-Forwarded-For` và không gửi `X-Halichi-Role-Pin` giữ mặc định `human_role="human_ceo"` khi chọn `actor="owner"` để tương thích 100% với máy chủ tại chỗ & test cũ; nhưng mọi truy cập từ IP Tailscale/LAN/Tunnel bắt buộc qua Role PIN (hoặc `tunnel.accessPin` trả quyền `"viewer"`).

- [ ] **Step 4: Chạy test mới + bộ test hồi quy cũ**
  Run: `python verify/test_task1_auth_network.py && python verify/test_phase2_proofs.py`
  Expected: PASS toàn bộ.

---

### Task 2: Hàng đợi Quay Video Tuần Tự Bền Vững (`RenderJobQueue`)

**Files:**
- Create: `backend/core/render_queue.py`
- Modify: `backend/app.py`
- Test: `verify/test_task2_render_queue.py`

**Interfaces:**
- Produces in `backend/core/render_queue.py`:
  - `class RenderJobQueue(db_path: str, spawn_fn: Callable[[str, bool], asyncio.subprocess.Process | Awaitable[int]], on_change: Callable[[dict], Awaitable[None]] | None = None, max_concurrent: int = 1)`:
    - `enqueue(record_id: str, allow_fallback: bool = False, requested_by: str = "producer") -> dict` (chống trùng idempotent nếu `record_id` đang `queued` hoặc `running`; ném `ValueError` nếu `record_id` rỗng)
    - `cancel(job_id_or_record_id: str) -> bool`
    - `list_jobs(limit: int = 30) -> list[dict]`
    - `recover_interrupted_jobs() -> int` (đưa các job đang `running` lúc sập nguồn về đầu hàng `queued`)
    - `start_worker() -> None` & `stop_worker() -> None`
- Produces in `backend/app.py`:
  - Thay `_spawn_muse_worker` trực tiếp bằng `self.render_queue.enqueue(...)` (nếu `HALICHI_DISABLE_MUSE == "1"` vẫn chỉ ghi nhận/bỏ qua an toàn cho môi trường test).
  - Routes `GET /api/render-queue` & `POST /api/render-queue` (`action` in `"enqueue"`, `"cancel"`).
  - Đính kèm `"renderQueue": self.render_queue.get_summary()` vào `_build_enriched_state`.

- [ ] **Step 1: Viết bài kiểm thử thất bại `verify/test_task2_render_queue.py`**
  Kiểm tra: (1) Đẩy 3 hồ sơ liên tiếp vào hàng đợi với `max_concurrent=1` → tại mọi thời điểm chỉ đúng 1 worker chạy, 2 hồ sơ còn lại ở trạng thái `queued` kèm `position` chính xác; (2) Bấm đúp 2 lần cùng 1 `record_id` chỉ tạo 1 job duy nhất; (3) Giả lập sập nguồn khi đang `running`, khởi tạo lại `RenderJobQueue` và gọi `recover_interrupted_jobs()` → job tự quay về `queued` và chạy hoàn tất; (4) `cancel` hủy được job đang chờ.

- [ ] **Step 2: Chạy test xác nhận FAIL**
  Run: `python verify/test_task2_render_queue.py`
  Expected: FAIL (`ModuleNotFoundError: No module named 'core.render_queue'`)

- [ ] **Step 3: Triển khai `backend/core/render_queue.py` và nối vào `VirtualOfficeApp` trong `backend/app.py`**
  Worker chạy nền bằng `asyncio.create_subprocess_exec` đợi tiến trình `muse_film_worker.py` kết thúc rồi mới kéo job kế tiếp trong FIFO; cập nhật `autoJobStatus="queued"` và `autoJobMsg="⏳ Đang xếp hàng chờ quay trên Máy Chủ (Vị trí #N)..."` lên hồ sơ kèm phát WebSocket `render_queue_updated`.

- [ ] **Step 4: Chạy test xác nhận PASS**
  Run: `python verify/test_task2_render_queue.py && python verify/test_phase2_proofs.py`
  Expected: PASS.

---

### Task 3: Luồng Cổng 1 (`noMuse=True`), Khóa cứng Cổng 2 & Ngăn 3 Thư mục `san-sang-dang/` Tự Động

**Files:**
- Create: `backend/core/outbox_publisher.py`
- Modify: `backend/ai_staff_dispatcher.py`
- Modify: `backend/app.py`
- Test: `verify/test_task3_gates_and_outbox.py`

**Interfaces:**
- Produces in `backend/core/outbox_publisher.py`:
  - `stage_approved_package_atomic(record: dict, pages_root: str, scheduled_iso: str, caption_text: str, pinned_comment: str, hashtags: list[str], approved_by: str, external_outbox_dir: str = "") -> dict`
    - Chép nguyên tử qua `.staging_<recordId>` rồi `os.replace` sang `01-pages/<pageSlug>/03-noi-dung/san-sang-dang/<YYYYMMDD>_<recordId>/` chứa đủ `video-chinh.mp4`, `anh-bia.png`, `phu-de.srt`, `caption.txt`, `publish_manifest.json` (tự dọn các `.staging_*` mồ côi và ném `ValueError` nếu `is_excluded_news_page`).
  - `reconcile_published_folders(state: dict, pages_root: str) -> list[dict]`
    - Quét các hồ sơ đang ở `Stage 4` có cờ `outboxStagedFolder`: nếu thư mục trong `san-sang-dang/` đã được tool đăng bài dời sang `da-dang/` (hoặc có `published_url.txt` bên trong), trả danh sách sự kiện để `app.py` tự chuyển `Stage 4 → 5` và lưu `actual` + `link`.
- Modifies `backend/ai_staff_dispatcher.py`:
  - Trong `run_qa_linhcute`: khóa cứng `auto_forward_pass = False` cho mọi trường hợp (AI đạt chuẩn 100% luôn dừng tại `Stage 3 · substep 3` chờ người thật duyệt Cổng 2).
- Modifies `backend/app.py`:
  - Khi duyệt Cổng 1 (`Stage 1 → 2` trong `handle_write` và `_handle_telegram_callback("approve1")`): đổi mặc định `_trigger_room2_relay_bg(no_muse=True)` (chỉ chạy `no_muse=False` nếu `body.get("forceAutoRender") is True` từ `human_ceo`).
  - Mở `handle_media_pages` cho phép đọc cả 3 thư mục `("cho-duyet", "san-sang-dang", "da-dang")` qua `web.FileResponse` (hỗ trợ `HTTP Range 206`).
  - Khi người thật (`human_qa` hoặc `human_ceo`) bấm `forward` từ `Stage 3 → 4` (hoặc `approve3` trên Telegram): tự tính ngay lịch Giờ vàng + Caption chuẩn Phòng 4, gọi `stage_approved_package_atomic` đẩy sang `san-sang-dang/`, và chạy vòng quét nền 30 giây (`_outbox_watcher_loop`) + endpoint `POST /api/publish-webhook` (kiểm tra `X-Halichi-Webhook-Secret`) để tự đẩy `Stage 4 → 5` khi bài đã đăng.

- [ ] **Step 1: Viết bài kiểm thử thất bại `verify/test_task3_gates_and_outbox.py`**
  Kiểm tra: (1) Duyệt Cổng 1 mặc định chạy xong 5 trạm tiền kỳ (`noMuse=True`) và dừng ở `Stage 2` chờ Máy Con 2 chứ không tự gọi Muse; (2) Hồ sơ có đủ 4 file chuẩn ở `Stage 3`, chạy `ai_staff_dispatcher.py run --room 3 --auto-ceo` → AI chứng nhận PASS nhưng hồ sơ **vẫn giữ nguyên ở `Stage 3` (`substep == 3`)**, không tự sang `Stage 4`; (3) Máy Con 3 (`human_qa`) bấm `forward` `Stage 3 → 4` → thư mục `01-pages/<slug>/03-noi-dung/san-sang-dang/<date>_<id>/` xuất hiện nguyên tử với đủ `publish_manifest.json` + 4 file, không còn thư mục `.staging_*`, và `GET /media/pages/<slug>/san-sang-dang/.../video-chinh.mp4` với header `Range: bytes=0-63` trả về HTTP `206`; (4) Khi tool đăng bài dời thư mục từ `san-sang-dang/` sang `da-dang/`, hàm `reconcile_published_folders` tự đẩy hồ sơ sang `Stage 5`; (5) Chặn cứng `tin-nay-nghia-la-gi`.

- [ ] **Step 2: Chạy test xác nhận FAIL**
  Run: `python verify/test_task3_gates_and_outbox.py`
  Expected: FAIL (`ModuleNotFoundError: No module named 'core.outbox_publisher'`)

- [ ] **Step 3: Triển khai `backend/core/outbox_publisher.py` và cập nhật `ai_staff_dispatcher.py` + `app.py`**
  Tái sử dụng hàm `compute_next_golden_slot` và `polish_publish_caption` để tạo gói xuất bản chuẩn ngay khoảnh khắc Cổng 2 được duyệt.

- [ ] **Step 4: Chạy test xác nhận PASS**
  Run: `python verify/test_task3_gates_and_outbox.py && python verify/check_office_rules.py && python verify/test_phase1_proofs.py && python verify/test_phase2_proofs.py`
  Expected: PASS toàn bộ.

---

### Task 4: Cầu Nối Điều Khiển Từ Cửa Sổ Antigravity Máy Con (`hq_remote_cli.py` & `Ket-Noi-May-Con.bat`)

**Files:**
- Create: `backend/hq_remote_cli.py`
- Create: `Ket-Noi-May-Con.bat`
- Modify: `.agents/skills/dieu-hanh-nhan-su-van-phong-ao/SKILL.md`
- Modify: `AGENTS.md`
- Test: `verify/test_task4_remote_cli.py`

**Interfaces:**
- Produces `backend/hq_remote_cli.py` (chỉ dùng thư viện chuẩn `urllib.request`, `json`, `argparse`):
  - Tự động đọc `config.client.json` (hoặc biến môi trường `HALICHI_REMOTE_URL` + `HALICHI_ROLE_PIN`), tự lấy `sessionToken` kèm `X-Halichi-Pin`.
  - Các lệnh con CLI:
    - `connect --url <http://100.x.y.z:8787> --pin <6-so>` (lưu `config.client.json` và in rõ vai trò được cấp)
    - `status` (in tóm tắt các phòng, các bài chờ Cổng 1/2/3 và Hàng đợi Render)
    - `create-key --title ... --market ... --page ... --notes ...`
    - `chat --room <0..5> --msg "..."`
    - `run-staff [--person <key> | --room <0..5>] [--no-muse]`
    - `enqueue-render --id <HL-...>`
    - `approve --id <HL-...> [--note "..."]`
    - `reject --id <HL-...> --reason "[Lỗi ...] ..."`
    - `decision-72h --id <HL-...> --choice <"Làm tiếp"|"Đổi góc"|"Dừng"> [--direction "..."]`
    - `metrics --id <HL-...> [--v24 N] [--e24 N] [--v72 N] [--e72 N]`

- [ ] **Step 1: Viết bài kiểm thử thất bại `verify/test_task4_remote_cli.py`**
  Dựng server thử nghiệm giả lập IP từ xa, chạy `hq_remote_cli.py` qua subprocess với `connect`, `status`, `create-key`, `chat`, `enqueue-render`, `approve`, `reject` cho cả 3 PIN (`ceoPin`, `producerPin`, `qaPin`) và xác nhận đúng quyền/kết quả JSON.

- [ ] **Step 2: Chạy test xác nhận FAIL**
  Run: `python verify/test_task4_remote_cli.py`
  Expected: FAIL (`hq_remote_cli.py` chưa tồn tại)

- [ ] **Step 3: Triển khai `backend/hq_remote_cli.py`, tạo `Ket-Noi-May-Con.bat` (giao diện hỏi IP + PIN tiếng Việt thân thiện) và cập nhật `SKILL.md` + `AGENTS.md`**
  Trong `SKILL.md` và `AGENTS.md`, ghi rõ quy tắc: nếu phát hiện tệp `config.client.json` tồn tại ở thư mục gốc, Antigravity đang chạy trên Máy Con → mọi thao tác đọc/ghi/giao việc đều gọi qua `python .\backend\hq_remote_cli.py ...` bắn thẳng về Máy Chủ.

- [ ] **Step 4: Chạy test xác nhận PASS**
  Run: `python verify/test_task4_remote_cli.py`
  Expected: PASS.

---

### Task 5: Bảng Quản Trị Máy Chủ — 3 Máy Con Trên Giao Diện Web & Gói Chạy Ngầm 24/7

**Files:**
- Create: `backend/server_watchdog.py`
- Create: `Chay-May-Chu-Trung-Tam.bat`
- Create: `Cai-Tu-Khoi-Dong-May-Chu.bat`
- Modify: `public/v2-studio.js`
- Modify: `public/v2-studio.css`
- Sync: `docs/` (qua `python backend/sync_docs.py`)
- Test: `verify/test_task5_watchdog_and_ui_sync.py`

**Interfaces:**
- Produces `backend/server_watchdog.py`:
  - Chạy vòng lặp giám sát `backend/app.py --host 0.0.0.0 --port 8787`, ghi `data/watchdog.log`, tự khởi động lại sau 5 giây nếu tiến trình thoát khác `0` (dừng sạch khi nhận `SIGINT`/`SIGTERM` hoặc cờ `--once` dùng cho test).
- Produces UI Panel trong `public/v2-studio.js`:
  - Hiển thị huy hiệu Vai Trò hiện tại trên thanh đầu trang (`Tổng Chỉ Huy`, `Máy Con 2 · Sản Xuất`, `Máy Con 3 · Kiểm Duyệt`).
  - Mục **"Máy Chủ Trung Tâm & 3 Máy Con"**: hiển thị địa chỉ Tailscale/LAN để bấm 1 nút Copy, 3 ô quản lý Mã PIN 6 số (chỉ hiện cho `human_ceo`), danh sách trực tiếp **Hàng Đợi Quay Video** (kèm nút Hủy job), và đường dẫn ngăn `san-sang-dang/` đang hoạt động.
  - Ẩn/khóa các nút bấm vượt quyền trên giao diện máy con tương ứng với `humanRole` để nhân sự không bấm nhầm.

- [ ] **Step 1: Viết bài kiểm thử thất bại `verify/test_task5_watchdog_and_ui_sync.py`**
  Kiểm tra: (1) `server_watchdog.py --once` khởi chạy và thu dọn sạch tiến trình con; (2) Các tệp `.bat` (`Chay-May-Chu-Trung-Tam.bat`, `Cai-Tu-Khoi-Dong-May-Chu.bat`, `Ket-Noi-May-Con.bat`) tồn tại, mã hóa UTF-8 hợp lệ; (3) `public/v2-studio.js` gọi `/api/server-access` & `/api/render-queue` và đồng bộ khớp 100% byte-for-byte sang `docs/v2-studio.js` sau khi chạy `sync_docs.py`.

- [ ] **Step 2: Chạy test xác nhận FAIL**
  Run: `python verify/test_task5_watchdog_and_ui_sync.py`
  Expected: FAIL (`server_watchdog.py` chưa tồn tại)

- [ ] **Step 3: Triển khai `server_watchdog.py`, 2 file `.bat` cho PC Chủ, giao diện quản trị trên `public/v2-studio.js` + `public/v2-studio.css`, và chạy `python backend/sync_docs.py`**
  Trong `Cai-Tu-Khoi-Dong-May-Chu.bat`, dùng `schtasks` đăng ký tự bật `Chay-May-Chu-Trung-Tam.bat` khi đăng nhập Windows + chạy `powercfg /change standby-timeout-ac 0` để PC để bàn cắm điện không tự ngủ đông.

- [ ] **Step 4: Chạy test tổng lực toàn dự án + tạo Hướng dẫn Cầm tay Chỉ việc 1 trang cho Chủ dự án (`HUONG-DAN-3-MAY-CON.md`)**
  Run: `python verify/check_office_rules.py && python verify/test_phase1_proofs.py && python verify/test_phase2_proofs.py && python verify/test_task1_auth_network.py && python verify/test_task2_render_queue.py && python verify/test_task3_gates_and_outbox.py && python verify/test_task4_remote_cli.py && python verify/test_task5_watchdog_and_ui_sync.py`
  Expected: Tất cả 8 bộ kiểm thử PASS 100%.
