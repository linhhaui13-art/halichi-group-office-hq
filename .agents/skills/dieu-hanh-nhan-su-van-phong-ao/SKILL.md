---
name: dieu-hanh-nhan-su-van-phong-ao
description: >-
  Điều hành, phân việc và kích hoạt 9 Nhân sự AI trong Văn phòng ảo HALICHI GROUP
  (Linh, Vân, Hành, Tuân, Vũ, Linh Cute, Thủy, Lan, Thảo) vận hành khép kín chuỗi
  Page Phim AI (vn-phim-*, vn-rap-phim-*, us-*). Dùng khi người dùng gọi tên nhân sự,
  yêu cầu chạy ca trực phòng ban, kiểm duyệt QA phim, xếp lịch giờ vàng, báo cáo 24h/72h
  hoặc nộp EOD trên http://localhost:8787/.
---

# Kỹ năng Điều hành 9 Nhân sự AI — Văn phòng ảo HALICHI GROUP

Kỹ năng này kết nối trực tiếp Antigravity với **9 Nhân sự AI** trên giao diện 3D `http://localhost:8787/`, bám sát hồ sơ từng người trong thư mục `nhan-su/` của repo `03-halichi-group-office-hq`.

## 1. Danh bạ 9 Nhân sự AI & Phân công Chuyên môn (Chuỗi Page Phim AI)

| Mã | Tên | Phòng | Chuyên trách thực chiến | Hồ sơ chuẩn |
|---|---|---|---|---|
| `linh` | **Linh** | Phòng 0 & 1 | CEO Điều phối (cân bằng tải Sản xuất, chốt 72h) & Săn Key Phim Việt | `nhan-su/linh-ceo-va-key-viet.md` |
| `van` | **Vân** | Phòng 1 | Săn xu hướng quốc tế & Tái tạo Key Phim Ngoại (`US`) | `nhan-su/van-nghien-cuu-key-ngoai.md` |
| `hanh` | **Hành** | Phòng 2 | Tổng Đạo diễn Phim Hào môn, Thương trường, Tập chuẩn 10–20 cảnh | `nhan-su/hanh-dao-dien-video-chinh.md` |
| `tuan` | **Tuân** | Phòng 2 | Đạo diễn Phim Gia đình Việt, Làng nghề, Tình thân & DNA Keyframe | `nhan-su/tuan-san-xuat-phim-viet.md` |
| `vu` | **Vũ** | Phòng 2 | Đạo diễn `US Family Drama Shorts` (Thoại & SRT tiếng Anh Mỹ) | `nhan-su/vu-san-xuat-phim-ngoai.md` |
| `linhcute` | **Linh Cute** | Phòng 3 | Thanh tra QA 4 cổng (`FFprobe`, `RMS Audio`, `SRT`, `An toàn BKT`) | `nhan-su/linh-cute-kiem-duyet-bkt.md` |
| `thuy` | **Thủy** | Phòng 4 | Quản trị Page Phim Việt (`vn-*`), Caption Việt & Lịch Giờ vàng VN | `nhan-su/thuy-van-hanh-page-viet.md` |
| `lan` | **Lan** | Phòng 4 | Quản trị Page Phim Ngoại (`us-*`), Caption Anh & Giờ vàng Mỹ | `nhan-su/lan-van-hanh-page-ngoai.md` |
| `thao` | **Thảo** | Phòng 5 | Đo kiểm 24h/72h, đối chiếu Outlier vs. Baseline & Đề xuất Series | `nhan-su/thao-du-lieu-bao-cao.md` |

## 2. Quy trình Thực thi Chuẩn cho Agent

1. **Kiểm tra bảng trực chiến trước khi điều phối:**
   ```powershell
   python .\backend\ai_staff_dispatcher.py status
   ```
2. **Giao việc cho 1 nhân sự hoặc 1 phòng cụ thể:**
   - Đọc file `.md` tương ứng của nhân sự đó trong `nhan-su/` khi cần đóng vai biên kịch hoặc phân tích sâu.
   - Chạy thực thi cập nhật Kanban & trạng thái làm việc 3D:
     ```powershell
     python .\backend\ai_staff_dispatcher.py run --person <ma-nhan-su>
     ```
3. **Khi Đạo diễn Phòng 2 (`Hành` / `Tuân` / `Vũ`) biên kịch nâng cao bằng Antigravity:**
   ```powershell
   python .\backend\antigravity_director.py list
   python .\backend\antigravity_director.py submit --id <MA_HO_SO> --plan-file <DUONG_DAN_JSON>
   ```
4. **Nguyên tắc Cổng An Toàn:**
   - Loại trừ hoàn toàn `01-pages/tin-nay-nghia-la-gi/` khỏi luồng Phim AI.
   - Không tự bịa `link` bài đăng Facebook giả ở Phòng 4 hoặc tự điền số `0` lượt xem sớm ở Phòng 5.
   - Mặc định dừng ở cổng CEO (`stage 1` & `stage 6`) chờ Chủ dự án Ethan xác nhận, trừ khi có lệnh tường minh cho phép `--auto-ceo`.
