# language: Python 3.11, file: backend/core/wiki_vault.py, target: Windows 11
"""Obsidian-Compatible Second Brain Wiki Engine (Zettelkasten + [[Wikilinks]] + MOCs + FTS5 1-Hop Graph Recall)."""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import sqlite3
import threading
from datetime import datetime, timedelta, timezone

try:
    from core.rules import (
        STAFF_KEYS,
        is_excluded_news_page,
        normalize_actor_key,
        normalize_vi_slug,
        resolve_film_page_slug,
    )
except ImportError:
    from backend.core.rules import (
        STAFF_KEYS,
        is_excluded_news_page,
        normalize_actor_key,
        normalize_vi_slug,
        resolve_film_page_slug,
    )

VN_TZ = timezone(timedelta(hours=7))

WIKI_FOLDERS: dict[str, str] = {
    "moc": "00-ban-do-chu-de",
    "hop-thu": "01-hop-thu-nap-tho",
    "wiki": "02-wiki-chuyen-mon",
    "mau-no-view": "03-kho-mau-no-view",
}

WIKI_DISTILL_SCHEMA: dict = {
    "type": "object",
    "required": ["notes"],
    "properties": {
        "notes": {
            "type": "array",
            "minItems": 1,
            "maxItems": 3,
            "items": {
                "type": "object",
                "required": ["title", "category", "summary", "bodyMarkdown", "relatedSlugs"],
                "properties": {
                    "title": {"type": "string"},
                    "category": {"type": "string", "enum": ["bien-kich", "kiem-duyet", "van-hanh", "mau-no-view"]},
                    "summary": {"type": "string"},
                    "bodyMarkdown": {"type": "string"},
                    "relatedSlugs": {"type": "array", "items": {"type": "string"}},
                },
            },
        }
    },
}

OBSIDIAN_GRAPH_CONFIG: dict = {
    "collapse-filter": False,
    "search": "",
    "showTags": False,
    "showAttachments": False,
    "hideUnresolved": False,
    "showOrphans": True,
    "collapse-color-groups": False,
    "colorGroups": [
        {"query": "path:00-ban-do-chu-de", "color": {"a": 1, "rgb": 15058318}},
        {"query": "path:02-wiki-chuyen-mon", "color": {"a": 1, "rgb": 3462041}},
        {"query": "path:03-kho-mau-no-view", "color": {"a": 1, "rgb": 3718648}},
        {"query": "path:01-hop-thu-nap-tho", "color": {"a": 1, "rgb": 10335677}},
    ],
    "collapse-display": False,
    "showArrow": True,
    "textFadeMultiplier": 0,
    "nodeSizeMultiplier": 1.15,
    "lineSizeMultiplier": 1.0,
}

# Seed Obsidian Vault Notes (written to tri-thuc-mau/ and copied to runtime tri-thuc/)
SEED_WIKI_NOTES: list[dict] = [
    {
        "folder": "00-ban-do-chu-de",
        "slug": "MOC-Bien-Kich-Phim-Ngan",
        "title": "Bản đồ Chủ đề — Biên kịch & Đạo diễn Phim Ngắn 9:16 Triệu View",
        "category": "moc",
        "roles": ["all"],
        "pages": ["all"],
        "body": (
            "## Tổng quan Bản đồ Tri thức Biên kịch & Đạo diễn 9:16\n"
            "Trang mục lục gốc (Map of Content) kết nối toàn bộ kiến trúc kịch bản 5 nhịp, nhịp thoại 10–18 từ và bố cục máy quay dọc 9:16 cho 14 nhân sự AI.\n\n"
            "## Các Thẻ Kỹ thuật Lõi cần nắm\n"
            "- Cấu trúc toán học 5 nhịp & hình học trục Y–Z: [[Kien-Truc-5-Nhip-Micro-Drama-9x16]]\n"
            "- Mở màn 3 giây đầu: [[Ky-Thuat-Hook-Dao-Cu-0-1s]]\n"
            "- Xây dựng mạch truyện không nhảy cóc: [[Cong-Thuc-Nhan-Qua-Vi-Cho-Nen]]\n"
            "- Viết lời thoại cuốn liên hoàn: [[Thoai-Moc-Duoi-Dop-Dau]]\n"
            "- Quay đa máy chống lỗi nhép môi: [[Quy-Tac-Multi-Cam-Mot-Mieng-Noi]]\n"
            "- Lưới tọa độ an toàn đa nền tảng: [[Ban-Do-Safe-Zone-1080x1920-Da-Nen-Tang]]\n"
            "- Khóa đồng nhất nhân vật 4 tầng trên Muse: [[Khoa-Dong-Nhat-4-Tang-Muse-Zero-Drift]]\n\n"
            "## Kho Mẫu Kịch bản & Shotlist 20 Cảnh Đã Kiểm chứng\n"
            "- Bản Shotlist 20 cảnh 75s hoàn chỉnh: [[Mau-20-Canh-Bua-Tiec-Xe-Hop-Dong-9x16]]\n"
            "- Mẫu Hào môn / Gia đình Việt: [[Mau-Mo-Man-Thu-Long-Nang-Dau]]\n"
            "- Mẫu Phim Mỹ US Drama: [[Mau-Mo-Man-Hidden-Billionaire-US]]"
        ),
    },
    {
        "folder": "00-ban-do-chu-de",
        "slug": "MOC-Kiem-Duyet-Va-An-Toan-BKT",
        "title": "Bản đồ Chủ đề — Kiểm duyệt 4 Cổng QA, Safe Zone & An toàn BKT",
        "category": "moc",
        "roles": ["an", "linhcute", "linh", "hanh", "khoi", "vu", "nhi", "tuan", "chi", "thuy", "lan"],
        "pages": ["all"],
        "body": (
            "## Tổng quan 4 Cổng QA Gates & Bảo vệ Trạng thái Xanh Page BKT\n"
            "Mọi bản dựng trước khi xếp lịch đăng lên Facebook Reels bắt buộc đi qua lưới lọc kỹ thuật của An Kiểm duyệt Kỹ thuật và chính sách kiếm tiền của Linh Cute.\n\n"
            "## Danh mục Thẻ Quy chuẩn Kiểm định\n"
            "- Thông số kỹ thuật 4 cổng tổng thể: [[Bon-Cong-Kiem-Duyet-Ky-Thuat-QA]]\n"
            "- Bản đồ tọa độ pixel Safe Zone 1080×1920: [[Ban-Do-Safe-Zone-1080x1920-Da-Nen-Tang]]\n"
            "- Khóa đồng nhất khuôn mặt & quy tắc thread_url Muse: [[Khoa-Dong-Nhat-4-Tang-Muse-Zero-Drift]]\n"
            "- Khóa tần số giọng Hz & Lip-Sync tiếng Việt: [[Khoa-Giong-Hz-Va-LipSync-Tieng-Viet]]\n"
            "- Chuẩn âm thanh loa điện thoại -14 LUFS & nhịp dựng 15–30 CPM: [[Am-Thanh-Loa-Dien-Thoai-14LUFS-Va-Nhip-15-30CPM]]\n"
            "- Chính sách Nội dung Nguyên gốc & Từ khóa Cấm: [[Luat-Xanh-Kiem-Tien-Facebook-Reels]]\n"
            "- Chống lỗi 2 nhân vật mở miệng cùng lúc: [[Quy-Tac-Multi-Cam-Mot-Mieng-Noi]]"
        ),
    },
    {
        "folder": "00-ban-do-chu-de",
        "slug": "MOC-Phan-Phoi-Gio-Vang-Va-72h",
        "title": "Bản đồ Chủ đề — Tâm lý Khán giả, Giờ Vàng & Retention 72h",
        "category": "moc",
        "roles": ["linh", "minh", "van", "thuy", "lan", "thao"],
        "pages": ["all"],
        "body": (
            "## Tổng quan Phân phối & Nhân bản Series Thắng\n"
            "Kết nối chân dung khán giả từng thị trường với công thức đặt lịch giờ vàng và ma trận đo giữ chân (Retention) sau 24h/72h.\n\n"
            "## Các Thẻ Chuyên môn Vận hành & Số liệu\n"
            "- Chân dung khán giả kênh Việt: [[Tam-Ly-Khan-Gia-Hao-Mon-Va-Gia-Dinh-Viet]]\n"
            "- Chân dung khán giả kênh Mỹ (US RPM cao): [[Tam-Ly-Khan-Gia-My-US-Drama]]\n"
            "- Tối ưu dòng đầu & câu hỏi kéo bình luận: [[Cong-Thuc-Caption-Keo-Binh-Luan]]\n"
            "- Công thức chấm điểm Outlier & Retention 72h: [[Ma-Tran-Chot-Vong-Lap-72h]]\n"
            "- Kiểm lưới hiển thị trước khi xuất bản: [[Ban-Do-Safe-Zone-1080x1920-Da-Nen-Tang]]"
        ),
    },
    {
        "folder": "01-hop-thu-nap-tho",
        "slug": "README-Hop-Thu-Nap-Tho",
        "title": "Hướng dẫn Hộp thư Nạp Tri thức Thô (Inbox)",
        "category": "hop-thu",
        "roles": ["all"],
        "pages": ["all"],
        "body": (
            "## Cách nạp tài liệu mới cho đội 14 Nhân sự AI\n"
            "1. Dán trực tiếp bài viết dài, giáo trình biên kịch hoặc ghi chú phân tích kênh đối thủ bằng nút **Nạp & Chưng cất Giáo trình Mới** trên giao diện Web.\n"
            "2. Hoặc thả trực tiếp tệp `.md` vào thư mục `tri-thuc/01-hop-thu-nap-tho/` trên ổ cứng.\n"
            "3. Bản gốc luôn được giữ nguyên tại đây; các ý cốt lõi được tách sang `02-wiki-chuyen-mon/` và gắn liên kết vào [[MOC-Bien-Kich-Phim-Ngan]]."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Ky-Thuat-Hook-Dao-Cu-0-1s",
        "title": "Kỹ thuật Mở màn Đạo cụ Mỏ neo tại 0.0s (Hero Prop Pre-Strike)",
        "category": "bien-kich",
        "roles": ["linh", "minh", "van", "hanh", "khoi", "vu", "nhi"],
        "pages": ["all"],
        "body": (
            "## Nguyên lý Giữ chân 3 Giây đầu (3s Hook Rate >= 65%)\n"
            "Khán giả lướt Reels quyết định dừng ngón tay trong `0.8s` đầu tiên. Cảnh 01 tuyệt đối không mở bằng cảnh toàn thiết lập bối cảnh hay chào hỏi xã giao.\n\n"
            "## Cấu trúc Chuẩn Cảnh 01\n"
            "- **`0.0s` (Pre-Strike):** Đạo cụ Mỏ neo (*ly rượu vang đỏ nghiêng sát mép váy, hộp nhẫn gia bảo, tờ đơn ly hôn, thẻ tín dụng đen*) đặt tại vùng trung tâm ngực–bụng `Y: 850–1200px` (xem [[Ban-Do-Safe-Zone-1080x1920-Da-Nen-Tang]]).\n"
            "- **`0.08s – 0.15s`:** Hành động vật lý dứt khoát tác động lên đạo cụ kèm câu thoại đối kháng trực diện đầu tiên.\n"
            "- Nối thẳng sang Cảnh 02 bằng kỹ thuật [[Thoai-Moc-Duoi-Dop-Dau]] và chuỗi [[Kien-Truc-5-Nhip-Micro-Drama-9x16]]."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Thoai-Moc-Duoi-Dop-Dau",
        "title": "Kỹ thuật Thoại Móc Đuôi Câu Trước — Đốp Đầu Câu Sau (10–18 Từ)",
        "category": "bien-kich",
        "roles": ["hanh", "khoi", "vu"],
        "pages": ["all"],
        "body": (
            "## Triệt tiêu Hội thoại Rời rạc như Đọc Khẩu hiệu\n"
            "Mỗi câu thoại ở cảnh sau bắt buộc bắt lấy **từ khóa cuối cùng hoặc ẩn ý sát thương** của câu trước để phản pháo ngay lập tức.\n\n"
            "## Quy chuẩn Độ dài Câu thoại Tối ưu Khẩu hình AI (3.0–4.8 Giây)\n"
            "- **Phim Việt (`vn-*` — Hạnh Biên kịch Việt):** Gói gọn **`10–18 từ tiếng Việt`** mỗi cảnh, dùng dấu `,` hoặc `.` rõ nhịp nghỉ; tránh lạm dụng `...` làm AI ngắt hụt vế sau.\n"
            "- **Phim Mỹ (`us-*` — Khôi Biên kịch Mỹ):** **`10–16 words`** tiếng Anh đời thường Mỹ (xem thêm [[Tam-Ly-Khan-Gia-My-US-Drama]]).\n"
            "- Phối hợp bắt buộc với [[Quy-Tac-Multi-Cam-Mot-Mieng-Noi]] và [[Khoa-Giong-Hz-Va-LipSync-Tieng-Viet]]."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Cong-Thuc-Nhan-Qua-Vi-Cho-Nen",
        "title": "Quy luật Nhân-Quả Liên hoàn (Vì... Cho nên... Nhưng...)",
        "category": "bien-kich",
        "roles": ["linh", "minh", "van", "hanh", "khoi", "vu"],
        "pages": ["all"],
        "body": (
            "## Cấm nối cảnh bằng từ 'Và rồi'\n"
            "Kịch bản bị tụt giữ chân ở giây thứ 15 (`15s Drop-off`) thường do các cảnh xếp cạnh nhau kiểu *'Cảnh 1 xảy ra VÀ RỒI Cảnh 2 xảy ra'*.\n\n"
            "## Công thức Khóa Mạch Truyện\n"
            "- Giữa bất kỳ 2 cảnh liền kề nào cũng phải điền được từ nối **'CHO NÊN'** (hệ quả tất yếu) hoặc **'NHƯNG BẤT NGỜ'** (lật tình thế).\n"
            "- Đặt trong khung [[Kien-Truc-5-Nhip-Micro-Drama-9x16]] và mở màn từ [[Ky-Thuat-Hook-Dao-Cu-0-1s]]."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Quy-Tac-Multi-Cam-Mot-Mieng-Noi",
        "title": "Ngôn ngữ Máy quay 9:16, Khóa Trục 180° & Luật 1 Miệng Duy Nhất",
        "category": "bien-kich",
        "roles": ["vu", "nhi", "tuan", "an", "linhcute"],
        "pages": ["all"],
        "body": (
            "## Chặn đứng 100% Lỗi Nhảy Miệng (Mouth Swap) của Video AI\n"
            "- **Single MCU / CU (`60mm–85mm`):** Dùng cho `70%` cảnh thoại — chỉ có 1 người trong khung ở góc `3/4`, thấy rõ 2 mắt và duy nhất 1 miệng.\n"
            "- **Deep 3/4 OTS (`60mm`):** Người nghe ở tiền cảnh quay phía sau đầu/bờ vai làm mờ (**che khuất 100% miệng và cằm**); người nói ở trung cảnh lộ mặt `3/4`.\n"
            "- **Cấm tuyệt đối góc ngang `90° Side Profile`** lộ cả 2 miệng.\n\n"
            "## Khóa Trục Sân khấu 180° & Đẩy Cận Đồng trục\n"
            "- Nhân vật A luôn `slightly frame-left, looking off-camera right`; Nhân vật B luôn `slightly frame-right, looking off-camera left`.\n"
            "- Đẩy kịch tính giữa câu bằng `Cam A 60mm` → `Cam B 85mm Axial Punch-In` trên 1 đường tiếng gốc, kiểm định tại [[Bon-Cong-Kiem-Duyet-Ky-Thuat-QA]]."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Kien-Truc-5-Nhip-Micro-Drama-9x16",
        "title": "Kiến trúc 5 Nhịp Micro-Drama (60–90s) & Hình học Trục Y–Z 9:16",
        "category": "bien-kich",
        "roles": ["linh", "minh", "van", "hanh", "khoi", "vu"],
        "pages": ["all"],
        "body": (
            "## Đảo chiều Hình học: Từ Trục Ngang (X) sang Trục Cao & Sâu (Y – Z)\n"
            "Khung dọc `9:16` cắt bỏ `70%` chiều rộng nhưng phóng đại cảm xúc cận mặt. Bắt buộc dựng không gian **3 lớp theo trục Z** (Tiền cảnh mờ → Trung cảnh nét tại đường mắt 1/3 trên → Hậu cảnh giàu đường dọc như cột đá, rèm cao, cầu thang) kèm ánh sáng **High-Key + Rim Light tách tóc**.\n\n"
            "## Công thức 5 Nhịp Toán học cho 1 Tập 60–90 Giây (18–22 Cảnh)\n"
            "1. **Nhịp 1 — Hard Hook (`0–3s` | Cảnh 01–02):** Đập thẳng biến cố `0.0s` ([[Ky-Thuat-Hook-Dao-Cu-0-1s]]).\n"
            "2. **Nhịp 2 — Setup Siêu tốc (`3–15s` | Cảnh 03–05):** Tốc ký thị giác phân cấp địa vị (phục trang + góc máy `Low-angle` vs `High-angle`).\n"
            "3. **Nhịp 3 — Leo thang Áp lực (`15–55s` | Cảnh 06–14):** Phản diện ép 2–3 nấc dồn chân tường theo [[Cong-Thuc-Nhan-Qua-Vi-Cho-Nen]].\n"
            "4. **Nhịp 4 — Cú lật / Đáp trả (`55–70s` | Cảnh 15–18):** Nhân chứng/vật chứng xuất hiện dọc trục Z, đổi hẳn ánh mắt nhân vật chính.\n"
            "5. **Nhịp 5 — Cliffhanger Cưỡng bức (`5–10s` cuối | Cảnh 19–20):** Cắt đen đúng tích tắc trước kết cục để kéo sang Tập kế tiếp (xem mẫu đầy đủ tại [[Mau-20-Canh-Bua-Tiec-Xe-Hop-Dong-9x16]])."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Ban-Do-Safe-Zone-1080x1920-Da-Nen-Tang",
        "title": "Bản đồ Tọa độ Pixel Safe Zone 1080×1920 & Công cụ Kiểm duyệt Keyframe",
        "category": "kiem-duyet",
        "roles": ["vu", "nhi", "chi", "an", "thuy", "lan"],
        "pages": ["all"],
        "body": (
            "## Khung An toàn Sạch Chung Đa Nền Tảng (Universal Safe Zone `1080 × 1920`)\n"
            "- **Trục ngang an toàn:** `X = 120 px → 885 px` (né trọn cột nút Like/Comment chữ L của TikTok, Reels và Shorts).\n"
            "- **Trục dọc an toàn:** `Y = 288 px → 1248 px`.\n\n"
            "## Ba Dải Tọa độ Bắt buộc Khi Sinh Keyframe & Dựng Hậu kỳ\n"
            "- **Vùng Khuôn mặt & Trục mắt:** `Y = 350 px → 850 px` (bám vạch `EYE-LINE 1/3 Y: 640px`, khoảng thở đỉnh đầu `12–18%`).\n"
            "- **Vùng Đạo cụ & Cử chỉ tay:** `Y = 850 px → 1200 px`.\n"
            "- **Đáy Phụ đề Tối đa:** **`Y <= 1200 px`** (tối đa 2 dòng, cách đáy màn hình ít nhất `720 px`).\n"
            "- Công cụ thực thi chính quy: chạy `02-tools/safe-zone-9x16/generate_safe_zones.py --qa` trước Cổng QA Gate 2 của [[Bon-Cong-Kiem-Duyet-Ky-Thuat-QA]]."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Khoa-Dong-Nhat-4-Tang-Muse-Zero-Drift",
        "title": "Khóa Đồng nhất Nhân vật 4 Tầng trên Muse Studio (Zero-Drift Architecture)",
        "category": "kiem-duyet",
        "roles": ["nhi", "tuan", "vu", "an"],
        "pages": ["all"],
        "body": (
            "## Tầng 1 & 2 — Character Bible 3 Góc & Phân lớp `data/refs/`\n"
            "- Tuyệt đối không dùng từ mơ hồ (`beautiful, handsome`); khóa 5 mốc hình học trong **Text Anchor bất biến** và loại bỏ **phụ kiện sát thủ** (áo in chữ/logo, vải kẻ caro mịn gây moiré, khuyên tai chùm dài, huy hiệu đỏ chạm bộ lọc).\n"
            "- Tách 3 lớp tham chiếu trong `data/refs/`: `rpng_loc_*.png` (phòng trống `0°` ngang ngực `4500K`), `rpng_actor_*.png` (miệng khép kín sẵn), `rpng_3q_*_trio.png` (chỉ dùng ở bước ảnh, cấm đưa thẳng vào Video).\n\n"
            "## Quy tắc Vàng `account_id` & `thread_url` trên Muse 5 Luồng\n"
            "- **Gán cứng `1 account_id / 1 nhân vật`** xuyên suốt 20 cảnh để giữ ổn định ngữ cảnh và chất giọng.\n"
            "- **Cảnh đơn / `3/4 OTS`:** Kế thừa `thread_url` từ tác vụ Keyframe sang Video.\n"
            "- **Cảnh tạo từ ảnh ghép `Trio`:** **BẮT BUỘC đặt `thread_url = NULL`** khi gọi `type='video'` và chỉ đính 1 ảnh `0.0s Exact First Frame` để triệt tiêu lỗi tách khung hoặc đẻ người thừa; giới hạn góc quay đầu `<= 35°`. Kết hợp tiếp với [[Khoa-Giong-Hz-Va-LipSync-Tieng-Viet]]."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Khoa-Giong-Hz-Va-LipSync-Tieng-Viet",
        "title": "Khóa Tần số Giọng Hz, Khởi thoại 0.08s & Đặc trị Lip-Sync Tiếng Việt",
        "category": "kiem-duyet",
        "roles": ["tuan", "chi", "an", "hanh"],
        "pages": ["all"],
        "body": (
            "## Kiến trúc A — Tối ưu Native Audio Tiếng Việt trên Muse / Veo 3.1\n"
            "- **Ghim tần số `Hz` cố định cho từng tuyến vai:** Nữ trẻ `210Hz`, Nữ trung niên `182Hz`, Nam trẻ `132Hz`, Nam lớn tuổi `110–115Hz` (`native Northern Vietnamese Hanoi accent`).\n"
            "- **Khởi thoại tức thì & Khóa miệng người nghe:** Luôn ép `IMMEDIATE LIP-SYNC ONSET AT 0.08s`, `STRICT SILENT-LISTENER MOUTH LOCK` và `0% burned-in subtitles`.\n"
            "- **Đồng bộ 3 lớp ở Hậu kỳ:** Chọn *Anchor Voice* → lọc ngữ âm bằng `faster-whisper` → khớp màu giọng bằng **`8-Band Spectral Formant EQ`** (**cấm tuyệt đối dùng `asetrate`** làm méo giọng vịt).\n\n"
            "## Kiến trúc B (Series 10–100 Tập) & Mẹo Cứu Cảnh Giật Môi\n"
            "- Tách lớp khi cần khóa giọng 100%: chốt *Master Voice* (`ElevenLabs / Voice Clone`) → sinh *Silent Acting Pass* → chạy `Sync.so` (Hero CU), `OmniHuman` hoặc `ComfyUI + LatentSync`.\n"
            "- Nếu 1 câu thoại rất hay bị giật môi 6–10 frame ở giữa: giữ nguyên đường tiếng, đè `0.8–1.2s` *ECU Reaction Shot* (xem [[Am-Thanh-Loa-Dien-Thoai-14LUFS-Va-Nhip-15-30CPM]])."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Am-Thanh-Loa-Dien-Thoai-14LUFS-Va-Nhip-15-30CPM",
        "title": "Nhịp Dựng 15–30 CPM (Zero Dead Frames) & Chuẩn Âm thanh Loa Điện thoại -14 LUFS",
        "category": "kiem-duyet",
        "roles": ["chi", "an", "linhcute"],
        "pages": ["all"],
        "body": (
            "## Nhịp Dựng Dọc Zero Dead Frames (`15–30+ cắt/phút`)\n"
            "- Cắt bỏ hoàn toàn 1–2s đứng hình đầu clip AI bằng mốc `faster-whisper`: mở cảnh tại **`t_start = max(0, w_first.start - 0.10s)`**, đóng cảnh tại **`t_end = w_last.end + 0.14s`** kèm đệm im lặng sạch, nối bằng *Clean Hard Cut*.\n"
            "- Giữ độ phân giải Native `1080×1920` (`Laplacian Sharpness >= 180.0`), cấm phóng kỹ thuật số quá `115%`.\n\n"
            "## Kỹ thuật Mix Âm thanh Cho Loa Ngoài Điện thoại\n"
            "- **Độ lớn chuẩn hóa:** **`-14 LUFS`** (`True Peak -1.0 dBTP`, `Peak RMS >= 900`, nén chặt `LRA 4–9 LU`).\n"
            "- **EQ rõ chữ xuyên tiếng ồn:** Lọc bỏ trầm `< 80 Hz`, cắt ồm `200–400 Hz`, đẩy vùng rõ chữ **`2–4 kHz (+2.5 dB)`**, kiềm chói De-esser `5–8 kHz`.\n"
            "- **Nhạc nền & SFX:** Gắn Foley dứt khoát cho từng va chạm vật lý; ép BGM xuống `-20..-24 LUFS` (Sidechain Ducking giảm `6–10 dB` khi có thoại). Kiểm định cuối tại [[Bon-Cong-Kiem-Duyet-Ky-Thuat-QA]]."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Bon-Cong-Kiem-Duyet-Ky-Thuat-QA",
        "title": "4 Cổng Kiểm duyệt Chất lượng (QA Gates 1–4) & Định tuyến Trả sửa Đúng Người",
        "category": "kiem-duyet",
        "roles": ["an", "linhcute", "vu", "nhi", "tuan", "chi"],
        "pages": ["all"],
        "body": (
            "## 4 Cổng Gác Chất lượng Không Đổ Lỗi Chéo (RACI)\n"
            "1. **QA Gate 1 — Kịch bản & Shotlist (`Vũ Đạo diễn`):** Đạt Hard Hook `0–3s`, đủ 5 nhịp, `10–18 từ/cảnh`, khóa trục `180°`, `0%` cảnh 2 miệng ngang.\n"
            "2. **QA Gate 2 — Keyframe 9:16 & Safe Zone (`Nhi Mỹ thuật` → `An`):** Khớp 100% Character Bible, lọt [[Ban-Do-Safe-Zone-1080x1920-Da-Nen-Tang]], `0%` chữ rác.\n"
            "3. **QA Gate 3 — Video I2V & Giọng nói (`Tuân Quay AI` → `An`):** `0%` nhảy miệng, khớp `faster-whisper` + `Voiceprint >= 0.975` theo [[Khoa-Giong-Hz-Va-LipSync-Tieng-Viet]].\n"
            "4. **QA Gate 4 — Master & Luật Xanh BKT (`Chi Hậu kỳ` → `An` & `Linh Cute`):** `1080×1920`, `Laplacian >= 180.0`, `-14 LUFS`, `Peak RMS >= 900` ([[Am-Thanh-Loa-Dien-Thoai-14LUFS-Va-Nhip-15-30CPM]]), vượt bài test tắt tiếng 5s đầu và [[Luat-Xanh-Kiem-Tien-Facebook-Reels]].\n\n"
            "## Nhãn Định tuyến Trả sửa Đúng Khâu (`Smart Substep Rework`)\n"
            "- `[Lỗi Biên kịch]` → `substep 0` (`Hạnh`/`Khôi`) · `[Lỗi Phân cảnh]` → `substep 1` (`Vũ`) · `[Lỗi Mỹ thuật]` → `substep 2` (`Nhi`) · `[Lỗi Quay AI]` → `substep 3` (`Tuân`) · `[Lỗi Hậu kỳ]` → `substep 4` (`Chi`)."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Luat-Xanh-Kiem-Tien-Facebook-Reels",
        "title": "Luật Xanh Bật Kiếm Tiền Facebook Reels (Content Monetization)",
        "category": "kiem-duyet",
        "roles": ["all"],
        "pages": ["all"],
        "body": (
            "## 4 Nguyên tắc Bảo vệ Page BKT Tuyệt đối\n"
            "- **100% Nội dung Nguyên gốc (`Original Content`):** Chỉ học cấu trúc tâm lý từ kênh xu hướng, tuyệt đối làm mới hoàn toàn nhân vật, lời thoại, bối cảnh và âm thanh.\n"
            "- **Không đăng trùng chéo (`Zero Cross-Post Duplicate`):** Một video thành phẩm chỉ xuất bản trên duy nhất 1 Page BKT.\n"
            "- **Từ khóa & Hình ảnh Cấm:** Không máu me bạo lực cực đoan, không ngôn từ thù ghét vùng miền/sắc tộc, không tuyên bố y tế sai lệch, không watermark nền tảng khác.\n"
            "- Liên kết quy trình: [[MOC-Kiem-Duyet-Va-An-Toan-BKT]] và [[Cong-Thuc-Caption-Keo-Binh-Luan]]."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Tam-Ly-Khan-Gia-Hao-Mon-Va-Gia-Dinh-Viet",
        "title": "Chân dung & Tâm lý Khán giả Phim Hào Môn và Gia Đình Việt",
        "category": "van-hanh",
        "roles": ["linh", "minh", "hanh", "vu", "thuy", "thao"],
        "pages": ["vn-rap-phim-hao-mon", "vn-phim-gia-dinh"],
        "body": (
            "## Phân khúc 2 Chuỗi Kênh Việt Nam\n"
            "- **`VN Rạp Phim Hào Môn`:** Tệp nữ `25–48` tuổi, thích bối cảnh biệt thự/tập đoàn sáng sang trọng (High-Key), xung đột khinh thường người nghèo/thân phận ẩn danh và màn phản đòn bằng chứng cứ pháp lý sắc gọn.\n"
            "- **`VN Phim Gia Đình`:** Khán giả gia đình `30–55` tuổi, giữ chân rất cao ở chủ đề hiếu nghĩa cha mẹ, bữa cơm đoàn viên, đạo lý gia phong.\n"
            "- **Khung giờ vàng VN (`GMT+7`):** `11:30`, `19:30`, `21:00` (giãn cách `>= 3 tiếng`), kết hợp [[Cong-Thuc-Caption-Keo-Binh-Luan]]."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Tam-Ly-Khan-Gia-My-US-Drama",
        "title": "Chân dung Khán giả Bắc Mỹ & Chuẩn Ngôn ngữ US Family Drama",
        "category": "van-hanh",
        "roles": ["van", "khoi", "vu", "lan", "linh", "thao"],
        "pages": ["us-family-drama-shorts"],
        "body": (
            "## Đặc thù Thị trường Bắc Mỹ (RPM Cao)\n"
            "- **Khán giả mục tiêu:** Người xem Mỹ `28–55` tuổi, phản ứng mạnh với chủ đề *self-made dignity, prenup betrayal, workplace fairness, ungrateful relatives vs. quiet generosity*.\n"
            "- **Ngôn ngữ Thoại & Phụ đề:** Dùng thành ngữ đời thường Mỹ ngắn gọn (`10–16 words/cảnh`), tránh câu chữ dịch cứng kiểu Á Đông (xem [[Thoai-Moc-Duoi-Dop-Dau]]).\n"
            "- **Khung giờ vàng Mỹ quy đổi sang `GMT+7`:** `07:30` (`19:30 EST`), `09:30` (`21:30 EST` / `18:30 PST`), và `23:00` (`11:00 EST`)."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Cong-Thuc-Caption-Keo-Binh-Luan",
        "title": "Công thức Viết Caption 2 Dòng & Bình luận Mồi Kéo Tương tác",
        "category": "van-hanh",
        "roles": ["thuy", "lan", "hanh", "khoi", "chi"],
        "pages": ["all"],
        "body": (
            "## Cấu trúc Caption Tăng Tương tác 2 Giờ đầu\n"
            "1. **Dòng 1 (Hook Tò mò):** Tóm gọn tình thế ngang trái trong `<= 16 chữ`, không tiết lộ trước cái kết.\n"
            "2. **Dòng 2 (Câu hỏi Đạo đức Mở):** Đặt người xem vào vị trí nhân vật chính (*'Nếu là bạn trong bữa cơm đó, bạn nhịn cho êm cửa nhà hay nói thẳng?'* / *'Would you forgive them or walk away?'*).\n"
            "3. **Bình luận Ghim (Pinned Comment) & Hashtag:** Ghim bình luận đầu tiên dẫn link Tập tiếp theo; gắn `3–5` thẻ chuẩn ngách tuân thủ [[Luat-Xanh-Kiem-Tien-Facebook-Reels]]."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Ma-Tran-Chot-Vong-Lap-72h",
        "title": "Ma trận Đo kiểm Retention 24h / 72h & Quyết định Nhân bản Series",
        "category": "van-hanh",
        "roles": ["thao", "linh", "minh", "van"],
        "pages": ["all"],
        "body": (
            "## 3 Chỉ số Retention Sống còn & Quy tắc Trung thực Số liệu\n"
            "- Chưa đủ `24h` hoặc `72h` kể từ giờ đăng thực tế (`actual`): bắt buộc giữ `null`, tuyệt đối không điền `0`.\n"
            "- Soi đồng thời **`3s Hook Rate >= 65%`** (phản hồi về Biên kịch), **`15s Drop-off`** (phản hồi về Đạo diễn/Hậu kỳ) và **`Completion Rate`**.\n"
            "- **`v72 >= 2.0 × Baseline` (hoặc `>= 10.000` view trên Page mới):** Chốt **Outlier Thắng `[Chắc]`** → **`Làm tiếp`** mở Series 5–10 tập giữ nguyên DNA nhân vật.\n"
            "- **`0.5 × Baseline <= v72 < 2.0 × Baseline`:** Đạt mặt bằng **`[Khả năng cao]`** → **`Đổi góc`** bằng cách thay [[Ky-Thuat-Hook-Dao-Cu-0-1s]] mới.\n"
            "- **`v72 < 0.5 × Baseline`:** Dưới chuẩn **`[Chắc]`** → **`Dừng`** nhánh Key này."
        ),
    },
    {
        "folder": "03-kho-mau-no-view",
        "slug": "Mau-20-Canh-Bua-Tiec-Xe-Hop-Dong-9x16",
        "title": "Mẫu Shotlist 20 Cảnh Hoàn chỉnh (75s) — Bữa Tiệc Sinh Nhật Bị Xé Hợp Đồng",
        "category": "mau-no-view",
        "roles": ["linh", "minh", "hanh", "vu", "nhi", "tuan", "chi"],
        "pages": ["vn-rap-phim-hao-mon", "vn-phim-gia-dinh"],
        "body": (
            "## Khóa DNA & Trục Sân khấu 180° Mẫu (1 Phòng Tiệc Gia Tộc `4500K`)\n"
            "- **`[MINH ANH - NV1]`** đứng **TRÁI trục** (`slightly frame-left, looking off-camera right`); **`[BÀ LAN]` & `[HOÀNG NAM]`** đứng **PHẢI trục** (`slightly frame-right, looking off-camera left`); **`[TRỢ LÝ QUÂN]`** bước vào dọc **trục Z trung tâm** (xem [[Quy-Tac-Multi-Cam-Mot-Mieng-Noi]] và [[Khoa-Dong-Nhat-4-Tang-Muse-Zero-Drift]]).\n\n"
            "## Phân rã 5 Nhịp Thực chiến (20 Cảnh / ~3.7s mỗi cảnh)\n"
            "- **Cảnh 01–02 (Hard Hook `0–7s`):** Insert `50mm` tay đeo vòng ngọc hất tung ly vang đỏ lên váy be (`0.0s Pre-Strike`) → Single MCU `60mm` Bà Lan mỉa mai `15 từ` ([[Ky-Thuat-Hook-Dao-Cu-0-1s]]).\n"
            "- **Cảnh 03–05 (Setup `7–18s`):** Deep `3/4 OTS` che kín miệng Bà Lan, Minh Anh nâng hộp quà → Hoàng Nam tung đơn ly hôn → CU `85mm` Minh Anh sững sờ.\n"
            "- **Cảnh 06–14 (Leo thang `18–52s`):** Ép ký tay trắng, giật hộp quà ném xuống sàn; lời thoại nối đanh bằng [[Thoai-Moc-Duoi-Dop-Dau]].\n"
            "- **Cảnh 15–20 (Cú lật & Cliffhanger `52–75s`):** Cửa đôi bật mở dọc trục Z, Trợ lý Quân cúi đầu gọi *'Chủ tịch Minh Anh'*, xác nhận hợp đồng 500 tỷ vừa bị hủy — cắt đen ngay đỉnh sững sờ theo [[Kien-Truc-5-Nhip-Micro-Drama-9x16]]."
        ),
    },
    {
        "folder": "03-kho-mau-no-view",
        "slug": "Mau-Mo-Man-Thu-Long-Nang-Dau",
        "title": "Mẫu Kịch bản Nổ View — Mẹ Chồng Thử Lòng Nàng Dâu Bằng Kỷ Vật",
        "category": "mau-no-view",
        "roles": ["linh", "minh", "hanh", "vu", "nhi"],
        "pages": ["vn-rap-phim-hao-mon", "vn-phim-gia-dinh"],
        "body": (
            "## Phân tích Cấu trúc Thắng (Case Study Việt Nam)\n"
            "- **Đạo cụ `0.0s`:** Chiếc hộp nhung đựng vòng ngọc gia truyền đặt sát mép bàn trà phòng khách High-Key (áp dụng [[Ky-Thuat-Hook-Dao-Cu-0-1s]]).\n"
            "- **Câu mở màn `0.08s` (Mẹ chồng — `17 từ`):** *'Chiếc vòng ngọc giả này hợp với xuất thân nhà cô hơn chiếc thật của gia tộc.'*\n"
            "- **Câu phản đòn Cảnh 02 (Nàng dâu — áp dụng [[Thoai-Moc-Duoi-Dop-Dau]]):** *'Nhà con nghèo thật, nhưng con nhận ra ngay vết nứt trên chiếc vòng mẹ đang đeo.'*\n"
            "- **Góc máy:** Quay đúng chuẩn [[Quy-Tac-Multi-Cam-Mot-Mieng-Noi]] và tâm lý [[Tam-Ly-Khan-Gia-Hao-Mon-Va-Gia-Dinh-Viet]]."
        ),
    },
    {
        "folder": "03-kho-mau-no-view",
        "slug": "Mau-Mo-Man-Hidden-Billionaire-US",
        "title": "Mẫu Kịch bản Nổ View — The Torn Jacket at the Country Club (US)",
        "category": "mau-no-view",
        "roles": ["van", "khoi", "vu", "lan"],
        "pages": ["us-family-drama-shorts"],
        "body": (
            "## Phân tích Cấu trúc Thắng (Case Study Bắc Mỹ)\n"
            "- **Hero Prop `0.0s`:** Tấm thiệp mời mạ vàng bị đặt đè dưới hóa đơn giặt ủi trên quầy lễ tân câu lạc bộ (áp dụng [[Ky-Thuat-Hook-Dao-Cu-0-1s]]).\n"
            "- **Opening Line `0.08s` (`15 words`):** *'Sir, the service entrance is out back, and this gala costs more than your truck.'*\n"
            "- **Echo Reply Scene 02 (`15 words` — áp dụng [[Thoai-Moc-Duoi-Dop-Dau]]):** *'Funny thing about my truck—it hauled the steel that built your founder hall.'*\n"
            "- **Phân phối:** Canh khung giờ vàng bờ Đông Mỹ theo [[Tam-Ly-Khan-Gia-My-US-Drama]]."
        ),
    },
]

def _vn_date() -> str:
    return datetime.now(VN_TZ).strftime("%Y-%m-%d")


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _slugify_wiki_name(raw: str) -> str:
    cleaned = (raw or "").strip()
    cleaned = re.sub(r"\.md$", "", cleaned, flags=re.IGNORECASE)
    if re.fullmatch(r"[A-Za-z0-9_-]{2,80}", cleaned):
        return cleaned
    s = normalize_vi_slug(cleaned)
    if not s:
        return "The-Tri-Thuc-Moi"
    return "-".join(part.capitalize() if part != "moc" else "MOC" for part in s.split("-") if part)


def _format_frontmatter_and_body(
    title: str,
    category: str,
    roles: list[str],
    pages: list[str],
    body: str,
    updated: str | None = None,
) -> str:
    upd = updated or _vn_date()
    r_str = ", ".join(roles or ["all"])
    p_str = ", ".join(pages or ["all"])
    return (
        f"---\n"
        f"title: {title}\n"
        f"category: {category}\n"
        f"roles: [{r_str}]\n"
        f"pages: [{p_str}]\n"
        f"updated: {upd}\n"
        f"---\n\n"
        f"# {title}\n\n"
        f"{body.strip()}\n"
    )


def _parse_wiki_markdown(raw_md: str, fallback_slug: str) -> dict:
    meta: dict[str, object] = {
        "title": fallback_slug,
        "category": "wiki",
        "roles": ["all"],
        "pages": ["all"],
        "updated": _vn_date(),
    }
    body = raw_md or ""
    if body.startswith("---\n") or body.startswith("---\r\n"):
        end_idx = re.search(r"\r?\n---\r?\n", body[3:])
        if end_idx:
            fm_block = body[4 : 3 + end_idx.start()]
            body = body[3 + end_idx.end() :]
            for line in fm_block.splitlines():
                if ":" not in line:
                    continue
                k, v = line.split(":", 1)
                k = k.strip().lower()
                v = v.strip().strip('"').strip("'")
                if k in ("roles", "pages"):
                    inner = v.strip("[]")
                    items = [x.strip().strip('"').strip("'").lower() for x in inner.split(",") if x.strip()]
                    meta[k] = items or ["all"]
                elif k in ("title", "category", "updated"):
                    meta[k] = v

    for ln in body.splitlines():
        if ln.startswith("# "):
            if meta["title"] == fallback_slug:
                meta["title"] = ln[2:].strip()
            break

    links_found: list[str] = []
    for m in re.finditer(r"\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]", raw_md or ""):
        target = m.group(1).strip()
        if target and target not in links_found:
            links_found.append(target)

    return {
        "title": str(meta["title"]),
        "category": str(meta["category"]).lower(),
        "roles": list(meta["roles"]),  # type: ignore[arg-type]
        "pages": list(meta["pages"]),  # type: ignore[arg-type]
        "updated": str(meta["updated"]),
        "body": body.strip(),
        "outboundRaw": links_found,
    }


def _split_markdown_chunks(title: str, body: str) -> list[tuple[str, str]]:
    """Splits a Markdown Wiki body by ## headings into semantic chunks for FTS5 indexing."""
    chunks: list[tuple[str, str]] = []
    cur_heading = title
    cur_lines: list[str] = []
    for ln in (body or "").splitlines():
        if ln.startswith("# ") and not cur_lines:
            continue
        if ln.startswith("## "):
            txt = "\n".join(cur_lines).strip()
            if txt:
                chunks.append((cur_heading, txt))
            cur_heading = ln[3:].strip()
            cur_lines = []
        else:
            cur_lines.append(ln)
    tail = "\n".join(cur_lines).strip()
    if tail:
        chunks.append((cur_heading, tail))
    return chunks or [(title, (body or "").strip()[:800])]


class WikiVaultManager:
    """Manages the Obsidian-compatible `tri-thuc/` Second Brain Vault, [[Wikilinks]] graph, and FTS5 1-hop recall."""

    def __init__(self, vault_root: str, db_path: str, template_root: str | None = None) -> None:
        self.vault_root = vault_root
        self.db_path = db_path
        self.template_root = template_root
        self._lock = threading.RLock()
        self._init_vault_and_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=15.0)
        conn.row_factory = sqlite3.Row
        return conn

    @staticmethod
    def ensure_seed_templates_on_disk(template_root: str) -> None:
        """Writes the canonical Obsidian seed vault into `tri-thuc-mau/` if missing."""
        os.makedirs(template_root, exist_ok=True)
        obs_dir = os.path.join(template_root, ".obsidian")
        os.makedirs(obs_dir, exist_ok=True)
        graph_fp = os.path.join(obs_dir, "graph.json")
        if not os.path.isfile(graph_fp):
            with open(graph_fp, "w", encoding="utf-8") as f:
                json.dump(OBSIDIAN_GRAPH_CONFIG, f, ensure_ascii=False, indent=2)
        for folder in WIKI_FOLDERS.values():
            os.makedirs(os.path.join(template_root, folder), exist_ok=True)
        for item in SEED_WIKI_NOTES:
            fp = os.path.join(template_root, item["folder"], f"{item['slug']}.md")
            if not os.path.isfile(fp):
                md = _format_frontmatter_and_body(
                    title=item["title"],
                    category=item["category"],
                    roles=item["roles"],
                    pages=item["pages"],
                    body=item["body"],
                )
                with open(fp, "w", encoding="utf-8") as f:
                    f.write(md)

    def _init_vault_and_schema(self) -> None:
        os.makedirs(self.vault_root, exist_ok=True)
        for folder in WIKI_FOLDERS.values():
            os.makedirs(os.path.join(self.vault_root, folder), exist_ok=True)

        if self.template_root and os.path.isdir(self.template_root):
            for dirpath, _, filenames in os.walk(self.template_root):
                rel_dir = os.path.relpath(dirpath, self.template_root)
                dst_dir = self.vault_root if rel_dir == "." else os.path.join(self.vault_root, rel_dir)
                os.makedirs(dst_dir, exist_ok=True)
                for fn in filenames:
                    src_fp = os.path.join(dirpath, fn)
                    dst_fp = os.path.join(dst_dir, fn)
                    if not os.path.isfile(dst_fp):
                        shutil.copy2(src_fp, dst_fp)
        else:
            # Direct single-source-of-truth seeding into vault_root (no redundant tri-thuc-mau/ needed)
            self.ensure_seed_templates_on_disk(self.vault_root)

        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS wiki_notes (
                    slug TEXT PRIMARY KEY,
                    slug_norm TEXT NOT NULL,
                    folder TEXT NOT NULL,
                    rel_path TEXT NOT NULL,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    roles_json TEXT NOT NULL,
                    pages_json TEXT NOT NULL,
                    outbound_json TEXT NOT NULL,
                    raw_markdown TEXT NOT NULL,
                    body_text TEXT NOT NULL,
                    mtime REAL NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE VIRTUAL TABLE IF NOT EXISTS wiki_chunks_fts USING fts5(
                    slug UNINDEXED,
                    title,
                    section_heading,
                    chunk_text,
                    tokenize='unicode61'
                );
                """
            )
            conn.commit()
        self.sync_from_disk()

    def can_write_wiki(self, actor: str) -> bool:
        ak = normalize_actor_key(actor)
        return ak in ("owner", "linh", "linhcute", "an") or ak in STAFF_KEYS

    def sync_from_disk(self) -> int:
        with self._lock, self._connect() as conn:
            existing = {
                row["slug"]: float(row["mtime"])
                for row in conn.execute("SELECT slug, mtime FROM wiki_notes").fetchall()
            }
            seen_slugs: set[str] = set()
            changed = 0
            for dirpath, dirnames, filenames in os.walk(self.vault_root):
                dirnames[:] = [d for d in sorted(dirnames) if not d.startswith(".")]
                for fn in sorted(filenames):
                    if not fn.lower().endswith(".md"):
                        continue
                    fp = os.path.join(dirpath, fn)
                    slug = fn[:-3]
                    if is_excluded_news_page(slug):
                        continue
                    seen_slugs.add(slug)
                    mtime = os.path.getmtime(fp)
                    if slug in existing and abs(existing[slug] - mtime) < 1e-4:
                        continue
                    with open(fp, "r", encoding="utf-8") as f:
                        raw_md = f.read()
                    if is_excluded_news_page(raw_md):
                        continue
                    parsed = _parse_wiki_markdown(raw_md, slug)
                    rel_folder = os.path.relpath(dirpath, self.vault_root).replace("\\", "/")
                    if rel_folder == ".":
                        rel_folder = "02-wiki-chuyen-mon"
                    rel_path = f"tri-thuc/{rel_folder}/{fn}".replace("//", "/")
                    conn.execute(
                        """
                        INSERT INTO wiki_notes (
                            slug, slug_norm, folder, rel_path, title, category,
                            roles_json, pages_json, outbound_json, raw_markdown, body_text, mtime, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(slug) DO UPDATE SET
                            slug_norm=excluded.slug_norm,
                            folder=excluded.folder,
                            rel_path=excluded.rel_path,
                            title=excluded.title,
                            category=excluded.category,
                            roles_json=excluded.roles_json,
                            pages_json=excluded.pages_json,
                            outbound_json=excluded.outbound_json,
                            raw_markdown=excluded.raw_markdown,
                            body_text=excluded.body_text,
                            mtime=excluded.mtime,
                            updated_at=excluded.updated_at
                        """,
                        (
                            slug,
                            normalize_vi_slug(slug),
                            rel_folder,
                            rel_path,
                            parsed["title"],
                            parsed["category"],
                            json.dumps(parsed["roles"], ensure_ascii=False),
                            json.dumps(parsed["pages"], ensure_ascii=False),
                            json.dumps(parsed["outboundRaw"], ensure_ascii=False),
                            raw_md,
                            parsed["body"],
                            mtime,
                            parsed["updated"],
                        ),
                    )
                    conn.execute("DELETE FROM wiki_chunks_fts WHERE slug = ?", (slug,))
                    for sec_head, chunk_txt in _split_markdown_chunks(parsed["title"], parsed["body"]):
                        conn.execute(
                            "INSERT INTO wiki_chunks_fts (slug, title, section_heading, chunk_text) VALUES (?, ?, ?, ?)",
                            (slug, parsed["title"], sec_head, chunk_txt),
                        )
                    changed += 1

            for stale in set(existing.keys()) - seen_slugs:
                conn.execute("DELETE FROM wiki_notes WHERE slug = ?", (stale,))
                conn.execute("DELETE FROM wiki_chunks_fts WHERE slug = ?", (stale,))
                changed += 1
            if changed:
                conn.commit()
        return changed

    def _load_all_notes_and_graph(self) -> tuple[dict[str, dict], dict[str, list[str]], dict[str, list[str]]]:
        self.sync_from_disk()
        with self._lock, self._connect() as conn:
            rows = [dict(r) for r in conn.execute("SELECT * FROM wiki_notes ORDER BY folder, slug").fetchall()]
        by_slug: dict[str, dict] = {}
        norm_to_slug: dict[str, str] = {}
        for r in rows:
            r["roles"] = json.loads(r["roles_json"])
            r["pages"] = json.loads(r["pages_json"])
            r["outboundRaw"] = json.loads(r["outbound_json"])
            by_slug[r["slug"]] = r
            norm_to_slug[r["slug_norm"]] = r["slug"]
            norm_to_slug[r["slug"].lower()] = r["slug"]

        outbound: dict[str, list[str]] = {s: [] for s in by_slug}
        backlinks: dict[str, list[str]] = {s: [] for s in by_slug}
        for s, item in by_slug.items():
            for raw_target in item["outboundRaw"]:
                resolved = (
                    raw_target
                    if raw_target in by_slug
                    else norm_to_slug.get(raw_target.lower()) or norm_to_slug.get(normalize_vi_slug(raw_target))
                )
                if resolved and resolved != s and resolved not in outbound[s]:
                    outbound[s].append(resolved)
                    if s not in backlinks[resolved]:
                        backlinks[resolved].append(s)
        return by_slug, outbound, backlinks

    def get_overview(self) -> dict:
        by_slug, outbound, backlinks = self._load_all_notes_and_graph()
        folders: dict[str, list[dict]] = {
            "00-ban-do-chu-de": [],
            "02-wiki-chuyen-mon": [],
            "03-kho-mau-no-view": [],
            "01-hop-thu-nap-tho": [],
        }
        nodes: list[dict] = []
        edges: list[dict] = []
        seen_edges: set[tuple[str, str]] = set()

        mocs = [s for s, n in by_slug.items() if n["folder"] == "00-ban-do-chu-de"]
        others = [s for s in by_slug if s not in mocs]

        coords: dict[str, tuple[float, float]] = {}
        for idx, s in enumerate(mocs):
            angle = (2 * math.pi * idx / max(1, len(mocs))) - math.pi / 2
            coords[s] = (round(50 + 18 * math.cos(angle), 1), round(50 + 18 * math.sin(angle), 1))
        for idx, s in enumerate(others):
            ring = 38 if idx % 2 == 0 else 44
            angle = (2 * math.pi * idx / max(1, len(others))) - math.pi / 3
            coords[s] = (round(50 + ring * math.cos(angle), 1), round(50 + ring * math.sin(angle), 1))

        orphan_count = 0
        for s, n in by_slug.items():
            out_l = outbound.get(s, [])
            in_l = backlinks.get(s, [])
            is_orphan = n["folder"] != "00-ban-do-chu-de" and len(out_l) == 0 and len(in_l) == 0
            if is_orphan:
                orphan_count += 1
            summary_Item = {
                "slug": s,
                "title": n["title"],
                "folder": n["folder"],
                "relPath": n["rel_path"],
                "category": n["category"],
                "roles": n["roles"],
                "pages": n["pages"],
                "outboundCount": len(out_l),
                "backlinkCount": len(in_l),
                "orphan": is_orphan,
                "updatedAt": n["updated_at"],
            }
            folders.setdefault(n["folder"], []).append(summary_Item)
            cx, cy = coords.get(s, (50.0, 50.0))
            nodes.append(
                {
                    "slug": s,
                    "title": n["title"],
                    "category": n["category"],
                    "folder": n["folder"],
                    "roles": n["roles"],
                    "degree": len(out_l) + len(in_l),
                    "x": cx,
                    "y": cy,
                }
            )
            for tgt in out_l:
                key = (s, tgt)
                if key not in seen_edges:
                    seen_edges.add(key)
                    edges.append({"from": s, "to": tgt})

        return {
            "ok": True,
            "vaultPath": "tri-thuc/",
            "obsidianCompatible": True,
            "totalNotes": len(by_slug),
            "totalLinks": len(edges),
            "orphanCount": orphan_count,
            "folders": folders,
            "graph": {"nodes": nodes, "edges": edges},
        }

    def get_note(self, slug_or_name: str) -> dict:
        by_slug, outbound, backlinks = self._load_all_notes_and_graph()
        target = (slug_or_name or "").strip()
        if target not in by_slug:
            norm = normalize_vi_slug(target)
            for s, item in by_slug.items():
                if s.lower() == target.lower() or item["slug_norm"] == norm:
                    target = s
                    break
        if target not in by_slug:
            raise FileNotFoundError(f"Không tìm thấy thẻ Wiki '{slug_or_name}' trong tủ sách.")
        n = by_slug[target]
        out_items = [{"slug": s, "title": by_slug[s]["title"], "category": by_slug[s]["category"]} for s in outbound[target]]
        in_items = [{"slug": s, "title": by_slug[s]["title"], "category": by_slug[s]["category"]} for s in backlinks[target]]
        return {
            "ok": True,
            "slug": n["slug"],
            "title": n["title"],
            "folder": n["folder"],
            "relPath": n["rel_path"],
            "category": n["category"],
            "roles": n["roles"],
            "pages": n["pages"],
            "updatedAt": n["updated_at"],
            "body": n["body_text"],
            "rawMarkdown": n["raw_markdown"],
            "outboundLinks": out_items,
            "backlinks": in_items,
        }

    def write_note(
        self,
        actor: str,
        title_or_slug: str,
        body_or_raw: str,
        category: str = "bien-kich",
        roles: list[str] | None = None,
        pages: list[str] | None = None,
        folder: str = "",
        raw_mode: bool = False,
    ) -> dict:
        ak = normalize_actor_key(actor)
        if not self.can_write_wiki(ak):
            raise PermissionError(f"Vai '{actor}' không có quyền ghi vào Thư viện Wiki.")
        if is_excluded_news_page(title_or_slug) or is_excluded_news_page(body_or_raw):
            raise ValueError("Kênh tin tức 'tin-nay-nghia-la-gi' bị loại trừ cứng khỏi Thư viện Wiki Phim AI.")
        for pg in pages or []:
            if is_excluded_news_page(pg):
                raise ValueError(f"Page '{pg}' nằm ngoài phạm vi chuỗi Page Phim AI.")

        slug = _slugify_wiki_name(title_or_slug)
        by_slug, _, _ = self._load_all_notes_and_graph()
        if slug in by_slug and not folder:
            target_folder = by_slug[slug]["folder"]
        else:
            target_folder = folder or WIKI_FOLDERS.get(category, "02-wiki-chuyen-mon")
        if target_folder not in WIKI_FOLDERS.values():
            target_folder = "02-wiki-chuyen-mon"

        if ak not in ("owner", "linh", "linhcute", "an") and target_folder == "00-ban-do-chu-de":
            raise PermissionError("Chỉ Chủ dự án, CEO Linh hoặc Linh Cute mới được sửa Bản đồ gốc MOC.")

        fp = os.path.join(self.vault_root, target_folder, f"{slug}.md")
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        if raw_mode:
            final_md = body_or_raw.strip() + "\n"
        else:
            clean_roles = [r.strip().lower() for r in (roles or ["all"]) if r.strip()] or ["all"]
            clean_pages = [p.strip().lower() for p in (pages or ["all"]) if p.strip()] or ["all"]
            title_txt = title_or_slug.strip() if " " in title_or_slug.strip() else slug.replace("-", " ")
            final_md = _format_frontmatter_and_body(
                title=title_txt,
                category=category,
                roles=clean_roles,
                pages=clean_pages,
                body=body_or_raw,
            )

        with self._lock, open(fp, "w", encoding="utf-8") as f:
            f.write(final_md)
        self.sync_from_disk()
        return self.get_note(slug)

    def _link_into_moc(self, note_slug: str, note_title: str, category: str) -> None:
        moc_slug = (
            "MOC-Kiem-Duyet-Va-An-Toan-BKT"
            if category == "kiem-duyet"
            else "MOC-Phan-Phoi-Gio-Vang-Va-72h"
            if category == "van-hanh"
            else "MOC-Bien-Kich-Phim-Ngan"
        )
        moc_fp = os.path.join(self.vault_root, "00-ban-do-chu-de", f"{moc_slug}.md")
        if not os.path.isfile(moc_fp):
            return
        with self._lock:
            with open(moc_fp, "r", encoding="utf-8") as f:
                cur = f.read()
            if f"[[{note_slug}]]" in cur:
                return
            bullet = f"\n- {note_title}: [[{note_slug}]]\n"
            with open(moc_fp, "w", encoding="utf-8") as f:
                f.write(cur.rstrip() + bullet)

    async def distill_raw_document(
        self,
        actor: str,
        source_title: str,
        raw_text: str,
        roles: list[str] | None,
        pages: list[str] | None,
        agy_router,
        ai_config: dict | None = None,
    ) -> dict:
        """Saves immutable raw source to `01-hop-thu-nap-tho/` and distills connected atomic Wiki notes via agy.exe."""
        ak = normalize_actor_key(actor)
        if ak not in ("owner", "linh", "linhcute", "an"):
            raise PermissionError("Chỉ Chủ dự án, CEO Linh hoặc Linh Cute mới có quyền nạp & chưng cất giáo trình mới.")
        clean_raw = (raw_text or "").strip()
        if len(clean_raw) < 20:
            raise ValueError("Nội dung tài liệu cần nạp tối thiểu 20 ký tự.")
        if is_excluded_news_page(source_title) or is_excluded_news_page(clean_raw):
            raise ValueError("Kênh tin tức 'tin-nay-nghia-la-gi' bị loại trừ cứng khỏi Thư viện Wiki.")

        inbox_slug = _slugify_wiki_name(f"Nguon-{_vn_date()}-{source_title[:45]}")
        self.write_note(
            actor=ak,
            title_or_slug=f"Nguồn nạp thô — {source_title.strip() or inbox_slug}",
            body_or_raw=f"## Tài liệu gốc nguyên bản ({_vn_date()})\n\n{clean_raw}",
            category="hop-thu",
            roles=roles or ["all"],
            pages=pages or ["all"],
            folder="01-hop-thu-nap-tho",
        )
        # Ensure exact inbox slug filename if title had spaces
        by_slug, _, _ = self._load_all_notes_and_graph()
        existing_slugs = [s for s in by_slug if by_slug[s]["folder"] != "01-hop-thu-nap-tho"]

        distill_prompt = (
            "Chưng cất tài liệu đào tạo dưới đây thành 1 đến 3 Thẻ Wiki nguyên tử (Atomic Notes) chuẩn Obsidian bằng tiếng Việt.\n"
            f"Danh sách các thẻ Wiki đã có trong kho để nối [[Wikilinks]]: {', '.join(existing_slugs[:20])}.\n"
            "Mỗi thẻ cần tiêu đề rõ nghĩa, phân loại (`bien-kich`, `kiem-duyet`, `van-hanh`, hoặc `mau-no-view`), "
            "nội dung chia mục `##` súc tích và chèn ít nhất 1-2 liên kết `[[Slug-Co-San]]` phù hợp.\n\n"
            f"=== TÀI LIỆU GỐC ({source_title}) ===\n{clean_raw[:5000]}"
        )
        ai_res = await agy_router.ask_staff(
            staff_key="linh",
            staff_profile_md="Chuyên gia kiến trúc Thư viện Tri thức Obsidian Zettelkasten cho đội làm phim AI.",
            memory_bundle={"promptBlock": ""},
            task_prompt=distill_prompt,
            ai_config=ai_config,
            json_schema=WIKI_DISTILL_SCHEMA,
            timeout_sec=45,
        )

        created_notes: list[dict] = []
        parsed_cards: list[dict] = []
        if ai_res.get("engine") == "agy_cli" and ai_res.get("text"):
            try:
                txt = ai_res["text"].strip().strip("`")
                if txt.lower().startswith("json"):
                    txt = txt[4:].strip()
                obj = json.loads(txt)
                if isinstance(obj.get("notes"), list):
                    parsed_cards = obj["notes"][:3]
            except Exception:
                parsed_cards = []

        if not parsed_cards:
            # Deterministic local chunking distiller when offline or non-JSON
            sections = _split_markdown_chunks(source_title or "Tri thức Mới", clean_raw)[:2]
            for sec_title, sec_body in sections:
                parsed_cards.append(
                    {
                        "title": sec_title if len(sec_title) > 5 else (source_title or "Thẻ Tri thức Mới"),
                        "category": "bien-kich",
                        "summary": sec_body[:140],
                        "bodyMarkdown": (
                            f"## Nội dung Cốt lõi\n{sec_body}\n\n"
                            f"## Liên kết Tri thức\n- Bản đồ gốc: [[MOC-Bien-Kich-Phim-Ngan]]\n- Kỹ thuật liên quan: [[Ky-Thuat-Hook-Dao-Cu-0-1s]]"
                        ),
                        "relatedSlugs": ["MOC-Bien-Kich-Phim-Ngan", "Ky-Thuat-Hook-Dao-Cu-0-1s"],
                    }
                )

        for card in parsed_cards:
            c_title = str(card.get("title") or source_title or "Tri thức Mới").strip()
            c_cat = str(card.get("category") or "bien-kich").strip().lower()
            c_body = str(card.get("bodyMarkdown") or "").strip()
            rel_list = [str(x).strip() for x in (card.get("relatedSlugs") or []) if str(x).strip()]
            missing_links = [f"[[{r}]]" for r in rel_list if f"[[{r}]]" not in c_body]
            if missing_links:
                c_body += "\n\n## Liên kết Mạng lưới\n" + "\n".join(f"- {ml}" for ml in missing_links)
            saved = self.write_note(
                actor=ak,
                title_or_slug=c_title,
                body_or_raw=c_body,
                category=c_cat,
                roles=roles or ["all"],
                pages=pages or ["all"],
                folder="03-kho-mau-no-view" if c_cat == "mau-no-view" else "02-wiki-chuyen-mon",
            )
            self._link_into_moc(saved["slug"], saved["title"], c_cat)
            created_notes.append({"slug": saved["slug"], "title": saved["title"], "relPath": saved["relPath"]})

        self.sync_from_disk()
        return {
            "ok": True,
            "engine": ai_res.get("engine", "offline_fallback"),
            "model": ai_res.get("model"),
            "createdCount": len(created_notes),
            "createdNotes": created_notes,
        }

    def promote_rule_to_wiki(
        self,
        actor: str,
        rule_text: str,
        title: str = "",
        category: str = "bien-kich",
        roles: list[str] | None = None,
    ) -> dict:
        """Consolidates a battle-tested 3-tier memory rule into an evergreen Obsidian Wiki note linked to its MOC."""
        ak = normalize_actor_key(actor)
        if ak not in ("owner", "linh", "linhcute", "an"):
            raise PermissionError("Chỉ Chủ dự án, CEO Linh hoặc Linh Cute mới được thăng cấp bài học lên Thư viện Wiki chung.")
        clean_rule = re.sub(r"^\[[0-9-]+\]\s*", "", (rule_text or "").strip())
        if len(clean_rule) < 8:
            raise ValueError("Nội dung quy tắc cần thăng cấp quá ngắn.")
        note_title = (title or "").strip() or f"Đúc kết Thực chiến — {clean_rule[:48].rstrip('.,;:')}"
        anchor_link = (
            "[[Bon-Cong-Kiem-Duyet-Ky-Thuat-QA]]"
            if category == "kiem-duyet"
            else "[[Cong-Thuc-Caption-Keo-Binh-Luan]]"
            if category == "van-hanh"
            else "[[Ky-Thuat-Hook-Dao-Cu-0-1s]]"
        )
        body = (
            f"## Nguyên tắc Đúc kết từ Thực chiến\n"
            f"- {clean_rule}\n\n"
            f"## Hướng dẫn Áp dụng cho Đội ngũ\n"
            f"- Kiểm tra bắt buộc nguyên tắc này trước khi bàn giao sang cổng tiếp theo.\n"
            f"- Liên kết kỹ thuật gốc: {anchor_link}"
        )
        saved = self.write_note(
            actor=ak,
            title_or_slug=note_title,
            body_or_raw=body,
            category=category,
            roles=roles or ["all"],
            pages=["all"],
            folder="02-wiki-chuyen-mon",
        )
        self._link_into_moc(saved["slug"], saved["title"], category)
        self.sync_from_disk()
        return self.get_note(saved["slug"])

    def recall_with_graph_hop(
        self,
        staff_key: str,
        page_slug_or_name: str = "",
        topic_query: str = "",
        max_primary: int = 2,
        max_hops: int = 2,
    ) -> dict:
        """Retrieves role-scoped Wiki chunks via FTS5, then traverses 1-hop [[Wikilinks]] like associative memory."""
        by_slug, outbound, backlinks = self._load_all_notes_and_graph()
        sk = normalize_actor_key(staff_key) or "linh"
        page_slug = resolve_film_page_slug(page_slug_or_name) if page_slug_or_name else None

        def _eligible(note: dict) -> bool:
            if note["folder"] in ("00-ban-do-chu-de", "01-hop-thu-nap-tho"):
                return False
            r_list = note.get("roles") or ["all"]
            if "all" not in r_list and sk not in r_list:
                return False
            p_list = note.get("pages") or ["all"]
            if page_slug and "all" not in p_list and page_slug not in p_list:
                return False
            return True

        tokens = [
            t
            for t in re.findall(r"[0-9a-zA-ZÀ-ỹ]+", (topic_query or "").strip())
            if len(t) >= 2
        ]
        primary_hits: list[dict] = []
        seen_primary: set[str] = set()

        if tokens:
            fts_expr = " OR ".join(f'"{tok}"*' for tok in tokens[:10])
            with self._lock, self._connect() as conn:
                try:
                    rows = conn.execute(
                        """
                        SELECT slug, title, section_heading, chunk_text, bm25(wiki_chunks_fts) AS score
                        FROM wiki_chunks_fts
                        WHERE wiki_chunks_fts MATCH ?
                        ORDER BY score
                        LIMIT 16
                        """,
                        (fts_expr,),
                    ).fetchall()
                except sqlite3.OperationalError:
                    rows = []
            for r in rows:
                s = r["slug"]
                if s in seen_primary or s not in by_slug or not _eligible(by_slug[s]):
                    continue
                seen_primary.add(s)
                primary_hits.append(
                    {
                        "slug": s,
                        "title": r["title"],
                        "section": r["section_heading"],
                        "excerpt": str(r["chunk_text"])[:320],
                        "hop": 0,
                        "via": "FTS5 trực tiếp",
                    }
                )
                if len(primary_hits) >= max_primary:
                    break

        if not primary_hits:
            for s, note in by_slug.items():
                if _eligible(note):
                    chunks = _split_markdown_chunks(note["title"], note["body_text"])
                    primary_hits.append(
                        {
                            "slug": s,
                            "title": note["title"],
                            "section": chunks[0][0],
                            "excerpt": chunks[0][1][:280],
                            "hop": 0,
                            "via": "Sách chuyên môn mặc định của vai trò",
                        }
                    )
                    seen_primary.add(s)
                    if len(primary_hits) >= max_primary:
                        break

        # 1-Hop Topological Traversal across [[Wikilinks]]!
        hop_hits: list[dict] = []
        seen_all = set(seen_primary)
        for p_hit in primary_hits:
            src_slug = p_hit["slug"]
            neighbors = list(outbound.get(src_slug, [])) + list(backlinks.get(src_slug, []))
            for nb in neighbors:
                if nb in seen_all or nb not in by_slug or not _eligible(by_slug[nb]):
                    continue
                seen_all.add(nb)
                nb_note = by_slug[nb]
                chunks = _split_markdown_chunks(nb_note["title"], nb_note["body_text"])
                hop_hits.append(
                    {
                        "slug": nb,
                        "title": nb_note["title"],
                        "section": chunks[0][0],
                        "excerpt": chunks[0][1][:260],
                        "hop": 1,
                        "via": f"Liên tưởng 1-hop từ [[{src_slug}]]",
                    }
                )
                if len(hop_hits) >= max_hops:
                    break
            if len(hop_hits) >= max_hops:
                break

        lines: list[str] = []
        if primary_hits or hop_hits:
            lines.append("=== [VÙNG 3 · TỦ SÁCH WIKI OBSIDIAN (LIÊN TƯỞNG [[WIKILINKS]])] ===")
            for h in primary_hits + hop_hits:
                tag = "Khớp chủ đề" if h["hop"] == 0 else h["via"]
                compact_txt = re.sub(r"\s+", " ", h["excerpt"]).strip()
                lines.append(f"- [[{h['slug']}]] ({tag} · {h['section']}): {compact_txt}")

        return {
            "staff": sk,
            "primaryHits": primary_hits,
            "hopHits": hop_hits,
            "totalRecalled": len(primary_hits) + len(hop_hits),
            "promptSection": "\n".join(lines),
        }
