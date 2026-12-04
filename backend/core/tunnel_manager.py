# language: Python 3.11, file: backend/core/tunnel_manager.py, target: Windows 11
"""Cloudflare Tunnel manager + remote Team Access PIN guard for shared realtime office."""
from __future__ import annotations

import asyncio
import json
import os
import re
import secrets
import shutil
import subprocess
import urllib.request
from pathlib import Path
from typing import Callable, Awaitable

CLOUDFLARED_WIN_AMD64_URL = (
    "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"
)
TRYCLOUDFLARE_RE = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com", re.IGNORECASE)


def is_loopback_host(host_header: str, remote_ip: str) -> bool:
    """Returns True ONLY when request genuinely originates locally without Cloudflare proxy headers."""
    ip = (remote_ip or "").strip().lower()
    if ip not in ("127.0.0.1", "::1", "localhost", "::ffff:127.0.0.1"):
        return False
    h = (host_header or "").split(":", 1)[0].strip().lower()
    return h in ("localhost", "127.0.0.1", "[::1]", "::1")


class CloudflareTunnelManager:
    """Manages optional cloudflared subprocess and PIN protection for remote team collaboration."""

    def __init__(
        self,
        hq_root: str,
        local_port: int = 8787,
        on_change: Callable[[dict], Awaitable[None]] | None = None,
    ):
        self.hq_root = os.path.abspath(hq_root)
        self.local_port = int(local_port)
        self.on_change = on_change
        self.config_path = os.path.join(self.hq_root, "config.local.json")
        self.managed_bin_path = os.path.join(self.hq_root, "tools", "cloudflared", "cloudflared.exe")

        self._proc: asyncio.subprocess.Process | None = None
        self._reader_task: asyncio.Task | None = None
        self.public_url: str = ""
        self.busy_installing: bool = False
        self.last_error: str = ""
        self._state = self._load_saved_config()

    def _load_full_local_json(self) -> dict:
        try:
            if os.path.isfile(self.config_path):
                with open(self.config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        return data
        except Exception:
            pass
        return {}

    def _save_tunnel_config(self, cfg: dict) -> None:
        full = self._load_full_local_json()
        full["tunnel"] = cfg
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(full, f, ensure_ascii=False, indent=2)

    def _load_saved_config(self) -> dict:
        full = self._load_full_local_json()
        tun = full.get("tunnel") if isinstance(full.get("tunnel"), dict) else {}
        pin = str(tun.get("accessPin") or "").strip()
        if not pin:
            pin = f"{secrets.randbelow(900000) + 100000}"
            tun["accessPin"] = pin
            tun.setdefault("requirePin", True)
            self._save_tunnel_config(tun)
        return {
            "requirePin": bool(tun.get("requirePin", True)),
            "accessPin": pin,
            "namedTunnelToken": str(tun.get("namedTunnelToken") or "").strip(),
            "customDomain": str(tun.get("customDomain") or "").strip(),
        }

    def find_binary(self) -> str | None:
        if os.path.isfile(self.managed_bin_path):
            return self.managed_bin_path
        which_bin = shutil.which("cloudflared") or shutil.which("cloudflared.exe")
        if which_bin and os.path.isfile(which_bin):
            return which_bin
        candidates = [
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "cloudflared" / "cloudflared.exe",
            Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "cloudflared" / "cloudflared.exe",
            Path.home() / ".cloudflared" / "cloudflared.exe",
        ]
        for c in candidates:
            if c.is_file():
                return str(c)
        return None

    def is_running(self) -> bool:
        return self._proc is not None and self._proc.returncode is None

    def verify_pin(self, candidate: str) -> bool:
        if not self._state.get("requirePin", True):
            return True
        expected = str(self._state.get("accessPin") or "").strip()
        if not expected:
            return True
        return secrets.compare_digest(str(candidate or "").strip(), expected)

    def get_status(self, include_pin: bool = False) -> dict:
        bin_path = self.find_binary()
        running = self.is_running()
        url = self.public_url
        if running and not url and self._state.get("customDomain"):
            dom = self._state["customDomain"].strip()
            url = dom if dom.startswith("http") else f"https://{dom}"
        share_url = ""
        if url:
            if include_pin and self._state.get("requirePin") and self._state.get("accessPin"):
                share_url = f"{url}/?pin={self._state['accessPin']}"
            else:
                share_url = url
        return {
            "ok": True,
            "binaryInstalled": bool(bin_path),
            "binaryPath": bin_path or "",
            "running": running,
            "installing": self.busy_installing,
            "publicUrl": url,
            "shareUrlWithPin": share_url if include_pin else "",
            "requirePin": bool(self._state.get("requirePin", True)),
            "accessPin": self._state.get("accessPin", "") if include_pin else "***",
            "hasNamedToken": bool(self._state.get("namedTunnelToken")),
            "customDomain": self._state.get("customDomain", ""),
            "lastError": self.last_error,
        }

    async def install_binary(self) -> str:
        existing = self.find_binary()
        if existing:
            return existing
        self.busy_installing = True
        self.last_error = ""
        if self.on_change:
            await self.on_change(self.get_status(include_pin=False))

        os.makedirs(os.path.dirname(self.managed_bin_path), exist_ok=True)
        tmp_path = self.managed_bin_path + ".tmp"

        def _download_sync() -> None:
            req = urllib.request.Request(
                CLOUDFLARED_WIN_AMD64_URL,
                headers={"User-Agent": "HalichiOfficeHQ/2.2"},
            )
            with urllib.request.urlopen(req, timeout=90) as resp, open(tmp_path, "wb") as out_f:
                shutil.copyfileobj(resp, out_f)
            if os.path.getsize(tmp_path) < 5_000_000:
                raise RuntimeError("File cloudflared tải về không hợp lệ (<5MB).")
            os.replace(tmp_path, self.managed_bin_path)

        try:
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(None, _download_sync)
            return self.managed_bin_path
        except Exception as exc:
            if os.path.isfile(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
            self.last_error = f"Không tải được cloudflared: {exc}"
            raise
        finally:
            self.busy_installing = False
            if self.on_change:
                await self.on_change(self.get_status(include_pin=False))

    def update_settings(
        self,
        *,
        require_pin: bool | None = None,
        access_pin: str | None = None,
        named_token: str | None = None,
        custom_domain: str | None = None,
    ) -> None:
        if require_pin is not None:
            self._state["requirePin"] = bool(require_pin)
        if access_pin is not None:
            cleaned = re.sub(r"[^A-Za-z0-9_-]", "", access_pin.strip())
            if len(cleaned) >= 4:
                self._state["accessPin"] = cleaned[:16]
        if named_token is not None:
            self._state["namedTunnelToken"] = named_token.strip()
        if custom_domain is not None:
            self._state["customDomain"] = custom_domain.strip()
        self._save_tunnel_config(self._state)

    async def start(self, auto_install: bool = True) -> dict:
        if self.is_running():
            return self.get_status(include_pin=True)
        bin_path = self.find_binary()
        if not bin_path:
            if not auto_install:
                raise FileNotFoundError("Chưa cài đặt cloudflared.exe trên máy chủ.")
            bin_path = await self.install_binary()

        self.last_error = ""
        self.public_url = ""
        tok = self._state.get("namedTunnelToken", "").strip()
        if tok:
            cmd = [bin_path, "tunnel", "--no-autoupdate", "run", "--token", tok]
        else:
            cmd = [bin_path, "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{self.local_port}"]

        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self._proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            creationflags=flags,
        )
        self._reader_task = asyncio.create_task(self._watch_output())

        # Wait up to 8s for Quick Tunnel URL to appear so single click returns live URL immediately
        for _ in range(32):
            if self.public_url or not self.is_running():
                break
            await asyncio.sleep(0.25)

        if not self.is_running() and not self.last_error:
            self.last_error = f"Tiến trình cloudflared dừng sớm (mã thoát {self._proc.returncode})."
        if self.on_change:
            await self.on_change(self.get_status(include_pin=False))
        return self.get_status(include_pin=True)

    async def _watch_output(self) -> None:
        proc = self._proc
        if not proc or not proc.stdout:
            return
        try:
            while True:
                line_b = await proc.stdout.readline()
                if not line_b:
                    break
                line = line_b.decode("utf-8", errors="replace").strip()
                m = TRYCLOUDFLARE_RE.search(line)
                if m and not self.public_url:
                    self.public_url = m.group(0)
                    if self.on_change:
                        await self.on_change(self.get_status(include_pin=False))
                elif "error" in line.lower() and "failed" in line.lower():
                    self.last_error = line[:200]
        except asyncio.CancelledError:
            return
        except Exception:
            pass
        finally:
            if self.on_change:
                await self.on_change(self.get_status(include_pin=False))

    async def stop(self) -> dict:
        if self._reader_task and not self._reader_task.done():
            self._reader_task.cancel()
        if self._proc and self._proc.returncode is None:
            try:
                self._proc.terminate()
                await asyncio.wait_for(self._proc.wait(), timeout=4.0)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
        self._proc = None
        self.public_url = ""
        if self.on_change:
            await self.on_change(self.get_status(include_pin=False))
        return self.get_status(include_pin=True)
