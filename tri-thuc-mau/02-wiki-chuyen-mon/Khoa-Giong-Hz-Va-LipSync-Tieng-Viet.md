---
title: Khóa Tần số Giọng Hz, Khởi thoại 0.08s & Đặc trị Lip-Sync Tiếng Việt
category: kiem-duyet
roles: [tuan, chi, an, hanh_bk]
pages: [all]
updated: 2026-12-03
---

# Khóa Tần số Giọng Hz, Khởi thoại 0.08s & Đặc trị Lip-Sync Tiếng Việt

## Kiến trúc A — Tối ưu Native Audio Tiếng Việt trên Muse / Veo 3.1
- **Ghim tần số `Hz` cố định cho từng tuyến vai:** Nữ trẻ `210Hz`, Nữ trung niên `182Hz`, Nam trẻ `132Hz`, Nam lớn tuổi `110–115Hz` (`native Northern Vietnamese Hanoi accent`).
- **Khởi thoại tức thì & Khóa miệng người nghe:** Luôn ép `IMMEDIATE LIP-SYNC ONSET AT 0.08s`, `STRICT SILENT-LISTENER MOUTH LOCK` và `0% burned-in subtitles`.
- **Đồng bộ 3 lớp ở Hậu kỳ:** Chọn *Anchor Voice* → lọc ngữ âm bằng `faster-whisper` → khớp màu giọng bằng **`8-Band Spectral Formant EQ`** (**cấm tuyệt đối dùng `asetrate`** làm méo giọng vịt).

## Kiến trúc B (Series 10–100 Tập) & Mẹo Cứu Cảnh Giật Môi
- Tách lớp khi cần khóa giọng 100%: chốt *Master Voice* (`ElevenLabs / Voice Clone`) → sinh *Silent Acting Pass* → chạy `Sync.so` (Hero CU), `OmniHuman` hoặc `ComfyUI + LatentSync`.
- Nếu 1 câu thoại rất hay bị giật môi 6–10 frame ở giữa: giữ nguyên đường tiếng, đè `0.8–1.2s` *ECU Reaction Shot* (xem [[Am-Thanh-Loa-Dien-Thoai-14LUFS-Va-Nhip-15-30CPM]]).
