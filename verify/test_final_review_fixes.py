# language: Python 3.11, file: verify/test_final_review_fixes.py, target: Windows 11
"""TDD Verification for Final Whole-Branch Review Fixes (#1..#11 Critical & Important findings)."""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

from aiohttp import ClientSession, web

HQ_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = HQ_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import VirtualOfficeApp  # noqa: E402
from core.outbox_publisher import cleanup_all_staging_dirs, stage_approved_package_atomic  # noqa: E402


async def run_final_review_tests() -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="halichi_final_fix_"))
    try:
        # --- Test F1 & F7 (Unit): Split-brain read/write roots, missing video-chinh.mp4 guard, & safe parallel .staging_ ---
        read_pages = tmp_dir / "ext_01_pages"
        write_pages = tmp_dir / "local_out_pages"
        slug = "vn-phim-gia-dinh"
        item_f = "20261205_HL-SPLIT1"
        src_ext = read_pages / slug / "03-noi-dung" / "cho-duyet" / item_f
        src_ext.mkdir(parents=True, exist_ok=True)
        (src_ext / "anh-bia.png").write_bytes(b"PNGDATA" * 1000)

        # Missing video-chinh.mp4 must raise ValueError instead of silently writing bogus manifest!
        try:
            stage_approved_package_atomic(
                record={"id": "HL-SPLIT1", "page": "VN Phim Gia Đình", "pageSlug": slug, "itemFolder": item_f},
                pages_root=str(write_pages),
                scheduled_iso="2026-12-05T19:30",
                caption_text="Test",
                pinned_comment="Pin",
                hashtags=["#test"],
                approved_by="human_qa",
                fallback_read_roots=[str(read_pages)],
            )
            raise AssertionError("Expected ValueError when video-chinh.mp4 is missing")
        except ValueError:
            pass

        (src_ext / "video-chinh.mp4").write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"M" * 4096)
        (src_ext / "phu-de.srt").write_text("1\n00:00:00,100 --> 00:00:02,000\nAlo\n", encoding="utf-8")

        # Create a fresh parallel .staging_OTHER_LIVE (must NOT be deleted) and an old .staging_OLD (mtime -2000s, MUST be deleted)
        san_dir = write_pages / slug / "03-noi-dung" / "san-sang-dang"
        live_stg = san_dir / ".staging_OTHER_LIVE"
        old_stg = san_dir / ".staging_OLD_STALE"
        live_stg.mkdir(parents=True, exist_ok=True)
        old_stg.mkdir(parents=True, exist_ok=True)
        old_ts = time.time() - 2000
        os.utime(old_stg, (old_ts, old_ts))

        st_res = stage_approved_package_atomic(
            record={"id": "HL-SPLIT1", "page": "VN Phim Gia Đình", "pageSlug": slug, "itemFolder": item_f},
            pages_root=str(write_pages),
            scheduled_iso="2026-12-05T19:30",
            caption_text="Test",
            pinned_comment="Pin",
            hashtags=["#test"],
            approved_by="human_qa",
            fallback_read_roots=[str(read_pages)],
        )
        assert st_res["staged"] is True, "Must resolve src_dir from fallback_read_roots (split-brain fix)"
        assert live_stg.exists(), "Active parallel .staging_OTHER_LIVE must NOT be wiped mid-copy"
        assert not old_stg.exists(), "Stale .staging_OLD_STALE (>15m) must be cleaned"

        # Startup cleanup wipes all leftover .staging_* after power cut
        cleaned_cnt = cleanup_all_staging_dirs(str(write_pages))
        assert cleaned_cnt >= 1 and not live_stg.exists()

        # --- Full Server Security, Role Escalation, PIN Revocation, Queue Status, CLI submit-plan & Telegram Gate 2 ---
        mem_dir = tmp_dir / "bo-nho"
        wiki_dir = tmp_dir / "tri-thuc"
        pages_dir = tmp_dir / "01-pages"
        shutil.copytree(HQ_ROOT / "bo-nho", mem_dir)
        shutil.copytree(HQ_ROOT / "tri-thuc", wiki_dir)
        pages_dir.mkdir(parents=True, exist_ok=True)

        db_path = tmp_dir / "office_final.db"
        port = 18821
        os.environ["HALICHI_DB_PATH"] = str(db_path)
        os.environ["HALICHI_MEMORY_ROOT"] = str(mem_dir)
        os.environ["HALICHI_WIKI_ROOT"] = str(wiki_dir)
        os.environ["HALICHI_PAGES_ROOT"] = str(pages_dir)
        os.environ["HALICHI_AI_MODE"] = "offline"
        os.environ["HALICHI_DISABLE_MUSE"] = "1"
        os.environ["HALICHI_MUSE_AUTOCONNECT"] = "0"

        office = VirtualOfficeApp(port=port, hq_config_dir=str(tmp_dir))
        office.role_auth.update_role_pins(ceo_pin="111999", producer_pin="222888", qa_pin="333777")
        office.tunnel.update_settings(require_pin=True, access_pin="999000")

        runner = web.AppRunner(office.create_web_app())
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", port)
        await site.start()
        base = f"http://127.0.0.1:{port}"

        try:
            async with ClientSession() as sess:
                def mk_hdrs(pin: str, tok: str = "") -> dict[str, str]:
                    h = {
                        "Host": f"100.88.10.20:{port}",
                        "Origin": f"http://100.88.10.20:{port}",
                        "X-Forwarded-For": "100.88.10.55",
                        "X-Halichi-Pin": pin,
                        "Content-Type": "application/json",
                    }
                    if tok:
                        h["X-Halichi-Token"] = tok
                    return h

                st_v = await (await sess.get(f"{base}/api/state", headers=mk_hdrs("999000"))).json()
                viewer_hdrs = mk_hdrs("999000", st_v["sessionToken"])

                st_p = await (await sess.get(f"{base}/api/state", headers=mk_hdrs("222888"))).json()
                prod_tok = st_p["sessionToken"]
                prod_hdrs = mk_hdrs("222888", prod_tok)

                st_q = await (await sess.get(f"{base}/api/state", headers=mk_hdrs("333777"))).json()
                qa_hdrs = mk_hdrs("333777", st_q["sessionToken"])

                st_c = await (await sess.get(f"{base}/api/state", headers=mk_hdrs("111999"))).json()
                ceo_hdrs = mk_hdrs("111999", st_c["sessionToken"])

                # F2: Block privilege escalation via /api/ai-staff/run
                for h in (viewer_hdrs, prod_hdrs, qa_hdrs):
                    r_esc = await sess.post(
                        f"{base}/api/ai-staff/run",
                        headers=h,
                        json={"mode": "room", "room": 0, "autoCeo": True},
                    )
                    assert r_esc.status == 403, f"Expected 403 on ai-staff/run room 0 autoCeo, got {r_esc.status}"
                assert (await sess.post(f"{base}/api/ai-staff/run", headers=prod_hdrs, json={"mode": "room", "room": 3})).status == 403
                assert (await sess.post(f"{base}/api/ai-staff/run", headers=qa_hdrs, json={"mode": "room", "room": 2})).status == 403

                # F3: Block direct REST API bypasses
                assert (await sess.post(f"{base}/api/write", headers=viewer_hdrs, json={"action": "create", "kind": "key", "data": {"title": "Hack"}})).status == 403
                assert (await sess.post(f"{base}/api/write", headers=qa_hdrs, json={"action": "create", "kind": "key", "data": {"title": "QA tạo chui"}})).status == 403
                assert (await sess.post(f"{base}/api/write", headers=prod_hdrs, json={"action": "seed_room", "room": 4})).status == 403
                assert (await sess.post(f"{base}/api/hub", headers=viewer_hdrs, json={"action": "del_page", "id": "pg-1"})).status == 403
                assert (await sess.post(f"{base}/api/radar-scan", headers=viewer_hdrs, json={"action": "run"})).status == 403
                assert (
                    await sess.post(
                        f"{base}/api/memory/write",
                        headers=qa_hdrs,
                        json={"tier": "chung", "target": "chi-dao-chu-du-an", "mode": "append", "rule": "QA ghi đè chung"},
                    )
                ).status == 403

                # Create real key via Producer -> CEO approves Gate 1 -> Stage 2
                cr = await (
                    await sess.post(
                        f"{base}/api/write",
                        headers=prod_hdrs,
                        json={"action": "create", "kind": "key", "data": {"title": "Việt | Test Final Fix", "market": "Việt Nam", "page": "VN Phim Gia Đình"}},
                    )
                ).json()
                rid = cr["id"]
                assert (await sess.post(f"{base}/api/render-queue", headers=prod_hdrs, json={"action": "enqueue", "id": rid})).status == 400  # Still Stage 0!
                await sess.post(f"{base}/api/write", headers=prod_hdrs, json={"id": rid, "action": "forward", "data": {}})  # 0 -> 1
                await sess.post(f"{base}/api/write", headers=ceo_hdrs, json={"id": rid, "action": "forward", "data": {}, "noMuse": True})  # 1 -> 2

                # QA cannot save/edit Stage 2 script, and cannot trigger Muse!
                assert (await sess.post(f"{base}/api/write", headers=qa_hdrs, json={"id": rid, "action": "save", "data": {"script": "QA sửa trộm"}})).status == 403
                assert (await sess.post(f"{base}/api/film-trigger", headers=qa_hdrs, json={"id": rid})).status == 403

                # F9: CLI submit-plan from Producer updates Stage 2 filmPlan & script
                plan_fp = tmp_dir / "plan_test.json"
                plan_fp.write_text(
                    json.dumps(
                        {
                            "caption": "Câu mở màn nắn từ Antigravity Máy Con 2",
                            "scenes": [{"idx": 1, "speaker": "Con dâu", "dialogue": "Mẹ nhìn kỹ tờ giấy này đi!"}],
                        },
                        ensure_ascii=False,
                    ),
                    encoding="utf-8",
                )
                cfg_p = tmp_dir / "cli_prod.json"
                p_conn = await asyncio.create_subprocess_exec(
                    sys.executable, str(BACKEND_DIR / "hq_remote_cli.py"),
                    "connect", "--url", base, "--pin", "222888", "--config", str(cfg_p),
                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
                )
                await p_conn.communicate()
                # Override Host/Forwarded not needed on localhost connect? Wait: on localhost without X-Forwarded-For, connect gets pin_role="human_producer"!
                p_sub = await asyncio.create_subprocess_exec(
                    sys.executable, str(BACKEND_DIR / "hq_remote_cli.py"),
                    "--config", str(cfg_p), "submit-plan", "--id", rid, "--plan-file", str(plan_fp), "--no-muse",
                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
                )
                sub_out, sub_err = await p_sub.communicate()
                assert p_sub.returncode == 0, f"submit-plan failed: {sub_err.decode()} {sub_out.decode()}"

                # F8: Second queued render shows waiting status even at pos == 1 when 1 job is running!
                gate_hold = asyncio.Event()

                async def hold_worker(_r: str, _fb: bool) -> int:
                    await gate_hold.wait()
                    return 0

                office.render_queue.spawn_fn = hold_worker
                cr2 = await (
                    await sess.post(
                        f"{base}/api/write",
                        headers=prod_hdrs,
                        json={"action": "create", "kind": "key", "data": {"title": "Việt | Phim số 2", "market": "Việt Nam", "page": "VN Phim Gia Đình"}},
                    )
                ).json()
                rid2 = cr2["id"]
                await sess.post(f"{base}/api/write", headers=prod_hdrs, json={"id": rid2, "action": "forward", "data": {}})
                await sess.post(f"{base}/api/write", headers=ceo_hdrs, json={"id": rid2, "action": "forward", "data": {}, "noMuse": True})

                await sess.post(f"{base}/api/render-queue", headers=prod_hdrs, json={"action": "enqueue", "id": rid})
                await asyncio.sleep(0.05)  # rid is now 'running'
                await sess.post(f"{base}/api/render-queue", headers=prod_hdrs, json={"action": "enqueue", "id": rid2})
                st_qcheck = await (await sess.get(f"{base}/api/state", headers=prod_hdrs)).json()
                rec2_now = next(r for r in st_qcheck["records"] if r["id"] == rid2)
                assert rec2_now.get("autoJobStatus") == "queued" and "⏳" in str(rec2_now.get("autoJobMsg") or ""), rec2_now
                gate_hold.set()
                await asyncio.sleep(0.08)

                # Move rid to Stage 3 -> Producer blocked from saving Stage 3!
                await sess.post(f"{base}/api/write", headers=prod_hdrs, json={"id": rid, "action": "forward", "data": {}})
                assert (await sess.post(f"{base}/api/write", headers=prod_hdrs, json={"id": rid, "action": "save", "data": {"feedback": "Sửa trộm QA"}})).status == 403

                # F10: Linh Cute skips already-verified substep==3 cards; Telegram approve3 honors autoAdvanceStage4To5
                await sess.post(f"{base}/api/write", headers=qa_hdrs, json={"id": rid, "action": "substep", "data": {"substep": 3, "stepName": "Chờ người thật"}})
                import ai_staff_dispatcher as disp_mod
                disp_mod.OFFICE_API = base
                os.environ["HALICHI_WORKER_TOKEN"] = office.worker_token
                st_s3 = await (await sess.get(f"{base}/api/state", headers=ceo_hdrs)).json()
                rev_before = next(r for r in st_s3["records"] if r["id"] == rid)["rev"]
                qa_acts = await asyncio.to_thread(disp_mod.run_qa_linhcute, st_s3, False)
                assert qa_acts == [], f"Linh Cute must skip substep==3 cards, got {qa_acts}"
                st_s3_after = await (await sess.get(f"{base}/api/state", headers=ceo_hdrs)).json()
                assert next(r for r in st_s3_after["records"] if r["id"] == rid)["rev"] == rev_before

                # F6: CEO switches actor to 'vu' -> STILL retains full CEO access to /api/server-access & /api/scheduler!
                sw_ceo_vu = await sess.post(f"{base}/api/session", headers=ceo_hdrs, json={"actor": "vu"})
                assert sw_ceo_vu.status == 200
                acc_still_ceo = await (await sess.get(f"{base}/api/server-access", headers=ceo_hdrs)).json()
                assert acc_still_ceo["ceoPin"] == "111999", "human_ceo viewing as 'vu' must still see PINs"
                assert (
                    await sess.post(f"{base}/api/server-access", headers=ceo_hdrs, json={"autoAdvanceStage4To5": True})
                ).status == 200

                # Telegram approve3 with autoAdvanceStage4To5=True advances Stage 3 -> 5!
                ok_tg3, _ = await office._handle_telegram_callback("approve3", rid, "owner")
                assert ok_tg3 is True
                st_after_tg3 = await (await sess.get(f"{base}/api/state", headers=ceo_hdrs)).json()
                assert next(r for r in st_after_tg3["records"] if r["id"] == rid)["stage"] == 5

                # F4: Reverse tunnel PIN collision rejected + Rotating producerPin revokes old prod_tok immediately!
                tun_coll = await sess.post(f"{base}/api/tunnel", headers=ceo_hdrs, json={"action": "save", "accessPin": "111999"})
                assert tun_coll.status == 400, f"Tunnel PIN colliding with Role PIN must fail 400, got {tun_coll.status}"

                rot_res = await sess.post(f"{base}/api/server-access", headers=ceo_hdrs, json={"producerPin": "222555"})
                assert rot_res.status == 200
                # Old producerPin ("222888") rejected with 401
                assert (await sess.get(f"{base}/api/state", headers=prod_hdrs)).status == 401
                # Even if attacker uses public viewer tunnel PIN ("999000") + old prod_tok, session was downgraded/revoked -> 403 on write!
                hijack_hdrs = mk_hdrs("999000", prod_tok)
                assert (
                    await sess.post(
                        f"{base}/api/write",
                        headers=hijack_hdrs,
                        json={"action": "create", "kind": "key", "data": {"title": "Hijack"}},
                    )
                ).status in (401, 403)
        finally:
            await runner.cleanup()

        # F5 & F11: Static verification of public/app.js role sync & Cai-Tu-Khoi-Dong-May-Chu.bat
        app_js = (HQ_ROOT / "public" / "app.js").read_text(encoding="utf-8")
        docs_app_js = (HQ_ROOT / "docs" / "app.js").read_text(encoding="utf-8")
        assert "sessionHumanRole" in app_js, "public/app.js must enforce sessionHumanRole in UI"
        assert app_js == docs_app_js, "docs/app.js must match public/app.js"

        bat_txt = (HQ_ROOT / "Cai-Tu-Khoi-Dong-May-Chu.bat").read_text(encoding="utf-8")
        for raw_ln in bat_txt.splitlines():
            assert not raw_ln.strip().startswith("Start-Process "), "Bare PowerShell Start-Process in .bat fails in cmd.exe"

        print("ALL FINAL REVIEW FIXES VERIFIED (F1..F11)!")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    asyncio.run(run_final_review_tests())
