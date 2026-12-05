# language: Python 3.11, file: backend/server_watchdog.py, target: Windows 11
"""24/7 Supervisor Watchdog keeping HALICHI Master Server (--host 0.0.0.0 --port 8787) alive across crashes."""
from __future__ import annotations

import argparse
import os
import shlex
import signal
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
HQ_ROOT = os.path.dirname(BACKEND_DIR)
DEFAULT_LOG = os.path.join(HQ_ROOT, "data", "watchdog.log")
VN_TZ = timezone(timedelta(hours=7))


def _ts() -> str:
    return datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S+07:00")


def _append_log(log_path: str, msg: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(log_path)), exist_ok=True)
    line = f"[{_ts()}] {msg}"
    print(line, flush=True)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="HALICHI Central Master Server 24/7 Watchdog")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument("--restart-delay", type=float, default=5.0)
    parser.add_argument("--max-restarts", type=int, default=0, help="0 = chạy bất tử không giới hạn")
    parser.add_argument("--once", action="store_true", help="Chạy đúng 1 lượt rồi thoát (dùng kiểm thử)")
    parser.add_argument("--log-file", default=DEFAULT_LOG)
    parser.add_argument("--child-cmd", default="", help="Ghi đè lệnh tiến trình con (dùng cho unit test)")
    args = parser.parse_args()

    stop_requested = False
    child_proc: subprocess.Popen | None = None

    def _handle_sig(_signum, _frame):
        nonlocal stop_requested
        stop_requested = True
        if child_proc is not None and child_proc.poll() is None:
            child_proc.terminate()

    signal.signal(signal.SIGINT, _handle_sig)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _handle_sig)

    if args.child_cmd:
        cmd = shlex.split(args.child_cmd, posix=(os.name != "nt"))
        # Strip outer quotes on Windows shlex when needed
        cmd = [c[1:-1] if len(c) >= 2 and c[0] == c[-1] and c[0] in ('"', "'") else c for c in cmd]
    else:
        app_py = os.path.join(BACKEND_DIR, "app.py")
        cmd = [sys.executable, app_py, "--host", str(args.host), "--port", str(args.port)]

    child_env = os.environ.copy()
    if not args.child_cmd:
        child_env.setdefault("HALICHI_ALLOW_EXTERNAL_WRITE", "1")

    restarts = 0
    while not stop_requested:
        _append_log(args.log_file, f"Starting master server: {' '.join(cmd)}")
        child_proc = subprocess.Popen(cmd, cwd=HQ_ROOT, env=child_env)
        rc = child_proc.wait()
        _append_log(args.log_file, f"Master server exited with exit_code={rc}")

        if args.once or stop_requested:
            return int(rc)

        restarts += 1
        if args.max_restarts > 0 and restarts > args.max_restarts:
            _append_log(args.log_file, f"Reached max_restarts={args.max_restarts}, stopping watchdog.")
            return int(rc)

        _append_log(args.log_file, f"Restarting master server after {args.restart_delay}s (attempt #{restarts})...")
        time.sleep(max(0.05, float(args.restart_delay)))

    return 0


if __name__ == "__main__":
    sys.exit(main())
