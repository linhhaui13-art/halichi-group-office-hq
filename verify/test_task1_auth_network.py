# language: Python 3.11, file: verify/test_task1_auth_network.py, target: Windows 11
"""TDD Verification for Task 1: 3-Client RoleAuthManager, Tailscale/LAN Host Guard & SQLite Persistent Sessions."""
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
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import VirtualOfficeApp  # noqa: E402
from core.auth_roles import RoleAuthManager, is_trusted_lan_or_tailscale_host  # noqa: E402


async def run_task1_tests() -> None:
    # 1. Host validation: Tailscale CGNAT (100.64.0.0/10), *.ts.net, RFC1918 LAN vs untrusted public/DNS-rebinding
    assert is_trusted_lan_or_tailscale_host("100.88.1.2") is True
    assert is_trusted_lan_or_tailscale_host("100.64.0.1") is True
    assert is_trusted_lan_or_tailscale_host("100.127.255.254") is True
    assert is_trusted_lan_or_tailscale_host("100.128.0.1") is False  # Outside 100.64.0.0/10
    assert is_trusted_lan_or_tailscale_host("pc-chu.tail99.ts.net") is True
    assert is_trusted_lan_or_tailscale_host("192.168.1.50") is True
    assert is_trusted_lan_or_tailscale_host("10.0.0.15") is True
    assert is_trusted_lan_or_tailscale_host("172.20.1.5") is True
    assert is_trusted_lan_or_tailscale_host("203.0.113.5") is False
    assert is_trusted_lan_or_tailscale_host("evil.example.com") is False

    tmp_dir = Path(tempfile.mkdtemp(prefix="halichi_t1_auth_"))
    try:
        # 2. Duplicate PIN rejection & role resolution
        ram = RoleAuthManager(str(tmp_dir))
        try:
            ram.update_role_pins(ceo_pin="111222", producer_pin="111222", qa_pin="333444")
            raise AssertionError("Expected ValueError on duplicate role PINs")
        except ValueError:
            pass

        ram.update_role_pins(ceo_pin="111999", producer_pin="222888", qa_pin="333777")
        assert ram.verify_role_pin("111999") == "human_ceo"
        assert ram.verify_role_pin("222888") == "human_producer"
        assert ram.verify_role_pin("333777") == "human_qa"
        assert ram.verify_role_pin("000000") is None

        # 3. Full HTTP + Persistent SQLite Sessions + 3-Gate Permission Boundaries
        mem_dir = tmp_dir / "bo-nho"
        wiki_dir = tmp_dir / "tri-thuc"
        pages_dir = tmp_dir / "01-pages"
        shutil.copytree(HQ_ROOT / "bo-nho", mem_dir)
        shutil.copytree(HQ_ROOT / "tri-thuc", wiki_dir)
        pages_dir.mkdir(parents=True, exist_ok=True)

        db_path = tmp_dir / "office_t1.db"
        port = 18801
        os.environ["HALICHI_DB_PATH"] = str(db_path)
        os.environ["HALICHI_MEMORY_ROOT"] = str(mem_dir)
        os.environ["HALICHI_WIKI_ROOT"] = str(wiki_dir)
        os.environ["HALICHI_PAGES_ROOT"] = str(pages_dir)
        os.environ["HALICHI_AI_MODE"] = "offline"
        os.environ["HALICHI_DISABLE_MUSE"] = "1"

        office = VirtualOfficeApp(port=port, hq_config_dir=str(tmp_dir))
        office.role_auth.update_role_pins(ceo_pin="111999", producer_pin="222888", qa_pin="333777")
        office.tunnel.update_settings(require_pin=True, access_pin="999000")

        runner = web.AppRunner(office.create_web_app())
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", port)
        await site.start()
        base = f"http://127.0.0.1:{port}"

        prod_tok = ""
        qa_tok = ""
        ceo_tok = ""
        rec_id = ""

        try:
            async with ClientSession() as sess:
                # Untrusted Host header rejected (DNS-rebinding protection)
                bad_host = await sess.get(f"{base}/api/state", headers={"Host": "evil.example.com"})
                assert bad_host.status == 403

                # Trusted Tailscale Host WITHOUT PIN rejected with 401
                ts_headers_no_pin = {"Host": f"100.88.10.20:{port}", "X-Forwarded-For": "100.88.10.55"}
                no_pin_res = await sess.get(f"{base}/api/state", headers=ts_headers_no_pin)
                assert no_pin_res.status == 401

                # Client 2 (Producer) logs in via Tailscale Host + producerPin
                prod_hdrs_init = {
                    "Host": f"100.88.10.20:{port}",
                    "Origin": f"http://100.88.10.20:{port}",
                    "X-Forwarded-For": "100.88.10.55",
                    "X-Halichi-Pin": "222888",
                    "Content-Type": "application/json",
                }
                st_prod = await (await sess.get(f"{base}/api/state", headers=prod_hdrs_init)).json()
                assert st_prod["sessionHumanRole"] == "human_producer", st_prod
                assert st_prod["sessionActor"] == "hanh", st_prod
                prod_tok = st_prod["sessionToken"]
                prod_hdrs = {**prod_hdrs_init, "X-Halichi-Token": prod_tok}

                # Producer can switch to 'vu' (Room 2), CANNOT switch to 'owner' or 'linhcute'
                sw_vu = await sess.post(f"{base}/api/session", headers=prod_hdrs, json={"actor": "vu"})
                assert sw_vu.status == 200
                sw_own = await sess.post(f"{base}/api/session", headers=prod_hdrs, json={"actor": "owner"})
                assert sw_own.status == 403
                sw_qa = await sess.post(f"{base}/api/session", headers=prod_hdrs, json={"actor": "linhcute"})
                assert sw_qa.status == 403

                # Producer cannot view secret Role PINs
                acc_prod = await (await sess.get(f"{base}/api/server-access", headers=prod_hdrs)).json()
                assert acc_prod["ceoPin"] == "***"

                # Producer creates Stage 0 key & forwards Stage 0 -> 1 (allowed), CANNOT approve Gate 1 (Stage 1 -> 2)
                cr = await (
                    await sess.post(
                        f"{base}/api/write",
                        headers=prod_hdrs,
                        json={
                            "action": "create",
                            "kind": "key",
                            "data": {"title": "Việt | Test phân quyền 3 máy con", "market": "Việt Nam", "page": "VN Phim Gia Đình"},
                        },
                    )
                ).json()
                rec_id = cr["id"]
                fw0 = await sess.post(f"{base}/api/write", headers=prod_hdrs, json={"id": rec_id, "action": "forward", "data": {}})
                assert fw0.status == 200
                fw1_blocked = await sess.post(f"{base}/api/write", headers=prod_hdrs, json={"id": rec_id, "action": "forward", "data": {}})
                assert fw1_blocked.status == 403

                # Client 3 (QA) logs in via LAN Host + qaPin
                qa_hdrs_init = {
                    "Host": f"192.168.1.10:{port}",
                    "Origin": f"http://192.168.1.10:{port}",
                    "X-Forwarded-For": "192.168.1.99",
                    "X-Halichi-Pin": "333777",
                    "Content-Type": "application/json",
                }
                st_qa = await (await sess.get(f"{base}/api/state", headers=qa_hdrs_init)).json()
                assert st_qa["sessionHumanRole"] == "human_qa"
                assert st_qa["sessionActor"] == "linhcute"
                qa_tok = st_qa["sessionToken"]
                qa_hdrs = {**qa_hdrs_init, "X-Halichi-Token": qa_tok}

                # QA also CANNOT approve Gate 1 (Stage 1 -> 2)
                fw1_qa_blocked = await sess.post(f"{base}/api/write", headers=qa_hdrs, json={"id": rec_id, "action": "forward", "data": {}})
                assert fw1_qa_blocked.status == 403

                # Client 1 (CEO / AN0N) logs in via Tailscale Host + ceoPin
                ceo_hdrs_init = {
                    "Host": f"100.88.10.20:{port}",
                    "Origin": f"http://100.88.10.20:{port}",
                    "X-Forwarded-For": "100.88.10.11",
                    "X-Halichi-Pin": "111999",
                    "Content-Type": "application/json",
                }
                st_ceo = await (await sess.get(f"{base}/api/state", headers=ceo_hdrs_init)).json()
                assert st_ceo["sessionHumanRole"] == "human_ceo"
                assert st_ceo["sessionActor"] == "owner"
                ceo_tok = st_ceo["sessionToken"]
                ceo_hdrs = {**ceo_hdrs_init, "X-Halichi-Token": ceo_tok}

                # CEO sees full Role PINs and approves Gate 1 (Stage 1 -> 2)
                acc_ceo = await (await sess.get(f"{base}/api/server-access", headers=ceo_hdrs)).json()
                assert acc_ceo["ceoPin"] == "111999"
                assert acc_ceo["producerPin"] == "222888"
                assert acc_ceo["qaPin"] == "333777"

                fw1_ceo = await sess.post(f"{base}/api/write", headers=ceo_hdrs, json={"id": rec_id, "action": "forward", "data": {}, "noMuse": True})
                assert fw1_ceo.status == 200

                # Producer forwards Stage 2 -> 3, CANNOT approve Gate 2 (Stage 3 -> 4)
                fw2_prod = await sess.post(f"{base}/api/write", headers=prod_hdrs, json={"id": rec_id, "action": "forward", "data": {}})
                assert fw2_prod.status == 200
                fw3_prod_blocked = await sess.post(f"{base}/api/write", headers=prod_hdrs, json={"id": rec_id, "action": "forward", "data": {}})
                assert fw3_prod_blocked.status == 403

                # QA CAN approve Gate 2 (Stage 3 -> 4), Stage 4 -> 5, Stage 5 -> 6, CANNOT decide Gate 3 (Stage 6)
                fw3_qa = await sess.post(f"{base}/api/write", headers=qa_hdrs, json={"id": rec_id, "action": "forward", "data": {}})
                assert fw3_qa.status == 200
                fw4_qa = await sess.post(f"{base}/api/write", headers=qa_hdrs, json={"id": rec_id, "action": "forward", "data": {}})
                assert fw4_qa.status == 200
                fw5_qa = await sess.post(f"{base}/api/write", headers=qa_hdrs, json={"id": rec_id, "action": "forward", "data": {"v72": 15000, "e72": 1200}})
                assert fw5_qa.status == 200

                dec_qa_blocked = await sess.post(
                    f"{base}/api/decision",
                    headers=qa_hdrs,
                    json={"id": rec_id, "data": {"decision": "Làm tiếp", "direction": "QA cố chốt"}},
                )
                assert dec_qa_blocked.status == 403

                # CEO decides Gate 3 (Stage 6) -> 200
                dec_ceo = await sess.post(
                    f"{base}/api/decision",
                    headers=ceo_hdrs,
                    json={"id": rec_id, "data": {"decision": "Làm tiếp", "direction": "CEO chốt tập 2"}},
                )
                assert dec_ceo.status == 200
        finally:
            await runner.cleanup()

        # 5. Restart server on same SQLite DB -> sessions survive restart!
        office2 = VirtualOfficeApp(port=port + 1, hq_config_dir=str(tmp_dir))
        runner2 = web.AppRunner(office2.create_web_app())
        await runner2.setup()
        site2 = web.TCPSite(runner2, "127.0.0.1", port + 1)
        await site2.start()
        base2 = f"http://127.0.0.1:{port + 1}"
        try:
            async with ClientSession() as sess2:
                st_resumed = await (
                    await sess2.get(
                        f"{base2}/api/state",
                        headers={
                            "Host": f"100.88.10.20:{port + 1}",
                            "X-Forwarded-For": "100.88.10.55",
                            "X-Halichi-Pin": "222888",
                            "X-Halichi-Token": prod_tok,
                        },
                    )
                ).json()
                assert st_resumed["sessionToken"] == prod_tok
                assert st_resumed["sessionHumanRole"] == "human_producer"
                assert st_resumed["sessionActor"] == "vu"  # Preserved actor switch across restart!
        finally:
            await runner2.cleanup()

        print("TASK 1 TESTS PASSED!")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    asyncio.run(run_task1_tests())
