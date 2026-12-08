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

CREATIVE_STAFF = frozenset({"linh", "hanh", "khoi", "vu"})

DEFAULT_MODEL_CATALOG: list[dict] = [
    {"id": "gemini-4-hydrogen-medium", "label": "Gemini 4 Hydrogen (Medium)", "vendor": "Google (via AGY)"},
    {"id": "gemini-4-hydrogen-high", "label": "Gemini 4 Hydrogen (High)", "vendor": "Google (via AGY)"},
    {"id": "gemini-4-carbon-high", "label": "Gemini 4 Carbon (High)", "vendor": "Google (via AGY)"},
    {"id": "gemini-4-neon-high", "label": "Gemini 4 Neon (High)", "vendor": "Google (via AGY)"},
    {"id": "claude-sonnet-5-5-high", "label": "Claude Sonnet 5.5 (High)", "vendor": "Anthropic (via AGY)"},
]

ROLE_PREFERRED_MODELS: dict[str, list[str]] = {
    "linh": ["gemini-4-carbon-high", "gemini-4-neon-high", "gemini-4-hydrogen-high"],
    "minh": ["gemini-4-hydrogen-medium", "gemini-4-carbon-high"],
    "van": ["gemini-4-hydrogen-medium", "gemini-4-carbon-high"],
    "hanh": ["gemini-4-carbon-high", "gemini-4-neon-high", "gemini-4-hydrogen-high"],
    "khoi": ["gemini-4-carbon-high", "gemini-4-neon-high", "gemini-4-hydrogen-high"],
    "vu": ["gemini-4-carbon-high", "gemini-4-hydrogen-high", "gemini-4-hydrogen-medium"],
    "nhi": ["gemini-4-hydrogen-medium", "gemini-4-hydrogen-high"],
    "tuan": ["gemini-4-hydrogen-medium", "gemini-4-hydrogen-high"],
    "chi": ["gemini-4-hydrogen-medium", "gemini-4-hydrogen-high"],
    "an": ["gemini-4-hydrogen-medium", "gemini-4-carbon-high"],
    "linhcute": ["gemini-4-hydrogen-medium", "gemini-4-carbon-high"],
    "thuy": ["gemini-4-hydrogen-medium", "gemini-4-hydrogen-high"],
    "lan": ["gemini-4-hydrogen-medium", "gemini-4-hydrogen-high"],
    "thao": ["gemini-4-hydrogen-medium", "gemini-4-carbon-high"],
    "khang": ["gemini-4-carbon-high", "gemini-4-neon-high", "gemini-4-hydrogen-high"],
}

STAFF_SKILL_MAP: dict[str, list[str]] = {
    "linh": ["dieu-hanh-nhan-su-van-phong-ao", "phan-tich-retention-72h-nhan-ban-series"],
    "minh": ["phan-tich-kenh-xu-huong-tai-tao-kich-ban"],
    "van": ["phan-tich-kenh-xu-huong-tai-tao-kich-ban", "bien-kich-ban-dia-hoa-phim-my-us"],
    "hanh": ["bien-kich-cau-chuyen-va-hoi-thoai-phim"],
    "khoi": ["bien-kich-ban-dia-hoa-phim-my-us"],
    "vu": ["xay-dung-kich-ban-phim-ngan-trieu-view"],
    "nhi": ["kiem-duyet-keyframe-va-bo-cuc-dao-dien"],
    "tuan": ["kiem-duyet-keyframe-va-bo-cuc-dao-dien", "kiem-duyet-video-am-thanh-va-hau-ky-phim"],
    "chi": ["kiem-duyet-video-am-thanh-va-hau-ky-phim"],
    "an": ["kiem-duyet-keyframe-va-bo-cuc-dao-dien", "kiem-duyet-video-am-thanh-va-hau-ky-phim"],
    "linhcute": ["kiem-duyet-video-am-thanh-va-hau-ky-phim", "van-hanh-phat-hanh-page-gio-vang"],
    "thuy": ["van-hanh-phat-hanh-page-gio-vang"],
    "lan": ["van-hanh-phat-hanh-page-gio-vang", "bien-kich-ban-dia-hoa-phim-my-us"],
    "thao": ["phan-tich-retention-72h-nhan-ban-series"],
    "khang": [
        "superpowers/systematic-debugging",
        "superpowers/verification-before-completion",
        "superpowers/brainstorming",
        "superpowers/writing-plans",
        "superpowers/executing-plans",
        "superpowers/test-driven-development",
        "superpowers/dispatching-parallel-agents",
        "superpowers/subagent-driven-development",
        "superpowers/requesting-code-review",
        "superpowers/receiving-code-review",
        "superpowers/using-git-worktrees",
        "superpowers/finishing-a-development-branch",
        "superpowers/diagnosing-superpowers",
        "superpowers/using-superpowers",
        "superpowers/writing-skills",
    ],
}

HQ_SKILLS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), ".agents", "skills")


def load_staff_skills_block(staff_key: str, max_chars_per_skill: int = 1800) -> tuple[list[str], str]:
    """Loads executable instructions from repo `.agents/skills/<skill>/SKILL.md` for the given staff member."""
    sk = normalize_actor_key(staff_key) or "linh"
    skill_names = STAFF_SKILL_MAP.get(sk, [])
    loaded: list[str] = []
    sections: list[str] = []
    per_cap = max(450, min(max_chars_per_skill, 6500 // max(1, len(skill_names))))
    for s_name in skill_names:
        md_fp = os.path.join(HQ_SKILLS_DIR, *s_name.split("/"), "SKILL.md")
        if not os.path.isfile(md_fp):
            continue
        raw = open(md_fp, "r", encoding="utf-8").read().strip()
        body = raw
        if body.startswith("---\n"):
            end_fm = body.find("\n---\n", 4)
            if end_fm != -1:
                body = body[end_fm + 5 :].strip()
        if body:
            loaded.append(s_name)
            sections.append(f"### Skill `{s_name}`\n{body[:per_cap]}")
    if not sections:
        return [], ""
    return loaded, "=== [KỸ NĂNG THỰC THI CHUYÊN NGÀNH (.agents/skills)] ===\n" + "\n\n".join(sections)

DIRECTOR_PLAN_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "caption": {"type": "string"},
        "scenes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "idx": {"type": "integer"},
                    "speaker": {"type": "string"},
                    "dialogue": {"type": "string"},
                },
                "required": ["idx", "speaker", "dialogue"],
            },
        },
    },
    "required": ["caption", "scenes"],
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


def _parse_models_output(combined: str) -> list[dict]:
    models: list[dict] = []
    for raw_line in (combined or "").splitlines():
        line = raw_line.strip()
        if not line or line.lower().startswith("fetching"):
            continue
        if "\t" in line:
            mid, label = line.split("\t", 1)
            mid, label = mid.strip(), label.strip()
            if mid and " " not in mid:
                vendor = "Anthropic (via AGY)" if "claude" in mid.lower() else "Google (via AGY)"
                models.append({"id": mid, "label": label, "vendor": vendor})
    return models


class AgySubscriptionEngine:
    """Manages non-blocking model discovery and prompt execution through signed-in subscription CLIs."""

    def __init__(self):
        self.agy_bin = find_agy_binary()
        self.claude_bin = find_claude_binary()
        self._cached_models: list[dict] = list(DEFAULT_MODEL_CATALOG)
        self._discovered_live: bool = False
        self._cache_time: float = time.time()

    def discover_models(self) -> list[dict]:
        """Non-blocking synchronous getter returning the warmed or default model catalog."""
        return list(self._cached_models)

    async def discover_models_async(self, force_refresh: bool = False) -> list[dict]:
        """Asynchronously queries `agy.exe models` without blocking the HTTP/WebSocket event loop."""
        if not force_refresh and self._discovered_live:
            return list(self._cached_models)

        if self.agy_bin and os.environ.get("HALICHI_AI_MODE") != "offline":
            proc: asyncio.subprocess.Process | None = None
            try:
                flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                proc = await asyncio.create_subprocess_exec(
                    self.agy_bin,
                    "models",
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    creationflags=flags,
                )
                stdout_b, stderr_b = await asyncio.wait_for(proc.communicate(), timeout=8.0)
                combined = (stdout_b or b"").decode("utf-8", errors="replace") + "\n" + (
                    stderr_b or b""
                ).decode("utf-8", errors="replace")
                parsed = _parse_models_output(combined)
                if parsed:
                    self._cached_models = parsed
                    self._discovered_live = True
                    self._cache_time = time.time()
            except Exception:
                if proc is not None and proc.returncode is None:
                    try:
                        proc.kill()
                        await proc.wait()
                    except Exception:
                        pass
        return list(self._cached_models)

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

        loaded_skills, skills_block = load_staff_skills_block(sk)
        skills_part = f"{skills_block}\n\n" if skills_block else ""
        full_prompt = (
            f"Bạn là nhân sự AI '{sk}' trong Văn phòng ảo HALICHI GROUP.\n"
            f"Trả lời ngắn gọn, thực chiến bằng tiếng Việt (trừ lời thoại phim Mỹ tiếng Anh).\n\n"
            f"=== [VÙNG 1 · HỒ SƠ CHUYÊN MÔN & RANH GIỚI VAI TRÒ] ===\n{(staff_profile_md or '')[:6500]}\n\n"
            f"{skills_part}"
            f"{memory_bundle.get('promptBlock', '')}\n\n"
            f"=== [YÊU CẦU CÔNG VIỆC HIỆN TẠI] ===\n{task_prompt}\n"
        )

        started = time.perf_counter()
        fallback_reason = "offline_mode_configured" if mode != "agy_cli" else "agy_binary_not_found"

        if mode == "agy_cli" and self.agy_bin:
            cmd = [
                self.agy_bin,
                "--disable-slash-commands",
                "--model",
                chosen_model,
            ]
            if json_schema:
                cmd.extend(["--json-schema", json.dumps(json_schema, ensure_ascii=False)])
            cmd.extend(["--print", full_prompt])
            proc: asyncio.subprocess.Process | None = None
            try:
                flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                proc = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdin=asyncio.subprocess.DEVNULL,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    creationflags=flags,
                )
                stdout_b, stderr_b = await asyncio.wait_for(
                    proc.communicate(),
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
                        "requestedModel": chosen_model,
                        "reason": None,
                        "elapsedMs": elapsed_ms,
                        "text": out_txt,
                        "memoryUsed": {
                            "chung": memory_bundle.get("chungCount", 0),
                            "page": memory_bundle.get("pageCount", 0),
                            "private": memory_bundle.get("privateCount", 0),
                            "wiki": memory_bundle.get("wikiCount", 0),
                        },
                        "skillsLoaded": loaded_skills,
                    }
                err_txt = (stderr_b or b"").decode("utf-8", errors="replace").strip()
                fallback_reason = f"agy_exit_{proc.returncode}: {err_txt[:120]}" if err_txt else f"agy_exit_{proc.returncode}"
            except asyncio.TimeoutError:
                fallback_reason = f"agy_timeout_{timeout_sec}s"
                if proc is not None and proc.returncode is None:
                    try:
                        proc.kill()
                        await proc.wait()
                    except Exception:
                        pass
            except Exception as exc:
                fallback_reason = f"agy_error: {str(exc)[:100]}"
                if proc is not None and proc.returncode is None:
                    try:
                        proc.kill()
                        await proc.wait()
                    except Exception:
                        pass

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
            "model": None,
            "requestedModel": chosen_model,
            "reason": fallback_reason,
            "elapsedMs": elapsed_ms,
            "text": fallback_text,
            "memoryUsed": {
                "chung": memory_bundle.get("chungCount", 0),
                "page": memory_bundle.get("pageCount", 0),
                "private": memory_bundle.get("privateCount", 0),
                "wiki": memory_bundle.get("wikiCount", 0),
            },
            "skillsLoaded": loaded_skills,
        }

    async def author_director_plan(
        self,
        record: dict,
        base_plan: dict,
        staff_key: str,
        staff_profile_md: str,
        memory_bundle: dict,
        ai_config: dict | None = None,
        timeout_sec: int = 35,
    ) -> tuple[dict, dict]:
        """Authors or reworks a Stage-2 director filmPlan using agy.exe + 3-tier recalled memory (with QA defect lessons)."""
        plan = json.loads(json.dumps(base_plan))
        scenes_count = max(1, len(plan.get("scenes") or []))
        mkt = str(record.get("market") or "Việt Nam")
        lang_hint = "natural American English (12-18 words per line)" if mkt == "Nước ngoài" else "tiếng Việt tự nhiên, sắc gọn (14-20 chữ mỗi câu)"
        qa_note = str(record.get("feedback") or "").strip()
        rework_clause = (
            f"\nĐẶC BIỆT LƯU Ý SỬA LỖI TỪ QA TRẢ VỀ: {qa_note}\nHãy khắc phục triệt để lỗi này và tuân thủ các bài học trong Sổ tay riêng của bạn."
            if record.get("returned") and qa_note
            else ""
        )
        prompt = (
            f"Biên kịch phân cảnh cho hồ sơ [{record.get('id')}] '{record.get('title')}' "
            f"(Page: {record.get('page') or 'Phim AI'}, Thị trường: {mkt}).\n"
            f"Viết đúng {scenes_count} câu thoại phân cảnh bằng {lang_hint} và 1 caption cuốn hút cuối bài có câu hỏi mở.{rework_clause}\n"
            f"Trả về đúng cấu trúc JSON gồm `caption` và mảng `scenes` (`idx`, `speaker`, `dialogue`)."
        )
        ai_res = await self.ask_staff(
            staff_key=staff_key,
            staff_profile_md=staff_profile_md,
            memory_bundle=memory_bundle,
            task_prompt=prompt,
            ai_config=ai_config,
            json_schema=DIRECTOR_PLAN_SCHEMA,
            timeout_sec=timeout_sec,
        )
        applied_ai_plan = False
        if ai_res.get("engine") == "agy_cli" and ai_res.get("text"):
            try:
                raw_txt = ai_res["text"].strip()
                if raw_txt.startswith("```"):
                    raw_txt = raw_txt.strip("`")
                    if raw_txt.lower().startswith("json"):
                        raw_txt = raw_txt[4:].strip()
                parsed = json.loads(raw_txt)
                ai_scenes = parsed.get("scenes") if isinstance(parsed, dict) else None
                if isinstance(ai_scenes, list) and ai_scenes:
                    orig_scenes = plan.get("scenes") or []
                    for i, orig_sc in enumerate(orig_scenes):
                        if i < len(ai_scenes) and isinstance(ai_scenes[i], dict):
                            if ai_scenes[i].get("dialogue"):
                                orig_sc["dialogue"] = str(ai_scenes[i]["dialogue"]).strip()
                            if ai_scenes[i].get("speaker"):
                                orig_sc["speaker"] = str(ai_scenes[i]["speaker"]).strip()
                    if parsed.get("caption"):
                        plan["caption"] = str(parsed["caption"]).strip()
                    applied_ai_plan = True
            except Exception:
                applied_ai_plan = False

        if ai_res.get("engine") == "agy_cli" and not applied_ai_plan:
            ai_res = {
                **ai_res,
                "engine": "offline_fallback",
                "model": None,
                "reason": "agy_invalid_json_output",
            }

        plan["memoryContext"] = {
            "staff": staff_key,
            "engine": ai_res.get("engine"),
            "model": ai_res.get("model"),
            "requestedModel": ai_res.get("requestedModel"),
            "reason": ai_res.get("reason"),
            "recalledPrivateRules": (memory_bundle.get("privateRules") or [])[:3],
            "recalledPageRules": (memory_bundle.get("pageRules") or [])[:3],
            "returnedRework": bool(record.get("returned")),
        }
        return plan, ai_res
