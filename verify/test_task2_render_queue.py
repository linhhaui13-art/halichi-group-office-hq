# language: Python 3.11, file: verify/test_task2_render_queue.py, target: Windows 11
"""TDD Verification for Task 2: Persistent FIFO RenderJobQueue (max_concurrent=1, idempotency, crash recovery & HTTP API)."""
from __future__ import annotations

import asyncio
import os
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

from aiohttp import ClientSession, web

HQ_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = HQ_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import VirtualOfficeApp  # noqa: E402
from core.render_queue import RenderJobQueue  # noqa: E402


async def run_task2_tests() -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="halichi_t2_rq_"))
    try:
        db_path = str(tmp_dir / "rq_unit.db")
        running_now = 0
        max_observed_concurrency = 0
        completed_order: list[str] = []
        gate_hl1 = asyncio.Event()

        async def fake_spawn(rec_id: str, allow_fb: bool) -> int:
            nonlocal running_now, max_observed_concurrency
            running_now += 1
            max_observed_concurrency = max(max_observed_concurrency, running_now)
            try:
                if rec_id == "HL-001":
                    await gate_hl1.wait()
                else:
                    await asyncio.sleep(0.03)
                completed_order.append(rec_id)
                return 0
            finally:
                running_now -= 1

        rq = RenderJobQueue(db_path=db_path, spawn_fn=fake_spawn, max_concurrent=1)
        rq.start_worker()
        try:
            j1 = rq.enqueue("HL-001", requested_by="hanh")
            j2 = rq.enqueue("HL-002", requested_by="hanh")
            j2_dup = rq.enqueue("HL-002", requested_by="hanh")  # Double-click idempotency
            j3 = rq.enqueue("HL-003", requested_by="hanh")

            assert j2["jobId"] == j2_dup["jobId"], "Double-click enqueue must return existing active/queued job"
            await asyncio.sleep(0.04)

            jobs_mid = rq.list_jobs()
            by_rec = {j["recordId"]: j for j in jobs_mid}
            assert by_rec["HL-001"]["status"] == "running"
            assert by_rec["HL-002"]["status"] == "queued" and by_rec["HL-002"]["position"] == 1
            assert by_rec["HL-003"]["status"] == "queued" and by_rec["HL-003"]["position"] == 2

            # Cancel HL-003 while queued
            assert rq.cancel("HL-003") is True

            # Release HL-001 -> HL-002 runs next -> HL-003 skipped
            gate_hl1.set()
            await asyncio.sleep(0.15)
            assert max_observed_concurrency == 1
            assert completed_order == ["HL-001", "HL-002"], completed_order
            jobs_after = {j["recordId"]: j for j in rq.list_jobs()}
            assert jobs_after["HL-001"]["status"] == "done"
            assert jobs_after["HL-002"]["status"] == "done"
            assert jobs_after["HL-003"]["status"] == "cancelled"
        finally:
            await rq.stop_worker()

        # Crash recovery test: insert a stuck 'running' job directly into SQLite
        with sqlite3.connect(db_path) as conn:
            conn.execute(
                """
                INSERT INTO render_jobs (job_id, record_id, allow_fallback, requested_by, status, created_at, started_at)
                VALUES ('JB-CRASH', 'HL-CRASH99', 0, 'vu', 'running', '2026-12-05T08:00:00Z', '2026-12-05T08:00:01Z')
                """
            )
            conn.commit()

        recovered_done: list[str] = []

        async def fast_spawn(rec_id: str, _fb: bool) -> int:
            recovered_done.append(rec_id)
            return 0

        rq2 = RenderJobQueue(db_path=db_path, spawn_fn=fast_spawn, max_concurrent=1)
        rec_cnt = rq2.recover_interrupted_jobs()
        assert rec_cnt == 1
        rq2.start_worker()
        try:
            await asyncio.sleep(0.1)
            assert "HL-CRASH99" in recovered_done
        finally:
            await rq2.stop_worker()

        # HTTP Endpoint Integration Test
        mem_dir = tmp_dir / "bo-nho"
        wiki_dir = tmp_dir / "tri-thuc"
        pages_dir = tmp_dir / "01-pages"
        shutil.copytree(HQ_ROOT / "bo-nho", mem_dir)
        shutil.copytree(HQ_ROOT / "tri-thuc", wiki_dir)
        pages_dir.mkdir(parents=True, exist_ok=True)

        app_db = tmp_dir / "office_t2.db"
        port = 18805
        os.environ["HALICHI_DB_PATH"] = str(app_db)
        os.environ["HALICHI_MEMORY_ROOT"] = str(mem_dir)
        os.environ["HALICHI_WIKI_ROOT"] = str(wiki_dir)
        os.environ["HALICHI_PAGES_ROOT"] = str(pages_dir)
        os.environ["HALICHI_AI_MODE"] = "offline"
        os.environ["HALICHI_DISABLE_MUSE"] = "1"
        os.environ["HALICHI_MUSE_AUTOCONNECT"] = "0"

        office = VirtualOfficeApp(port=port, hq_config_dir=str(tmp_dir))
        office.role_auth.update_role_pins(ceo_pin="111999", producer_pin="222888", qa_pin="333777")
        runner = web.AppRunner(office.create_web_app())
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", port)
        await site.start()
        base = f"http://127.0.0.1:{port}"
        try:
            async with ClientSession() as sess:
                prod_hdrs_init = {
                    "Host": f"100.88.10.20:{port}",
                    "Origin": f"http://100.88.10.20:{port}",
                    "X-Forwarded-For": "100.88.10.55",
                    "X-Halichi-Pin": "222888",
                    "Content-Type": "application/json",
                }
                st = await (await sess.get(f"{base}/api/state", headers=prod_hdrs_init)).json()
                assert "renderQueue" in st
                prod_hdrs = {**prod_hdrs_init, "X-Halichi-Token": st["sessionToken"]}

                cr = await (
                    await sess.post(
                        f"{base}/api/write",
                        headers=prod_hdrs,
                        json={
                            "action": "create",
                            "kind": "key",
                            "data": {"title": "Việt | Test hàng đợi Render", "market": "Việt Nam", "page": "VN Phim Gia Đình"},
                        },
                    )
                ).json()
                rid = cr["id"]
                ceo_hdrs_init = {
                    "Host": f"100.88.10.20:{port}",
                    "Origin": f"http://100.88.10.20:{port}",
                    "X-Forwarded-For": "100.88.10.11",
                    "X-Halichi-Pin": "111999",
                    "Content-Type": "application/json",
                }
                st_c = await (await sess.get(f"{base}/api/state", headers=ceo_hdrs_init)).json()
                ceo_hdrs = {**ceo_hdrs_init, "X-Halichi-Token": st_c["sessionToken"]}
                await sess.post(f"{base}/api/write", headers=prod_hdrs, json={"id": rid, "action": "forward", "data": {}})
                await sess.post(f"{base}/api/write", headers=ceo_hdrs, json={"id": rid, "action": "forward", "data": {}, "noMuse": True})
                enq_res = await (
                    await sess.post(
                        f"{base}/api/render-queue",
                        headers=prod_hdrs,
                        json={"action": "enqueue", "id": rid},
                    )
                ).json()
                assert enq_res["ok"] is True
                assert enq_res["job"]["recordId"] == rid

                q_get = await (await sess.get(f"{base}/api/render-queue", headers=prod_hdrs)).json()
                assert q_get["ok"] is True
                assert any(j["recordId"] == rid for j in q_get["jobs"])
        finally:
            await runner.cleanup()

        print("TASK 2 TESTS PASSED!")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    asyncio.run(run_task2_tests())
