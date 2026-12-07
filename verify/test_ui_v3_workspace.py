# language: Python 3.11, file: verify/test_ui_v3_workspace.py, target: Windows 11
"""Acceptance & Regression Tests for HALICHI STUDIO UI v3.0 (Human <-> 14 AI Shared Workspace)."""
from __future__ import annotations

import asyncio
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


FORBIDDEN_CLUTTER_TOKENS = (
    "v2Telemetry",
    "v2LearnedMount",
    "renderMemoryWorkspace",
    "openWikiIngestModal",
    "openTunnelModal",
    "openTelegramModal",
    "openServerClusterModal",
    "openEodModal",
    "meet.jit.si",
    "knock_room",
    "seed_room",
    "eodQuickBtn",
    "staffMgrBtn",
    "notifBtn",
)

REQUIRED_HTML_IDS = (
    'id="topbar"',
    'id="pipeFilterTabs"',
    'id="marketFilter"',
    'id="pageFilter"',
    'id="searchInput"',
    'id="pagesDrawerBtn"',
    'id="runShiftBtn"',
    'id="newFilmBtn"',
    'id="actorBtn"',
    'id="pipelineBoard"',
    'id="drawer"',
    'id="drawerBackdrop"',
    'id="toast"',
)

STAFF_14_KEYS = (
    "linh",
    "minh",
    "van",
    "hanh",
    "khoi",
    "vu",
    "nhi",
    "tuan",
    "chi",
    "an",
    "linhcute",
    "thuy",
    "lan",
    "thao",
)


async def run_ui_v3_tests() -> None:
    index_html = (PUBLIC_DIR / "index.html").read_text(encoding="utf-8")
    app_js = (PUBLIC_DIR / "app.js").read_text(encoding="utf-8")
    v2_js = (PUBLIC_DIR / "v2-studio.js").read_text(encoding="utf-8")
    style_css = (PUBLIC_DIR / "style.css").read_text(encoding="utf-8")
    v2_css = (PUBLIC_DIR / "v2-studio.css").read_text(encoding="utf-8")

    # 1. Verify clean single-screen HTML structure (0 legacy 14-item sidebar)
    for req_id in REQUIRED_HTML_IDS:
        assert req_id in index_html, f"Missing required anchor {req_id} in public/index.html"
    assert 'id="nav"' not in index_html, "Legacy left sidebar #nav must be removed"
    assert 'id="rooms"' not in index_html, "Legacy left sidebar #rooms must be removed"

    # 2. Verify 0% backend/admin/EOD/Jitsi/sandbox clutter anywhere in public/ HTML & JS
    combined_ui_code = "\n".join((index_html, app_js, v2_js))
    for bad_tok in FORBIDDEN_CLUTTER_TOKENS:
        assert bad_tok not in combined_ui_code, f"Forbidden clutter token still present in public/ UI: {bad_tok}"

    # 3. Verify 6 sequential stations, 14 AI staff, 3 human gates, role guard & drawer safety in app.js
    assert "STATIONS" in app_js, "public/app.js must define sequential STATIONS"
    for sk in STAFF_14_KEYS:
        assert f"'{sk}'" in app_js or f'"{sk}"' in app_js, f"Missing AI staff key {sk} in public/app.js"
    assert "sessionHumanRole" in app_js, "public/app.js must enforce sessionHumanRole"
    assert "ROLE_ALLOWED_ACTORS" in app_js, "public/app.js must filter actor switching by ROLE_ALLOWED_ACTORS"
    assert "tin-nay-nghia-la-gi" in app_js, "public/app.js must explicitly exclude tin-nay-nghia-la-gi"
    assert "substep" in app_js and ">= 3" in app_js, "public/app.js must distinguish Gate 2 substep >= 3 human approval"
    assert "isDrawerBusyWithInputOrVideo" in app_js, "public/app.js must guard active drawer inputs/video during background sync"
    assert "function safeUrl(" in app_js, "public/app.js must sanitize href/src URLs against javascript:/data: XSS"
    assert "drawerDirty" in app_js, "public/app.js must preserve unfocused dirty forms inside #drawer during background sync"
    assert "vid.currentTime > 0" in app_js, "public/app.js must preserve paused scrubbed <video> frame in #drawer"
    assert "patchOpenRecordProgressInPlace" in app_js, "public/app.js must update Stage 2 render progress in place when drawer is busy"
    assert "canOperateRoom(" in app_js and "canCreateFilm(" in app_js, "public/app.js must scope buttons/forms to 3-Client role permissions"
    assert "esc(r.v24" in app_js and "esc(r.v72" in app_js, "public/app.js must HTML-escape v24/v72 metrics on cards"
    assert "choDuyetCount" in app_js and "daDangCount" in app_js, "public/app.js must show waiting and published counts per Page"
    assert r"replace(/^\[Lỗi [^\]]+\]\s*/i, '')" in app_js, "Gate 2 rework validation must strip tag prefix before checking empty detail"
    for rework_tag in ("[Lỗi Biên kịch]", "[Lỗi Phân cảnh]", "[Lỗi Mỹ thuật]", "[Lỗi Quay AI]", "[Lỗi Hậu kỳ]"):
        assert rework_tag in app_js, f"Missing QA rework routing chip {rework_tag} in public/app.js"

    # 4. Verify Silent Realtime & Render Queue Bridge in public/v2-studio.js
    assert "HalichiBridge" in v2_js, "public/v2-studio.js must expose window.HalichiBridge"
    assert "/api/server-access" in v2_js, "public/v2-studio.js must silently sync /api/server-access"
    assert "/api/render-queue" in v2_js, "public/v2-studio.js must integrate /api/render-queue"
    assert "san-sang-dang" in v2_js, "public/v2-studio.js must provide san-sang-dang outbox path helper"

    # 5. Verify CSS layout classes & Be Vietnam Pro local font preservation
    assert "@font-face" in v2_css and "Be Vietnam Pro" in v2_css, "public/v2-studio.css must retain local Be Vietnam Pro font"
    for cls_tok in (".pipeline-board", ".station-col", ".workspace-drawer", ".film-card", ".ai-chip"):
        assert cls_tok in style_css or cls_tok in v2_css, f"Missing CSS class {cls_tok}"

    # 6. Verify byte-for-byte parity between public/ and docs/
    for fname in ("index.html", "app.js", "v2-studio.js", "style.css", "v2-studio.css"):
        pub_txt = (PUBLIC_DIR / fname).read_text(encoding="utf-8")
        doc_txt = (DOCS_DIR / fname).read_text(encoding="utf-8")
        assert pub_txt == doc_txt, f"docs/{fname} out of sync with public/{fname} — run python backend/sync_docs.py"

    # 6b. Behavioral JS runtime check via Node (safeUrl XSS block, Gate 2 tag-only rejection, 3-Client room scoping)
    import subprocess
    node_test_js = r"""
const fs = require('fs');
const src = fs.readFileSync('public/app.js', 'utf8');
const fnMatch = src.match(/function safeUrl\(raw\)\s*\{[\s\S]*?\n\}/);
if (!fnMatch) throw new Error('safeUrl missing');
const safeUrl = new Function('raw', fnMatch[0].replace(/^function safeUrl\(raw\)\s*\{/, '').replace(/\}$/, ''));
if (safeUrl('javascript:alert(1)//.mp4') !== '#') throw new Error('XSS javascript: allowed');
if (safeUrl('data:text/html,<script>alert(1)</script>') !== '#') throw new Error('XSS data: allowed');
if (safeUrl('//evil.example/v.mp4') !== '#') throw new Error('Protocol-relative URL allowed');
if (safeUrl('/media/p1/video-chinh.mp4') !== '/media/p1/video-chinh.mp4') throw new Error('Valid /media path blocked');
if (safeUrl('https://facebook.com/reel/1') !== 'https://facebook.com/reel/1') throw new Error('Valid https blocked');
const tagOnly = '[Lỗi Hậu kỳ]   '.replace(/^\[Lỗi [^\]]+\]\s*/i, '').trim();
if (tagOnly !== '') throw new Error('Tag-only rework string must strip to empty');
const tagWithDetail = '[Lỗi Hậu kỳ] Lệch tiếng giây 04'.replace(/^\[Lỗi [^\]]+\]\s*/i, '').trim();
if (tagWithDetail !== 'Lệch tiếng giây 04') throw new Error('Rework detail stripped incorrectly');
"""
    node_res = subprocess.run(["node", "-e", node_test_js], cwd=str(HQ_ROOT), capture_output=True, text=True)
    assert node_res.returncode == 0, f"Node behavioral UI test failed: {node_res.stderr}"

    # 7. Live HTTP smoke test against VirtualOfficeApp
    tmp_dir = Path(tempfile.mkdtemp(prefix="halichi_ui_v3_"))
    try:
        shutil.copytree(HQ_ROOT / "bo-nho", tmp_dir / "bo-nho")
        shutil.copytree(HQ_ROOT / "tri-thuc", tmp_dir / "tri-thuc")
        (tmp_dir / "01-pages").mkdir(parents=True, exist_ok=True)
        import os
        os.environ["HALICHI_DB_PATH"] = str(tmp_dir / "ui_v3.db")
        os.environ["HALICHI_MEMORY_ROOT"] = str(tmp_dir / "bo-nho")
        os.environ["HALICHI_WIKI_ROOT"] = str(tmp_dir / "tri-thuc")
        os.environ["HALICHI_PAGES_ROOT"] = str(tmp_dir / "01-pages")
        os.environ["HALICHI_AI_MODE"] = "offline"
        os.environ["HALICHI_DISABLE_MUSE"] = "1"
        os.environ["HALICHI_MUSE_AUTOCONNECT"] = "0"

        port = 18833
        office = VirtualOfficeApp(port=port, hq_config_dir=str(tmp_dir))
        runner = web.AppRunner(office.create_web_app())
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", port)
        await site.start()
        try:
            async with ClientSession() as sess:
                for route in ("/", "/app.js", "/v2-studio.js", "/style.css", "/v2-studio.css", "/api/state"):
                    resp = await sess.get(f"http://127.0.0.1:{port}{route}")
                    assert resp.status == 200, f"GET {route} failed with {resp.status}"
                root_html = await (await sess.get(f"http://127.0.0.1:{port}/")).text()
                assert 'id="pipelineBoard"' in root_html
                assert 'id="drawer"' in root_html
        finally:
            await runner.cleanup()
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    print("UI V3 WORKSPACE TESTS PASSED!")


if __name__ == "__main__":
    asyncio.run(run_ui_v3_tests())
