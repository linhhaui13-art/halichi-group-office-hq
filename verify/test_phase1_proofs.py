# language: Python 3.11, file: verify/test_phase1_proofs.py, target: Windows 11
"""End-to-end proof tests for Phase 1 Asks 6 & 7 + Round-1 Security, State Machine, and AGY Director Recall."""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import sys
import tempfile

from aiohttp.test_utils import TestClient, TestServer

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app import VirtualOfficeApp
from core.rules import is_excluded_news_page


async def run_proof_suite() -> None:
    tmp_dir = tempfile.mkdtemp(prefix="halichi_proof_")
    try:
        real_db_json = os.path.join(ROOT_DIR, "data", "db.json")
        with open(real_db_json, "r", encoding="utf-8-sig") as f:
            orig_json = json.load(f)

        # Seed an extra excluded-display-name record into test copy to prove migration drops "Tin Này Nghĩa Là Gì" & "@tinnaynghialagi"
        seeded_json = json.loads(json.dumps(orig_json))
        seeded_json.setdefault("records", []).append(
            {
                "id": "NEWS-DROP-01",
                "kind": "key",
                "stage": 0,
                "rev": 1,
                "title": "Bản tin thời sự",
                "page": "Tin Này Nghĩa Là Gì",
                "market": "Việt Nam",
            }
        )
        test_json = os.path.join(tmp_dir, "db.json")
        with open(test_json, "w", encoding="utf-8") as f:
            json.dump(seeded_json, f, ensure_ascii=False, indent=2)

        test_sqlite = os.path.join(tmp_dir, "office.db")
        test_mem = os.path.join(tmp_dir, "bo-nho")
        test_wiki = os.path.join(tmp_dir, "tri-thuc")
        test_pages = os.path.join(tmp_dir, "pages_sandbox")

        os.environ["HALICHI_DB_PATH"] = test_sqlite
        os.environ["HALICHI_LEGACY_JSON"] = test_json
        os.environ["HALICHI_MEMORY_ROOT"] = test_mem
        os.environ["HALICHI_WIKI_ROOT"] = test_wiki
        os.environ["HALICHI_PAGES_ROOT"] = test_pages
        os.environ["HALICHI_DISABLE_MUSE"] = "1"
        os.environ["HALICHI_NO_JSON_MIRROR"] = "1"
        os.environ["HALICHI_AI_MODE"] = "offline"
        os.environ["HALICHI_DISABLE_GIT_SYNC"] = "1"

        office = VirtualOfficeApp(port=0)
        app = office.create_web_app()

        async with TestClient(TestServer(app)) as client:
            # --- SECURITY GATE (F1): Unauthenticated / Cross-Origin POSTs must be blocked ---
            no_tok = await client.post("/api/write", json={"id": "M-101", "action": "delete"})
            assert no_tok.status == 401, f"Expected 401 without X-Halichi-Token, got {no_tok.status}"

            # --- ASK 7: Control & Lossless Migration Proof ---
            st_resp = await client.get("/api/state")
            assert st_resp.status == 200, f"Expected 200 on /api/state, got {st_resp.status}"
            assert st_resp.headers.get("Access-Control-Allow-Origin") != "*", "Wildcard CORS must not be present"
            st = await st_resp.json()
            tok = st["sessionToken"]
            assert tok and st["sessionActor"] == "viewer", "New session must default to least-privileged 'viewer'"
            hdrs = {"X-Halichi-Token": tok}

            cross_orig = await client.post(
                "/api/write",
                json={"id": "M-101", "action": "delete"},
                headers={**hdrs, "Origin": "https://evil.example"},
            )
            assert cross_orig.status == 403, f"Expected 403 for foreign Origin, got {cross_orig.status}"

            orig_ids = [
                r["id"]
                for r in orig_json.get("records", [])
                if not is_excluded_news_page(str(r.get("page") or ""))
                and not is_excluded_news_page(str(r.get("pageSlug") or ""))
            ]
            migrated_ids = [r["id"] for r in st["records"]]
            assert migrated_ids == orig_ids, f"Migrated IDs mismatch: {migrated_ids} != {orig_ids}"
            assert "NEWS-DROP-01" not in migrated_ids, "Display-name news record must be filtered at migration"
            assert len(st["staff"]) == 6, "6 rooms must be preserved"
            assert os.path.isfile(os.path.join(tmp_dir, "db.backup.json")), "Backup db.backup.json must be created"

            # Default 'viewer' session cannot write to chung even if omitting actor in body
            viewer_write = await client.post(
                "/api/memory/write",
                headers=hdrs,
                json={"tier": "chung", "target": "luat-an-toan-bkt", "mode": "append", "rule": "Viewer tự ghi"},
            )
            assert viewer_write.status == 403, f"Viewer session must get 403 on memory write, got {viewer_write.status}"

            # Switch session to CEO Linh for workflow operations
            sw_linh = await client.post("/api/session", headers=hdrs, json={"actor": "linh"})
            assert sw_linh.status == 200

            # Control: News channel blocked across slug, @handle, and Vietnamese display name (F5)
            for bad_nm in ("tin-nay-nghia-la-gi", "@tinnaynghialagi", "Tin Này Nghĩa Là Gì", "TinNayNghiaLaGi"):
                bad_pg = await client.post(
                    "/api/hub", headers=hdrs, json={"action": "add_page", "name": bad_nm, "market": "Việt Nam"}
                )
                assert bad_pg.status == 400, f"Expected 400 rejecting {bad_nm}, got {bad_pg.status}"

            # Control: Clean QA pass (stage 3 -> 4) emits NO false error lesson
            create_clean = await client.post(
                "/api/write",
                headers=hdrs,
                json={
                    "kind": "key",
                    "data": {
                        "title": "Việt | Phim ngắn | Kiểm chứng Control Sạch | Tập 01",
                        "market": "Việt Nam",
                        "page": "VN Phim Gia Đình",
                    },
                },
            )
            clean_id = (await create_clean.json())["id"]

            # Field tampering & premature 72h decision checks (F7, F11)
            tamper_stage = await client.post(
                "/api/write", headers=hdrs, json={"id": clean_id, "action": "save", "data": {"stage": 6}}
            )
            assert tamper_stage.status == 400, "Direct stage overwrite in data must be rejected (400)"
            premature_dec = await client.post(
                "/api/decision", headers=hdrs, json={"id": clean_id, "data": {"decision": "Làm tiếp"}}
            )
            assert premature_dec.status == 400, "72h decision before stage 6 must be rejected (400)"

            # Move 0 -> 1 -> 2 -> 3
            for _ in range(3):
                r_fw = await client.post(
                    "/api/write", headers=hdrs, json={"id": clean_id, "action": "forward", "data": {"producer": "Tuân"}}
                )
                assert r_fw.status == 200

            # Revision conflict check (F7)
            stale_rev = await client.post(
                "/api/write",
                headers=hdrs,
                json={"id": clean_id, "revision": 1, "action": "save", "data": {"notes": "Ghi đè cũ"}},
            )
            assert stale_rev.status == 409, f"Expected 409 on stale revision, got {stale_rev.status}"

            # Empty QA return note must be refused with 400 by compute_stage_transition (F3)
            empty_qa = await client.post(
                "/api/write", headers=hdrs, json={"id": clean_id, "action": "back", "data": {"feedback": "   "}}
            )
            assert empty_qa.status == 400, f"Empty QA return feedback must return 400, got {empty_qa.status}"

            tuan_before = (await (await client.get("/api/memory/doc?tier=rieng&target=tuan")).json())["rules"]
            r_pass = await client.post("/api/write", headers=hdrs, json={"id": clean_id, "action": "forward", "data": {}})
            pass_json = await r_pass.json()
            assert pass_json["ok"] is True and pass_json["memoryLearned"] is False
            tuan_after = (await (await client.get("/api/memory/doc?tier=rieng&target=tuan")).json())["rules"]
            assert tuan_before == tuan_after, "Clean QA pass must not add a false defect lesson"

            # --- ASK 6: Planted Defect QA Rejection + FTS5 Recall + Stage-2 Director Plan Recall + Permission Guard ---
            create_planted = await client.post(
                "/api/write",
                headers=hdrs,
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
                await client.post(
                    "/api/write", headers=hdrs, json={"id": planted_id, "action": "forward", "data": {"producer": "Hành"}}
                )

            # DNS-rebinding defense (Round-2 F10): foreign Host header must be rejected on GET /api/state
            rebind_get = await client.get("/api/state", headers={"Host": "evil.example:8787"})
            assert rebind_get.status == 403, f"Expected 403 on DNS-rebinding Host header, got {rebind_get.status}"

            # Malformed integer input returns 400, not 500 (Round-2 F13) & scheduler role/confirm guards (Round-5 F5)
            bad_num = await client.post("/api/scheduler", headers=hdrs, json={"intervalMinutes": "abc"})
            assert bad_num.status == 400, f"Expected 400 on invalid integer, got {bad_num.status}"
            unconfirmed_auto = await client.post("/api/scheduler", headers=hdrs, json={"enabled": True, "autoCeo": True})
            assert unconfirmed_auto.status == 400, f"Expected 400 without confirmAutoCeo, got {unconfirmed_auto.status}"
            viewer_st = await (await client.get("/api/state")).json()
            viewer_hdrs = {"X-Halichi-Token": viewer_st["sessionToken"]}
            viewer_sched = await client.post("/api/scheduler", headers=viewer_hdrs, json={"enabled": True})
            assert viewer_sched.status == 403, f"Expected 403 for viewer on /api/scheduler, got {viewer_sched.status}"

            # Multi-line QA rejection note is collapsed cleanly and both lines remain FTS5-searchable (Round-2 F5)
            planted_defect = "Cảnh 02 lộ 2 nhân vật cùng mở miệng nói\nÂm lượng Peak RMS chỉ đạt 640 dưới ngưỡng 900"
            qa_ret = await client.post(
                "/api/write",
                headers=hdrs,
                json={"id": planted_id, "action": "back", "data": {"feedback": planted_defect}},
            )
            ret_json = await qa_ret.json()
            assert qa_ret.status == 200 and ret_json["memoryLearned"] is True, "QA rejection must trigger private memory learning"

            hanh_md_path = os.path.join(test_mem, "rieng", "hanh", "bai-hoc.md")
            with open(hanh_md_path, "r", encoding="utf-8") as f:
                disk_md = f.read()
            assert "mở miệng nói Âm lượng Peak RMS chỉ đạt 640" in disk_md, "Multi-line QA note must be stored on one bullet without truncation"

            # Verify Stage-2 Director Plan endpoint recalls the learned QA lesson for rework (F2)
            dir_plan_resp = await client.post("/api/ai-engine/director-plan", headers=hdrs, json={"id": planted_id})
            assert dir_plan_resp.status == 200
            dir_plan_json = await dir_plan_resp.json()
            recalled_priv = "\n".join(dir_plan_json["filmPlan"]["memoryContext"]["recalledPrivateRules"])
            assert "Peak RMS chỉ đạt 640" in recalled_priv, "Stage-2 director rework must recall the newly learned QA defect"

            # Submitting film-plan clears returned=False and blocks non-Stage-2 cards (Round-2 F3, F6)
            fp_ok = await client.post(
                "/api/film-plan",
                headers=hdrs,
                json={"id": planted_id, "filmPlan": dir_plan_json["filmPlan"], "noMuse": True},
            )
            assert fp_ok.status == 200
            fp_wrong_stage = await client.post(
                "/api/film-plan",
                headers=hdrs,
                json={"id": clean_id, "filmPlan": dir_plan_json["filmPlan"], "noMuse": True},
            )
            assert fp_wrong_stage.status == 409, f"film-plan on Stage-4 card must return 409, got {fp_wrong_stage.status}"

            # Setting source to @tinnaynghialagi returns 400 and does NOT delete the card (Round-2 F9)
            bad_src = await client.post(
                "/api/write",
                headers=hdrs,
                json={"id": planted_id, "action": "save", "data": {"source": "https://facebook.com/tinnaynghialagi/posts/1"}},
            )
            assert bad_src.status == 400, "News source URL must return 400"

            # Simulated `git pull` bumping db.json mtime MUST NOT wipe SQLite office.db on restart (Round-2 F1)
            os.utime(test_json, (os.path.getmtime(test_json) + 120.0, os.path.getmtime(test_json) + 120.0))
            restarted_db = VirtualOfficeApp(port=0).db.load_state_dict()
            restarted_ids = {r["id"] for r in restarted_db["records"]}
            assert planted_id in restarted_ids and clean_id in restarted_ids, "Restart after git pull mtime bump must NEVER wipe v2 SQLite records"

            # Sandbox QA simulation must not touch Hành's real notebook (F4)
            hanh_before_sim = open(hanh_md_path, "r", encoding="utf-8").read()
            sim_resp = await client.post("/api/memory/simulate-qa", headers=hdrs, json={})
            assert sim_resp.status == 200 and (await sim_resp.json())["sandbox"] is True
            hanh_after_sim = open(hanh_md_path, "r", encoding="utf-8").read()
            assert hanh_before_sim == hanh_after_sim, "Sandbox simulation must leave real bai-hoc.md untouched"

            # Verify FTS5 search & agent prompt builder surface the lesson
            fts_resp = await client.post(
                "/api/memory/search",
                headers=hdrs,
                json={"staff": "hanh", "page": "VN Rạp Phim Hào Môn", "query": "mở miệng nói Peak RMS 640"},
            )
            fts_data = await fts_resp.json()
            assert fts_data["count"] >= 1, "FTS5 must match the newly learned lesson"
            prompt_preview = fts_data["agentPromptPreview"]["promptBlock"]
            assert "Peak RMS chỉ đạt 640" in prompt_preview, "Hành's assembled 3-tier prompt must include the learned lesson"

            # Switch session to Hành: unauthorized write into bo-nho/chung/ AND spoofing 'owner' must both fail (403)
            await client.post("/api/session", headers=hdrs, json={"actor": "hanh"})
            chung_before = open(os.path.join(test_mem, "chung", "luat-an-toan-bkt.md"), "r", encoding="utf-8").read()
            unauth_resp = await client.post(
                "/api/memory/write",
                headers=hdrs,
                json={"tier": "chung", "target": "luat-an-toan-bkt", "mode": "append", "rule": "Hành tự ý sửa luật công ty"},
            )
            assert unauth_resp.status == 403, f"Expected 403 when hanh writes to chung, got {unauth_resp.status}"
            spoof_resp = await client.post(
                "/api/memory/write",
                headers=hdrs,
                json={"actor": "owner", "tier": "chung", "target": "luat-an-toan-bkt", "mode": "append", "rule": "Giả mạo owner"},
            )
            assert spoof_resp.status == 403, f"Expected 403 when hanh spoofs owner, got {spoof_resp.status}"
            chung_after = open(os.path.join(test_mem, "chung", "luat-an-toan-bkt.md"), "r", encoding="utf-8").read()
            assert chung_before == chung_after, "Rejected write must leave chung Markdown byte-for-byte unchanged"

            # Switch session to Linh Cute: authorized write into bo-nho/chung/ succeeds (200)
            await client.post("/api/session", headers=hdrs, json={"actor": "linhcute"})
            auth_resp = await client.post(
                "/api/memory/write",
                headers=hdrs,
                json={"tier": "chung", "target": "luat-an-toan-bkt", "mode": "append", "rule": "Cấm chèn nhạc bản quyền TikTok thương mại"},
            )
            assert auth_resp.status == 200, "Linh Cute must be permitted to append BKT safety rules to chung"

            # --- 4-BRAIN PROFILES & OBSIDIAN WIKI VAULT PROOFS ---
            from app import ROSTER_META

            prof_resp = await client.get("/api/ai-staff/profiles")
            assert prof_resp.status == 200
            assert len(ROSTER_META) == 14, f"Expected 14 standardized AI staff profiles, got {len(ROSTER_META)}"
            from core.agy_engine import load_staff_skills_block

            for p_meta in ROSTER_META:
                sk_loaded, sk_blk = load_staff_skills_block(p_meta["key"])
                assert len(sk_loaded) >= 1 and "=== [KỸ NĂNG THỰC THI CHUYÊN NGÀNH" in sk_blk, f"Staff {p_meta['key']} failed to load repo skills"

            ask_resp = await client.post(
                "/api/ai-engine/ask",
                headers=hdrs,
                json={"staff": "khoi", "page": "US Family Drama Shorts", "market": "Nước ngoài", "prompt": "Viết câu Hook 0-3s về Prenup"},
            )
            assert ask_resp.status == 200
            ask_data = await ask_resp.json()
            assert "bien-kich-ban-dia-hoa-phim-my-us" in ask_data.get("skillsLoaded", []), f"Expected US skill loaded for khoi, got {ask_data}"
            for p_meta in ROSTER_META:
                p_fp = os.path.join(ROOT_DIR, "nhan-su", p_meta["file"])
                p_txt = open(p_fp, "r", encoding="utf-8").read()
                assert len(p_txt) <= 6500, f"Profile {p_meta['file']} ({len(p_txt)} chars) must fit inside 6500-char agy window"
                assert "tri-thuc/" in p_txt and "bo-nho/" in p_txt, f"Profile {p_meta['file']} must specify 4-Brain Wiki + Memory wiring"

            wiki_ov_resp = await client.get("/api/wiki/overview")
            assert wiki_ov_resp.status == 200
            wiki_ov = await wiki_ov_resp.json()
            assert wiki_ov.get("obsidianCompatible") is True
            assert wiki_ov.get("totalNotes", 0) >= 22, f"Expected >= 22 seed Obsidian notes, got {wiki_ov.get('totalNotes')}"
            assert wiki_ov.get("totalLinks", 0) >= 20, f"Expected >= 20 [[Wikilinks]], got {wiki_ov.get('totalLinks')}"
            assert os.path.isfile(os.path.join(test_wiki, ".obsidian", "graph.json")), "Obsidian graph.json must exist in vault"

            # 1-Hop [[Wikilink]] Graph Recall + 4-Brain Agent Prompt Injection
            recall_resp = await client.post(
                "/api/wiki/recall",
                headers=hdrs,
                json={"staff": "hanh", "page": "VN Rạp Phim Hào Môn", "query": "Mẹ chồng thử lòng nàng dâu bằng chiếc vòng ngọc"},
            )
            assert recall_resp.status == 200
            recall_data = await recall_resp.json()
            prim_slugs = [h["slug"] for h in recall_data.get("primaryHits", [])]
            assert "Mau-Mo-Man-Thu-Long-Nang-Dau" in prim_slugs, f"Expected case study primary hit, got {prim_slugs}"
            assert len(recall_data.get("hopHits", [])) >= 1, "Expected >= 1 associative 1-hop [[Wikilink]] neighbor"
            assert "=== [VÙNG 3 · TỦ SÁCH WIKI OBSIDIAN" in prompt_preview, "Agent 4-Brain prompt must inject VÙNG 3 Wiki block"

            # News exclusion guard (400) & Promote rule -> MOC backlink (200) & Viewer guard (403)
            bad_wiki = await client.post(
                "/api/wiki/write",
                headers=hdrs,
                json={"title": "Chiến thuật kênh tin-nay-nghia-la-gi", "body": "Bản tin tổng hợp", "category": "van-hanh"},
            )
            assert bad_wiki.status == 400, f"Expected 400 rejecting excluded news page in Wiki, got {bad_wiki.status}"

            prom_resp = await client.post(
                "/api/wiki/promote",
                headers=hdrs,
                json={
                    "rule": "[2026-12-02] Bắt buộc khóa Peak RMS >= 900 và Laplacian >= 180.0 trên toàn bộ 20 cảnh Master",
                    "category": "kiem-duyet",
                    "roles": ["hanh", "tuan", "vu", "linhcute"],
                },
            )
            assert prom_resp.status == 200, f"Expected 200 on /api/wiki/promote by linhcute, got {prom_resp.status}"
            prom_note = await prom_resp.json()
            assert len(prom_note.get("backlinks", [])) >= 1, "Promoted Wiki card must be auto-linked from its MOC"

            dist_resp = await client.post(
                "/api/wiki/distill",
                headers=hdrs,
                json={
                    "title": "Giáo trình Nhịp cắt 1.8 giây Cảnh Cao trào",
                    "rawText": "## Nhịp cắt Cao trào\nỞ phút thứ 2 khi lật tẩy di chúc giả, nhịp cắt giữa Cam A 60mm và Cam B 85mm rút xuống 1.8 giây mỗi câu để giữ áp lực tâm lý.",
                    "roles": ["hanh", "tuan", "vu"],
                    "pages": ["all"],
                },
            )
            assert dist_resp.status == 200, f"Expected 200 on offline-fallback /api/wiki/distill, got {dist_resp.status}"
            dist_data = await dist_resp.json()
            assert dist_data.get("createdCount", 0) >= 1, "Distiller must create >= 1 atomic Wiki card"

            # End-to-end Smart Substep Rework API proof: [Lỗi Hậu kỳ] at Stage 3 -> routes directly to substep=4 & Chi Hậu kỳ's private notebook!
            await client.post("/api/session", headers=hdrs, json={"actor": "an"})
            await client.post("/api/write", headers=hdrs, json={"id": planted_id, "action": "forward", "data": {}})
            rework_ret = await client.post(
                "/api/write",
                headers=hdrs,
                json={"id": planted_id, "action": "back", "data": {"feedback": "[Lỗi Hậu kỳ] Độ lớn tổng thể -19 LUFS nhỏ hơn chuẩn -14 LUFS loa điện thoại"}},
            )
            assert rework_ret.status == 200
            rework_json = await rework_ret.json()
            assert rework_json["memoryLearned"] is True
            st_after_rework = await (await client.get("/api/state")).json()
            reworked_card = next(x for x in st_after_rework["records"] if x["id"] == planted_id)
            assert reworked_card["stage"] == 2 and reworked_card["substep"] == 4, f"Expected substep=4 for [Lỗi Hậu kỳ], got {reworked_card}"
            assert reworked_card["producer"] == "Chi Hậu kỳ", f"Expected producer='Chi Hậu kỳ', got {reworked_card['producer']}"
            chi_md = open(os.path.join(test_mem, "rieng", "chi", "bai-hoc.md"), "r", encoding="utf-8").read()
            assert "-19 LUFS" in chi_md, "Chi Hậu kỳ's private notebook must record the targeted post-production lesson"

            await client.post("/api/session", headers=hdrs, json={"actor": "viewer"})
            viewer_wiki = await client.post(
                "/api/wiki/write",
                headers=hdrs,
                json={"title": "Thẻ trái phép", "body": "Nội dung thử", "category": "bien-kich"},
            )
            assert viewer_wiki.status == 403, f"Expected 403 when viewer writes Wiki, got {viewer_wiki.status}"
            viewer_prom = await client.post(
                "/api/wiki/promote",
                headers=hdrs,
                json={"rule": "Quy tắc thử nghiệm dài hơn tám ký tự", "category": "bien-kich"},
            )
            assert viewer_prom.status == 403, f"Expected 403 when viewer promotes rule to Wiki, got {viewer_prom.status}"
            viewer_cloud = await client.post("/api/cloud-sync", headers=hdrs, json={"syncNow": True})
            assert viewer_cloud.status == 403, f"Expected 403 when viewer triggers cloud-sync, got {viewer_cloud.status}"
            cloud_get = await client.get("/api/cloud-sync")
            assert cloud_get.status == 200 and (await cloud_get.json())["scopedFolders"] == ["bo-nho", "tri-thuc"]

            print(
                f"PROOF SUITE PASS: migrated {len(migrated_ids)}/{len(orig_ids)} records, "
                f"origin/token/session guards verified (401/403), revision & stage guards verified (400/409), "
                f"planted QA defect learned, recalled in Stage-2 director plan & FTS5, "
                f"14 standardized 4-Brain profiles + {wiki_ov.get('totalNotes')} Obsidian Wiki notes + 1-hop [[Wikilinks]] verified."
            )
    finally:
        import gc

        gc.collect()
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    asyncio.run(run_proof_suite())
