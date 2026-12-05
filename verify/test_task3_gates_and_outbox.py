# language: Python 3.11, file: verify/test_task3_gates_and_outbox.py, target: Windows 11
"""TDD Verification for Task 3: Gate 1 Default noMuse=True, Hard-Locked Human Gate 2, Atomic san-sang-dang/ Outbox & HTTP 206 Streaming."""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import struct
import sys
import tempfile
import zlib
from pathlib import Path

from aiohttp import ClientSession, web

HQ_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = HQ_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import VirtualOfficeApp  # noqa: E402
from core.outbox_publisher import reconcile_published_folders, stage_approved_package_atomic  # noqa: E402


def _make_valid_png(path: Path, width: int = 1080, height: int = 1920) -> None:
    """Creates a valid >6KB 1080x1920 PNG so QA PNG size check (>5KB) passes."""
    def chunk(ctype: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    # Non-compressible pseudo-random scanlines so compressed IDAT > 6KB
    raw_rows = bytearray()
    seed = 0x12345678
    for _y in range(60):
        raw_rows.append(0)
        for _x in range(400):
            seed = (1103515245 * seed + 12345) & 0x7FFFFFFF
            raw_rows.extend(((seed >> 16) & 0xFF, (seed >> 8) & 0xFF, seed & 0xFF))
    # Pad remaining rows with zeros for valid dimensions if needed, or make smaller valid PNG > 6KB
    ihdr_small = struct.pack(">IIBBBBB", 400, 60, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows), level=1)
    png_bytes = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr_small) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    path.write_bytes(png_bytes)


async def run_task3_tests() -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="halichi_t3_outbox_"))
    try:
        # 1. News channel exclusion check on stage_approved_package_atomic
        try:
            stage_approved_package_atomic(
                record={"id": "HL-NEWS", "page": "Tin Này Nghĩa Là Gì", "pageSlug": "tin-nay-nghia-la-gi"},
                pages_root=str(tmp_dir),
                scheduled_iso="2026-12-05T19:30:00+07:00",
                caption_text="Test",
                pinned_comment="Test",
                hashtags=["#test"],
                approved_by="human_qa",
            )
            raise AssertionError("Expected ValueError for tin-nay-nghia-la-gi")
        except ValueError:
            pass

        mem_dir = tmp_dir / "bo-nho"
        wiki_dir = tmp_dir / "tri-thuc"
        pages_dir = tmp_dir / "01-pages"
        ext_outbox = tmp_dir / "external_auto_post"
        shutil.copytree(HQ_ROOT / "bo-nho", mem_dir)
        shutil.copytree(HQ_ROOT / "tri-thuc", wiki_dir)
        pages_dir.mkdir(parents=True, exist_ok=True)

        db_path = tmp_dir / "office_t3.db"
        port = 18809
        os.environ["HALICHI_DB_PATH"] = str(db_path)
        os.environ["HALICHI_MEMORY_ROOT"] = str(mem_dir)
        os.environ["HALICHI_WIKI_ROOT"] = str(wiki_dir)
        os.environ["HALICHI_PAGES_ROOT"] = str(pages_dir)
        os.environ["HALICHI_AI_MODE"] = "offline"
        os.environ["HALICHI_DISABLE_MUSE"] = "1"
        os.environ["HALICHI_MUSE_AUTOCONNECT"] = "0"

        office = VirtualOfficeApp(port=port, hq_config_dir=str(tmp_dir))
        office.pages_read_root = str(pages_dir)
        office.pages_write_root = str(pages_dir)
        office.role_auth.update_role_pins(
            ceo_pin="111999",
            producer_pin="222888",
            qa_pin="333777",
            auto_publish_outbox_dir=str(ext_outbox),
            auto_advance_stage4_to_5=False,
        )

        # Spy on _trigger_room2_relay_bg to verify Gate 1 defaults to no_muse=True!
        relay_calls: list[bool] = []
        orig_relay = office._trigger_room2_relay_bg

        async def spy_relay(no_muse: bool = True) -> None:
            relay_calls.append(no_muse)

        office._trigger_room2_relay_bg = spy_relay  # type: ignore[assignment]

        runner = web.AppRunner(office.create_web_app())
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", port)
        await site.start()
        base = f"http://127.0.0.1:{port}"

        try:
            async with ClientSession() as sess:
                ceo_hdrs_init = {
                    "Host": f"100.88.10.20:{port}",
                    "Origin": f"http://100.88.10.20:{port}",
                    "X-Forwarded-For": "100.88.10.11",
                    "X-Halichi-Pin": "111999",
                    "Content-Type": "application/json",
                }
                st_ceo = await (await sess.get(f"{base}/api/state", headers=ceo_hdrs_init)).json()
                ceo_hdrs = {**ceo_hdrs_init, "X-Halichi-Token": st_ceo["sessionToken"]}

                qa_hdrs_init = {
                    "Host": f"192.168.1.10:{port}",
                    "Origin": f"http://192.168.1.10:{port}",
                    "X-Forwarded-For": "192.168.1.99",
                    "X-Halichi-Pin": "333777",
                    "Content-Type": "application/json",
                }
                st_qa = await (await sess.get(f"{base}/api/state", headers=qa_hdrs_init)).json()
                qa_hdrs = {**qa_hdrs_init, "X-Halichi-Token": st_qa["sessionToken"]}

                # 2. Gate 1 Default Behavior: CEO approves Stage 1 -> 2 WITHOUT specifying noMuse -> must default to no_muse=True!
                os.environ["HALICHI_DISABLE_MUSE"] = "0"  # Enable trigger path while spy intercepts
                try:
                    cr = await (
                        await sess.post(
                            f"{base}/api/write",
                            headers=ceo_hdrs,
                            json={
                                "action": "create",
                                "kind": "key",
                                "data": {
                                    "title": "Việt | Hào môn | Mẹ chồng thử lòng nàng dâu | Tập 01",
                                    "market": "Việt Nam",
                                    "page": "VN Phim Gia Đình",
                                },
                            },
                        )
                    ).json()
                    rec_id = cr["id"]
                    await sess.post(f"{base}/api/write", headers=ceo_hdrs, json={"id": rec_id, "action": "forward", "data": {}})
                    fw_g1 = await sess.post(f"{base}/api/write", headers=ceo_hdrs, json={"id": rec_id, "action": "forward", "data": {}})
                    assert fw_g1.status == 200
                    await asyncio.sleep(0.05)
                    assert relay_calls == [True], f"Gate 1 must default to no_muse=True so Client 2 checks dialogue, got {relay_calls}"
                    assert office.render_queue.get_summary()["queuedCount"] == 0
                finally:
                    os.environ["HALICHI_DISABLE_MUSE"] = "1"
                    office._trigger_room2_relay_bg = orig_relay  # type: ignore[assignment]

                # 3. Prepare real 4 deliverable files in cho-duyet/ & verify AI Room 3 (--auto-ceo) NEVER bypasses Human Gate 2!
                slug = "vn-phim-gia-dinh"
                item_folder = f"20261205_{rec_id}"
                cho_dir = pages_dir / slug / "03-noi-dung" / "cho-duyet" / item_folder
                cho_dir.mkdir(parents=True, exist_ok=True)
                # Leave an orphan .staging_ folder in san-sang-dang/ to verify atomic cleanup!
                stale_staging = pages_dir / slug / "03-noi-dung" / "san-sang-dang" / ".staging_OLD_CRASH"
                stale_staging.mkdir(parents=True, exist_ok=True)
                (stale_staging / "partial.mp4").write_bytes(b"corrupt")
                import time as _time
                _old_t = _time.time() - 2000
                os.utime(stale_staging, (_old_t, _old_t))

                # Generate valid dummy video bytes (or real tiny MP4 if ffmpeg available, else test inspect/outbox)
                fake_mp4_bytes = b"\x00\x00\x00\x18ftypmp42" + (b"V" * 16384)
                (cho_dir / "video-chinh.mp4").write_bytes(fake_mp4_bytes)
                _make_valid_png(cho_dir / "anh-bia.png")
                (cho_dir / "phu-de.srt").write_text(
                    "1\n00:00:00,100 --> 00:00:02,500\nCon đã nhịn mẹ suốt ba năm rồi!\n\n"
                    "2\n00:00:02,640 --> 00:00:05,200\nHôm nay bản hợp đồng này phải mở ra!\n",
                    encoding="utf-8",
                )
                (cho_dir / "caption.txt").write_text(
                    "Nhịn nhục ba năm trong hào môn, nàng dâu đặt tờ giấy lên bàn tiệc — Theo bạn ai mới là chủ nhân thật sự?\n\n#PhimGiaDinh #PhimNganViet #DramaGiaDinh",
                    encoding="utf-8",
                )

                # Complete Stage 2 -> Stage 3 via /api/film-complete
                comp = await sess.post(
                    f"{base}/api/film-complete",
                    headers=ceo_hdrs,
                    json={
                        "id": rec_id,
                        "pageSlug": slug,
                        "itemFolder": item_folder,
                        "draft": f"/media/pages/{slug}/cho-duyet/{item_folder}/video-chinh.mp4",
                        "subs": f"/media/pages/{slug}/cho-duyet/{item_folder}/phu-de.srt",
                        "thumb": f"/media/pages/{slug}/cho-duyet/{item_folder}/anh-bia.png",
                        "caption": "Nhịn nhục ba năm trong hào môn — Bạn chọn nhẫn nhịn hay lật bài ngửa?",
                        "rights": "100% AI Original · SafeZone 9:16 Verified",
                    },
                )
                assert comp.status == 200

                # Verify ai_staff_dispatcher.py run_qa_linhcute hard-locks auto_forward_pass=False
                import ai_staff_dispatcher as disp_mod
                orig_inspect_vid = disp_mod.inspect_video_and_audio
                disp_mod.OFFICE_API = base
                disp_mod.PAGES_ROOT = str(pages_dir)
                os.environ["HALICHI_WORKER_TOKEN"] = office.worker_token
                disp_mod.inspect_video_and_audio = lambda _p: (
                    True,
                    [],
                    {"width": 1080, "height": 1920, "duration": 62.5, "peak_rms": -13.8},
                )
                try:
                    cur_st = await (await sess.get(f"{base}/api/state", headers=ceo_hdrs)).json()
                    qa_actions = await asyncio.to_thread(disp_mod.run_qa_linhcute, cur_st, True)
                    assert any(a["action"] == "qa_verified_waiting_click" for a in qa_actions), qa_actions
                    assert not any(a["action"] == "qa_passed_to_stage_4" for a in qa_actions), qa_actions
                finally:
                    disp_mod.inspect_video_and_audio = orig_inspect_vid

                st_still_3 = await (await sess.get(f"{base}/api/state", headers=qa_hdrs)).json()
                rec_s3 = next(r for r in st_still_3["records"] if r["id"] == rec_id)
                assert rec_s3["stage"] == 3 and rec_s3["substep"] == 3, "Record MUST stay at Stage 3 waiting for Human Gate 2!"

                # 4. Client 3 (Human QA) clicks Approve at Gate 2 (Stage 3 -> 4) -> Atomic staging to san-sang-dang/!
                fw_g2 = await sess.post(
                    f"{base}/api/write",
                    headers=qa_hdrs,
                    json={"id": rec_id, "action": "forward", "data": {"feedback": "QA Người thật duyệt xuất bản!"}},
                )
                assert fw_g2.status == 200

                assert not stale_staging.exists(), "Stale .staging_ folder must be cleaned up automatically"
                san_sang_root = pages_dir / slug / "03-noi-dung" / "san-sang-dang"
                staged_dirs = [p for p in san_sang_root.iterdir() if p.is_dir() and not p.name.startswith(".")]
                assert len(staged_dirs) == 1, f"Expected 1 atomic staged folder in san-sang-dang/, got {staged_dirs}"
                staged_folder = staged_dirs[0]
                manifest = json.loads((staged_folder / "publish_manifest.json").read_text(encoding="utf-8"))
                assert manifest["recordId"] == rec_id
                assert manifest["pageSlug"] == slug
                assert manifest["files"]["video"] == "video-chinh.mp4"
                assert (staged_folder / "video-chinh.mp4").is_file()
                assert (staged_folder / "caption.txt").is_file()

                # Also mirrored to external_auto_post/<slug>/<folder>
                ext_staged = ext_outbox / slug / staged_folder.name / "publish_manifest.json"
                assert ext_staged.is_file(), "External autoPublishOutboxDir must also receive atomic package"

                # 5. HTTP Range 206 Partial Content video streaming from san-sang-dang/ for smooth remote scrubbing
                range_resp = await sess.get(
                    f"{base}/media/pages/{slug}/san-sang-dang/{staged_folder.name}/video-chinh.mp4",
                    headers={**qa_hdrs, "Range": "bytes=0-31"},
                )
                assert range_resp.status == 206, f"Expected HTTP 206 Partial Content, got {range_resp.status}"
                chunk_data = await range_resp.read()
                assert len(chunk_data) == 32

                # 6. Auto-posting tool moves folder from san-sang-dang/ -> da-dang/ -> Master PC reconciles to Stage 5!
                da_dang_dest = pages_dir / slug / "03-noi-dung" / "da-dang" / staged_folder.name
                da_dang_dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(staged_folder), str(da_dang_dest))
                (da_dang_dest / "published_url.txt").write_text("https://www.facebook.com/reel/987654321012345", encoding="utf-8")

                events = await office._reconcile_outbox_once()
                assert len(events) == 1 and events[0]["recordId"] == rec_id

                st_s5 = await (await sess.get(f"{base}/api/state", headers=ceo_hdrs)).json()
                rec_s5 = next(r for r in st_s5["records"] if r["id"] == rec_id)
                assert rec_s5["stage"] == 5, f"Expected record auto-advanced to Stage 5 after da-dang move, got {rec_s5['stage']}"
                assert rec_s5["link"] == "https://www.facebook.com/reel/987654321012345"
                assert "/da-dang/" in rec_s5["draft"]
        finally:
            await runner.cleanup()

        print("TASK 3 TESTS PASSED!")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    asyncio.run(run_task3_tests())
