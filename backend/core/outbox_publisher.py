# language: Python 3.11, file: backend/core/outbox_publisher.py, target: Windows 11
"""Atomic 3-folder per-page outbox staging (cho-duyet -> san-sang-dang -> da-dang) & auto-publish reconciliation."""
from __future__ import annotations

import json
import os
import shutil
import time
from datetime import datetime, timedelta, timezone

from .database import utc_now_iso
from .rules import compute_stage_transition, is_excluded_news_page, resolve_film_page_slug

VN_TZ = timezone(timedelta(hours=7))


def compute_next_golden_slot(market: str, target_page: str, records: list[dict], current_id: str) -> str:
    slots_hm = [(7, 30), (9, 30), (23, 0)] if market == "Nước ngoài" else [(11, 30), (19, 30), (21, 0)]
    taken = set()
    for item in records or []:
        if item.get("id") != current_id and (item.get("page") or "") == target_page and item.get("scheduled"):
            taken.add(str(item["scheduled"])[:16])

    now_vn = datetime.now(VN_TZ)
    for day_offset in range(0, 14):
        day = now_vn.date() + timedelta(days=day_offset)
        for hh, mm in slots_hm:
            cand_dt = datetime(day.year, day.month, day.day, hh, mm, tzinfo=VN_TZ)
            if cand_dt <= now_vn + timedelta(minutes=25):
                continue
            iso_slot = cand_dt.strftime("%Y-%m-%dT%H:%M")
            if iso_slot not in taken:
                return iso_slot
    return (now_vn + timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M")


def polish_publish_bundle(raw_caption: str, title: str, market: str, page_name: str) -> tuple[str, str, list[str]]:
    base = (raw_caption or "").strip() or (title or "Tập phim mới")
    if market == "Nước ngoài":
        hashtags = ["#FamilyDrama", "#ShortFilm", "#LifeLessons", "#DramaShorts"]
        if "?" not in base:
            base = f"{base} — Would you forgive them or walk away with the truth?"
        pinned = "Follow the page for Episode 2! What would you do in their shoes?"
    else:
        hashtags = (
            ["#RapPhimHaoMon", "#PhimNganViet", "#DramaGiaDinh", "#BaiHocCuocSong"]
            if "hào môn" in (page_name or "").lower()
            else ["#PhimGiaDinh", "#PhimNganViet", "#ChuyenNhaMinh", "#TinhThan"]
        )
        if "?" not in base:
            base = f"{base} — Nếu ở trong hoàn cảnh đó, bạn chọn nhịn cho êm chuyện hay lật bài ngửa?"
        pinned = "Bấm Theo dõi Page để xem ngay Tập tiếp theo! Bạn đứng về phe ai trong tập này?"

    if "#" in base:
        full_caption = base
    else:
        full_caption = f"{base}\n\n{' '.join(hashtags)}"
    return full_caption, pinned, hashtags


def _cleanup_stale_staging_dirs(parent_dir: str, max_age_sec: float = 900.0) -> int:
    """Removes only stale .staging_* directories older than max_age_sec (default 15m) so parallel copies stay safe."""
    if not os.path.isdir(parent_dir):
        return 0
    removed = 0
    cutoff = time.time() - max(0.0, float(max_age_sec))
    try:
        for entry in os.scandir(parent_dir):
            if entry.is_dir() and entry.name.startswith(".staging_"):
                try:
                    if max_age_sec <= 0 or entry.stat().st_mtime <= cutoff:
                        shutil.rmtree(entry.path, ignore_errors=True)
                        removed += 1
                except OSError:
                    pass
    except OSError:
        pass
    return removed


def cleanup_all_staging_dirs(pages_root: str) -> int:
    """Wipes all orphan .staging_* folders across every page on server startup after power loss."""
    root = os.path.abspath(pages_root)
    if not os.path.isdir(root):
        return 0
    total = 0
    try:
        for pg in os.scandir(root):
            if pg.is_dir():
                san = os.path.join(pg.path, "03-noi-dung", "san-sang-dang")
                total += _cleanup_stale_staging_dirs(san, max_age_sec=0.0)
    except OSError:
        pass
    return total


def _atomic_populate_folder(
    dest_parent: str,
    folder_name: str,
    record_id: str,
    src_dir: str,
    caption_text: str,
    manifest: dict,
) -> str:
    mp4_src = os.path.join(src_dir, "video-chinh.mp4")
    if not os.path.isfile(mp4_src):
        raise ValueError(f"Thiếu file video-chinh.mp4 trong {src_dir}, không thể xuất gói san-sang-dang/.")

    os.makedirs(dest_parent, exist_ok=True)
    _cleanup_stale_staging_dirs(dest_parent, max_age_sec=900.0)
    staging_dir = os.path.join(dest_parent, f".staging_{record_id}")
    final_dir = os.path.join(dest_parent, folder_name)
    if os.path.exists(staging_dir):
        shutil.rmtree(staging_dir, ignore_errors=True)
    os.makedirs(staging_dir, exist_ok=True)

    for fname in ("video-chinh.mp4", "anh-bia.png", "phu-de.srt"):
        s_fp = os.path.join(src_dir, fname)
        if os.path.isfile(s_fp):
            shutil.copy2(s_fp, os.path.join(staging_dir, fname))

    with open(os.path.join(staging_dir, "caption.txt"), "w", encoding="utf-8") as cf:
        cf.write(caption_text)
        cf.flush()
        os.fsync(cf.fileno())

    with open(os.path.join(staging_dir, "publish_manifest.json"), "w", encoding="utf-8") as mf:
        json.dump(manifest, mf, ensure_ascii=False, indent=2)
        mf.flush()
        os.fsync(mf.fileno())

    if os.path.isdir(final_dir):
        shutil.rmtree(final_dir, ignore_errors=True)
    os.replace(staging_dir, final_dir)
    return final_dir


def stage_approved_package_atomic(
    record: dict,
    pages_root: str,
    scheduled_iso: str,
    caption_text: str,
    pinned_comment: str,
    hashtags: list[str],
    approved_by: str,
    external_outbox_dir: str = "",
    fallback_read_roots: list[str] | None = None,
) -> dict:
    page_name = str(record.get("page") or "")
    raw_slug = str(record.get("pageSlug") or "")
    market = str(record.get("market") or "Việt Nam")
    if is_excluded_news_page(page_name) or is_excluded_news_page(raw_slug):
        raise ValueError("Page tin tức tin-nay-nghia-la-gi bị khóa tuyệt đối khỏi ngăn xuất bản tự động.")

    slug = raw_slug or resolve_film_page_slug(page_name or "VN Phim Gia Đình", market)
    if not slug or is_excluded_news_page(slug):
        raise ValueError("Không xác định được slug hợp lệ cho Page Phim AI.")

    rid = str(record.get("id") or "HL-UNKNOWN")
    noi_dung_root = os.path.join(os.path.abspath(pages_root), slug, "03-noi-dung")
    for sub in ("cho-duyet", "san-sang-dang", "da-dang"):
        os.makedirs(os.path.join(noi_dung_root, sub), exist_ok=True)
    _cleanup_stale_staging_dirs(os.path.join(noi_dung_root, "san-sang-dang"), max_age_sec=900.0)

    item_folder = str(record.get("itemFolder") or "").strip()
    src_dir = ""
    if item_folder:
        search_roots = [os.path.abspath(pages_root)] + [
            os.path.abspath(r) for r in (fallback_read_roots or []) if r
        ]
        for cand_root in search_roots:
            cand_src = os.path.join(cand_root, slug, "03-noi-dung", "cho-duyet", item_folder)
            if os.path.isdir(cand_src):
                src_dir = cand_src
                break
    if not src_dir:
        return {"staged": False, "pageSlug": slug, "folderName": ""}

    date_prefix = datetime.now(VN_TZ).strftime("%Y%m%d")
    out_folder = item_folder if item_folder.startswith("20") else f"{date_prefix}_{rid}"
    approved_at = datetime.now(VN_TZ).strftime("%Y-%m-%dT%H:%M:%S+07:00")

    manifest = {
        "schemaVersion": "1.0",
        "recordId": rid,
        "title": str(record.get("title") or ""),
        "market": market,
        "pageName": page_name or slug,
        "pageSlug": slug,
        "scheduledGoldenHour": scheduled_iso,
        "captionText": caption_text,
        "pinnedComment": pinned_comment,
        "hashtags": list(hashtags),
        "files": {
            "video": "video-chinh.mp4",
            "thumbnail": "anh-bia.png",
            "subtitles": "phu-de.srt",
            "caption": "caption.txt",
        },
        "approvedBy": approved_by,
        "approvedAt": approved_at,
    }

    san_sang_parent = os.path.join(noi_dung_root, "san-sang-dang")
    staged_path = _atomic_populate_folder(san_sang_parent, out_folder, rid, src_dir, caption_text, manifest)

    ext_clean = (external_outbox_dir or "").strip()
    ext_path = ""
    if ext_clean:
        ext_page_parent = os.path.join(os.path.abspath(ext_clean), slug)
        ext_path = _atomic_populate_folder(ext_page_parent, out_folder, rid, src_dir, caption_text, manifest)

    return {
        "staged": True,
        "pageSlug": slug,
        "folderName": out_folder,
        "stagedPath": staged_path,
        "externalPath": ext_path,
        "manifest": manifest,
    }


def _rewrite_media_state_urls(rec: dict, new_state: str, folder_name: str) -> None:
    slug = str(rec.get("pageSlug") or "")
    if not slug or not folder_name:
        return
    rec["folderState"] = new_state
    rec["draft"] = f"/media/pages/{slug}/{new_state}/{folder_name}/video-chinh.mp4"
    rec["subs"] = f"/media/pages/{slug}/{new_state}/{folder_name}/phu-de.srt"
    rec["thumb"] = f"/media/pages/{slug}/{new_state}/{folder_name}/anh-bia.png"


def reconcile_published_folders(state: dict, pages_root: str) -> list[dict]:
    """Detects folders moved from san-sang-dang/ to da-dang/ (or containing published_url.txt) and advances Stage 4 -> 5."""
    records = state.get("records") or []
    events: list[dict] = []
    now_iso = utc_now_iso()
    vn_date = datetime.now(VN_TZ).strftime("%Y-%m-%d")
    vn_now_hm = datetime.now(VN_TZ).strftime("%Y-%m-%dT%H:%M")

    for idx, rec in enumerate(records):
        if not isinstance(rec, dict) or rec.get("kind") != "key" or int(rec.get("stage", -1)) != 4:
            continue
        slug = str(rec.get("pageSlug") or "").strip()
        out_folder = str(rec.get("outboxStagedFolder") or "").strip()
        if not slug or not out_folder or is_excluded_news_page(slug):
            continue

        noi_dung = os.path.join(os.path.abspath(pages_root), slug, "03-noi-dung")
        san_dir = os.path.join(noi_dung, "san-sang-dang", out_folder)
        da_dir = os.path.join(noi_dung, "da-dang", out_folder)

        detected = False
        pub_url = str(rec.get("link") or "").strip()

        if os.path.isdir(san_dir):
            url_txt_in_san = os.path.join(san_dir, "published_url.txt")
            if os.path.isfile(url_txt_in_san):
                try:
                    pub_url = open(url_txt_in_san, "r", encoding="utf-8").read().strip() or pub_url
                except OSError:
                    pass
                os.makedirs(os.path.dirname(da_dir), exist_ok=True)
                if os.path.isdir(da_dir):
                    shutil.rmtree(da_dir, ignore_errors=True)
                shutil.move(san_dir, da_dir)
                detected = True
        elif os.path.isdir(da_dir):
            detected = True
            url_txt_in_da = os.path.join(da_dir, "published_url.txt")
            if os.path.isfile(url_txt_in_da):
                try:
                    pub_url = open(url_txt_in_da, "r", encoding="utf-8").read().strip() or pub_url
                except OSError:
                    pass

        if detected:
            # Clean cho-duyet duplicate if still lingering
            old_cho = os.path.join(noi_dung, "cho-duyet", str(rec.get("itemFolder") or out_folder))
            if os.path.isdir(old_cho):
                shutil.rmtree(old_cho, ignore_errors=True)
            rec["itemFolder"] = out_folder
            if pub_url:
                rec["link"] = pub_url
            if not rec.get("actual"):
                rec["actual"] = vn_now_hm
            _rewrite_media_state_urls(rec, "da-dang", out_folder)
            updated, _ = compute_stage_transition(rec, "forward", feedback="[Tự động] Đã xuất bản từ ngăn san-sang-dang/ sang da-dang/.", date_tag=vn_date)
            updated.setdefault("history", []).append(
                {"t": now_iso, "msg": f"Tự động phát hiện bài đã đăng tại da-dang/{out_folder} → Chuyển Phòng 5 đo 24h/72h"}
            )
            records[idx] = updated
            events.append({"recordId": updated["id"], "pageSlug": slug, "folder": out_folder, "link": pub_url})

    return events
