# language: Python 3.11, file: backend/core/agy_engine.py, target: Windows 11
"""Zero-API-Cost Subscription AI Router wrapping Antigravity CLI (agy.exe) & secondary Claude CLI."""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

from .rules import STAFF_KEYS, normalize_actor_key

CREATIVE_STAFF = frozenset({"linh", "hanh", "tuan", "vu"})

ROLE_PREFERRED_MODELS: dict[str, list[str]] = {
    "linh": ["gemini-4-carbon-high", "gemini-4-neon-high", "gemini-4-hydrogen-high"],
    "hanh": ["gemini-4-carbon-high", "gemini-4-neon-high", "gemini-4-hydrogen-high"],
    "tuan": ["gemini-4-carbon-high", "gemini-4-hydrogen-high", "gemini-4-hydrogen-medium"],
    "vu": ["gemini-4-carbon-high", "gemini-4-hydrogen-high", "gemini-4-hydrogen-medium"],
    "van": ["gemini-4-hydrogen-medium", "gemini-4-carbon-medium"],
    "linhcute": ["gemini-4-hydrogen-medium", "gemini-4-carbon-medium"],
    "thuy": ["gemini-4-hydrogen-medium", "gemini-4-hydrogen-low"],
    "lan": ["gemini-4-hydrogen-medium", "gemini-4-hydrogen-low"],
    "thao": ["gemini-4-hydrogen-medium", "gemini-4-carbon-medium"],
}


def find_agy_binary() -> str | None:
    env_bin = (os.environ.get("HALICHI_AGY_BIN") or "").strip()
    if env_bin and os.path.isfile(env_bin):
        return env_bin
    which_bin = shutil.which("agy") or shutil.which("agy.exe")
    if which_bin and os.path.isfile(which_bin):
        return which_bin
    home = Path.home()
    local_app = Path(os.environ.get("LOCALAPPDATA", str(home / "AppData" / "Local")))
    candidates = [
        home / ".gemini" / "bin" / "agy.exe",
        home / ".gemini" / "bin" / "agy",
        home / ".local" / "bin" / "agy.exe",
        home / ".local" / "bin" / "agy",
        local_app / "Programs" / "antigravity" / "agy.exe",
        local_app / "agy" / "bin" / "agy.exe",
    ]
    for c in candidates:
        if c.is_file():
            return str(c)
    return None


def find_claude_binary() -> str | None:
    which_bin = shutil.which("claude") or shutil.which("claude.exe")
    if which_bin and os.path.isfile(which_bin):
        return which_bin
    cand = Path.home() / ".local" / "bin" / "claude.exe"
    return str(cand) if cand.is_file() else None


class AgySubscriptionEngine:
    """Manages model discovery and prompt execution through signed-in subscription CLIs."""

    def __init__(self):
        self.agy_bin = find_agy_binary()
        self.claude_bin = find_claude_binary()
        self._cached_models: list[dict] | None = None
        self._cache_time: float = 0.0
        # Warm model catalog once at init; subsequent HTTP reads never block the event loop
        self.discover_models(force_refresh=True)

    def discover_models(self, force_refresh: bool = False) -> list[dict]:
        if not force_refresh and self._cached_models is not None:
            return self._cached_models

        models: list[dict] = []
        if self.agy_bin and os.environ.get("HALICHI_AI_MODE") != "offline":
            try:
                flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                proc = subprocess.run(
                    [self.agy_bin, "models"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=8,
                    creationflags=flags,
                )
                combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
                for raw_line in combined.splitlines():
                    line = raw_line.strip()
                    if not line or line.lower().startswith("fetching"):
                        continue
                    if "\t" in line:
                        mid, label = line.split("\t", 1)
                        mid, label = mid.strip(), label.strip()
                        if mid and " " not in mid:
                            vendor = "Anthropic (via AGY)" if "claude" in mid.lower() else "Google (via AGY)"
                            models.append({"id": mid, "label": label, "vendor": vendor})
            except Exception:
                pass

        if not models:
            models = [
                {"id": "gemini-4-hydrogen-medium", "label": "Gemini 4 Hydrogen (Medium)", "vendor": "Google (via AGY)"},
                {"id": "gemini-4-carbon-high", "label": "Gemini 4 Carbon (High)", "vendor": "Google (via AGY)"},
                {"id": "claude-sonnet-5-5-high", "label": "Claude Sonnet 5.5 (High)", "vendor": "Anthropic (via AGY)"},
            ]
        self._cached_models = models
        self._cache_time = time.time()
        return models

    def resolve_staff_models(self, custom_overrides: dict | None = None) -> dict[str, str]:
        catalog = self.discover_models()
        available_ids = {m["id"] for m in catalog}
        fallback_first = catalog[0]["id"] if catalog else "gemini-4-hydrogen-medium"
        overrides = custom_overrides or {}
        result: dict[str, str] = {}
        for sk in STAFF_KEYS:
            ov = (overrides.get(sk) or "").strip()
            if ov:
                result[sk] = ov
                continue
            picked = ""
            for cand in ROLE_PREFERRED_MODELS.get(sk, []):
                if cand in available_ids:
                    picked = cand
                    break
            result[sk] = picked or fallback_first
        return result

    def get_status(self, ai_config: dict | None = None) -> dict:
        cfg = ai_config or {}
        mode = "offline" if os.environ.get("HALICHI_AI_MODE") == "offline" else cfg.get("mode", "agy_cli")
        catalog = self.discover_models()
        resolved = self.resolve_staff_models(cfg.get("staffModels"))
        return {
            "ok": True,
            "mode": mode,
            "agyAvailable": bool(self.agy_bin),
            "agyPath": self.agy_bin or "",
            "claudeFallbackAvailable": bool(self.claude_bin),
            "claudePath": self.claude_bin or "",
            "zeroApiCost": True,
            "models": catalog,
            "staffModels": resolved,
            "honestLimit": (
                "Chạy 100% qua gói thuê bao Antigravity CLI (agy.exe) đã đăng nhập trên máy chủ (0đ phí API lẻ). "
                "Khi máy mất mạng hoặc chưa đăng nhập agy.exe, hệ thống tự chuyển sang chế độ tổng hợp quy tắc nội bộ kèm Bộ nhớ 3 Tầng."
            ),
        }

    async def ask_staff(
        self,
        staff_key: str,
        staff_profile_md: str,
        memory_bundle: dict,
        task_prompt: str,
        ai_config: dict | None = None,
        json_schema: dict | None = None,
        timeout_sec: int = 45,
    ) -> dict:
        sk = normalize_actor_key(staff_key) or "linh"
        cfg = ai_config or {}
        mode = "offline" if os.environ.get("HALICHI_AI_MODE") == "offline" else cfg.get("mode", "agy_cli")
        staff_models = self.resolve_staff_models(cfg.get("staffModels"))
        chosen_model = staff_models.get(sk, "gemini-4-hydrogen-medium")

        full_prompt = (
            f"Bạn là nhân sự AI '{sk}' trong Văn phòng ảo HALICHI GROUP.\n"
            f"Trả lời ngắn gọn, thực chiến bằng tiếng Việt (trừ lời thoại phim Mỹ tiếng Anh).\n\n"
            f"{memory_bundle.get('promptBlock', '')}\n\n"
            f"=== [HỒ SƠ VAI TRÒ TÓM TẮT] ===\n{(staff_profile_md or '')[:1400]}\n\n"
            f"=== [YÊU CẦU CÔNG VIỆC HIỆN TẠI] ===\n{task_prompt}\n"
        )

        started = time.perf_counter()
        if mode == "agy_cli" and self.agy_bin:
            cmd = [
                self.agy_bin,
                "--print",
                "--disable-slash-commands",
                "--model",
                chosen_model,
            ]
            if json_schema:
                cmd.extend(["--json-schema", json.dumps(json_schema, ensure_ascii=False)])
            try:
                flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                proc = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    creationflags=flags,
                )
                stdout_b, stderr_b = await asyncio.wait_for(
                    proc.communicate(input=full_prompt.encode("utf-8")),
                    timeout=timeout_sec,
                )
                out_txt = (stdout_b or b"").decode("utf-8", errors="replace").strip()
                if out_txt.startswith("[MAHI-V2-ANTIGRAVITY]"):
                    out_txt = out_txt[len("[MAHI-V2-ANTIGRAVITY]") :].strip()
                if proc.returncode == 0 and out_txt:
                    elapsed_ms = int((time.perf_counter() - started) * 1000)
                    return {
                        "ok": True,
                        "engine": "agy_cli",
                        "model": chosen_model,
                        "elapsedMs": elapsed_ms,
                        "text": out_txt,
                        "memoryUsed": {
                            "chung": memory_bundle.get("chungCount", 0),
                            "page": memory_bundle.get("pageCount", 0),
                            "private": memory_bundle.get("privateCount", 0),
                        },
                    }
            except Exception:
                pass

        # Memory-aware deterministic fallback (guarantees zero downtime when offline or in fast tests)
        priv_rules = memory_bundle.get("privateRules") or []
        page_rules = memory_bundle.get("pageRules") or []
        chung_rules = memory_bundle.get("chungRules") or []
        top_priv = priv_rules[0] if priv_rules else "Giữ chặt chuẩn 4 file sạch Page BKT."
        top_page = page_rules[0] if page_rules else chung_rules[0] if chung_rules else "Hook 0.1s đạo cụ mỏ neo."
        fallback_text = (
            f"[Tổng hợp Nội bộ + Bộ nhớ 3 Tầng · {sk.upper()}]\n"
            f"• Áp dụng Ký ức Riêng: {top_priv}\n"
            f"• Áp dụng Ký ức Page/Chung: {top_page}\n"
            f"• Phương án xử lý: Đã đối chiếu {memory_bundle.get('chungCount', 0)} luật chung, "
            f"{memory_bundle.get('pageCount', 0)} ghi chú Page và {memory_bundle.get('privateCount', 0)} bài học cá nhân để thực thi yêu cầu: "
            f"{task_prompt[:220]}"
        )
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return {
            "ok": True,
            "engine": "offline_fallback",
            "model": chosen_model,
            "elapsedMs": elapsed_ms,
            "text": fallback_text,
            "memoryUsed": {
                "chung": memory_bundle.get("chungCount", 0),
                "page": memory_bundle.get("pageCount", 0),
                "private": memory_bundle.get("privateCount", 0),
            },
        }
