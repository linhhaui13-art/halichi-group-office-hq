# language: Python 3.11, file: backend/hq_remote_cli.py, target: Windows 11
"""Zero-dependency Remote Command Bridge allowing 3 Client Machines' Antigravity windows to command the Master PC."""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
HQ_ROOT = os.path.dirname(BACKEND_DIR)
DEFAULT_CLIENT_CFG = os.path.join(HQ_ROOT, "config.client.json")


def normalize_server_url(raw_url: str) -> str:
    u = (raw_url or "").strip().rstrip("/")
    if not u:
        raise ValueError("Địa chỉ Máy Chủ (URL/IP) không được để trống.")
    if not u.startswith(("http://", "https://")):
        u = f"http://{u}"
    parsed = urllib.parse.urlsplit(u)
    if parsed.scheme == "http" and not parsed.port and parsed.hostname:
        u = f"http://{parsed.hostname}:8787{parsed.path}".rstrip("/")
    return u


def load_client_cfg(cfg_path: str) -> dict:
    env_url = (os.environ.get("HALICHI_REMOTE_URL") or "").strip()
    env_pin = (os.environ.get("HALICHI_ROLE_PIN") or "").strip()
    data: dict = {}
    if os.path.isfile(cfg_path):
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, dict):
                    data = loaded
        except Exception:
            pass
    if env_url:
        data["remoteServerUrl"] = normalize_server_url(env_url)
    if env_pin:
        data["rolePin"] = env_pin
    return data


def save_client_cfg(cfg_path: str, payload: dict) -> None:
    parent = os.path.dirname(os.path.abspath(cfg_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


class RemoteHQClient:
    def __init__(self, cfg_path: str):
        self.cfg_path = os.path.abspath(cfg_path)
        self.cfg = load_client_cfg(self.cfg_path)

    def _require_ready(self) -> tuple[str, str]:
        url = str(self.cfg.get("remoteServerUrl") or "").strip()
        pin = str(self.cfg.get("rolePin") or "").strip()
        if not url or not pin:
            raise RuntimeError(
                "Máy Con chưa kết nối Máy Chủ. Hãy chạy Ket-Noi-May-Con.bat hoặc: "
                "python backend/hq_remote_cli.py connect --url <IP_TAILSCALE> --pin <MA_PIN>"
            )
        return normalize_server_url(url), pin

    def _headers(self, base_url: str, pin: str, token: str = "") -> dict[str, str]:
        hdrs = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Origin": base_url,
            "X-Halichi-Pin": pin,
            "X-Halichi-Role-Pin": pin,
        }
        if token:
            hdrs["X-Halichi-Token"] = token
        return hdrs

    def request_json(self, method: str, path: str, body: dict | None = None, timeout: float = 120.0) -> dict:
        base_url, pin = self._require_ready()
        tok = str(self.cfg.get("sessionToken") or "").strip()
        if not tok and path != "/api/state":
            st = self.fetch_state()
            tok = str(st.get("sessionToken") or "").strip()

        full_url = f"{base_url}{path}"
        raw_body = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
        req = urllib.request.Request(full_url, data=raw_body, headers=self._headers(base_url, pin, tok), method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                txt = resp.read().decode("utf-8", errors="replace")
                return json.loads(txt) if txt.strip() else {"ok": True}
        except urllib.error.HTTPError as exc:
            err_txt = exc.read().decode("utf-8", errors="replace").strip()
            # Retry once if session token expired after DB wipe
            if exc.code == 401 and tok and path != "/api/state":
                self.cfg["sessionToken"] = ""
                st = self.fetch_state()
                new_tok = str(st.get("sessionToken") or "").strip()
                req2 = urllib.request.Request(
                    full_url, data=raw_body, headers=self._headers(base_url, pin, new_tok), method=method
                )
                with urllib.request.urlopen(req2, timeout=timeout) as resp2:
                    txt2 = resp2.read().decode("utf-8", errors="replace")
                    return json.loads(txt2) if txt2.strip() else {"ok": True}
            raise RuntimeError(f"HTTP {exc.code}: {err_txt}") from exc

    def fetch_state(self) -> dict:
        st = self.request_json("GET", "/api/state", None, timeout=20.0)
        tok = str(st.get("sessionToken") or "").strip()
        if tok and tok != self.cfg.get("sessionToken"):
            self.cfg["sessionToken"] = tok
            self.cfg["humanRole"] = st.get("sessionHumanRole", "")
            self.cfg["roleLabel"] = st.get("sessionRoleLabel", "")
            if os.path.isfile(self.cfg_path):
                save_client_cfg(self.cfg_path, self.cfg)
        return st

    def connect(self, raw_url: str, pin: str) -> dict:
        clean_url = normalize_server_url(raw_url)
        clean_pin = str(pin or "").strip()
        if len(clean_pin) < 4:
            raise ValueError("Mã PIN phải có ít nhất 4 ký tự.")
        self.cfg = {"remoteServerUrl": clean_url, "rolePin": clean_pin, "sessionToken": ""}
        st = self.request_json("GET", "/api/state", None, timeout=15.0)
        h_role = str(st.get("sessionHumanRole") or "viewer")
        if h_role == "viewer":
            raise PermissionError("Mã PIN không khớp với bất kỳ thẻ Chỉ Huy (CTO / CEO / Sản xuất / Kiểm duyệt) nào.")
        self.cfg["sessionToken"] = str(st.get("sessionToken") or "")
        self.cfg["humanRole"] = h_role
        self.cfg["roleLabel"] = str(st.get("sessionRoleLabel") or h_role)
        save_client_cfg(self.cfg_path, self.cfg)
        return {
            "ok": True,
            "serverUrl": clean_url,
            "humanRole": h_role,
            "roleLabel": self.cfg["roleLabel"],
            "actor": st.get("sessionActor", ""),
            "shareWebUrl": f"{clean_url}/?pin={clean_pin}",
        }


def build_parser() -> argparse.ArgumentParser:
    common_root = argparse.ArgumentParser(add_help=False)
    common_root.add_argument("--config", default=DEFAULT_CLIENT_CFG, help="Đường dẫn tệp config.client.json")

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--config", default=argparse.SUPPRESS, help="Đường dẫn tệp config.client.json")

    parser = argparse.ArgumentParser(
        description="Cầu nối điều khiển từ xa Máy Con -> Máy Chủ Trung Tâm HALICHI OFFICE HQ",
        parents=[common_root],
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_conn = sub.add_parser("connect", parents=[common], help="Lưu cấu hình kết nối Máy Con tới Máy Chủ")
    p_conn.add_argument("--url", required=True, help="Địa chỉ Tailscale/LAN của Máy Chủ (vd: 100.88.12.34:8787)")
    p_conn.add_argument("--pin", required=True, help="Mã PIN 6 số riêng của Máy Con")

    sub.add_parser("status", parents=[common], help="Xem tổng quan sàn Kanban, 3 Cổng Duyệt và Hàng đợi Quay")

    p_create = sub.add_parser("create-key", parents=[common], help="Tạo ý tưởng/chủ đề mới tại Phòng 1")
    p_create.add_argument("--title", required=True)
    p_create.add_argument("--market", default="Việt Nam")
    p_create.add_argument("--page", default="VN Phim Gia Đình")
    p_create.add_argument("--notes", default="")
    p_create.add_argument("--source", default="")

    p_chat = sub.add_parser("chat", parents=[common], help="Gửi tin nhắn @mention cho nhân sự AI trong Phòng Chat")
    p_chat.add_argument("--room", type=int, required=True, choices=[0, 1, 2, 3, 4, 5])
    p_chat.add_argument("--msg", required=True)

    p_run = sub.add_parser("run-staff", parents=[common], help="Kích hoạt ca trực nhân sự AI trên Máy Chủ")
    p_run.add_argument("--person", default="")
    p_run.add_argument("--room", type=int, default=None)
    p_run.add_argument("--no-muse", action="store_true")

    p_enq = sub.add_parser("enqueue-render", parents=[common], help="Đẩy hồ sơ vào Hàng đợi Quay Video trên Máy Chủ")
    p_enq.add_argument("--id", required=True)
    p_enq.add_argument("--fallback", action="store_true")

    p_plan = sub.add_parser("submit-plan", parents=[common], help="Nộp kịch bản phân cảnh filmPlan JSON lên Máy Chủ")
    p_plan.add_argument("--id", required=True)
    p_plan.add_argument("--plan-file", required=True, help="Đường dẫn tệp JSON chứa filmPlan")
    p_plan.add_argument("--no-muse", action="store_true", help="Chỉ lưu kịch bản, chưa tự đẩy quay Muse")

    p_app = sub.add_parser("approve", parents=[common], help="Duyệt / Chuyển tiếp hồ sơ sang chặng kế tiếp")
    p_app.add_argument("--id", required=True)
    p_app.add_argument("--note", default="")
    p_app.add_argument("--force-auto-render", action="store_true")

    p_rej = sub.add_parser("reject", parents=[common], help="Trả sửa hồ sơ từ Cổng 1 hoặc Cổng 2 kèm lý do")
    p_rej.add_argument("--id", required=True)
    p_rej.add_argument("--reason", required=True)

    p_met = sub.add_parser("metrics", parents=[common], help="Cập nhật số liệu 24h/72h tại Phòng 5")
    p_met.add_argument("--id", required=True)
    p_met.add_argument("--v24", type=float, default=None)
    p_met.add_argument("--e24", type=float, default=None)
    p_met.add_argument("--v72", type=float, default=None)
    p_met.add_argument("--e72", type=float, default=None)
    p_met.add_argument("--forward", action="store_true", help="Đẩy thẳng lên Cổng 3 (Stage 6) trình CEO")

    p_dec = sub.add_parser("decision-72h", parents=[common], help="Chốt Cổng 3 (Làm tiếp / Đổi góc / Dừng)")
    p_dec.add_argument("--id", required=True)
    p_dec.add_argument("--choice", required=True, choices=["Làm tiếp", "Đổi góc", "Dừng"])
    p_dec.add_argument("--direction", default="")

    p_zalo = sub.add_parser("zalo", parents=[common], help="Nhắn điều hành trực tuyến qua Không gian Chat Zalo + Javis Tool Hub")
    p_zalo.add_argument("--channel", default="hq", help="Kênh chat: hq, 1..5, hoặc dm:<ten_ai>")
    p_zalo.add_argument("--msg", required=True, help="Nội dung tin nhắn / lệnh giao việc / duyệt bài / dạy quy tắc")

    p_cto = sub.add_parser("cto-ops", parents=[common], help="Quản trị Hệ thống từ xa dành riêng cho CTO Vũ (status / git_pull / sync_docs)")
    p_cto.add_argument("--action", default="status", choices=["status", "git_pull", "sync_docs", "teach_memory"])
    p_cto.add_argument("--tier", default="chung")
    p_cto.add_argument("--target", default="chi-dao-chu-du-an")
    p_cto.add_argument("--rule", default="")

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    client = RemoteHQClient(args.config)

    try:
        if args.cmd == "connect":
            out = client.connect(args.url, args.pin)
        elif args.cmd == "status":
            st = client.fetch_state()
            keys = [r for r in (st.get("records") or []) if r.get("kind") == "key"]
            counts = {str(s): sum(1 for r in keys if int(r.get("stage", 0)) == s) for s in range(7)}
            out = {
                "ok": True,
                "humanRole": st.get("sessionHumanRole"),
                "roleLabel": st.get("sessionRoleLabel"),
                "actor": st.get("sessionActor"),
                "stageCounts": counts,
                "gate1Waiting": [{"id": r["id"], "title": r.get("title")} for r in keys if int(r.get("stage", -1)) == 1],
                "gate2Waiting": [{"id": r["id"], "title": r.get("title")} for r in keys if int(r.get("stage", -1)) == 3],
                "gate3Waiting": [
                    {"id": r["id"], "title": r.get("title")}
                    for r in keys
                    if int(r.get("stage", -1)) == 6 and not r.get("decision")
                ],
                "renderQueue": st.get("renderQueue", {}),
            }
        elif args.cmd == "create-key":
            out = client.request_json(
                "POST",
                "/api/write",
                {
                    "action": "create",
                    "kind": "key",
                    "data": {
                        "title": args.title,
                        "market": args.market,
                        "page": args.page,
                        "notes": args.notes,
                        "source": args.source,
                    },
                },
            )
        elif args.cmd == "chat":
            by_label = str(client.cfg.get("roleLabel") or "Máy Con")
            out = client.request_json(
                "POST",
                "/api/hub",
                {"action": "add_chat", "room": str(args.room), "by": by_label, "text": args.msg},
            )
        elif args.cmd == "run-staff":
            payload: dict = {"noMuse": bool(args.no_muse)}
            if args.person:
                payload["mode"] = "person"
                payload["person"] = args.person
            elif args.room is not None:
                payload["mode"] = "room"
                payload["room"] = args.room
            else:
                payload["mode"] = "all"
            out = client.request_json("POST", "/api/ai-staff/run", payload, timeout=310.0)
        elif args.cmd == "enqueue-render":
            out = client.request_json(
                "POST",
                "/api/render-queue",
                {"action": "enqueue", "id": args.id, "allowFallback": bool(args.fallback)},
            )
        elif args.cmd == "submit-plan":
            with open(args.plan_file, "r", encoding="utf-8") as pf:
                plan_obj = json.load(pf)
            out = client.request_json(
                "POST",
                "/api/film-plan",
                {"id": args.id, "filmPlan": plan_obj, "noMuse": bool(args.no_muse)},
            )
        elif args.cmd == "approve":
            data_obj = {"feedback": args.note} if args.note else {}
            out = client.request_json(
                "POST",
                "/api/write",
                {
                    "id": args.id,
                    "action": "forward",
                    "data": data_obj,
                    "forceAutoRender": bool(args.force_auto_render),
                },
            )
        elif args.cmd == "reject":
            out = client.request_json(
                "POST",
                "/api/write",
                {"id": args.id, "action": "back", "data": {"feedback": args.reason}},
            )
        elif args.cmd == "metrics":
            m_data: dict = {}
            for fld in ("v24", "e24", "v72", "e72"):
                val = getattr(args, fld)
                if val is not None:
                    m_data[fld] = val
            out = client.request_json(
                "POST",
                "/api/write",
                {"id": args.id, "action": "forward" if args.forward else "save", "data": m_data},
            )
        elif args.cmd == "decision-72h":
            out = client.request_json(
                "POST",
                "/api/decision",
                {"id": args.id, "data": {"decision": args.choice, "direction": args.direction}},
            )
        elif args.cmd == "zalo":
            out = client.request_json(
                "POST",
                "/api/chat/send",
                {"channel": args.channel, "text": args.msg},
            )
        elif args.cmd == "cto-ops":
            out = client.request_json(
                "POST",
                "/api/cto-ops",
                {
                    "action": args.action,
                    "tier": args.tier,
                    "target": args.target,
                    "rule": args.rule,
                },
            )
        else:
            raise ValueError(f"Lệnh không hỗ trợ: {args.cmd}")

        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
