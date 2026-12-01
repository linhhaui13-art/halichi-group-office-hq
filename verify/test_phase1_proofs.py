# language: Python 3.11, file: verify/test_phase1_proofs.py, target: Windows 11
"""End-to-end proof tests for Phase 1 Asks 6 & 7 (Planted QA-return learning, Permission guards, Control migration)."""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import sys
import tempfile

from aiohttp.test_utils import TestClient, TestServer

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app import VirtualOfficeApp


async def run_proof_suite() -> None:
    tmp_dir = tempfile.mkdtemp(prefix="halichi_proof_")
    try:
        real_db_json = os.path.join(ROOT_DIR, "data", "db.json")
        with open(real_db_json, "r", encoding="utf-8-sig") as f:
            orig_json = json.load(f)

        test_json = os.path.join(tmp_dir, "db.json")
        shutil.copy2(real_db_json, test_json)
        test_sqlite = os.path.join(tmp_dir, "office.db")
        test_mem = os.path.join(tmp_dir, "bo-nho")
        test_pages = os.path.join(tmp_dir, "pages_sandbox")

        os.environ["HALICHI_DB_PATH"] = test_sqlite
        os.environ["HALICHI_LEGACY_JSON"] = test_json
        os.environ["HALICHI_MEMORY_ROOT"] = test_mem
        os.environ["HALICHI_PAGES_ROOT"] = test_pages
        os.environ["HALICHI_DISABLE_MUSE"] = "1"
        os.environ["HALICHI_NO_JSON_MIRROR"] = "1"
        os.environ["HALICHI_AI_MODE"] = "offline"

        office = VirtualOfficeApp(port=0)
        app = office.create_web_app()

        async with TestClient(TestServer(app)) as client:
            # --- ASK 7: Control & Lossless Migration Proof ---
            st_resp = await client.get("/api/state")
            assert st_resp.status == 200, f"Expected 200 on /api/state, got {st_resp.status}"
            st = await st_resp.json()

            orig_ids = [r["id"] for r in orig_json.get("records", []) if "tin-nay-nghia-la-gi" not in str(r.get("page", ""))]
            migrated_ids = [r["id"] for r in st["records"]]
            assert migrated_ids == orig_ids, f"Migrated IDs mismatch: {migrated_ids} != {orig_ids}"
            assert len(st["staff"]) == 6, "6 rooms must be preserved"
            assert os.path.isfile(os.path.join(tmp_dir, "db.backup.json")), "Backup db.backup.json must be created"

            # Control: News channel tin-nay-nghia-la-gi strictly blocked
            bad_pg = await client.post("/api/hub", json={"action": "add_page", "name": "tin-nay-nghia-la-gi", "market": "Việt Nam"})
            assert bad_pg.status == 400, f"Expected 400 rejecting tin-nay-nghia-la-gi, got {bad_pg.status}"

            # Control: Clean QA pass (stage 3 -> 4) emits NO false error lesson
            create_clean = await client.post(
                "/api/write",
                json={
                    "kind": "key",
                    "data": {"title": "Việt | Phim ngắn | Kiểm chứng Control Sạch | Tập 01", "market": "Việt Nam", "page": "VN Phim Gia Đình"},
                },
            )
            clean_id = (await create_clean.json())["id"]
            # Move 0 -> 1 -> 2 -> 3
            for _ in range(3):
                r_fw = await client.post("/api/write", json={"id": clean_id, "action": "forward", "data": {"producer": "Tuân"}})
                assert r_fw.status == 200
            tuan_before = (await (await client.get("/api/memory/doc?tier=rieng&target=tuan")).json())["rules"]
            # Clean QA pass 3 -> 4
            r_pass = await client.post("/api/write", json={"id": clean_id, "action": "forward", "data": {}})
            pass_json = await r_pass.json()
            assert pass_json["ok"] is True and pass_json["memoryLearned"] is False
            tuan_after = (await (await client.get("/api/memory/doc?tier=rieng&target=tuan")).json())["rules"]
            assert tuan_before == tuan_after, "Clean QA pass must not add a false defect lesson"

            # --- ASK 6: Planted Defect QA Rejection + FTS5 Recall + Permission Guard ---
            create_planted = await client.post(
                "/api/write",
                json={
                    "kind": "key",
                    "data": {
                        "title": "Việt | Phim ngắn | Mẹ chồng thử lòng nàng dâu bằng két sắt | Tập 01",
                        "market": "Việt Nam",
                        "page": "VN Rạp Phim Hào Môn",
                    },
                },
            )
            planted_id = (await create_planted.json())["id"]
            for _ in range(3):
                await client.post("/api/write", json={"id": planted_id, "action": "forward", "data": {"producer": "Hành"}})

            planted_defect = "Cảnh 02 lộ 2 nhân vật cùng mở miệng nói và âm lượng Peak RMS chỉ đạt 640 dưới ngưỡng 900"
            qa_ret = await client.post(
                "/api/write",
                json={"id": planted_id, "action": "back", "data": {"feedback": planted_defect}},
            )
            ret_json = await qa_ret.json()
            assert qa_ret.status == 200 and ret_json["memoryLearned"] is True, "QA rejection must trigger private memory learning"

            # Verify disk file bo-nho/rieng/hanh/bai-hoc.md holds the planted lesson
            hanh_md_path = os.path.join(test_mem, "rieng", "hanh", "bai-hoc.md")
            with open(hanh_md_path, "r", encoding="utf-8") as f:
                disk_md = f.read()
            assert "Peak RMS chỉ đạt 640" in disk_md, "Disk Markdown file must contain the learned QA defect"

            # Verify FTS5 search & agent prompt builder immediately surface the lesson for Hành
            fts_resp = await client.post(
                "/api/memory/search",
                json={"staff": "hanh", "page": "VN Rạp Phim Hào Môn", "query": "mở miệng nói Peak RMS 640"},
            )
            fts_data = await fts_resp.json()
            assert fts_data["count"] >= 1, "FTS5 must match the newly learned lesson"
            prompt_preview = fts_data["agentPromptPreview"]["promptBlock"]
            assert "Peak RMS chỉ đạt 640" in prompt_preview, "Hành's assembled 3-tier prompt must include the learned lesson"

            # Verify unauthorized write by Hành into bo-nho/chung/ is strictly rejected (403)
            chung_before = open(os.path.join(test_mem, "chung", "luat-an-toan-bkt.md"), "r", encoding="utf-8").read()
            unauth_resp = await client.post(
                "/api/memory/write",
                json={"actor": "hanh", "tier": "chung", "target": "luat-an-toan-bkt", "mode": "append", "rule": "Hành tự ý sửa luật công ty"},
            )
            assert unauth_resp.status == 403, f"Expected 403 when hanh writes to chung, got {unauth_resp.status}"
            chung_after = open(os.path.join(test_mem, "chung", "luat-an-toan-bkt.md"), "r", encoding="utf-8").read()
            assert chung_before == chung_after, "Rejected write must leave chung Markdown byte-for-byte unchanged"

            # Verify authorized write by Linh Cute into bo-nho/chung/ succeeds (200)
            auth_resp = await client.post(
                "/api/memory/write",
                json={"actor": "linhcute", "tier": "chung", "target": "luat-an-toan-bkt", "mode": "append", "rule": "Cấm chèn nhạc bản quyền TikTok thương mại"},
            )
            assert auth_resp.status == 200, "Linh Cute must be permitted to append BKT safety rules to chung"

            print(
                f"PROOF SUITE PASS: migrated {len(migrated_ids)}/{len(orig_ids)} records, "
                f"control clean pass 0 false lessons, planted QA defect learned & recalled via FTS5, "
                f"unauthorized chung write blocked (403), authorized write accepted (200)."
            )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    asyncio.run(run_proof_suite())
