# language: Python 3.11, file: verify/test_phase2_proofs.py, target: Windows 11
"""End-to-end verification suite for Phase 2 (v2.2): 5-Station Relay, Dual-QA, @mention 2-Turn Bus, Tunnel PIN Guard & Telegram 1-Tap."""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from aiohttp import ClientSession

HQ_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = HQ_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import VirtualOfficeApp  # noqa: E402
from core.room_bus import MAX_DIALOGUE_TURNS, extract_mentioned_staff  # noqa: E402
from core.telegram_bridge import mask_bot_token  # noqa: E402


async def run_phase2_proofs() -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="halichi_p2_verify_"))
    try:
        mem_dir = tmp_dir / "bo-nho"
        wiki_dir = tmp_dir / "tri-thuc"
        pages_dir = tmp_dir / "01-pages"
        shutil.copytree(HQ_ROOT / "bo-nho", mem_dir)
        shutil.copytree(HQ_ROOT / "tri-thuc", wiki_dir)
        pages_dir.mkdir(parents=True, exist_ok=True)

        db_path = tmp_dir / "office_p2.db"
        port = 18792
        os.environ["HALICHI_DB_PATH"] = str(db_path)
        os.environ["HALICHI_MEMORY_ROOT"] = str(mem_dir)
        os.environ["HALICHI_WIKI_ROOT"] = str(wiki_dir)
        os.environ["HALICHI_PAGES_ROOT"] = str(pages_dir)
        os.environ["HALICHI_AI_MODE"] = "offline"
        os.environ["HALICHI_DISABLE_MUSE"] = "1"

        office = VirtualOfficeApp(port=port)
        office.pages_read_root = str(pages_dir)
        office.pages_write_root = str(pages_dir)
        # Isolate config.local.json inside tmp_dir so real workspace config is untouched
        office.tunnel.config_path = str(tmp_dir / "config.local.json")
        office.tunnel.update_settings(require_pin=True, access_pin="246810")
        office.telegram.config_path = str(tmp_dir / "config.local.json")

        web_app = office.create_web_app()
        from aiohttp import web

        runner = web.AppRunner(web_app)
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", port)
        await site.start()

        base = f"http://127.0.0.1:{port}"
        ws_events: list[dict] = []

        try:
            async with ClientSession() as sess:
                # Connect WebSocket listener to capture live Phase-2 events
                ws = await sess.ws_connect(f"{base}/ws", headers={"Origin": base})

                async def _drain_ws():
                    async for msg in ws:
                        if msg.type.name == "TEXT":
                            ws_events.append(json.loads(msg.data))

                ws_reader = asyncio.create_task(_drain_ws())

                st_res = await (await sess.get(f"{base}/api/state")).json()
                assert st_res["engineVersion"] == "2.2-phase2-relay-tunnel-tg"
                tok = st_res["sessionToken"]
                hdrs = {"Content-Type": "application/json", "X-Halichi-Token": tok, "Origin": base}
                await sess.post(f"{base}/api/session", headers=hdrs, json={"actor": "owner"})

                # --- PROOF P2-1: Create Key -> Telegram 1-Tap Approve Stage 1 -> 2 -> Full 5-Station Room 2 Relay ---
                c_res = await (
                    await sess.post(
                        f"{base}/api/write",
                        headers=hdrs,
                        json={
                            "action": "create",
                            "kind": "key",
                            "data": {
                                "title": "Việt | Hào môn | Mẹ chồng gạt bát canh thử lòng nàng dâu | Tập 01",
                                "market": "Việt Nam",
                                "page": "VN Rạp Phim Hào Môn",
                                "researcher": "Minh Xu hướng Việt",
                            },
                        },
                    )
                ).json()
                rec_id = c_res["id"]

                # Run Room 1 (Minh -> Stage 1) via async subprocess so event-loop HTTP server stays responsive
                disp_env = os.environ.copy()
                disp_env["HALICHI_OFFICE_API"] = base
                disp_env["HALICHI_WORKER_TOKEN"] = office.worker_token

                async def _run_disp(*cli_args: str) -> dict:
                    p = await asyncio.create_subprocess_exec(
                        sys.executable,
                        str(BACKEND_DIR / "ai_staff_dispatcher.py"),
                        *cli_args,
                        cwd=str(HQ_ROOT),
                        env=disp_env,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE,
                    )
                    out_b, err_b = await asyncio.wait_for(p.communicate(), timeout=35)
                    assert p.returncode == 0, f"Dispatcher {cli_args} failed: {(err_b or b'').decode('utf-8', 'replace')}"
                    return json.loads((out_b or b"{}").decode("utf-8"))

                r1_out = await _run_disp("run", "--room", "1")
                assert any(a["action"] == "stage_0_to_1" for a in r1_out["actions"]), r1_out

                # Test P2-5: Simulate 1-Tap Telegram callback `approve1:<id>` -> moves Stage 1 -> 2!
                ok_tg, tg_msg = await office._handle_telegram_callback("approve1", rec_id, "owner")
                assert ok_tg, tg_msg
                assert mask_bot_token("7123456789:AAHxyz1234567890abcd") == "712345...abcd"

                # Run Room 2 (`--no-muse`) -> Must chain all 5 stations: Hạnh (0->1) -> Vũ (1->2) -> Nhi (2->3) -> Tuân (3->4) -> Chi (4 ready)!
                r2_out = await _run_disp("run", "--room", "2", "--no-muse")
                r2_actions = [a["action"] for a in r2_out["actions"] if a["recordId"] == rec_id]
                expected_chain = [
                    "station_0_script_to_vu",
                    "station_1_shotlist_to_nhi",
                    "station_2_dna_to_tuan",
                    "station_3_preprod_to_chi",
                    "station_4_preprod_complete",
                ]
                assert r2_actions == expected_chain, f"Expected 5-station chain {expected_chain}, got {r2_actions}"

                st_after_r2 = await (await sess.get(f"{base}/api/state", headers=hdrs)).json()
                rec_after_r2 = next(r for r in st_after_r2["records"] if r["id"] == rec_id)
                assert rec_after_r2["substep"] == 4
                assert rec_after_r2["producer"] == "Chi Hậu kỳ"
                assert rec_after_r2["filmPlan"]["shotlistMeta"]["axis180Locked"] is True
                assert "SafeZone" in rec_after_r2["rights"]

                # --- PROOF P2-2: Room 3 Dual-Gate Inspection (An Gate 1 -> Linh Cute Gate 2 -> Smart Rework Routing) ---
                await sess.post(f"{base}/api/write", headers=hdrs, json={"id": rec_id, "action": "forward", "data": {}})
                r3_out = await _run_disp("run", "--room", "3")
                r3_actions = [a["action"] for a in r3_out["actions"] if a["recordId"] == rec_id]
                assert "qa_gate1_tech_to_linhcute" in r3_actions, r3_actions
                assert "qa_rejected_back_to_stage_2" in r3_actions, r3_actions

                # --- PROOF P2-3: @mention Multi-Agent Room Dialogue Bus (Hard 2-Turn Cap) ---
                parsed_tags = extract_mentioned_staff("@Hạnh @Vũ @Nhi đổi bối cảnh sang phòng họp cổ đông", 2)
                assert parsed_tags == ["hanh", "vu", "nhi"], parsed_tags

                chat_res = await (
                    await sess.post(
                        f"{base}/api/hub",
                        headers=hdrs,
                        json={
                            "action": "add_chat",
                            "room": "2",
                            "by": "Chủ dự án",
                            "text": "@Hạnh @Vũ @Nhi thống nhất đổi bối cảnh sang phòng họp cổ đông nhé",
                        },
                    )
                ).json()
                # Even though 3 staff were tagged, participants are capped strictly at MAX_DIALOGUE_TURNS (2)!
                assert len(chat_res["aiParticipants"]) == MAX_DIALOGUE_TURNS == 2, chat_res
                await asyncio.sleep(0.45)

                st_chat = await (await sess.get(f"{base}/api/state", headers=hdrs)).json()
                rm2_msgs = st_chat["roomChats"]["2"]
                tail_msgs = rm2_msgs[-3:]
                assert tail_msgs[0]["by"] == "Chủ dự án"
                assert tail_msgs[1]["by"] == "Hạnh Biên kịch Việt" and tail_msgs[1]["aiGenerated"] is True
                assert tail_msgs[2]["by"] == "Vũ Đạo diễn" and tail_msgs[2]["aiGenerated"] is True

                # Verify WebSocket emitted both `staff_handoff` and `room_chat`
                await asyncio.sleep(0.15)
                ev_types = {e.get("type") for e in ws_events}
                assert "staff_handoff" in ev_types, f"Missing staff_handoff in {ev_types}"
                assert "room_chat" in ev_types, f"Missing room_chat in {ev_types}"

                # --- PROOF P2-4: Remote Cloudflare Tunnel PIN Guard ---
                unauth_page = await sess.get(f"{base}/", headers={"X-Forwarded-For": "203.0.113.42"})
                assert unauth_page.status == 401
                unauth_api = await sess.get(f"{base}/api/state", headers={"X-Forwarded-For": "203.0.113.42"})
                assert unauth_api.status == 401

                auth_ok = await sess.get(f"{base}/?pin=246810", headers={"X-Forwarded-For": "203.0.113.42"})
                assert auth_ok.status == 200
                assert "halichi_pin" in auth_ok.cookies

                await ws.close()
                ws_reader.cancel()

            print("ALL PHASE 2 PROOFS PASSED (P2-1 5-Station Relay, P2-2 Dual-QA, P2-3 2-Turn Room Bus, P2-4 Tunnel PIN, P2-5 Telegram 1-Tap)!")
        finally:
            await runner.cleanup()
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    asyncio.run(run_phase2_proofs())
