# language: Python 3.11, file: verify/test_task4_remote_cli.py, target: Windows 11
"""TDD Verification for Task 4: Zero-dependency Antigravity Remote Command Bridge (backend/hq_remote_cli.py)."""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

from aiohttp import web

HQ_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = HQ_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import VirtualOfficeApp  # noqa: E402


async def _run_cli(*args: str, env: dict[str, str] | None = None) -> tuple[int, str, str]:
    cli_path = BACKEND_DIR / "hq_remote_cli.py"
    proc = await asyncio.create_subprocess_exec(
        sys.executable,
        str(cli_path),
        *args,
        cwd=str(HQ_ROOT),
        env=env or os.environ.copy(),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    out_b, err_b = await asyncio.wait_for(proc.communicate(), timeout=20.0)
    return (
        int(proc.returncode or 0),
        (out_b or b"").decode("utf-8", errors="replace").strip(),
        (err_b or b"").decode("utf-8", errors="replace").strip(),
    )


async def run_task4_tests() -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="halichi_t4_cli_"))
    try:
        mem_dir = tmp_dir / "bo-nho"
        wiki_dir = tmp_dir / "tri-thuc"
        pages_dir = tmp_dir / "01-pages"
        shutil.copytree(HQ_ROOT / "bo-nho", mem_dir)
        shutil.copytree(HQ_ROOT / "tri-thuc", wiki_dir)
        pages_dir.mkdir(parents=True, exist_ok=True)

        db_path = tmp_dir / "office_t4.db"
        port = 18814
        os.environ["HALICHI_DB_PATH"] = str(db_path)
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
        url = f"http://127.0.0.1:{port}"

        cfg_ceo = tmp_dir / "client_ceo.json"
        cfg_prod = tmp_dir / "client_prod.json"
        cfg_qa = tmp_dir / "client_qa.json"

        try:
            # 1. Connect all 3 client configs via CLI
            rc, out, err = await _run_cli("connect", "--url", url, "--pin", "111999", "--config", str(cfg_ceo))
            assert rc == 0, f"CEO connect failed: {err} {out}"
            assert json.loads(out)["humanRole"] == "human_ceo"

            rc, out, err = await _run_cli("connect", "--url", url, "--pin", "222888", "--config", str(cfg_prod))
            assert rc == 0, f"Producer connect failed: {err} {out}"
            assert json.loads(out)["humanRole"] == "human_producer"

            rc, out, err = await _run_cli("connect", "--url", url, "--pin", "333777", "--config", str(cfg_qa))
            assert rc == 0, f"QA connect failed: {err} {out}"
            assert json.loads(out)["humanRole"] == "human_qa"

            # 2. Client 2 (Producer) creates key, chats with Room 2, pushes Stage 0 -> 1, fails to approve Gate 1
            rc, out, err = await _run_cli(
                "--config",
                str(cfg_prod),
                "create-key",
                "--title",
                "Việt | Hào môn | Điều khiển từ Antigravity Máy Con 2",
                "--market",
                "Việt Nam",
                "--page",
                "VN Phim Gia Đình",
            )
            assert rc == 0, f"create-key failed: {err} {out}"
            rec_id = json.loads(out)["id"]

            rc, out, err = await _run_cli("--config", str(cfg_prod), "chat", "--room", "2", "--msg", "@Hạnh tối ưu câu thoại mở màn nhé")
            assert rc == 0, f"chat failed: {err} {out}"
            await asyncio.sleep(0.35)

            rc, out, _ = await _run_cli("--config", str(cfg_prod), "approve", "--id", rec_id)  # Stage 0 -> 1
            assert rc == 0

            rc_blocked, _, _ = await _run_cli("--config", str(cfg_prod), "approve", "--id", rec_id)  # Stage 1 -> 2 blocked!
            assert rc_blocked != 0, "Producer CLI must be blocked from approving Gate 1"

            # 3. Client 1 (CEO) approves Gate 1 (Stage 1 -> 2)
            rc, out, err = await _run_cli("--config", str(cfg_ceo), "approve", "--id", rec_id)
            assert rc == 0, f"CEO Gate 1 approve failed: {err} {out}"

            # 4. Client 2 enqueues render & moves Stage 2 -> 3
            rc, out, err = await _run_cli("--config", str(cfg_prod), "enqueue-render", "--id", rec_id)
            assert rc == 0 and json.loads(out)["ok"] is True
            rc, _, _ = await _run_cli("--config", str(cfg_prod), "approve", "--id", rec_id)  # Stage 2 -> 3
            assert rc == 0

            # 5. Client 3 (QA) tests reject (Stage 3 -> 2), Producer re-submits (2 -> 3), QA approves Gate 2 (3 -> 4), submits 72h metrics -> Stage 6
            rc, out, err = await _run_cli(
                "--config",
                str(cfg_qa),
                "reject",
                "--id",
                rec_id,
                "--reason",
                "[Lỗi Hậu kỳ] Âm lượng 3s đầu hơi nhỏ",
            )
            assert rc == 0, f"QA reject failed: {err} {out}"

            rc, _, _ = await _run_cli("--config", str(cfg_prod), "approve", "--id", rec_id)  # Back to Stage 3
            assert rc == 0
            rc, _, _ = await _run_cli("--config", str(cfg_qa), "approve", "--id", rec_id, "--note", "Video đạt chuẩn xuất bản!")  # Stage 3 -> 4
            assert rc == 0
            rc, _, _ = await _run_cli("--config", str(cfg_qa), "approve", "--id", rec_id)  # Stage 4 -> 5
            assert rc == 0
            rc, _, _ = await _run_cli("--config", str(cfg_qa), "metrics", "--id", rec_id, "--v24", "8500", "--v72", "24000", "--e72", "1900", "--forward")
            assert rc == 0

            # 6. Client 1 (CEO) checks status & decides Gate 3 (72h)
            rc, out, err = await _run_cli("--config", str(cfg_ceo), "status")
            assert rc == 0 and json.loads(out)["stageCounts"]["6"] == 1
            rc, out, err = await _run_cli("--config", str(cfg_ceo), "decision-72h", "--id", rec_id, "--choice", "Làm tiếp", "--direction", "Giữ nguyên dàn diễn viên")
            assert rc == 0, f"CEO 72h decision failed: {err} {out}"

            print("TASK 4 TESTS PASSED!")
        finally:
            await runner.cleanup()
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    asyncio.run(run_task4_tests())
