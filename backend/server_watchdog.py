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


def _disable_windows_quickedit() -> None:
    """Prevent accidental mouse clicks inside Windows CMD from freezing the server process."""
    if os.name != "nt":
        return
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        h_stdin = kernel32.GetStdHandle(-10)  # STD_INPUT_HANDLE
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(h_stdin, ctypes.byref(mode)):
            # Clear ENABLE_QUICK_EDIT_MODE (0x0040), set ENABLE_EXTENDED_FLAGS (0x0080)
            new_mode = (mode.value & ~0x0040) | 0x0080
            kernel32.SetConsoleMode(h_stdin, new_mode)
    except Exception:
        pass


def _append_log(log_path: str, msg: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(log_path)), exist_ok=True)
    line = f"[{_ts()}] {msg}"
    print(line, flush=True)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def _snapshot_py_tree(watch_dir: str) -> dict[str, tuple[int, int]]:
    snap: dict[str, tuple[int, int]] = {}
    if not watch_dir or not os.path.isdir(watch_dir):
        return snap
    for root, dirs, files in os.walk(watch_dir):
        dirs[:] = [d for d in dirs if d != "__pycache__" and not d.startswith(".")]
        for fn in files:
            if fn.endswith(".py"):
                fp = os.path.join(root, fn)
                try:
                    st = os.stat(fp)
                    snap[os.path.relpath(fp, watch_dir)] = (int(st.st_mtime_ns), int(st.st_size))
                except OSError:
                    pass
    return snap


def _terminate_child(proc: subprocess.Popen) -> int:
    if proc.poll() is not None:
        return int(proc.returncode or 0)
    proc.terminate()
    try:
        return int(proc.wait(timeout=5.0))
    except subprocess.TimeoutExpired:
        proc.kill()
        return int(proc.wait(timeout=3.0))


def _evict_stale_watchdog_and_port(port: int, log_path: str) -> list[int]:
    """Terminate any previous server_watchdog.py or stale process holding `port` before binding."""
    my_pid = os.getpid()
    pid_file = os.path.join(HQ_ROOT, "data", f"watchdog_{port}.pid")
    os.makedirs(os.path.dirname(pid_file), exist_ok=True)
    killed: list[int] = []

    if os.name == "nt":
        ps_script = (
            f"$myPid = {my_pid}; "
            "$k = @(); "
            "Get-CimInstance Win32_Process -Filter \"Name LIKE 'python%'\" -ErrorAction SilentlyContinue | ForEach-Object { "
            "  $cl = [string]$_.CommandLine; "
            f"  if ($_.ProcessId -ne $myPid -and ($cl -match 'server_watchdog\\.py' -or ($cl -match 'backend[\\\\/]app\\.py' -and $cl -match '{port}'))) {{ "
            "    Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; $k += $_.ProcessId "
            "  } "
            "}; "
            f"$conns = Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction SilentlyContinue; "
            "foreach ($c in $conns) { "
            "  if ($c.OwningProcess -and $c.OwningProcess -ne $myPid) { "
            "    Stop-Process -Id $c.OwningProcess -Force -ErrorAction SilentlyContinue; $k += $c.OwningProcess "
            "  } "
            "}; "
            "($k | Select-Object -Unique) -join ','"
        )
        try:
            res = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps_script],
                capture_output=True,
                text=True,
                timeout=10,
            )
            out = (res.stdout or "").strip()
            if out:
                killed = [int(x) for x in out.split(",") if x.strip().isdigit()]
        except Exception:
            pass

    try:
        with open(pid_file, "w", encoding="utf-8") as pf:
            pf.write(str(my_pid))
    except OSError:
        pass

    if killed:
        _append_log(log_path, f"Evicted stale watchdog/server PIDs on port {port}: {killed}")
        time.sleep(1.0)
    return killed


def main() -> int:
    parser = argparse.ArgumentParser(description="HALICHI Central Master Server 24/7 Watchdog")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument("--restart-delay", type=float, default=5.0)
    parser.add_argument("--max-restarts", type=int, default=0, help="0 = chạy bất tử không giới hạn")
    parser.add_argument("--once", action="store_true", help="Chạy đúng 1 lượt rồi thoát (dùng kiểm thử)")
    parser.add_argument("--detached", action="store_true", help="Chạy ẩn 24/7 ghi log ra file, không phụ thuộc cửa sổ CMD")
    parser.add_argument("--no-autoreload", action="store_true", help="Tắt tự nạp lại khi code backend/*.py cập nhật")
    parser.add_argument("--watch-dir", default=BACKEND_DIR, help="Thư mục theo dõi thay đổi .py để tự hot-reload")
    parser.add_argument("--log-file", default=DEFAULT_LOG)
    parser.add_argument("--child-cmd", default="", help="Ghi đè lệnh tiến trình con (dùng cho unit test)")
    args = parser.parse_args()
    _disable_windows_quickedit()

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
        cmd = [c[1:-1] if len(c) >= 2 and c[0] == c[-1] and c[0] in ('"', "'") else c for c in cmd]
    else:
        app_py = os.path.join(BACKEND_DIR, "app.py")
        cmd = [sys.executable, app_py, "--host", str(args.host), "--port", str(args.port)]

    child_env = os.environ.copy()
    if not args.child_cmd:
        child_env.setdefault("HALICHI_ALLOW_EXTERNAL_WRITE", "1")
        _evict_stale_watchdog_and_port(int(args.port), args.log_file)

    enable_autoreload = not args.once and not args.no_autoreload
    server_out_path = os.path.join(HQ_ROOT, "data", "master_server.log")
    restarts = 0
    while not stop_requested:
        base_snap = _snapshot_py_tree(args.watch_dir) if enable_autoreload else {}
        _append_log(args.log_file, f"Starting master server: {' '.join(cmd)}")
        if args.detached:
            os.makedirs(os.path.dirname(server_out_path), exist_ok=True)
            out_fh = open(server_out_path, "a", encoding="utf-8")
            creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            child_proc = subprocess.Popen(
                cmd,
                cwd=HQ_ROOT,
                env=child_env,
                stdout=out_fh,
                stderr=out_fh,
                creationflags=creation_flags,
            )
        else:
            out_fh = None
            child_proc = subprocess.Popen(cmd, cwd=HQ_ROOT, env=child_env)
        hot_reloaded = False

        if enable_autoreload:
            while child_proc.poll() is None and not stop_requested:
                time.sleep(0.5)
                cur_snap = _snapshot_py_tree(args.watch_dir)
                if cur_snap != base_snap:
                    # Debounce brief git pull multi-file checkout writes
                    time.sleep(0.5)
                    _append_log(
                        args.log_file,
                        "Detected backend/*.py update on disk (git pull) — hot-reloading master server...",
                    )
                    _terminate_child(child_proc)
                    hot_reloaded = True
                    break

        rc = int(child_proc.wait())
        if out_fh is not None:
            try:
                out_fh.close()
            except Exception:
                pass
        _append_log(args.log_file, f"Master server exited with exit_code={rc}")

        if args.once or stop_requested:
            return int(rc)

        if hot_reloaded:
            time.sleep(0.4)
            continue

        restarts += 1
        if args.max_restarts > 0 and restarts > args.max_restarts:
            _append_log(args.log_file, f"Reached max_restarts={args.max_restarts}, stopping watchdog.")
            return int(rc)

        _append_log(args.log_file, f"Restarting master server after {args.restart_delay}s (attempt #{restarts})...")
        time.sleep(max(0.05, float(args.restart_delay)))

    return 0


if __name__ == "__main__":
    sys.exit(main())
