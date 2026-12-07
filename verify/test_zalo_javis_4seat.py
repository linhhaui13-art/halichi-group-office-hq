# language: Python 3.11, file: verify/test_zalo_javis_4seat.py, target: Windows 11
"""TDD Verification for v4.0: 4 Human Seats (Chu Tich, Linh CEO, CTO Vu, GDSX Tuan), Javis-OS Actionable Chat Hub, CTO Remote Ops & Zalo 3-Column UI."""
from __future__ import annotations

import asyncio
import os
import shutil
import sys
import tempfile
from pathlib import Path

from aiohttp import ClientSession, web

HQ_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = HQ_ROOT / "backend"
PUBLIC_DIR = HQ_ROOT / "public"
DOCS_DIR = HQ_ROOT / "docs"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import VirtualOfficeApp  # noqa: E402


async def run_v4_tests() -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="halichi_v4_javis_"))
    try:
        mem_dir = tmp_dir / "bo-nho"
        wiki_dir = tmp_dir / "tri-thuc"
        pages_dir = tmp_dir / "01-pages"
        shutil.copytree(HQ_ROOT / "bo-nho", mem_dir)
        shutil.copytree(HQ_ROOT / "tri-thuc", wiki_dir)
        pages_dir.mkdir(parents=True, exist_ok=True)

        port = 18844
        os.environ["HALICHI_DB_PATH"] = str(tmp_dir / "office_v4.db")
        os.environ["HALICHI_MEMORY_ROOT"] = str(mem_dir)
        os.environ["HALICHI_WIKI_ROOT"] = str(wiki_dir)
        os.environ["HALICHI_PAGES_ROOT"] = str(pages_dir)
        os.environ["HALICHI_AI_MODE"] = "offline"
        os.environ["HALICHI_DISABLE_MUSE"] = "1"
        os.environ["HALICHI_MUSE_AUTOCONNECT"] = "0"

        office = VirtualOfficeApp(port=port, hq_config_dir=str(tmp_dir))
        # 1. Verify 4-seat PINs including distinct ctoPin (Seat #3: Vu CTO)
        office.role_auth.update_role_pins(
            ceo_pin="111222",
            cto_pin="888999",
            producer_pin="333444",
            qa_pin="555666",
        )
        assert office.role_auth.verify_role_pin("888999") == "human_cto"
        assert office.role_auth.verify_role_pin("111222") == "human_ceo"
        assert office.role_auth.verify_role_pin("333444") == "human_producer"

        runner = web.AppRunner(office.create_web_app())
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", port)
        await site.start()
        base = f"http://127.0.0.1:{port}"

        try:
            async with ClientSession() as sess:
                def remote_hdrs(pin: str, tok: str = "") -> dict[str, str]:
                    h = {
                        "Host": f"100.88.10.20:{port}",
                        "Origin": f"http://100.88.10.20:{port}",
                        "X-Forwarded-For": "100.88.10.77",
                        "X-Halichi-Pin": pin,
                        "Content-Type": "application/json",
                    }
                    if tok:
                        h["X-Halichi-Token"] = tok
                    return h

                # Seat 2: Linh CEO (real human, full business gates, NOT root system architect)
                st_ceo = await (await sess.get(f"{base}/api/state", headers=remote_hdrs("111222"))).json()
                assert st_ceo["sessionHumanRole"] == "human_ceo"
                assert st_ceo.get("isRootArchitect") is False
                ceo_h = remote_hdrs("111222", st_ceo["sessionToken"])

                # Seat 3: CTO Vu (remote laptop, 100% ROOT architect authority!)
                st_cto = await (await sess.get(f"{base}/api/state", headers=remote_hdrs("888999"))).json()
                assert st_cto["sessionHumanRole"] == "human_cto"
                assert st_cto.get("isRootArchitect") is True
                cto_h = remote_hdrs("888999", st_cto["sessionToken"])

                # Seat 4: GDSX Tuan (Production Director)
                st_prod = await (await sess.get(f"{base}/api/state", headers=remote_hdrs("333444"))).json()
                assert st_prod["sessionHumanRole"] == "human_producer"
                assert st_prod.get("isRootArchitect") is False
                prod_h = remote_hdrs("333444", st_prod["sessionToken"])

                # 2. Verify /api/cto-ops is strictly locked to Seat 1 (Chu Tich) & Seat 3 (CTO Vu)
                assert (await sess.get(f"{base}/api/cto-ops", headers=cto_h)).status == 200
                assert (await sess.get(f"{base}/api/cto-ops", headers=prod_h)).status == 403
                assert (await sess.get(f"{base}/api/cto-ops", headers=ceo_h)).status == 403

                cto_status = await (await sess.post(f"{base}/api/cto-ops", headers=cto_h, json={"action": "status"})).json()
                assert cto_status["ok"] is True and "gitHead" in cto_status

                # 3. Verify Javis-OS Actionable Zalo Chat Hub (POST /api/chat/send)
                # 3a. GDSX Tuan assigns Minh via natural Zalo chat in Sảnh Chung ("hq") -> creates real record + Approval Card!
                chat_create = await (
                    await sess.post(
                        f"{base}/api/chat/send",
                        headers=prod_h,
                        json={
                            "channel": "hq",
                            "text": "@Minh lên ý tưởng Mẹ chồng giấu tờ di chúc dưới đáy hộp trà cho page VN Phim Gia Đình",
                        },
                    )
                ).json()
                assert chat_create["ok"] is True
                created_id = chat_create.get("toolResult", {}).get("recordId")
                assert created_id and created_id.startswith("HL-"), f"Expected real HL- record created from chat, got {chat_create}"
                assert any(m.get("actionCard", {}).get("recordId") == created_id for m in chat_create.get("replies", []))

                # News channel exclusion in chat tool
                bad_news = await (
                    await sess.post(
                        f"{base}/api/chat/send",
                        headers=prod_h,
                        json={"channel": "hq", "text": "@Minh lên ý tưởng bản tin cho page tin-nay-nghia-la-gi"},
                    )
                ).json()
                assert not bad_news.get("toolResult", {}).get("recordId"), "Must never create record for tin-nay-nghia-la-gi"

                # 3b. GDSX Tuan tries to approve Gate 1 via chat -> denied; Linh CEO approves via chat -> advances Stage 1 -> 2!
                deny_prod = await (
                    await sess.post(
                        f"{base}/api/chat/send",
                        headers=prod_h,
                        json={"channel": "hq", "text": f"duyệt {created_id}"},
                    )
                ).json()
                assert deny_prod.get("toolResult", {}).get("executed") is False

                ok_ceo = await (
                    await sess.post(
                        f"{base}/api/chat/send",
                        headers=ceo_h,
                        json={"channel": "hq", "text": f"duyệt {created_id}"},
                    )
                ).json()
                assert ok_ceo.get("toolResult", {}).get("executed") is True
                st_after_approve = await (await sess.get(f"{base}/api/state", headers=cto_h)).json()
                rec_after = next(r for r in st_after_approve["records"] if r["id"] == created_id)
                assert rec_after["stage"] == 2, f"Expected stage 2 after chat approval, got {rec_after['stage']}"

                # 3c. GDSX Tuan asks @Kiên (renamed AI cameraman) in chat to enqueue video render!
                hold_ev = asyncio.Event()

                async def fake_spawn(_rid: str, _fb: bool) -> int:
                    await hold_ev.wait()
                    return 0

                office.render_queue.spawn_fn = fake_spawn
                rq_chat = await (
                    await sess.post(
                        f"{base}/api/chat/send",
                        headers=prod_h,
                        json={"channel": "hq", "text": f"@Kiên quay video bài {created_id}"},
                    )
                ).json()
                assert rq_chat.get("toolResult", {}).get("tool") == "enqueue_render"
                assert rq_chat.get("toolResult", {}).get("executed") is True
                hold_ev.set()
                await asyncio.sleep(0.05)

                # 3d. CTO Vu teaches Hanh a permanent memory rule directly in Zalo chat!
                teach_res = await (
                    await sess.post(
                        f"{base}/api/chat/send",
                        headers=cto_h,
                        json={"channel": "dm:hanh", "text": "@Hạnh ghi nhớ câu thoại mở màn cấm vượt quá 14 từ"},
                    )
                ).json()
                assert teach_res.get("toolResult", {}).get("tool") == "teach_memory"
                assert teach_res.get("toolResult", {}).get("executed") is True
                hanh_doc = office.memory.get_doc("rieng", "hanh")
                assert "14 từ" in hanh_doc["rawMarkdown"]

                # 3e. CTO slash command /status works for CTO Vu, blocked for GDSX Tuan
                slash_cto = await (
                    await sess.post(f"{base}/api/chat/send", headers=cto_h, json={"channel": "hq", "text": "/status"})
                ).json()
                assert slash_cto.get("toolResult", {}).get("tool") == "cto_status"
                assert slash_cto.get("toolResult", {}).get("executed") is True

                slash_prod = await (
                    await sess.post(f"{base}/api/chat/send", headers=prod_h, json={"channel": "hq", "text": "/status"})
                ).json()
                assert slash_prod.get("toolResult", {}).get("executed") is False
        finally:
            await runner.cleanup()

        # 4. Verify Frontend Zalo 3-Column Workspace, Non-colliding AI Personas, CTO-only Console Button & Docs Parity
        idx_html = (PUBLIC_DIR / "index.html").read_text(encoding="utf-8")
        app_js = (PUBLIC_DIR / "app.js").read_text(encoding="utf-8")

        for req_id in ('id="zaloWorkspace"', 'id="zaloSidebar"', 'id="zaloChatPane"', 'id="zaloPinPane"', 'id="viewSwitchSeg"', 'id="ctoConsoleBtn"'):
            assert req_id in idx_html, f"Missing {req_id} in public/index.html"

        for persona_lbl in ("Trợ lý Điều phối AI", "Kiên Quay AI", "Đức Đạo diễn 180°", "Sảnh Điều Hành Chung"):
            assert persona_lbl in app_js, f"Missing persona/channel '{persona_lbl}' in public/app.js"

        assert "isRootArchitect" in app_js, "public/app.js must gate CTO console visibility strictly on isRootArchitect"

        for fname in ("index.html", "app.js", "v2-studio.js", "style.css", "v2-studio.css"):
            assert (PUBLIC_DIR / fname).read_text(encoding="utf-8") == (DOCS_DIR / fname).read_text(encoding="utf-8"), (
                f"docs/{fname} out of sync with public/{fname}"
            )

        print("ZALO + JAVIS-OS + 4-SEAT WORKSPACE TESTS PASSED!")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    asyncio.run(run_v4_tests())
