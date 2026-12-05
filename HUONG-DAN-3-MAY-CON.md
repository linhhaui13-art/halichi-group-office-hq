# Hướng Dẫn Cài Đặt & Vận Hành: 1 Máy Chủ Trung Tâm + 3 Máy Con (Dành Cho Người Không Chuyên Công Nghệ)

Toàn bộ thời gian cài đặt lần đầu cho cả 4 máy (1 PC để bàn làm Máy Chủ + 3 Laptop/PC của 3 anh em): **khoảng 10 phút**.

---

## Bước 1: Cài "Đường dây mạng chung" Tailscale (2 phút/máy)

Giúp 3 anh em dù ngồi chung Wi-Fi công ty hay mang máy về nhà đều nối thẳng vào PC để bàn mà không cần mua tên miền hay chỉnh cục Wi-Fi:

1. Tải phần mềm miễn phí **Tailscale** tại https://tailscale.com/download/windows và cài lên cả **4 máy** (1 PC để bàn + 3 Máy Con).
2. Đăng nhập cùng 1 tài khoản Google/Email của xưởng trên cả 4 máy (hoặc bấm nút Share máy chủ cho email nhân viên).
3. Nhìn vào biểu tượng Tailscale góc dưới màn hình của **PC để bàn**, ghi lại dãy số địa chỉ của nó (dạng `100.xx.xx.xx`). Dãy số này cố định vĩnh viễn không bao giờ đổi.

---

## Bước 2: Bật Máy Chủ Trung Tâm 24/7 trên PC Để Bàn (1 lần duy nhất)

Trên chiếc **PC để bàn**:
1. Mở thư mục dự án `03-halichi-group-office-hq`.
2. Nhấp chuột phải vào file **`Cai-Tu-Khoi-Dong-May-Chu.bat`** → chọn **Run as administrator** (Chạy với quyền Quản trị).
   - Máy tính để bàn sẽ tự tắt chế độ ngủ gật (Sleep), tự mở cổng mạng nội bộ và tự đăng ký chạy ngầm mỗi khi bật nguồn.
3. Trình duyệt trên Máy Chủ mở lên → Bấm nút **`🖥 Máy Chủ & 3 Máy Con`** trên thanh công cụ góc phải để xem **3 Mã PIN 6 số** của 3 người:
   - **Mã PIN Máy Con 1**: Của bạn (Tổng Chỉ Huy).
   - **Mã PIN Máy Con 2**: Cấp cho bạn **Điều Phối Sản Xuất**.
   - **Mã PIN Máy Con 3**: Cấp cho bạn **Kiểm Duyệt Video & Số Liệu**.

---

## Bước 3: Kết nối trên 3 Máy Con của Team (1 phút/máy)

Trên mỗi máy tính cá nhân của 3 thành viên (có chép/kéo thư mục code nhẹ này về để mở Antigravity, **không cần cài phần mềm làm phim nặng**):
1. Nhấp đúp vào file **`Ket-Noi-May-Con.bat`**.
2. Dòng 1: Nhập dãy số Tailscale của PC để bàn (ví dụ `100.88.12.34`).
3. Dòng 2: Nhập **Mã PIN 6 số** của đúng người đó → Nhấn **Enter**.
4. Xong! Trình duyệt Web tự mở thẳng vào Văn phòng ảo theo đúng quyền của người đó (nhớ đăng nhập 30 ngày), đồng thời khi người đó mở **cửa sổ Antigravity** gõ lệnh bằng lời, lệnh cũng tự bắn thẳng về PC để bàn xử lý.

---

## Bước 4: Quy Trình Chạy Xưởng Hàng Ngày Qua 3 Cổng Duyệt

| Ai thao tác? | Làm gì? | Kết quả tự động trên PC Để Bàn |
|---|---|---|
| **Máy Con 2 (Sản xuất)** | Gõ lệnh trên Antigravity hoặc Web cho AI săn chủ đề, đẩy ý tưởng lên **Cổng 1**. | Gửi thông báo về Web & Telegram của bạn. |
| **Máy Con 1 (Bạn — Cổng 1)** | Đọc lướt 15 giây, bấm **Duyệt** ý tưởng hay. | AI Phòng 2 tự viết xong Kịch bản + 20 Phân cảnh rồi **dừng lại chờ Máy Con 2 rà thoại**. |
| **Máy Con 2 (Sản xuất)** | Đọc và chỉnh mượt lời thoại (nếu cần), bấm **Đẩy vào Hàng đợi Quay**. | PC để bàn tự xếp hàng quay lần lượt từng phim một, xong tự chuyển sang Phòng 3 cho AI đo thông số kỹ thuật. |
| **Máy Con 3 (Kiểm duyệt — Cổng 2)** | Mở Web xem & nghe kỹ video thành phẩm lần cuối. Lỗi thì bấm **Trả sửa**; đạt thì bấm **Duyệt Xuất Bản**. | PC để bàn lập tức gắn Giờ vàng + Caption và thả trọn bộ file sạch vào ngăn **`01-pages/<tên-page>/03-noi-dung/san-sang-dang/`**. |
| **Tool Đăng Bài Tự Động của bạn** | Chỉ việc quét ngăn **`san-sang-dang/`** của từng Page để lấy `video-chinh.mp4` + `caption.txt` đi đăng, đăng xong dời thư mục đó sang **`da-dang/`**. | PC để bàn tự phát hiện bài đã sang `da-dang/` và tự đẩy hồ sơ sang Phòng 5 chờ đo số liệu! |
| **Máy Con 3 → Máy Con 1 (Cổng 3)** | Sau 72 giờ, Máy Con 3 nhập số liệu lượt xem → Bạn bấm **Làm tiếp tập sau / Đổi góc / Dừng**. | Nếu bấm **Làm tiếp**, hệ thống tự đẻ sẵn hồ sơ Tập tiếp theo ở Phòng 1! |
