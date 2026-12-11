# language: Python 3.11, file: backend/core/station4_profiles.py, target: Windows 11
"""
Station 4 Dedicated Browser Profile Manager (1 Via - 1 Muse Account - 1 Page).
Each profile runs in an isolated Chromium/Chrome user-data-dir on the Master PC,
pre-loaded with:
  1. Device Shield (User-Agent Switcher: mod_dev_02 + --user-agent)
  2. WebRTC Leak Shield (mod_net_03 + --force-webrtc-ip-handling-policy=disable_non_proxied_udp)
  3. Muse from Meta connector (mod_muse_00)
"""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import socket
import subprocess
import time
import uuid
from datetime import datetime, timezone

from core.rules import normalize_vi_slug

DEVICE_PRESETS: list[dict[str, str]] = [
    {
        "id": "win11_chrome_134",
        "label": "Windows 11 · Chrome 134",
        "ua": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
    },
    {
        "id": "mac_sonoma_chrome_134",
        "label": "macOS Sonoma · Chrome 134",
        "ua": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_7_2) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
    },
    {
        "id": "win10_chrome_133",
        "label": "Windows 10 · Chrome 133",
        "ua": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0.6943.142 Safari/537.36",
    },
    {
        "id": "mac_sequoia_chrome_133",
        "label": "macOS Sequoia · Chrome 133",
        "ua": "Mozilla/5.0 (Macintosh; Intel Mac OS X 15_3_1) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36",
    },
    {
        "id": "win11_edge_134",
        "label": "Windows 11 · Edge 134",
        "ua": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36 Edg/134.0.0.0",
    },
    {
        "id": "mac_ventura_chrome_132",
        "label": "macOS Ventura · Chrome 132",
        "ua": "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_7_3) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36",
    },
    {
        "id": "win11_chrome_132",
        "label": "Windows 11 · Chrome 132",
        "ua": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.6834.160 Safari/537.36",
    },
    {
        "id": "win10_edge_133",
        "label": "Windows 10 · Edge 133",
        "ua": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36 Edg/133.0.0.0",
    },
]

VALID_VIA_STATUS = {"not_logged_in", "logged_in", "checkpoint"}
VALID_MUSE_STATUS = {"not_logged_in", "logged_in"}


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _safe_ascii_id(raw: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]", "", str(raw or "").strip())
    return cleaned or f"S4P-{uuid.uuid4().hex[:8].upper()}"


class Station4ProfileManager:
    def __init__(self, root_dir: str):
        self.root_dir = os.path.abspath(root_dir)
        self.store_path = os.path.join(self.root_dir, "data", "station4_profiles.local.json")
        self.repo_ext_dir = os.path.join(self.root_dir, "backend", "browser_extensions")
        # Pure-ASCII runtime directory outside repo so Chrome --load-extension & profile cookies never hit Unicode paths
        local_app = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        self.runtime_root = os.path.join(local_app, "HalichiStation4")
        self.runtime_ext_dir = os.path.join(self.runtime_root, "ext")
        self.runtime_profiles_dir = os.path.join(self.runtime_root, "profiles")
        self._running_procs: dict[str, subprocess.Popen] = {}
        self._cdp_ports: dict[str, int] = {}

    @staticmethod
    def _pick_free_port() -> int:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("127.0.0.1", 0))
            return int(s.getsockname()[1])

    def get_cdp_port(self, profile_id: str) -> int:
        if not self._is_proc_running(profile_id):
            self._cdp_ports.pop(profile_id, None)
            return 0
        return int(self._cdp_ports.get(profile_id) or 0)

    def _load_raw(self) -> list[dict]:
        if not os.path.isfile(self.store_path):
            return []
        try:
            with open(self.store_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and isinstance(data.get("profiles"), list):
                return data["profiles"]
            if isinstance(data, list):
                return data
        except Exception:
            pass
        return []

    def _save_raw(self, profiles: list[dict]) -> None:
        os.makedirs(os.path.dirname(self.store_path), exist_ok=True)
        tmp = self.store_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"updatedAt": _utc_now(), "profiles": profiles}, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.store_path)

    def _is_proc_running(self, profile_id: str) -> bool:
        proc = self._running_procs.get(profile_id)
        if not proc:
            return False
        if proc.poll() is None:
            return True
        self._running_procs.pop(profile_id, None)
        return False

    def find_chrome_exe(self) -> tuple[str, str]:
        """Returns (exe_path, engine_label) preferring Chrome for Testing / Playwright Chromium for full extension support."""
        local_app = os.environ.get("LOCALAPPDATA") or ""
        candidates: list[tuple[str, str]] = [
            (os.path.join(self.runtime_root, "chrome-win64", "chrome.exe"), "Google Chrome Chuyên Dụng"),
            (os.path.join(local_app, "Halichi_2Chrome_Cloud", "chrome-win64", "chrome.exe"), "Google Chrome HALICHI"),
        ]
        # Playwright Chromium (bundled on Master PC for Muse Radar, supports --load-extension 100%)
        pw_root = os.path.join(local_app, "ms-playwright")
        if os.path.isdir(pw_root):
            for pat in ("chromium-*", "chromium_*"):
                for sub in sorted(glob.glob(os.path.join(pw_root, pat)), reverse=True):
                    for rel in ("chrome-win64\\chrome.exe", "chrome-win\\chrome.exe"):
                        cand = os.path.join(sub, rel)
                        if os.path.isfile(cand):
                            candidates.append((cand, "Chrome Riêng Biệt (Chromium)"))
                            break
        # Fallback to system Google Chrome
        for env_k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            base = os.environ.get(env_k) or ""
            if base:
                candidates.append((os.path.join(base, "Google", "Chrome", "Application", "chrome.exe"), "Google Chrome Máy Chủ"))
        for path, label in candidates:
            if path and os.path.isfile(path):
                return path, label
        return "", ""

    def _ensure_runtime_extensions(self, want_device: bool, want_webrtc: bool, want_muse: bool = True) -> list[str]:
        os.makedirs(self.runtime_ext_dir, exist_ok=True)
        wanted: list[str] = []
        if want_muse:
            wanted.append("mod_muse_00")
        if want_device:
            wanted.append("mod_dev_02")
        if want_webrtc:
            wanted.append("mod_net_03")

        loaded_dirs: list[str] = []
        for mod_name in wanted:
            src = os.path.join(self.repo_ext_dir, mod_name)
            dst = os.path.join(self.runtime_ext_dir, mod_name)
            src_manifest = os.path.join(src, "manifest.json")
            dst_manifest = os.path.join(dst, "manifest.json")
            if os.path.isfile(src_manifest):
                need_copy = not os.path.isfile(dst_manifest)
                if not need_copy:
                    try:
                        if os.path.getmtime(src_manifest) > os.path.getmtime(dst_manifest):
                            need_copy = True
                    except Exception:
                        need_copy = True
                if need_copy:
                    if os.path.isdir(dst):
                        shutil.rmtree(dst, ignore_errors=True)
                    shutil.copytree(src, dst)
            if os.path.isfile(dst_manifest):
                loaded_dirs.append(dst)
        return loaded_dirs

    def _extension_status(self) -> dict:
        return {
            "deviceShield": os.path.isfile(os.path.join(self.repo_ext_dir, "mod_dev_02", "manifest.json")),
            "webrtcShield": os.path.isfile(os.path.join(self.repo_ext_dir, "mod_net_03", "manifest.json")),
            "museExtension": os.path.isfile(os.path.join(self.repo_ext_dir, "mod_muse_00", "manifest.json")),
        }

    def _enrich(self, item: dict) -> dict:
        out = dict(item)
        pid = out.get("id") or ""
        out["isRunning"] = self._is_proc_running(pid)
        prof_dir = os.path.join(self.runtime_profiles_dir, _safe_ascii_id(pid))
        out["hasBrowserData"] = os.path.isdir(os.path.join(prof_dir, "Default"))
        return out

    def list_payload(self) -> dict:
        chrome_exe, chrome_label = self.find_chrome_exe()
        raw = self._load_raw()
        profiles = [self._enrich(p) for p in raw]
        return {
            "ok": True,
            "profiles": profiles,
            "devicePresets": [{"id": d["id"], "label": d["label"]} for d in DEVICE_PRESETS],
            "chromeReady": bool(chrome_exe),
            "chromeLabel": chrome_label or "Chưa tìm thấy Chrome trên Máy Chủ",
            "extensions": self._extension_status(),
        }

    def upsert_profile(self, body: dict) -> dict:
        if not isinstance(body, dict):
            raise ValueError("Dữ liệu hồ sơ không hợp lệ.")

        page_name = str(body.get("pageName") or "").strip()
        if not page_name:
            raise ValueError("Vui lòng chọn hoặc nhập tên Page cho hồ sơ này.")
        page_slug = normalize_vi_slug(str(body.get("pageSlug") or page_name))

        via_name = str(body.get("viaName") or f"Via · {page_name}").strip()
        muse_account = str(body.get("museAccount") or f"Muse · {page_name}").strip()

        profiles = self._load_raw()
        edit_id = str(body.get("id") or "").strip()

        # Enforce 1 Via - 1 Muse - 1 Page
        for p in profiles:
            if edit_id and p.get("id") == edit_id:
                continue
            if normalize_vi_slug(p.get("pageSlug") or p.get("pageName") or "") == page_slug:
                raise ValueError(
                    f"Page \"{page_name}\" đã có hồ sơ riêng rồi ({p.get('viaName')}). "
                    "Mỗi Page chỉ gắn đúng 1 Via và 1 Tài khoản Muse — hãy bấm Sửa hồ sơ đó."
                )

        existing = next((p for p in profiles if p.get("id") == edit_id), None) if edit_id else None
        preset_id = str(body.get("devicePresetId") or "").strip()
        preset = next((d for d in DEVICE_PRESETS if d["id"] == preset_id), None)
        if not preset:
            if existing and existing.get("devicePresetId"):
                preset = next((d for d in DEVICE_PRESETS if d["id"] == existing["devicePresetId"]), None)
            if not preset:
                preset = DEVICE_PRESETS[len(profiles) % len(DEVICE_PRESETS)]

        via_status = str(body.get("viaStatus") or (existing or {}).get("viaStatus") or "not_logged_in").strip()
        if via_status not in VALID_VIA_STATUS:
            via_status = "not_logged_in"

        muse_status = str(body.get("museStatus") or (existing or {}).get("museStatus") or "not_logged_in").strip()
        if muse_status not in VALID_MUSE_STATUS:
            muse_status = "not_logged_in"

        now_iso = _utc_now()
        rec_id = existing["id"] if existing else f"S4P-{uuid.uuid4().hex[:8].upper()}"
        record = {
            "id": rec_id,
            "pageName": page_name,
            "pageSlug": page_slug,
            "market": "Nước ngoài" if str(body.get("market") or "").strip() == "Nước ngoài" else "Việt Nam",
            "viaName": via_name,
            "viaUid": str(body.get("viaUid") or "").strip(),
            "viaStatus": via_status,
            "museAccount": muse_account,
            "museStatus": muse_status,
            "museConnected": bool(body.get("museConnected", (existing or {}).get("museConnected", False))),
            "autoConnectState": str(body.get("autoConnectState") or (existing or {}).get("autoConnectState") or "idle"),
            "autoConnectMsg": str(body.get("autoConnectMsg") or (existing or {}).get("autoConnectMsg") or ""),
            "devicePresetId": preset["id"],
            "deviceLabel": preset["label"],
            "userAgent": preset["ua"],
            "shieldDevice": bool(body.get("shieldDevice", True)),
            "shieldWebrtc": bool(body.get("shieldWebrtc", True)),
            "notes": str(body.get("notes") or "").strip(),
            "createdAt": (existing or {}).get("createdAt") or now_iso,
            "updatedAt": now_iso,
            "lastOpenedAt": (existing or {}).get("lastOpenedAt") or "",
        }

        if existing:
            profiles = [record if p.get("id") == rec_id else p for p in profiles]
        else:
            profiles.append(record)

        self._save_raw(profiles)
        return self._enrich(record)

    def quick_get_or_create_for_page(self, page_name: str, market: str = "Việt Nam") -> dict:
        clean_page = str(page_name or "").strip()
        if not clean_page:
            raise ValueError("Vui lòng chọn Page trước khi mở hồ sơ.")
        slug = normalize_vi_slug(clean_page)
        profiles = self._load_raw()
        for p in profiles:
            if normalize_vi_slug(p.get("pageSlug") or p.get("pageName") or "") == slug:
                return self._enrich(p)
        return self.upsert_profile(
            {
                "pageName": clean_page,
                "pageSlug": slug,
                "market": market,
                "viaName": f"Via · {clean_page}",
                "museAccount": f"Muse · {clean_page}",
                "shieldDevice": True,
                "shieldWebrtc": True,
            }
        )

    def patch_profile_runtime(self, profile_id: str, patch: dict) -> dict | None:
        if not isinstance(patch, dict) or not patch:
            return None
        profiles = self._load_raw()
        target = next((p for p in profiles if p.get("id") == profile_id), None)
        if not target:
            return None
        allowed = {"viaStatus", "museStatus", "viaName", "museAccount", "museConnected", "autoConnectState", "autoConnectMsg"}
        changed = False
        for k, v in patch.items():
            if k in allowed and target.get(k) != v:
                target[k] = v
                changed = True
        if changed:
            target["updatedAt"] = _utc_now()
            self._save_raw(profiles)
        return self._enrich(target)

    def update_login_status(self, profile_id: str, via_status: str | None = None, muse_status: str | None = None) -> dict:
        profiles = self._load_raw()
        target = next((p for p in profiles if p.get("id") == profile_id), None)
        if not target:
            raise ValueError("Không tìm thấy hồ sơ cần cập nhật.")
        if via_status in VALID_VIA_STATUS:
            target["viaStatus"] = via_status
        if muse_status in VALID_MUSE_STATUS:
            target["museStatus"] = muse_status
        target["updatedAt"] = _utc_now()
        self._save_raw(profiles)
        return self._enrich(target)

    def delete_profile(self, profile_id: str) -> bool:
        self.close_profile(profile_id)
        profiles = self._load_raw()
        kept = [p for p in profiles if p.get("id") != profile_id]
        if len(kept) == len(profiles):
            return False
        self._save_raw(kept)
        return True

    def launch_profile(self, profile_id: str, mode: str = "both") -> dict:
        profiles = self._load_raw()
        target = next((p for p in profiles if p.get("id") == profile_id), None)
        if not target:
            raise ValueError("Không tìm thấy hồ sơ trình duyệt này.")

        chrome_exe, chrome_label = self.find_chrome_exe()
        if not chrome_exe:
            raise RuntimeError(
                "Chưa tìm thấy trình duyệt Chrome trên Máy Chủ Trung Tâm. "
                "Vui lòng cài Google Chrome hoặc chạy cài đặt môi trường trước."
            )

        want_dev = bool(target.get("shieldDevice", True))
        want_rtc = bool(target.get("shieldWebrtc", True))
        ext_dirs = self._ensure_runtime_extensions(want_device=want_dev, want_webrtc=want_rtc, want_muse=True)

        prof_dir = os.path.join(self.runtime_profiles_dir, _safe_ascii_id(profile_id))
        os.makedirs(prof_dir, exist_ok=True)

        # Open exact tabs based on requested mode
        mode_norm = (mode or "both").strip().lower()
        if mode_norm == "facebook":
            urls = ["https://www.facebook.com/"]
        elif mode_norm == "muse":
            urls = ["https://muse.ai/thread/new"]
        else:
            urls = ["https://www.facebook.com/", "https://muse.ai/thread/new"]

        cdp_port = self.get_cdp_port(profile_id)
        if cdp_port > 0 and self._is_proc_running(profile_id):
            # Already running with CDP open — keep live session cleanly
            return {
                "ok": True,
                "alreadyRunning": True,
                "cdpPort": cdp_port,
                "profile": self._enrich(target),
                "chromeLabel": chrome_label,
                "loadedShields": {
                    "deviceShield": want_dev and any("mod_dev_02" in d for d in ext_dirs),
                    "webrtcShield": want_rtc and any("mod_net_03" in d for d in ext_dirs),
                    "museExtension": any("mod_muse_00" in d for d in ext_dirs),
                },
                "mode": mode_norm,
            }

        cdp_port = self._pick_free_port()
        cmd = [
            chrome_exe,
            f"--user-data-dir={prof_dir}",
            f"--remote-debugging-port={cdp_port}",
            "--lang=vi",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-blink-features=AutomationControlled",
        ]
        if want_dev and target.get("userAgent"):
            cmd.append(f"--user-agent={target['userAgent']}")
        if want_rtc:
            cmd.append("--force-webrtc-ip-handling-policy=disable_non_proxied_udp")
            cmd.append("--enforce-webrtc-ip-permission-check")
        if ext_dirs:
            ext_csv = ",".join(ext_dirs)
            cmd.append("--disable-features=DisableLoadExtensionCommandLineSwitch")
            cmd.append(f"--disable-extensions-except={ext_csv}")
            cmd.append(f"--load-extension={ext_csv}")
        cmd.extend(urls)

        creation_flags = 0
        if os.name == "nt":
            creation_flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP

        proc = subprocess.Popen(
            cmd,
            cwd=self.runtime_root,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creation_flags,
        )
        self._running_procs[profile_id] = proc
        self._cdp_ports[profile_id] = cdp_port
        target["lastOpenedAt"] = _utc_now()
        target["updatedAt"] = target["lastOpenedAt"]
        self._save_raw(profiles)

        # Give Chrome 0.4s to spin up CDP port
        time.sleep(0.4)
        return {
            "ok": True,
            "cdpPort": cdp_port,
            "profile": self._enrich(target),
            "chromeLabel": chrome_label,
            "loadedShields": {
                "deviceShield": want_dev and any("mod_dev_02" in d for d in ext_dirs),
                "webrtcShield": want_rtc and any("mod_net_03" in d for d in ext_dirs),
                "museExtension": any("mod_muse_00" in d for d in ext_dirs),
            },
            "mode": mode_norm,
        }

    def close_profile(self, profile_id: str) -> bool:
        self._cdp_ports.pop(profile_id, None)
        proc = self._running_procs.pop(profile_id, None)
        if not proc:
            return False
        try:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except Exception:
                    proc.kill()
            return True
        except Exception:
            return False
