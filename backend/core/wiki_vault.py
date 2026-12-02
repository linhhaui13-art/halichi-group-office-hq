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
        "title": "Bản đồ Chủ đề — Biên kịch & Đạo diễn Phim Ngắn Triệu View",
        "category": "moc",
        "roles": ["all"],
        "pages": ["all"],
        "body": (
            "## Tổng quan Bản đồ Tri thức Biên kịch\n"
            "Trang mục lục gốc (Map of Content) kết nối toàn bộ kỹ thuật kể chuyện, nhịp thoại và bố cục máy quay cho chuỗi Page Phim AI.\n\n"
            "## Các Thẻ Kỹ thuật Lõi cần nắm\n"
            "- Mở màn 3 giây đầu: [[Ky-Thuat-Hook-Dao-Cu-0-1s]]\n"
            "- Xây dựng mạch truyện không nhảy cóc: [[Cong-Thuc-Nhan-Qua-Vi-Cho-Nen]]\n"
            "- Viết lời thoại cuốn liên hoàn: [[Thoai-Moc-Duoi-Dop-Dau]]\n"
            "- Quay đa máy chống lỗi nhép môi: [[Quy-Tac-Multi-Cam-Mot-Mieng-Noi]]\n\n"
            "## Kho Mẫu Kịch bản Đã Kiểm chứng\n"
            "- Mẫu Hào môn / Gia đình Việt: [[Mau-Mo-Man-Thu-Long-Nang-Dau]]\n"
            "- Mẫu Phim Mỹ US Drama: [[Mau-Mo-Man-Hidden-Billionaire-US]]"
        ),
    },
    {
        "folder": "00-ban-do-chu-de",
        "slug": "MOC-Kiem-Duyet-Va-An-Toan-BKT",
        "title": "Bản đồ Chủ đề — Kiểm duyệt 4 Cổng & An toàn Bật Kiếm Tiền",
        "category": "moc",
        "roles": ["linhcute", "linh", "hanh", "tuan", "vu", "thuy", "lan"],
        "pages": ["all"],
        "body": (
            "## Tổng quan Bảo vệ Trạng thái Xanh Page BKT\n"
            "Mọi bản dựng trước khi xếp lịch đăng lên Facebook Reels bắt buộc đi qua lưới lọc kỹ thuật và chính sách kiếm tiền tại đây.\n\n"
            "## Danh mục Thẻ Quy chuẩn Kiểm định\n"
            "- Thông số kỹ thuật Video, Âm thanh & Phụ đề: [[Bon-Cong-Kiem-Duyet-Ky-Thuat-QA]]\n"
            "- Chính sách Nội dung Nguyên gốc & Từ khóa Cấm: [[Luat-Xanh-Kiem-Tien-Facebook-Reels]]\n"
            "- Chống lỗi 2 nhân vật mở miệng cùng lúc: [[Quy-Tac-Multi-Cam-Mot-Mieng-Noi]]"
        ),
    },
    {
        "folder": "00-ban-do-chu-de",
        "slug": "MOC-Phan-Phoi-Gio-Vang-Va-72h",
        "title": "Bản đồ Chủ đề — Tâm lý Khán giả, Giờ Vàng & Vòng lặp 72h",
        "category": "moc",
        "roles": ["linh", "van", "thuy", "lan", "thao"],
        "pages": ["all"],
        "body": (
            "## Tổng quan Phân phối & Nhân bản Series Thắng\n"
            "Kết nối chân dung khán giả từng thị trường với công thức đặt lịch giờ vàng và ma trận ra quyết định sau 72h.\n\n"
            "## Các Thẻ Chuyên môn Vận hành & Số liệu\n"
            "- Chân dung khán giả kênh Việt: [[Tam-Ly-Khan-Gia-Hao-Mon-Va-Gia-Dinh-Viet]]\n"
            "- Chân dung khán giả kênh Mỹ (US RPM cao): [[Tam-Ly-Khan-Gia-My-US-Drama]]\n"
            "- Tối ưu dòng đầu & câu hỏi kéo bình luận: [[Cong-Thuc-Caption-Keo-Binh-Luan]]\n"
            "- Công thức chấm điểm Outlier sau 72h: [[Ma-Tran-Chot-Vong-Lap-72h]]"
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
            "## Cách nạp tài liệu mới cho đội 9 Nhân sự AI\n"
            "1. Dán trực tiếp bài viết dài, giáo trình biên kịch hoặc ghi chú phân tích kênh đối thủ bằng nút **Nạp & Chưng cất Tri thức** trên giao diện Web.\n"
            "2. Hoặc thả trực tiếp tệp `.md` vào thư mục `tri-thuc/01-hop-thu-nap-tho/` trên ổ cứng.\n"
            "3. Bản gốc luôn được giữ nguyên tại đây; các ý cốt lõi được tách sang `02-wiki-chuyen-mon/` và gắn liên kết vào [[MOC-Bien-Kich-Phim-Ngan]]."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Ky-Thuat-Hook-Dao-Cu-0-1s",
        "title": "Kỹ thuật Mở màn Đạo cụ Mỏ neo tại 0.1s (Hero Prop Hook)",
        "category": "bien-kich",
        "roles": ["linh", "van", "hanh", "tuan", "vu"],
        "pages": ["all"],
        "body": (
            "## Nguyên lý Giữ chân 3 Giây đầu\n"
            "Khán giả lướt Reels quyết định dừng ngón tay trong `0.8s` đầu tiên. Cảnh 01 tuyệt đối không mở bằng cảnh đi bộ từ xa hay chào hỏi xã giao.\n\n"
            "## Cấu trúc Chuẩn Cảnh 01\n"
            "- **`0.0s` (Pre-Strike):** Đạo cụ Mỏ neo (*hộp nhẫn gia bảo, tờ đơn ly hôn, thẻ tín dụng đen, bát thuốc, bản hợp đồng*) nằm ngay tâm điểm hoặc sát mép bàn.\n"
            "- **`0.08s – 0.15s`:** Hành động vật lý dứt khoát tác động lên đạo cụ kèm câu thoại đối kháng trực diện đầu tiên.\n"
            "- Nối thẳng sang Cảnh 02 bằng kỹ thuật [[Thoai-Moc-Duoi-Dop-Dau]] và chuỗi [[Cong-Thuc-Nhan-Qua-Vi-Cho-Nen]]."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Thoai-Moc-Duoi-Dop-Dau",
        "title": "Kỹ thuật Thoại Móc Đuôi Câu Trước — Đốp Đầu Câu Sau",
        "category": "bien-kich",
        "roles": ["hanh", "tuan", "vu"],
        "pages": ["all"],
        "body": (
            "## Triệt tiêu Hội thoại Rời rạc như Đọc Khẩu hiệu\n"
            "Mỗi câu thoại ở cảnh sau bắt buộc bắt lấy **từ khóa cuối cùng hoặc ẩn ý sát thương** của câu trước để phản pháo ngay lập tức.\n\n"
            "## Quy chuẩn Độ dài Câu thoại\n"
            "- **Phim Việt (`vn-*`):** `14–22 chữ` mỗi câu, chia 2 vế tự nhiên qua dấu phẩy để nhịp cắt hậu kỳ sắc gọn.\n"
            "- **Phim Mỹ (`us-*`):** `12–18 words` tiếng Anh đời thường Mỹ (xem thêm [[Tam-Ly-Khan-Gia-My-US-Drama]]).\n"
            "- Phối hợp bắt buộc với [[Quy-Tac-Multi-Cam-Mot-Mieng-Noi]] để không lộ 2 người mở miệng trong cùng khung hình."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Cong-Thuc-Nhan-Qua-Vi-Cho-Nen",
        "title": "Quy luật Nhân-Quả Liên hoàn (Vì... Cho nên... Nhưng...)",
        "category": "bien-kich",
        "roles": ["linh", "van", "hanh", "tuan", "vu"],
        "pages": ["all"],
        "body": (
            "## Cấm nối cảnh bằng từ 'Và rồi'\n"
            "Kịch bản bị tụt giữ chân ở giây thứ 15 thường do các cảnh xếp cạnh nhau kiểu *'Cảnh 1 xảy ra VÀ RỒI Cảnh 2 xảy ra'*.\n\n"
            "## Công thức Khóa Mạch Truyện\n"
            "- Giữa bất kỳ 2 cảnh liền kề nào cũng phải điền được từ nối **'CHO NÊN'** (hệ quả tất yếu) hoặc **'NHƯNG BẤT NGỜ'** (lật tình thế).\n"
            "- Đặt biến cố mở màn từ [[Ky-Thuat-Hook-Dao-Cu-0-1s]], đẩy cao trào bất công ở giữa tập và mở nút lật mặt sắc bén ở 20% thời lượng cuối."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Quy-Tac-Multi-Cam-Mot-Mieng-Noi",
        "title": "Quy tắc Quay Đa Máy Multi-Cam & Khóa 1 Miệng Nói Duy Nhất",
        "category": "bien-kich",
        "roles": ["hanh", "tuan", "vu", "linhcute"],
        "pages": ["all"],
        "body": (
            "## Chặn đứng Lỗi Nhảy Miệng của Video AI\n"
            "- **Mỗi cảnh = 1 câu thoại của duy nhất 1 nhân vật.** Người nghe bắt buộc khép chặt môi `100%`.\n"
            "- **Cấm góc ngang 90° (`Side Profile`)** đặt 2 người đối diện lộ cả 2 miệng: bắt buộc đổi sang góc Qua Vai `3/4 OTS` (che miệng người nghe) hoặc Cận cảnh đơn `3/4 Single MCU`.\n"
            "- **Chống nhảy vị trí:** Cam A `60mm` Trung cảnh ngang ngực + Cam B `85mm` đẩy cận đồng trục; cấm chụp chúc từ trần nhà xuống bàn ăn.\n"
            "- Được kiểm định tự động tại [[Bon-Cong-Kiem-Duyet-Ky-Thuat-QA]]."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Bon-Cong-Kiem-Duyet-Ky-Thuat-QA",
        "title": "4 Cổng Kiểm duyệt Kỹ thuật Tự động trước khi Lên lịch",
        "category": "kiem-duyet",
        "roles": ["linhcute", "hanh", "tuan", "vu"],
        "pages": ["all"],
        "body": (
            "## Bộ Thông số Chuẩn Toàn Đội (Đã Đồng bộ Đạo diễn & QA)\n"
            "1. **Cổng Hình & Codec:** Dọc `9:16` (`0.5625`), `H.264 + AAC`, thời lượng `>= 10s`, độ nét quang học `Laplacian Sharpness >= 180.0`, `0%` chữ rác/logo đè lên khung hình gốc.\n"
            "2. **Cổng Âm thanh & Nhịp cắt:** Âm lượng thoại `Peak RMS >= 900`, cắt mở cảnh tại `w_first.start - 0.10s`, cắt đóng tại `w_last.end + 0.14s`.\n"
            "3. **Cổng Phụ đề `.SRT` & Ngôn ngữ:** Mã UTF-8 sạch, mốc giờ không chồng chéo, kênh `vn-*` khớp tiếng Việt, kênh `us-*` khớp tiếng Anh.\n"
            "4. **Cổng Đóng gói & BKT:** Đúng 4 tệp sạch (`video-chinh.mp4`, `anh-bia.png`, `phu-de.srt`, `caption.txt`) tuân thủ [[Luat-Xanh-Kiem-Tien-Facebook-Reels]]."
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
        "roles": ["linh", "hanh", "tuan", "thuy", "thao"],
        "pages": ["vn-rap-phim-hao-mon", "vn-phim-gia-dinh"],
        "body": (
            "## Phân khúc 2 Chuỗi Kênh Việt Nam\n"
            "- **`VN Rạp Phim Hào Môn` (Đạo diễn Hành):** Tệp nữ `25–48` tuổi, thích bối cảnh biệt thự/tập đoàn sáng sang trọng (High-Key), xung đột khinh thường người nghèo/thân phận ẩn danh và màn phản đòn bằng năng lực/chứng cứ pháp lý sắc gọn.\n"
            "- **`VN Phim Gia Đình` (Đạo diễn Tuân):** Khán giả gia đình `30–55` tuổi, giữ chân rất cao ở chủ đề hiếu nghĩa cha mẹ, bữa cơm đoàn viên, đạo lý thầy trò làng nghề truyền thống.\n"
            "- **Khung giờ vàng VN (`GMT+7`):** `11:30`, `19:30`, `21:00` (giãn cách `>= 3 tiếng`), kết hợp [[Cong-Thuc-Caption-Keo-Binh-Luan]]."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Tam-Ly-Khan-Gia-My-US-Drama",
        "title": "Chân dung Khán giả Bắc Mỹ & Chuẩn Ngôn ngữ US Family Drama",
        "category": "van-hanh",
        "roles": ["van", "vu", "lan", "linh", "thao"],
        "pages": ["us-family-drama-shorts"],
        "body": (
            "## Đặc thù Thị trường Bắc Mỹ (RPM Cao)\n"
            "- **Khán giả mục tiêu:** Người xem Mỹ `28–55` tuổi, phản ứng mạnh với chủ đề *self-made dignity, workplace/diner fairness, ungrateful relatives vs. quiet generosity*.\n"
            "- **Ngôn ngữ Thoại & Phụ đề:** Dùng thành ngữ đời thường Mỹ ngắn gọn (`12–18 words/câu`), tránh câu chữ dịch cứng kiểu Á Đông (xem [[Thoai-Moc-Duoi-Dop-Dau]]).\n"
            "- **Khung giờ vàng Mỹ quy đổi sang `GMT+7`:** `07:30` (`19:30 EST`), `09:30` (`21:30 EST` / `18:30 PST`), và `23:00` (`11:00 EST`)."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Cong-Thuc-Caption-Keo-Binh-Luan",
        "title": "Công thức Viết Caption 2 Dòng Kéo Bình luận Tự nhiên",
        "category": "van-hanh",
        "roles": ["thuy", "lan", "hanh", "tuan", "vu"],
        "pages": ["all"],
        "body": (
            "## Cấu trúc Caption Tăng Tương tác 2 Giờ đầu\n"
            "1. **Dòng 1 (Hook Tò mò):** Tóm gọn tình thế ngang trái trong `<= 16 chữ`, không tiết lộ trước cái kết.\n"
            "2. **Dòng 2 (Câu hỏi Đạo đức Mở):** Đặt người xem vào vị trí nhân vật chính (*'Nếu là bạn trong bữa cơm đó, bạn nhịn cho êm cửa nhà hay nói thẳng?'* / *'Would you forgive them or walk away?'*).\n"
            "3. **Hashtag:** Gắn đúng `3–5` thẻ chuẩn ngách, tuân thủ [[Luat-Xanh-Kiem-Tien-Facebook-Reels]]."
        ),
    },
    {
        "folder": "02-wiki-chuyen-mon",
        "slug": "Ma-Tran-Chot-Vong-Lap-72h",
        "title": "Ma trận Đo kiểm 24h / 72h & Quyết định Nhân bản Series",
        "category": "van-hanh",
        "roles": ["thao", "linh"],
        "pages": ["all"],
        "body": (
            "## Quy tắc Trung thực Số liệu & Phân loại Outlier\n"
            "- Chưa đủ `24h` hoặc `72h` kể từ giờ đăng thực tế (`actual`): bắt buộc giữ `null`, tuyệt đối không điền `0`.\n"
            "- **`v72 >= 1.2 × Avg_v72` (hoặc `>= 10.000` view trên Page mới):** Chốt **Outlier Thắng `[Chắc]`** → **`Làm tiếp`** Tập 02 giữ nguyên DNA nhân vật.\n"
            "- **`0.5 × Avg_v72 <= v72 < 1.2 × Avg_v72`:** Đạt mặt bằng **`[Khả năng cao]`** → **`Đổi góc`** bằng cách thay [[Ky-Thuat-Hook-Dao-Cu-0-1s]] mới.\n"
            "- **`v72 < 0.5 × Avg_v72`:** Dưới chuẩn **`[Chắc]`** → **`Dừng`** nhánh Key này."
        ),
    },
    {
        "folder": "03-kho-mau-no-view",
        "slug": "Mau-Mo-Man-Thu-Long-Nang-Dau",
        "title": "Mẫu Kịch bản Nổ View — Mẹ Chồng Thử Lòng Nàng Dâu Bằng Kỷ Vật",
        "category": "mau-no-view",
        "roles": ["linh", "hanh", "tuan"],
        "pages": ["vn-rap-phim-hao-mon", "vn-phim-gia-dinh"],
        "body": (
            "## Phân tích Cấu trúc Thắng (Case Study Việt Nam)\n"
            "- **Đạo cụ `0.0s`:** Chiếc hộp nhung đựng vòng ngọc gia truyền đặt sát mép bàn trà phòng khách High-Key (áp dụng [[Ky-Thuat-Hook-Dao-Cu-0-1s]]).\n"
            "- **Câu mở màn `0.08s` (Mẹ chồng):** *'Chiếc vòng ngọc giả này hợp với xuất thân nhà cô hơn chiếc thật của gia tộc tôi.'*\n"
            "- **Câu phản đòn Cảnh 02 (Nàng dâu — áp dụng [[Thoai-Moc-Duoi-Dop-Dau]]):** *'Xuất thân nhà con nghèo thật, nhưng con phân biệt được đâu là vết nứt trên ngọc thật mẹ đang đeo.'*\n"
            "- **Góc máy:** Quay đúng chuẩn [[Quy-Tac-Multi-Cam-Mot-Mieng-Noi]] và tâm lý [[Tam-Ly-Khan-Gia-Hao-Mon-Va-Gia-Dinh-Viet]]."
        ),
    },
    {
        "folder": "03-kho-mau-no-view",
        "slug": "Mau-Mo-Man-Hidden-Billionaire-US",
        "title": "Mẫu Kịch bản Nổ View — The Torn Jacket at the Country Club (US)",
        "category": "mau-no-view",
        "roles": ["van", "vu", "lan"],
        "pages": ["us-family-drama-shorts"],
        "body": (
            "## Phân tích Cấu trúc Thắng (Case Study Bắc Mỹ)\n"
            "- **Hero Prop `0.0s`:** Tấm thiệp mời mạ vàng bị đặt đè dưới hóa đơn giặt ủi trên quầy lễ tân câu lạc bộ (áp dụng [[Ky-Thuat-Hook-Dao-Cu-0-1s]]).\n"
            "- **Opening Line `0.08s` (`15 words`):** *'Sir, the service entrance is out back, and this gala costs more than your truck.'*\n"
            "- **Echo Reply Scene 02 (`16 words` — áp dụng [[Thoai-Moc-Duoi-Dop-Dau]]):** *'Funny thing about my truck—it carried the steel that built your founder hall.'*\n"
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
        if self.template_root:
            self.ensure_seed_templates_on_disk(self.template_root)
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
        return ak in ("owner", "linh", "linhcute") or ak in STAFF_KEYS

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

        if ak not in ("owner", "linh", "linhcute") and target_folder == "00-ban-do-chu-de":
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
        if ak not in ("owner", "linh", "linhcute"):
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
        if ak not in ("owner", "linh", "linhcute"):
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
