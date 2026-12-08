# language: Python 3.11, file: backend/core/auth_roles.py, target: Windows 11
"""3-Client Role PIN authentication, Tailscale/LAN host trust, and 3-Gate permission matrix."""
from __future__ import annotations

import ipaddress
import json
import os
import secrets
import socket

from .rules import STAFF_KEYS

HUMAN_ROLES: tuple[str, ...] = ("human_cto", "human_ceo", "human_producer", "human_qa", "viewer")

ROLE_LABELS: dict[str, str] = {
    "local_console": "Ghế 1 · Chủ Tịch (Máy Chủ Trung Tâm)",
    "human_ceo": "Ghế 2 · Linh CEO (Tổng Giám Đốc)",
    "human_cto": "Ghế 3 · Vũ CTO (Giám Đốc Công Nghệ & Kiến Trúc)",
    "human_producer": "Ghế 4 · Anh Tuân (Giám Đốc Sản Xuất)",
    "human_qa": "Kiểm Duyệt & Số Liệu",
    "viewer": "Khách Xem (Chỉ đọc)",
}

ROLE_DEFAULT_ACTOR: dict[str, str] = {
    "human_cto": "owner",
    "human_ceo": "owner",
    "human_producer": "hanh",
    "human_qa": "linhcute",
    "viewer": "viewer",
}

ROLE_ALLOWED_ACTORS: dict[str, frozenset[str]] = {
    "human_cto": frozenset(set(STAFF_KEYS) | {"owner", "viewer"}),
    "human_ceo": frozenset(set(STAFF_KEYS) | {"owner", "viewer"}),
    "human_producer": frozenset({"minh", "van", "hanh", "khoi", "vu", "nhi", "tuan", "chi", "khang", "viewer"}),
    "human_qa": frozenset({"an", "linhcute", "thuy", "lan", "thao", "viewer"}),
    "viewer": frozenset({"viewer"}),
}

_TAILSCALE_V4 = ipaddress.ip_network("100.64.0.0/10")
_TAILSCALE_V6 = ipaddress.ip_network("fd7a:115c:a1e0::/48")
_RFC1918_NETS = (
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
)


def is_trusted_lan_or_tailscale_host(hostname: str) -> bool:
    """Returns True ONLY for Tailscale CGNAT (100.64.0.0/10), *.ts.net MagicDNS, or RFC1918 private LAN."""
    h = (hostname or "").strip().lower().strip("[]")
    if not h:
        return False
    if h.endswith(".ts.net") and len(h) > len(".ts.net"):
        return True
    try:
        ip = ipaddress.ip_address(h)
    except ValueError:
        return False
    if ip.version == 4:
        if ip in _TAILSCALE_V4:
            return True
        return any(ip in net for net in _RFC1918_NETS)
    return ip in _TAILSCALE_V6


def detect_local_network_urls(port: int = 8787) -> dict[str, list[str]]:
    """Discovers active Tailscale (100.64.0.0/10) and LAN (RFC1918) URLs on this Master PC."""
    tailscale_urls: list[str] = []
    lan_urls: list[str] = []
    seen: set[str] = set()
    try:
        infos = socket.getaddrinfo(socket.gethostname(), None, family=socket.AF_INET)
    except OSError:
        infos = []
    for item in infos:
        addr = str(item[4][0] or "").strip()
        if not addr or addr in seen or addr.startswith("127."):
            continue
        seen.add(addr)
        try:
            ip = ipaddress.ip_address(addr)
        except ValueError:
            continue
        url = f"http://{addr}:{int(port)}"
        if ip in _TAILSCALE_V4:
            tailscale_urls.append(url)
        elif any(ip in net for net in _RFC1918_NETS):
            lan_urls.append(url)
    return {"tailscaleUrls": sorted(tailscale_urls), "lanUrls": sorted(lan_urls)}


def _random_6digit(exclude: set[str]) -> str:
    while True:
        cand = f"{secrets.randbelow(900000) + 100000}"
        if cand not in exclude:
            exclude.add(cand)
            return cand


class RoleAuthManager:
    """Manages 3 distinct 6-digit Role PINs in config.local.json and enforces 3-Gate role boundaries."""

    def __init__(self, hq_root: str):
        self.hq_root = os.path.abspath(hq_root)
        self.config_path = os.path.join(self.hq_root, "config.local.json")
        self._state = self._load_or_init_config()

    def _read_full_json(self) -> dict:
        try:
            if os.path.isfile(self.config_path):
                with open(self.config_path, "r", encoding="utf-8") as f:
                    d = json.load(f)
                    if isinstance(d, dict):
                        return d
        except Exception:
            pass
        return {}

    def _write_role_section(self, role_cfg: dict) -> None:
        full = self._read_full_json()
        full["serverRoles"] = role_cfg
        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(full, f, ensure_ascii=False, indent=2)

    def _load_or_init_config(self) -> dict:
        full = self._read_full_json()
        sec = full.get("serverRoles") if isinstance(full.get("serverRoles"), dict) else {}
        tun = full.get("tunnel") if isinstance(full.get("tunnel"), dict) else {}
        used: set[str] = set()
        tun_pin = str(tun.get("accessPin") or "").strip()
        if tun_pin:
            used.add(tun_pin)

        changed = False
        ceo_pin = str(sec.get("ceoPin") or "").strip()
        if len(ceo_pin) < 4 or ceo_pin in used:
            ceo_pin = _random_6digit(used)
            changed = True
        else:
            used.add(ceo_pin)

        prod_pin = str(sec.get("producerPin") or "").strip()
        if len(prod_pin) < 4 or prod_pin in used:
            prod_pin = _random_6digit(used)
            changed = True
        else:
            used.add(prod_pin)

        qa_pin = str(sec.get("qaPin") or "").strip()
        if len(qa_pin) < 4 or qa_pin in used:
            qa_pin = _random_6digit(used)
            changed = True
        else:
            used.add(qa_pin)

        cto_pin = str(sec.get("ctoPin") or "").strip()
        if len(cto_pin) < 4 or cto_pin in used:
            cto_pin = _random_6digit(used)
            changed = True
        else:
            used.add(cto_pin)

        webhook_secret = str(sec.get("webhookSecret") or "").strip()
        if not webhook_secret:
            webhook_secret = secrets.token_urlsafe(18)
            changed = True

        cfg = {
            "ctoPin": cto_pin,
            "ceoPin": ceo_pin,
            "producerPin": prod_pin,
            "qaPin": qa_pin,
            "webhookSecret": webhook_secret,
            "autoPublishOutboxDir": str(sec.get("autoPublishOutboxDir") or "").strip(),
            "autoAdvanceStage4To5": bool(sec.get("autoAdvanceStage4To5", False)),
        }
        if changed:
            self._write_role_section(cfg)
        return cfg

    def verify_role_pin(self, candidate: str) -> str | None:
        cand = str(candidate or "").strip()
        if not cand:
            return None
        mapping = (
            ("human_cto", self._state.get("ctoPin", "")),
            ("human_ceo", self._state["ceoPin"]),
            ("human_producer", self._state["producerPin"]),
            ("human_qa", self._state["qaPin"]),
        )
        for role_key, expected in mapping:
            if expected and secrets.compare_digest(cand, expected):
                return role_key
        return None

    def verify_webhook_secret(self, candidate: str) -> bool:
        cand = str(candidate or "").strip()
        expected = str(self._state.get("webhookSecret") or "").strip()
        if not cand or not expected:
            return False
        return secrets.compare_digest(cand, expected)

    def update_role_pins(
        self,
        ceo_pin: str | None = None,
        producer_pin: str | None = None,
        qa_pin: str | None = None,
        cto_pin: str | None = None,
        auto_publish_outbox_dir: str | None = None,
        auto_advance_stage4_to_5: bool | None = None,
    ) -> dict:
        next_cto = str(cto_pin).strip() if cto_pin is not None else str(self._state.get("ctoPin") or "")
        next_ceo = str(ceo_pin).strip() if ceo_pin is not None else self._state["ceoPin"]
        next_prod = str(producer_pin).strip() if producer_pin is not None else self._state["producerPin"]
        next_qa = str(qa_pin).strip() if qa_pin is not None else self._state["qaPin"]
        if not next_cto:
            next_cto = _random_6digit({next_ceo, next_prod, next_qa})

        for label, val in (
            ("Ghế 3 (Vũ CTO)", next_cto),
            ("Ghế 2 (Linh CEO)", next_ceo),
            ("Ghế 4 (GĐSX Tuân)", next_prod),
            ("Kiểm duyệt QA", next_qa),
        ):
            if len(val) < 4:
                raise ValueError(f"Mã PIN của {label} phải có ít nhất 4 ký tự.")

        if len({next_cto, next_ceo, next_prod, next_qa}) < 4:
            raise ValueError("Các Mã PIN Vai trò không được phép trùng nhau.")

        full = self._read_full_json()
        tun_pin = str((full.get("tunnel") or {}).get("accessPin") or "").strip()
        if tun_pin and tun_pin in {next_cto, next_ceo, next_prod, next_qa}:
            raise ValueError("Mã PIN Vai trò không được trùng với Mã PIN Tunnel khách xem.")

        self._state["ctoPin"] = next_cto
        self._state["ceoPin"] = next_ceo
        self._state["producerPin"] = next_prod
        self._state["qaPin"] = next_qa
        if auto_publish_outbox_dir is not None:
            self._state["autoPublishOutboxDir"] = str(auto_publish_outbox_dir).strip()
        if auto_advance_stage4_to_5 is not None:
            self._state["autoAdvanceStage4To5"] = bool(auto_advance_stage4_to_5)
        self._write_role_section(self._state)
        return dict(self._state)

    @staticmethod
    def can_switch_actor(human_role: str, target_actor: str) -> bool:
        allowed = ROLE_ALLOWED_ACTORS.get(human_role, ROLE_ALLOWED_ACTORS["viewer"])
        return target_actor in allowed

    @staticmethod
    def check_gate_permission(human_role: str, stage: int, action: str, kind: str = "key") -> tuple[bool, str]:
        act = (action or "").strip().lower()
        if human_role in ("human_ceo", "human_cto"):
            return True, ""
        if human_role == "viewer":
            return False, "Tài khoản Khách xem chỉ có quyền theo dõi, không được chỉnh sửa hoặc duyệt cổng."

        if act == "seed_room":
            return False, "Chỉ Máy Con 1 (Tổng Chỉ Huy) mới được khởi tạo dữ liệu mẫu vào phòng."

        if kind == "issue":
            return False, "Chỉ Máy Con 1 (Tổng Chỉ Huy) mới có quyền tạo hoặc xử lý việc nóng CEO."

        if act == "create":
            if human_role == "human_producer":
                return True, ""
            return False, "Chỉ Máy Con 2 (Điều phối Sản xuất) hoặc Tổng Chỉ Huy mới được tạo ý tưởng mới tại Phòng 1."

        if act == "decision_72h" or (stage == 6 and act in ("forward", "back", "decision")):
            return False, "Chỉ Máy Con 1 (Tổng Chỉ Huy) mới được chốt Cổng 3 (Chiến lược Series 72h)."

        if act in ("save", "substep"):
            if stage in (0, 1, 2):
                if human_role == "human_producer":
                    return True, ""
                return False, "Chỉ Máy Con 2 (Điều phối Sản xuất) hoặc Tổng Chỉ Huy mới được chỉnh sửa kịch bản/hồ sơ Phòng 1–2."
            if stage in (3, 4, 5, 6):
                if human_role == "human_qa":
                    return True, ""
                return False, "Chỉ Máy Con 3 (Kiểm duyệt & Số liệu) hoặc Tổng Chỉ Huy mới được cập nhật dữ liệu Phòng 3–5."

        if act in ("forward", "back"):
            if stage == 1:
                return False, "Chỉ Máy Con 1 (Tổng Chỉ Huy) mới được duyệt Cổng 1 (Ý tưởng gốc)."
            if stage == 3:
                if human_role == "human_qa":
                    return True, ""
                return False, "Máy Con 2 (Sản xuất) không được tự duyệt Cổng 2 của chính mình — chuyển Máy Con 3 (Kiểm duyệt) duyệt."
            if stage in (0, 2):
                if human_role == "human_producer":
                    return True, ""
                return False, "Chỉ Máy Con 2 (Điều phối Sản xuất) hoặc Tổng Chỉ Huy mới được đẩy hồ sơ Phòng 1–2."
            if stage in (4, 5):
                if human_role == "human_qa":
                    return True, ""
                return False, "Chỉ Máy Con 3 (Kiểm duyệt & Số liệu) hoặc Tổng Chỉ Huy mới được chốt hồ sơ Phòng 4–5."

        return True, ""

    def get_public_summary(self, include_pins: bool = False, include_cto_pin: bool = False, port: int = 8787) -> dict:
        nets = detect_local_network_urls(port=port)
        return {
            "ok": True,
            "roleLabels": ROLE_LABELS,
            "tailscaleUrls": nets["tailscaleUrls"],
            "lanUrls": nets["lanUrls"],
            "ctoPin": self._state.get("ctoPin", "***") if include_cto_pin else "***",
            "ceoPin": self._state["ceoPin"] if include_pins else "***",
            "producerPin": self._state["producerPin"] if include_pins else "***",
            "qaPin": self._state["qaPin"] if include_pins else "***",
            "webhookSecret": self._state["webhookSecret"] if include_pins else "***",
            "autoPublishOutboxDir": self._state.get("autoPublishOutboxDir", ""),
            "autoAdvanceStage4To5": bool(self._state.get("autoAdvanceStage4To5", False)),
        }
