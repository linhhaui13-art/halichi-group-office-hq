# language: Python 3.11, file: backend/antigravity_director.py, target: Windows 11
# Helper CLI for Antigravity AI to fetch waiting film keys, run agy.exe + 3-tier memory plan authoring, or push filmPlan JSON
import argparse
import json
import os
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
OFFICE_API = (os.environ.get("HALICHI_OFFICE_API") or "http://localhost:8787").rstrip("/")


def _acquire_session_token() -> str:
    env_tok = (os.environ.get("HALICHI_WORKER_TOKEN") or "").strip()
    if env_tok:
        return env_tok
    with urllib.request.urlopen(f"{OFFICE_API}/api/state", timeout=10) as resp:
        st = json.loads(resp.read().decode("utf-8"))
        return str(st.get("sessionToken") or "")


def get_queue():
    with urllib.request.urlopen(f"{OFFICE_API}/api/film-queue", timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def auto_author_with_agy(rec_id: str, launch_muse: bool = True):
    tok = _acquire_session_token()
    req = urllib.request.Request(
        f"{OFFICE_API}/api/ai-engine/director-plan",
        data=json.dumps({"id": rec_id}, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8", "X-Halichi-Token": tok},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        plan_res = json.loads(resp.read().decode("utf-8"))
    sub_req = urllib.request.Request(
        f"{OFFICE_API}/api/film-plan",
        data=json.dumps({"id": rec_id, "filmPlan": plan_res["filmPlan"], "noMuse": not launch_muse}, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8", "X-Halichi-Token": tok},
        method="POST",
    )
    with urllib.request.urlopen(sub_req, timeout=15) as resp:
        sub_res = json.loads(resp.read().decode("utf-8"))
    return {"directorPlan": plan_res, "submitted": sub_res}


def submit_plan(rec_id: str, plan_path: str):
    tok = _acquire_session_token()
    with open(plan_path, "r", encoding="utf-8") as f:
        plan_obj = json.load(f)
    payload = json.dumps({"id": rec_id, "filmPlan": plan_obj}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        f"{OFFICE_API}/api/film-plan",
        data=payload,
        headers={"Content-Type": "application/json; charset=utf-8", "X-Halichi-Token": tok},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    parser = argparse.ArgumentParser(description="Antigravity AI Director CLI for Virtual Office HQ")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="Liệt kê các hồ sơ đang chờ AI viết kịch bản / đang sản xuất")

    p_auto = sub.add_parser("author", help="Tự động nạp Bộ nhớ 3 Tầng + gọi agy.exe biên kịch cho hồ sơ Stage 2")
    p_auto.add_argument("--id", required=True, help="Mã hồ sơ (VD: HL-xxxxxxxx)")
    p_auto.add_argument("--no-muse", action="store_true", help="Chỉ lưu kịch bản, không bật Muse ngay")

    p_sub = sub.add_parser("submit", help="Nộp kịch bản phân cảnh filmPlan JSON và kích hoạt Xưởng Phim")
    p_sub.add_argument("--id", required=True, help="Mã hồ sơ (VD: HL-xxxxxxxx)")
    p_sub.add_argument("--plan-file", required=True, help="Đường dẫn file JSON kịch bản")

    args = parser.parse_args()
    if args.cmd == "list":
        print(json.dumps(get_queue(), ensure_ascii=False, indent=2))
    elif args.cmd == "author":
        print(json.dumps(auto_author_with_agy(args.id, launch_muse=not args.no_muse), ensure_ascii=False, indent=2))
    elif args.cmd == "submit":
        res = submit_plan(args.id, args.plan_file)
        print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
