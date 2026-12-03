# language: Python 3.11, file: backend/core/brain_sync.py, target: Windows 11
"""Automatic Background Git Cloud Sync for `bo-nho/` (3-Tier Memory) and `tri-thuc/` (Obsidian Wiki)."""
from __future__ import annotations

import asyncio
import os
import shutil
import subprocess
import time
from datetime import datetime, timedelta, timezone

VN_TZ = timezone(timedelta(hours=7))
SCOPED_PATHS = ("bo-nho", "tri-thuc")


def _vn_stamp() -> str:
    return datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S")


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class BrainGitSync:
    """Debounced auto-commit/push & periodic pull scoped strictly to `bo-nho/` and `tri-thuc/`."""

    def __init__(
        self,
        repo_root: str,
        debounce_sec: float = 30.0,
        pull_interval_sec: float = 300.0,
        on_pulled_callback=None,
    ) -> None:
        self.repo_root = os.path.abspath(repo_root)
        self.debounce_sec = debounce_sec
        self.pull_interval_sec = pull_interval_sec
        self.on_pulled_callback = on_pulled_callback

        self.disabled_by_env = os.environ.get("HALICHI_DISABLE_GIT_SYNC") == "1"
        self.git_bin = shutil.which("git")
        self._dirty_since: float | None = None
        self._lock = asyncio.Lock()

        self.state: dict = {
            "enabled": not self.disabled_by_env,
            "gitAvailable": bool(self.git_bin),
            "scopedFolders": list(SCOPED_PATHS),
            "debounceSeconds": int(debounce_sec),
            "pullIntervalSeconds": int(pull_interval_sec),
            "busy": False,
            "pendingPush": False,
            "lastPullAt": None,
            "lastPushAt": None,
            "lastCommit": "",
            "lastError": "",
        }

    def mark_dirty(self) -> None:
        if not self.state["enabled"] or self.disabled_by_env:
            return
        if self._dirty_since is None:
            self._dirty_since = time.monotonic()
        self.state["pendingPush"] = True

    def get_status(self, persisted_cfg: dict | None = None) -> dict:
        if isinstance(persisted_cfg, dict) and "enabled" in persisted_cfg and not self.disabled_by_env:
            self.state["enabled"] = bool(persisted_cfg["enabled"])
        return {"ok": True, **self.state}

    async def _run_git(self, *args: str, timeout_sec: float = 35.0) -> tuple[int, str, str]:
        if not self.git_bin:
            return 127, "", "Không tìm thấy công cụ git trên máy."
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"
        proc = await asyncio.create_subprocess_exec(
            self.git_bin,
            *args,
            cwd=self.repo_root,
            env=env,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            creationflags=flags,
        )
        try:
            out_b, err_b = await asyncio.wait_for(proc.communicate(), timeout=timeout_sec)
        except asyncio.TimeoutError:
            if proc.returncode is None:
                proc.kill()
                await proc.wait()
            return 124, "", "Quá thời gian kết nối Git từ xa (timeout)."
        return (
            proc.returncode or 0,
            (out_b or b"").decode("utf-8", errors="replace").strip(),
            (err_b or b"").decode("utf-8", errors="replace").strip(),
        )

    async def has_scoped_disk_changes(self) -> bool:
        existing_paths = [p for p in SCOPED_PATHS if os.path.exists(os.path.join(self.repo_root, p))]
        if not existing_paths:
            return False
        rc, out, _ = await self._run_git("status", "--porcelain", "--", *existing_paths)
        return rc == 0 and bool(out.strip())

    async def sync_now(self, push_changes: bool = True, pull_remote: bool = True, reason: str = "auto") -> dict:
        """Atomically commits scoped `bo-nho/` & `tri-thuc/` edits (never touching code), pulls with rebase, and pushes."""
        if self.disabled_by_env or not self.git_bin:
            return self.get_status()
        if not os.path.isdir(os.path.join(self.repo_root, ".git")):
            self.state["lastError"] = "Thư mục hiện tại chưa khởi tạo kho Git."
            return self.get_status()

        async with self._lock:
            self.state["busy"] = True
            try:
                existing_paths = [p for p in SCOPED_PATHS if os.path.exists(os.path.join(self.repo_root, p))]
                committed_new = False

                if push_changes and existing_paths:
                    rc_st, out_st, _ = await self._run_git("status", "--porcelain", "--", *existing_paths)
                    if rc_st == 0 and out_st.strip():
                        await self._run_git("add", "-A", "--", *existing_paths)
                        _, staged_out, _ = await self._run_git("diff", "--cached", "--name-only", "--", *existing_paths)
                        staged_files = [ln.strip() for ln in staged_out.splitlines() if ln.strip()]
                        if staged_files:
                            msg = f"chore(brain): auto-sync bo-nho & tri-thuc [{_vn_stamp()}] ({reason})"
                            rc_cm, _, err_cm = await self._run_git("commit", "-m", msg, "--", *staged_files)
                            if rc_cm == 0:
                                committed_new = True
                                _, head_sha, _ = await self._run_git("rev-parse", "--short", "HEAD")
                                self.state["lastCommit"] = head_sha
                            elif "nothing to commit" not in err_cm.lower():
                                self.state["lastError"] = err_cm[:220]

                _, remotes, _ = await self._run_git("remote")
                has_origin = "origin" in (remotes or "").splitlines()

                if pull_remote and has_origin:
                    _, cur_branch, _ = await self._run_git("rev-parse", "--abbrev-ref", "HEAD")
                    branch = cur_branch if cur_branch and cur_branch != "HEAD" else "main"
                    _, before_sha, _ = await self._run_git("rev-parse", "HEAD")
                    rc_pl, _, err_pl = await self._run_git(
                        "pull", "--rebase", "--autostash", "-X", "ours", "origin", branch, timeout_sec=40.0
                    )
                    if rc_pl == 0:
                        self.state["lastPullAt"] = _utc_iso()
                        self.state["lastError"] = ""
                        _, after_sha, _ = await self._run_git("rev-parse", "HEAD")
                        if after_sha != before_sha and self.on_pulled_callback:
                            await self.on_pulled_callback()
                    else:
                        await self._run_git("rebase", "--abort")
                        self.state["lastError"] = f"Pull: {err_pl[:200]}"

                if push_changes and has_origin and (committed_new or reason == "manual"):
                    _, cur_branch, _ = await self._run_git("rev-parse", "--abbrev-ref", "HEAD")
                    branch = cur_branch if cur_branch and cur_branch != "HEAD" else "main"
                    rc_ps, _, err_ps = await self._run_git("push", "origin", f"HEAD:{branch}", timeout_sec=40.0)
                    if rc_ps == 0:
                        self.state["lastPushAt"] = _utc_iso()
                        self.state["lastError"] = ""
                        self._dirty_since = None
                        self.state["pendingPush"] = False
                    else:
                        self.state["lastError"] = f"Push: {err_ps[:200]}"
                elif not await self.has_scoped_disk_changes():
                    self._dirty_since = None
                    self.state["pendingPush"] = False

                return self.get_status()
            finally:
                self.state["busy"] = False

    async def background_loop(self, get_cfg_fn) -> None:
        """Runs initial pull on startup, checks 30s debounce for edits (including external Obsidian edits), and pulls every 5m."""
        if self.disabled_by_env or not self.git_bin:
            return
        await asyncio.sleep(2.5)
        cfg0 = get_cfg_fn()
        if cfg0.get("enabled", True):
            await self.sync_now(push_changes=False, pull_remote=True, reason="startup_pull")

        last_pull_mono = time.monotonic()
        while True:
            try:
                await asyncio.sleep(5.0)
                cfg = get_cfg_fn()
                enabled = bool(cfg.get("enabled", True))
                self.state["enabled"] = enabled
                if not enabled:
                    continue

                # Also detect external edits made directly in Obsidian Desktop!
                if self._dirty_since is None and await self.has_scoped_disk_changes():
                    self._dirty_since = time.monotonic()
                    self.state["pendingPush"] = True

                now_m = time.monotonic()
                if self._dirty_since is not None and (now_m - self._dirty_since) >= self.debounce_sec:
                    await self.sync_now(push_changes=True, pull_remote=True, reason="debounce_30s")
                    last_pull_mono = time.monotonic()
                elif (now_m - last_pull_mono) >= self.pull_interval_sec:
                    await self.sync_now(push_changes=False, pull_remote=True, reason="periodic_5m")
                    last_pull_mono = time.monotonic()
            except asyncio.CancelledError:
                break
            except Exception as exc:
                self.state["lastError"] = str(exc)[:200]
