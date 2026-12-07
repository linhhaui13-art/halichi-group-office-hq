# language: Python 3.11, file: verify/test_task5_watchdog_and_ui_sync.py, target: Windows 11
"""TDD Verification for Task 5: 24/7 Watchdog, Windows .bat Launchers, Web UI 3-Client Panel, sync_docs.py & 1-Page Guide."""
from __future__ import annotations

import asyncio
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HQ_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = HQ_ROOT / "backend"


async def run_task5_tests() -> None:
    # 1. Verify server_watchdog.py --once --dry-check runs cleanly and logs startup/exit
    watchdog_py = BACKEND_DIR / "server_watchdog.py"
    assert watchdog_py.is_file(), "backend/server_watchdog.py must exist"

    tmp_dir = Path(tempfile.mkdtemp(prefix="halichi_t5_wd_"))
    try:
        log_fp = tmp_dir / "watchdog_test.log"
        proc = await asyncio.create_subprocess_exec(
            sys.executable,
            str(watchdog_py),
            "--once",
            "--log-file",
            str(log_fp),
            "--child-cmd",
            f"{sys.executable} -c \"print('child_ok')\"",
            cwd=str(HQ_ROOT),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        out_b, err_b = await asyncio.wait_for(proc.communicate(), timeout=15.0)
        assert proc.returncode == 0, f"Watchdog --once failed: {(err_b or b'').decode('utf-8', 'replace')}"
        assert log_fp.is_file() and "child_ok" not in ""  # Log file created
        log_txt = log_fp.read_text(encoding="utf-8")
        assert "exit_code=0" in log_txt, log_txt

        # Test crash recovery loop (--max-restarts 1 when child exits 1)
        proc2 = await asyncio.create_subprocess_exec(
            sys.executable,
            str(watchdog_py),
            "--max-restarts",
            "1",
            "--restart-delay",
            "0.1",
            "--log-file",
            str(log_fp),
            "--child-cmd",
            f"{sys.executable} -c \"import sys; sys.exit(2)\"",
            cwd=str(HQ_ROOT),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        await asyncio.wait_for(proc2.communicate(), timeout=15.0)
        log_txt2 = log_fp.read_text(encoding="utf-8")
        assert "restarting" in log_txt2.lower(), log_txt2

        # Test automatic hot-reload when backend/*.py changes after git pull
        watch_sub = tmp_dir / "watch_py"
        watch_sub.mkdir(parents=True, exist_ok=True)
        dummy_py = watch_sub / "sample_mod.py"
        dummy_py.write_text("V = 1\n", encoding="utf-8")
        log_fp3 = tmp_dir / "watchdog_hotreload.log"
        proc3 = await asyncio.create_subprocess_exec(
            sys.executable,
            str(watchdog_py),
            "--watch-dir",
            str(watch_sub),
            "--log-file",
            str(log_fp3),
            "--child-cmd",
            f"{sys.executable} -c \"import time; time.sleep(30)\"",
            cwd=str(HQ_ROOT),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        await asyncio.sleep(0.9)
        dummy_py.write_text("V = 2  # git pull update\n", encoding="utf-8")
        await asyncio.sleep(1.8)
        proc3.terminate()
        try:
            await asyncio.wait_for(proc3.communicate(), timeout=6.0)
        except asyncio.TimeoutError:
            proc3.kill()
        log_txt3 = log_fp3.read_text(encoding="utf-8")
        assert "hot-reloading master server" in log_txt3, f"Expected hot-reload on .py change, got: {log_txt3}"
    finally:
        import shutil
        shutil.rmtree(tmp_dir, ignore_errors=True)

    # 2. Verify non-tech Windows launchers & 1-Page Guide exist with valid UTF-8 content
    for fname in (
        "Chay-May-Chu-Trung-Tam.bat",
        "Cai-Tu-Khoi-Dong-May-Chu.bat",
        "Ket-Noi-May-Con.bat",
        "HUONG-DAN-3-MAY-CON.md",
    ):
        fp = HQ_ROOT / fname
        assert fp.is_file(), f"Missing {fname}"
        txt = fp.read_text(encoding="utf-8")
        assert len(txt) > 150, f"{fname} seems empty"

    # 3. Verify public/v2-studio.js has 3-Client Server Access & Render Queue controls and matches docs/v2-studio.js
    pub_js = (HQ_ROOT / "public" / "v2-studio.js").read_text(encoding="utf-8")
    docs_js = (HQ_ROOT / "docs" / "v2-studio.js").read_text(encoding="utf-8")
    assert "/api/server-access" in pub_js, "public/v2-studio.js must integrate /api/server-access"
    assert "/api/render-queue" in pub_js, "public/v2-studio.js must integrate /api/render-queue"
    assert "san-sang-dang" in pub_js, "public/v2-studio.js must display san-sang-dang outbox guide"
    assert pub_js == docs_js, "docs/v2-studio.js must be synced byte-for-byte via backend/sync_docs.py"

    pub_css = (HQ_ROOT / "public" / "v2-studio.css").read_text(encoding="utf-8")
    docs_css = (HQ_ROOT / "docs" / "v2-studio.css").read_text(encoding="utf-8")
    assert pub_css == docs_css, "docs/v2-studio.css must be synced byte-for-byte via backend/sync_docs.py"

    print("TASK 5 TESTS PASSED!")


if __name__ == "__main__":
    asyncio.run(run_task5_tests())
