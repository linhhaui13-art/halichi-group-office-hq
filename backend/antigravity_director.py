# language: Python 3.11, file: backend/antigravity_director.py, target: Windows 11
# Helper CLI for Antigravity AI to fetch waiting film keys and push AI-authored filmPlan JSON
import argparse
import json
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
OFFICE_API = "http://localhost:8787"


def get_queue():
    with urllib.request.urlopen(f"{OFFICE_API}/api/film-queue", timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def submit_plan(rec_id: str, plan_path: str):
    with open(plan_path, "r", encoding="utf-8") as f:
        plan_obj = json.load(f)
    payload = json.dumps({"id": rec_id, "filmPlan": plan_obj}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        f"{OFFICE_API}/api/film-plan",
        data=payload,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    parser = argparse.ArgumentParser(description="Antigravity AI Director CLI for Virtual Office HQ")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="Liệt kê các hồ sơ đang chờ AI viết kịch bản / đang sản xuất")

    p_sub = sub.add_parser("submit", help="Nộp kịch bản phân cảnh filmPlan JSON và kích hoạt Xưởng Phim")
    p_sub.add_argument("--id", required=True, help="Mã hồ sơ (VD: HL-xxxxxxxx)")
    p_sub.add_argument("--plan-file", required=True, help="Đường dẫn file JSON kịch bản")

    args = parser.parse_args()
    if args.cmd == "list":
        print(json.dumps(get_queue(), ensure_ascii=False, indent=2))
    elif args.cmd == "submit":
        res = submit_plan(args.id, args.plan_file)
        print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
