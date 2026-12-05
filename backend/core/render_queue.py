# language: Python 3.11, file: backend/core/render_queue.py, target: Windows 11
"""SQLite-backed FIFO Render Job Queue preventing Muse/FFmpeg concurrency collisions and surviving power loss."""
from __future__ import annotations

import asyncio
import os
import sqlite3
import threading
import uuid
from typing import Awaitable, Callable

from .database import utc_now_iso
from .rules import is_excluded_news_page


class RenderJobQueue:
    """Serializes heavy video rendering jobs (default max_concurrent=1) with SQLite crash recovery."""

    def __init__(
        self,
        db_path: str,
        spawn_fn: Callable[[str, bool], Awaitable[int]],
        on_change: Callable[[dict], Awaitable[None]] | None = None,
        max_concurrent: int = 1,
    ):
        self.db_path = os.path.abspath(db_path)
        self.spawn_fn = spawn_fn
        self.on_change = on_change
        self.max_concurrent = max(1, int(max_concurrent))
        self._lock = threading.RLock()
        self._wakeup: asyncio.Event | None = None
        self._worker_task: asyncio.Task | None = None
        self._active_tasks: set[asyncio.Task] = set()
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS render_jobs (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id TEXT UNIQUE NOT NULL,
                    record_id TEXT NOT NULL,
                    allow_fallback INTEGER NOT NULL DEFAULT 0,
                    requested_by TEXT NOT NULL DEFAULT 'producer',
                    status TEXT NOT NULL DEFAULT 'queued',
                    created_at TEXT NOT NULL,
                    started_at TEXT,
                    finished_at TEXT,
                    error_msg TEXT DEFAULT ''
                )
                """
            )
            conn.commit()

    def _row_to_dict(self, row: sqlite3.Row, queued_positions: dict[str, int]) -> dict:
        jid = str(row["job_id"])
        st = str(row["status"])
        return {
            "jobId": jid,
            "recordId": str(row["record_id"]),
            "allowFallback": bool(row["allow_fallback"]),
            "requestedBy": str(row["requested_by"] or "producer"),
            "status": st,
            "position": queued_positions.get(jid, 0) if st == "queued" else 0,
            "createdAt": str(row["created_at"] or ""),
            "startedAt": str(row["started_at"] or ""),
            "finishedAt": str(row["finished_at"] or ""),
            "errorMsg": str(row["error_msg"] or ""),
        }

    def _compute_queued_positions(self, conn: sqlite3.Connection) -> dict[str, int]:
        q_rows = conn.execute(
            "SELECT job_id FROM render_jobs WHERE status = 'queued' ORDER BY seq ASC"
        ).fetchall()
        return {str(r["job_id"]): idx + 1 for idx, r in enumerate(q_rows)}

    def enqueue(self, record_id: str, allow_fallback: bool = False, requested_by: str = "producer") -> dict:
        rid = str(record_id or "").strip()
        if not rid:
            raise ValueError("Mã hồ sơ (record_id) không được để trống khi đưa vào Hàng đợi Quay.")
        if is_excluded_news_page(rid):
            raise ValueError("Không cho phép đưa kênh tin tức vào Hàng đợi Quay Phim AI.")

        with self._lock, self._connect() as conn:
            existing = conn.execute(
                """
                SELECT * FROM render_jobs
                WHERE record_id = ? AND status IN ('queued', 'running')
                ORDER BY seq ASC LIMIT 1
                """,
                (rid,),
            ).fetchone()
            if existing:
                pos_map = self._compute_queued_positions(conn)
                return self._row_to_dict(existing, pos_map)

            jid = "RJ-" + uuid.uuid4().hex[:8].upper()
            now_iso = utc_now_iso()
            conn.execute(
                """
                INSERT INTO render_jobs (job_id, record_id, allow_fallback, requested_by, status, created_at)
                VALUES (?, ?, ?, ?, 'queued', ?)
                """,
                (jid, rid, 1 if allow_fallback else 0, str(requested_by or "producer"), now_iso),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM render_jobs WHERE job_id = ?", (jid,)).fetchone()
            pos_map = self._compute_queued_positions(conn)
            job_dict = self._row_to_dict(row, pos_map)

        if self._wakeup is not None:
            self._wakeup.set()
        return job_dict

    def cancel(self, job_id_or_record_id: str) -> bool:
        target = str(job_id_or_record_id or "").strip()
        if not target:
            return False
        now_iso = utc_now_iso()
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                """
                UPDATE render_jobs
                SET status = 'cancelled', finished_at = ?
                WHERE status = 'queued' AND (job_id = ? OR record_id = ?)
                """,
                (now_iso, target, target),
            )
            conn.commit()
            return cur.rowcount > 0

    def recover_interrupted_jobs(self) -> int:
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                """
                UPDATE render_jobs
                SET status = 'queued', started_at = NULL
                WHERE status = 'running'
                """
            )
            conn.commit()
            return cur.rowcount

    def list_jobs(self, limit: int = 30) -> list[dict]:
        with self._lock, self._connect() as conn:
            pos_map = self._compute_queued_positions(conn)
            rows = conn.execute(
                "SELECT * FROM render_jobs ORDER BY seq DESC LIMIT ?",
                (max(1, int(limit)),),
            ).fetchall()
            return [self._row_to_dict(r, pos_map) for r in reversed(rows)]

    def get_summary(self, limit: int = 20) -> dict:
        with self._lock, self._connect() as conn:
            running_cnt = conn.execute("SELECT COUNT(*) AS c FROM render_jobs WHERE status = 'running'").fetchone()["c"]
            queued_cnt = conn.execute("SELECT COUNT(*) AS c FROM render_jobs WHERE status = 'queued'").fetchone()["c"]
            pos_map = self._compute_queued_positions(conn)
            rows = conn.execute(
                "SELECT * FROM render_jobs ORDER BY seq DESC LIMIT ?",
                (max(1, int(limit)),),
            ).fetchall()
            jobs = [self._row_to_dict(r, pos_map) for r in reversed(rows)]
        return {
            "ok": True,
            "maxConcurrent": self.max_concurrent,
            "runningCount": int(running_cnt),
            "queuedCount": int(queued_cnt),
            "jobs": jobs,
        }

    def _claim_next_queued(self) -> sqlite3.Row | None:
        now_iso = utc_now_iso()
        with self._lock, self._connect() as conn:
            running_cnt = conn.execute("SELECT COUNT(*) AS c FROM render_jobs WHERE status = 'running'").fetchone()["c"]
            if int(running_cnt) >= self.max_concurrent:
                return None
            nxt = conn.execute(
                "SELECT * FROM render_jobs WHERE status = 'queued' ORDER BY seq ASC LIMIT 1"
            ).fetchone()
            if not nxt:
                return None
            conn.execute(
                "UPDATE render_jobs SET status = 'running', started_at = ? WHERE job_id = ?",
                (now_iso, nxt["job_id"]),
            )
            conn.commit()
            return conn.execute("SELECT * FROM render_jobs WHERE job_id = ?", (nxt["job_id"],)).fetchone()

    def _finish_job(self, job_id: str, ok: bool, error_msg: str = "") -> None:
        now_iso = utc_now_iso()
        st = "done" if ok else "failed"
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE render_jobs SET status = ?, finished_at = ?, error_msg = ? WHERE job_id = ?",
                (st, now_iso, error_msg[:300], job_id),
            )
            conn.commit()

    async def _notify_change(self) -> None:
        if self.on_change:
            try:
                await self.on_change(self.get_summary())
            except Exception:
                pass

    async def _execute_claimed_row(self, row: sqlite3.Row) -> None:
        jid = str(row["job_id"])
        rid = str(row["record_id"])
        allow_fb = bool(row["allow_fallback"])
        await self._notify_change()
        try:
            rc = await self.spawn_fn(rid, allow_fb)
            self._finish_job(jid, ok=(rc == 0), error_msg="" if rc == 0 else f"exit_code={rc}")
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            self._finish_job(jid, ok=False, error_msg=str(exc))
        await self._notify_change()
        if self._wakeup is not None:
            self._wakeup.set()

    async def _worker_loop(self) -> None:
        assert self._wakeup is not None
        while True:
            claimed = self._claim_next_queued()
            if claimed is not None:
                t = asyncio.create_task(self._execute_claimed_row(claimed))
                self._active_tasks.add(t)
                t.add_done_callback(self._active_tasks.discard)
                continue
            self._wakeup.clear()
            # Re-check once after clear to prevent missed signal race
            if self._claim_next_queued() is not None:
                self._wakeup.set()
                continue
            await self._wakeup.wait()

    def start_worker(self) -> None:
        if self._worker_task is not None and not self._worker_task.done():
            return
        self._wakeup = asyncio.Event()
        self._wakeup.set()
        self._worker_task = asyncio.create_task(self._worker_loop())

    async def stop_worker(self) -> None:
        if self._worker_task is not None:
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass
            self._worker_task = None
        for t in list(self._active_tasks):
            t.cancel()
            try:
                await t
            except asyncio.CancelledError:
                pass
        self._active_tasks.clear()
