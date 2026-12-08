# language: Python 3.11, file: verify/test_auto_ai_gate_prereview.py, target: Windows 11
"""TDD Verification: Automatic Round-1 AI Pre-Review across ALL 3 Human Gates (Trạm 2, Trạm 4, Trạm 6)."""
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
from core.gate_prereview import (  # noqa: E402
    build_gate1_ai_review,
    build_gate2_ai_review,
    build_gate3_ai_review,
)


async def run_gate_prereview_tests() -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="halichi_gate_r1_"))
    prev_env = {
        k: os.environ.get(k)
        for k in (
            "HALICHI_DB_PATH",
            "HALICHI_MEMORY_ROOT",
            "HALICHI_WIKI_ROOT",
            "HALICHI_PAGES_ROOT",
            "HALICHI_AI_MODE",
            "HALICHI_DISABLE_MUSE",
            "HALICHI_MUSE_AUTOCONNECT",
            "HALICHI_FORCE_AUTO_GATE_REVIEW",
        )
    }
    try:
        mem_dir = tmp_dir / "bo-nho"
        wiki_dir = tmp_dir / "tri-thuc"
        pages_dir = tmp_dir / "01-pages"
        shutil.copytree(HQ_ROOT / "bo-nho", mem_dir)
        shutil.copytree(HQ_ROOT / "tri-thuc", wiki_dir)
        pages_dir.mkdir(parents=True, exist_ok=True)

        port = 18846
        os.environ["HALICHI_DB_PATH"] = str(tmp_dir / "office_gate_r1.db")
        os.environ["HALICHI_MEMORY_ROOT"] = str(mem_dir)
        os.environ["HALICHI_WIKI_ROOT"] = str(wiki_dir)
        os.environ["HALICHI_PAGES_ROOT"] = str(pages_dir)
        os.environ["HALICHI_AI_MODE"] = "offline"
        os.environ["HALICHI_DISABLE_MUSE"] = "1"
        os.environ["HALICHI_MUSE_AUTOCONNECT"] = "0"
        os.environ.pop("HALICHI_FORCE_AUTO_GATE_REVIEW", None)

        office = VirtualOfficeApp(port=port, hq_config_dir=str(tmp_dir))
        runner = web.AppRunner(office.create_web_app())
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", port)
        await site.start()
        base = f"http://127.0.0.1:{port}"

        try:
            async with ClientSession() as sess:
                st0 = await (await sess.get(f"{base}/api/state", headers={"Origin": base})).json()
                hdrs = {
                    "Origin": base,
                    "Content-Type": "application/json",
                    "X-Halichi-Token": st0["sessionToken"],
                }
                sw = await (await sess.post(f"{base}/api/session", headers=hdrs, json={"actor": "owner"})).json()
                assert sw.get("ok") is True and sw.get("actor") == "owner"

                async def get_rec(rid: str) -> dict:
                    st = await (await sess.get(f"{base}/api/state", headers=hdrs)).json()
                    return next(r for r in st["records"] if r["id"] == rid)

                async def write_rec(payload: dict) -> dict:
                    resp = await sess.post(f"{base}/api/write", headers=hdrs, json=payload)
                    assert resp.status == 200, f"/api/write failed {resp.status}: {await resp.text()}"
                    return await resp.json()

                # 1. GATE 1 via Zalo Chat (create_film_brief -> Stage 1 with automatic Round-1 PASS)
                chat_res = await (
                    await sess.post(
                        f"{base}/api/chat/send",
                        headers=hdrs,
                        json={
                            "channel": "hq",
                            "text": "@Minh lên ý tưởng Con dâu giấu sổ tiết kiệm dưới hộp bánh trung thu cho page VN Phim Gia Đình",
                        },
                    )
                ).json()
                assert chat_res["ok"] is True
                chat_rid = chat_res["toolResult"]["recordId"]
                rec_chat = await get_rec(chat_rid)
                assert rec_chat["stage"] == 1, f"Gate 1 must wait for human click, got stage={rec_chat['stage']}"
                g1_chat = rec_chat.get("aiGateReview")
                assert isinstance(g1_chat, dict) and g1_chat["gate"] == 1, f"Missing Gate 1 AI review: {g1_chat}"
                assert g1_chat["status"] == "PASS", f"Expected PASS for clean family concept, got {g1_chat}"
                assert g1_chat["reviewer"] == "Trợ lý Điều phối AI"
                assert len(g1_chat.get("checks") or []) >= 3

                # 2. GATE 1 via /api/write (Stage 0 -> Stage 1) with BKT risky term -> WARN, then edit -> PASS, then forward -> clears review
                r_create = await write_rec(
                    {
                        "action": "create",
                        "kind": "key",
                        "data": {
                            "title": "Việt | Phim ngắn | Cờ bạc online phá nát gia đình | Tập 01",
                            "market": "Việt Nam",
                            "page": "VN Phim Gia Đình",
                            "notes": "Mở màn 3 giây chồng đánh cờ bạc thua sạch tiền cưới.",
                        },
                    }
                )
                bkt_rid = r_create["id"]
                rec0 = await get_rec(bkt_rid)
                assert rec0["stage"] == 0

                await write_rec(
                    {
                        "action": "forward",
                        "id": bkt_rid,
                        "revision": rec0["rev"],
                        "data": {"feedback": "Chuyển Trạm 2 để AI duyệt vòng 1"},
                    }
                )
                rec_s1 = await get_rec(bkt_rid)
                assert rec_s1["stage"] == 1, "Must remain at Stage 1 waiting for human approval"
                assert rec_s1["aiGateReview"]["gate"] == 1
                assert rec_s1["aiGateReview"]["status"] == "WARN", f"Expected BKT WARN, got {rec_s1['aiGateReview']}"
                assert rec_s1["aiGateReview"]["checks"][0]["ok"] is False

                # Save clean edit at Stage 1 -> automatically re-evaluates to PASS
                await write_rec(
                    {
                        "action": "save",
                        "id": bkt_rid,
                        "revision": rec_s1["rev"],
                        "data": {
                            "title": "Việt | Phim ngắn | Tờ giấy vay nợ dưới gầm bàn ăn | Tập 01",
                            "notes": "Mở màn 3 giây người vợ hất chiếc khăn bàn để lộ tập giấy vay nợ ký tên anh chồng.",
                        },
                    }
                )
                rec_s1_clean = await get_rec(bkt_rid)
                assert rec_s1_clean["aiGateReview"]["status"] == "PASS"

                # Human approves Stage 1 -> Stage 2 -> clears stale Gate 1 review
                await write_rec(
                    {
                        "action": "forward",
                        "id": bkt_rid,
                        "revision": rec_s1_clean["rev"],
                        "data": {"feedback": "Sếp duyệt vòng cuối vào xưởng"},
                    }
                )
                rec_s2 = await get_rec(bkt_rid)
                assert rec_s2["stage"] == 2
                assert rec_s2.get("aiGateReview") is None

                # 3. GATE 2 (Stage 3 QA) unit & safety verification
                g2_pass = build_gate2_ai_review(
                    passed=True,
                    metrics={"width": 1080, "height": 1920, "duration": 72.5, "peak_rms": 4200},
                    cue_count=20,
                    issues=[],
                )
                assert g2_pass["gate"] == 2 and g2_pass["status"] == "PASS"
                assert len(g2_pass["checks"]) == 4 and all(c["ok"] for c in g2_pass["checks"])

                g2_fail = build_gate2_ai_review(
                    passed=False,
                    metrics={"width": 1080, "height": 1920, "duration": 65.0, "peak_rms": 3000},
                    cue_count=0,
                    issues=["Thiếu phụ đề .SRT chuẩn"],
                )
                assert g2_fail["gate"] == 2 and g2_fail["status"] == "WARN"
                assert g2_fail["checks"][2]["ok"] is False

                # Advance record Stage 2 -> Stage 3 (save Gate 2 PASS card like An & Linh Cute)
                await write_rec(
                    {
                        "action": "forward",
                        "id": bkt_rid,
                        "revision": rec_s2["rev"],
                        "data": {"feedback": "Hoàn tất 5 khâu đẩy QA", "substep": 4},
                    }
                )
                rec_s3 = await get_rec(bkt_rid)
                assert rec_s3["stage"] == 3

                await write_rec(
                    {
                        "action": "save",
                        "id": bkt_rid,
                        "revision": rec_s3["rev"],
                        "data": {"substep": 3, "aiGateReview": g2_pass},
                    }
                )
                rec_s3_qa = await get_rec(bkt_rid)
                assert rec_s3_qa["stage"] == 3
                assert rec_s3_qa["aiGateReview"]["gate"] == 2
                assert rec_s3_qa["aiGateReview"]["status"] == "PASS"

                # Human approves Stage 3 -> Stage 4 -> Stage 5 -> Stage 6
                await write_rec(
                    {
                        "action": "forward",
                        "id": bkt_rid,
                        "revision": rec_s3_qa["rev"],
                        "data": {"feedback": "Sếp duyệt đăng"},
                    }
                )
                rec_s4 = await get_rec(bkt_rid)
                assert rec_s4["stage"] == 4
                assert rec_s4.get("aiGateReview") is None

                await write_rec(
                    {
                        "action": "forward",
                        "id": bkt_rid,
                        "revision": rec_s4["rev"],
                        "data": {"fbLink": "https://fb.com/reel/123456"},
                    }
                )
                rec_s5 = await get_rec(bkt_rid)
                assert rec_s5["stage"] == 5

                # 4. GATE 3 (Stage 5 -> Stage 6) automatic 72h Round-1 AI Pre-Review
                await write_rec(
                    {
                        "action": "forward",
                        "id": bkt_rid,
                        "revision": rec_s5["rev"],
                        "data": {"v24": 42000, "e24": 3900, "v72": 150000, "e72": 18000},
                    }
                )
                rec_s6 = await get_rec(bkt_rid)
                assert rec_s6["stage"] == 6
                assert not rec_s6.get("decision"), "AI must never auto-close Gate 3 decision"
                g3 = rec_s6.get("aiGateReview")
                assert isinstance(g3, dict) and g3["gate"] == 3, f"Missing Gate 3 AI review: {g3}"
                assert g3["status"] == "PASS"
                assert g3["recommendedDecision"] == "Làm tiếp", f"Expected Làm tiếp for 150k views, got {g3}"
                assert "Tập 02" in g3["suggestedNextTitle"]
                assert len(g3.get("suggestedDirection") or "") > 10

                # Update Stage 6 to v72 = 0 -> automatically switches recommendation to Dừng (WARN)
                await write_rec(
                    {
                        "action": "save",
                        "id": bkt_rid,
                        "revision": rec_s6["rev"],
                        "data": {"v72": 0, "e72": 0},
                    }
                )
                rec_s6_zero = await get_rec(bkt_rid)
                g3_zero = rec_s6_zero["aiGateReview"]
                assert g3_zero["status"] == "WARN"
                assert g3_zero["recommendedDecision"] == "Dừng"

                # 5. Live auto-QA trigger safety check when HALICHI_FORCE_AUTO_GATE_REVIEW=1
                # Moving a bare Stage 2 record (no MP4) to Stage 3 fires _trigger_gate2_qa_bg -> An QA returns it to Stage 2!
                os.environ["HALICHI_FORCE_AUTO_GATE_REVIEW"] = "1"
                r_bare = await write_rec(
                    {
                        "action": "create",
                        "kind": "key",
                        "data": {
                            "title": "Việt | Phim ngắn | Kiểm tra tự động Trạm 4 | Tập 01",
                            "market": "Việt Nam",
                            "page": "VN Phim Gia Đình",
                            "notes": "Mở màn 3 giây chiếc ly vỡ trên sàn gạch trắng.",
                        },
                    }
                )
                bare_id = r_bare["id"]
                for step_note in ("Đẩy Trạm 2", "Duyệt vào Trạm 3", "Đẩy Trạm 4 test Auto QA"):
                    cur = await get_rec(bare_id)
                    await write_rec(
                        {
                            "action": "forward",
                            "id": bare_id,
                            "revision": cur["rev"],
                            "data": {"feedback": step_note},
                        }
                    )
                rec_bare_s3 = await get_rec(bare_id)
                assert rec_bare_s3["stage"] == 3

                bounced = False
                for _ in range(40):
                    await asyncio.sleep(0.25)
                    rec_chk = await get_rec(bare_id)
                    if rec_chk["stage"] == 2:
                        bounced = True
                        break
                assert bounced, "Expected automatic Gate 2 QA background trigger to return missing-MP4 Stage 3 film to Stage 2"

                # 5b. Verify In-App User Manual (/api/guide + static /huong-dan/*.png)
                g_resp = await sess.get(f"{base}/api/guide", headers=hdrs)
                assert g_resp.status == 200, f"/api/guide returned {g_resp.status}"
                g_json = await g_resp.json()
                assert g_json.get("ok") is True
                md = g_json.get("markdown") or ""
                assert "CẨM NANG SỬ DỤNG VĂN PHÒNG ẢO" in md
                assert "(/huong-dan/03-ngan-chi-tiet-tap-phim.png)" in md
                img_resp = await sess.get(f"{base}/huong-dan/03-ngan-chi-tiet-tap-phim.png")
                assert img_resp.status == 200 and img_resp.content_type == "image/png"

            # 6. Verify UI wiring & public/docs parity
            pub_html = (PUBLIC_DIR / "index.html").read_text(encoding="utf-8")
            doc_html = (DOCS_DIR / "index.html").read_text(encoding="utf-8")
            assert pub_html == doc_html and 'id="guideDrawerBtn"' in pub_html
            pub_js = (PUBLIC_DIR / "app.js").read_text(encoding="utf-8")
            doc_js = (DOCS_DIR / "app.js").read_text(encoding="utf-8")
            pub_css = (PUBLIC_DIR / "style.css").read_text(encoding="utf-8")
            doc_css = (DOCS_DIR / "style.css").read_text(encoding="utf-8")
            assert pub_js == doc_js, "public/app.js and docs/app.js out of sync"
            assert pub_css == doc_css, "public/style.css and docs/style.css out of sync"
            assert "renderAiGateReviewBox" in pub_js
            assert "AI DUYỆT VÒNG 1" in pub_js
            assert ".ai-r1-card" in pub_css

            # Direct unit check for excluded news page at Gate 1
            g1_news = build_gate1_ai_review({"title": "Tin nóng hôm nay", "page": "tin-nay-nghia-la-gi", "notes": "Bản tin tổng hợp nhanh"})
            assert g1_news["status"] == "WARN" and g1_news["checks"][0]["ok"] is False

            # Direct unit check for Gate 3 with only 24h metrics
            g3_24 = build_gate3_ai_review({"id": "X1", "title": "Việt | Phim | Demo | Tập 02", "page": "VN Phim Gia Đình", "v24": 5500, "e24": 600}, [])
            assert g3_24["gate"] == 3 and g3_24["recommendedDecision"] == "Làm tiếp" and "Tập 03" in g3_24["suggestedNextTitle"]

            print("ALL AUTOMATIC ROUND-1 AI GATE PRE-REVIEW TESTS PASSED!")
            await asyncio.sleep(0.3)
        finally:
            await runner.cleanup()
    finally:
        for k, v in prev_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    asyncio.run(run_gate_prereview_tests())
