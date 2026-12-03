# language: Python 3.11, file: verify/check_office_rules.py, target: Windows 11
"""Exhaustive explicit-state model checker for backend/core/rules.py."""
from __future__ import annotations

import argparse
import copy
import json
import os
import sys
from collections import deque

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from core.rules import (
    CHUNG_WRITERS,
    PAGES_WRITERS,
    STAFF_KEYS,
    apply_memory_write,
    can_write_memory,
    compact_rules_list,
    compute_stage_transition,
    resolve_film_page_slug,
)

ACTORS = ("viewer", "owner", "linh", "minh", "van", "hanh_bk", "hanh", "vu", "nhi", "tuan", "chi", "an", "linhcute", "thuy", "lan", "thao")
TIERS_AND_TARGETS = (
    ("chung", "luat-an-toan-bkt"),
    ("pages", "VN Rạp Phim Hào Môn"),
    ("pages", "tin-nay-nghia-la-gi"),
    ("pages", "@tinnaynghialagi"),
    ("pages", "Tin Này Nghĩa Là Gì"),
    ("rieng", "hanh_bk"),
    ("rieng", "hanh"),
    ("rieng", "nhi"),
    ("rieng", "chi"),
    ("rieng", "an"),
)


def canonical(state: dict) -> str:
    return json.dumps(state, sort_keys=True, ensure_ascii=False)


def initial_model_state() -> dict:
    return {
        "record": {
            "id": "HL-VERIFY01",
            "kind": "key",
            "stage": 0,
            "substep": 0,
            "rev": 1,
            "returned": False,
            "producer": "Hành",
            "page": "VN Rạp Phim Hào Môn",
            "market": "Việt Nam",
        },
        "mem": {
            "chung": {},
            "pages": {},
            "rieng": {},
        },
    }


def check_all(target_prop: str = "all") -> int:
    failures: list[str] = []

    # 1. Precondition & Immutability Matrix over all Actor x Tier x Target x Empty/NonEmpty combinations
    base_mem = {"chung": {}, "pages": {}, "rieng": {}}
    pre_checked = 0
    for actor in ACTORS:
        for tier, target in TIERS_AND_TARGETS:
            for text in ("", "Luật kiểm thử A"):
                pre_checked += 1
                snap = copy.deepcopy(base_mem)
                spec_allowed = bool(text.strip()) and (
                    (tier == "chung" and actor in CHUNG_WRITERS)
                    or (
                        tier == "pages"
                        and actor in PAGES_WRITERS
                        and target not in ("tin-nay-nghia-la-gi", "@tinnaynghialagi", "Tin Này Nghĩa Là Gì")
                    )
                    or (tier == "rieng" and (actor == "owner" or actor == target))
                )
                guard_ans = can_write_memory(actor, tier, target) and bool(text.strip())
                if guard_ans != spec_allowed:
                    failures.append(
                        f"FAIL precondition-memory-guards: can_write_memory({actor}, {tier}, {target})={guard_ans}, expected {spec_allowed}"
                    )
                try:
                    out = apply_memory_write(base_mem, actor, tier, target, text)
                    if not spec_allowed:
                        failures.append(
                            f"FAIL precondition-memory-guards: apply_memory_write accepted forbidden ({actor}, {tier}, {target}, {text!r})"
                        )
                    if base_mem != snap:
                        failures.append("FAIL transition-determinism: apply_memory_write mutated input dict in place")
                    out2 = apply_memory_write(base_mem, actor, tier, target, text)
                    if out != out2:
                        failures.append("FAIL transition-determinism: non-deterministic apply_memory_write output")
                except (PermissionError, ValueError):
                    if spec_allowed:
                        failures.append(
                            f"FAIL precondition-memory-guards: apply_memory_write refused valid ({actor}, {tier}, {target})"
                        )
                    if base_mem != snap:
                        failures.append("FAIL postcondition-qa-return-lesson: refused write mutated state")

    # 2. Compaction Postcondition & Determinism
    raw_rules = [
        "[2026-12-01] Giữ 1 người mở miệng mỗi cảnh",
        "[2026-12-02] giữ 1 người mở miệng mỗi cảnh",
        "[2026-12-02] Peak RMS >= 900",
        "   ",
    ]
    compacted = compact_rules_list(raw_rules, max_items=10)
    if len(compacted) != 2 or "Peak RMS >= 900" not in compacted[-1]:
        failures.append(f"FAIL postcondition-qa-return-lesson: compact_rules_list expected 2 unique rules, got {compacted}")
    if compact_rules_list(raw_rules, max_items=10) != compacted:
        failures.append("FAIL transition-determinism: compact_rules_list non-deterministic")

    # News page slug exclusion check (slug, @handle, CamelCase, and Vietnamese display name)
    for bad_name in ("tin-nay-nghia-la-gi", "@tinnaynghialagi", "TinNayNghiaLaGi", "Tin Này Nghĩa Là Gì", "vn-tin-nay-nghia-la-gi"):
        if resolve_film_page_slug(bad_name, "Việt Nam") is not None:
            failures.append(f"FAIL invariant-no-pollution-or-news-slug: slug allowed excluded page {bad_name}")

    # Hạnh vs Hành diacritic disambiguation & Smart Substep Rework routing check
    from core.rules import normalize_actor_key
    if normalize_actor_key("Hạnh Biên kịch Việt") != "hanh_bk" or normalize_actor_key("Hành Biên kịch Mỹ") != "hanh":
        failures.append("FAIL precondition-memory-guards: Hạnh vs Hành actor disambiguation failed")
    base_stage3 = {"id": "HL-REWORK", "kind": "key", "stage": 3, "substep": 0, "rev": 2, "returned": False, "producer": "Hạnh Biên kịch Việt", "page": "VN Rạp Phim Hào Môn", "market": "Việt Nam"}
    for fb_tag, exp_step, exp_target in (
        ("[Lỗi Biên kịch] Câu thoại dài 25 từ", 0, "hanh_bk"),
        ("[Lỗi Phân cảnh] Ngược trục 180 độ ở cảnh 4", 1, "vu"),
        ("[Lỗi Mỹ thuật] Keyframe tràn Safe Zone Y>1248px", 2, "nhi"),
        ("[Lỗi Quay AI] Cảnh Trio quên thread_url=NULL", 3, "tuan"),
        ("[Lỗi Hậu kỳ] Độ lớn âm thanh lệch -14 LUFS", 4, "chi"),
    ):
        nr, nev = compute_stage_transition(base_stage3, "back", feedback=fb_tag)
        if nr["stage"] != 2 or nr["substep"] != exp_step or not nev or nev["target"] != exp_target:
            failures.append(f"FAIL postcondition-qa-return-lesson: Smart Substep Rework failed on {fb_tag} -> {nr['substep']}, {nev}")

    # 3. Exhaustive Explicit-State Exploration of Kanban + 3-Tier Memory Coupled System
    init_s = initial_model_state()
    init_k = canonical(init_s)
    visited: dict[str, dict] = {init_k: init_s}
    adj: dict[str, list[tuple[str, str]]] = {init_k: []}
    queue: deque[str] = deque([init_k])
    MAX_BOUND = 50000

    while queue:
        if len(visited) > MAX_BOUND:
            print(f"BOUNDED stopped at {MAX_BOUND}")
            return 2
        cur_k = queue.popleft()
        cur_s = visited[cur_k]
        rec = cur_s["record"]
        mem = cur_s["mem"]

        # Candidate transitions from cur_s (capped rev <= 10 so rejected stage-2 at rev=5 can advance 4 steps to stage 6 at rev=9)
        candidates: list[tuple[str, dict]] = []

        if int(rec["rev"]) < 10:
            # Action A: forward
            if int(rec["stage"]) < 6:
                snap_r = copy.deepcopy(rec)
                next_r, ev = compute_stage_transition(rec, "forward")
                if rec != snap_r:
                    failures.append("FAIL transition-determinism: compute_stage_transition mutated input record")
                if int(next_r["stage"]) != int(rec["stage"]) + 1 or next_r.get("returned") is not False:
                    failures.append("FAIL state-domain: forward did not increment stage cleanly")
                if ev is not None:
                    failures.append("FAIL postcondition-qa-return-lesson: forward unexpectedly emitted lesson")
                candidates.append(("forward", {"record": next_r, "mem": copy.deepcopy(mem)}))

            # Action B: back (CEO stage 1 -> 0 or QA stage 3 -> 2 with auto lesson)
            if int(rec["stage"]) in (1, 3):
                fb = "Lệch phụ đề cảnh 2" if int(rec["stage"]) == 3 else "Bổ sung nguồn"
                next_r, ev = compute_stage_transition(rec, "back", feedback=fb)
                next_mem = copy.deepcopy(mem)
                if int(rec["stage"]) == 3:
                    if int(next_r["stage"]) != 2 or next_r.get("returned") is not True:
                        failures.append("FAIL postcondition-qa-return-lesson: QA return did not move stage 3 -> 2 with returned=True")
                    if not ev or ev.get("tier") != "rieng" or ev.get("target") != "hanh":
                        failures.append(f"FAIL postcondition-qa-return-lesson: QA return missing private lesson for hanh: {ev}")
                    else:
                        before_cnt = len(next_mem.get("rieng", {}).get("hanh", []))
                        next_mem = apply_memory_write(next_mem, ev["actor"], ev["tier"], ev["target"], "Lỗi QA cố định")
                        after_cnt = len(next_mem.get("rieng", {}).get("hanh", []))
                        if after_cnt != before_cnt + 1:
                            failures.append("FAIL postcondition-qa-return-lesson: private lesson count did not grow by 1")
                        # Compact to bound rule list growth on multi-rejection cycles while preserving invariant
                        dedup = compact_rules_list([e["text"] for e in next_mem["rieng"]["hanh"]], max_items=5)
                        next_mem["rieng"]["hanh"] = [{"by": "hanh", "text": t} for t in dedup]
                candidates.append(("back", {"record": next_r, "mem": next_mem}))

        # Action C: Authorized vs Unauthorized Memory Write attempts in state
        if len(mem.get("chung", {}).get("luat-an-toan-bkt", [])) == 0:
            m_ok = apply_memory_write(mem, "linhcute", "chung", "luat-an-toan-bkt", "RMS >= 900")
            candidates.append(("chung_write_linhcute", {"record": copy.deepcopy(rec), "mem": m_ok}))

        # Forbidden write from hanh into chung must ALWAYS raise PermissionError
        try:
            apply_memory_write(mem, "hanh", "chung", "luat-an-toan-bkt", "Luật trái phép")
            failures.append("FAIL invariant-no-pollution-or-news-slug: hanh wrote into chung memory!")
        except PermissionError:
            pass

        for act_name, nxt_s in candidates:
            # Check state & invariant properties on nxt_s
            r_n = nxt_s["record"]
            m_n = nxt_s["mem"]
            if not (0 <= int(r_n["stage"]) <= 6) or int(r_n["rev"]) < 1:
                failures.append(f"FAIL state-domain: invalid stage/rev in {r_n}")
            if "tin-nay-nghia-la-gi" in m_n.get("pages", {}):
                failures.append("FAIL invariant-no-pollution-or-news-slug: excluded slug in pages memory")
            for item_list in m_n.get("chung", {}).values():
                for entry in item_list:
                    if entry.get("by") not in CHUNG_WRITERS:
                        failures.append(f"FAIL invariant-no-pollution-or-news-slug: unauthorized chung author {entry}")
            for sk, item_list in m_n.get("rieng", {}).items():
                if sk not in STAFF_KEYS:
                    failures.append(f"FAIL state-domain: unknown staff key {sk}")
                for entry in item_list:
                    if entry.get("by") not in ("owner", sk):
                        failures.append(f"FAIL invariant-no-pollution-or-news-slug: cross-staff private write {entry} in {sk}")

            nxt_k = canonical(nxt_s)
            adj[cur_k].append((act_name, nxt_k))
            if nxt_k not in visited:
                visited[nxt_k] = nxt_s
                adj[nxt_k] = []
                queue.append(nxt_k)

    # 4. Liveness Check over Exhaustive State Graph:
    # Every rejected card at stage 2 (returned=True) with rev <= 6 (room to advance 4 steps) MUST reach stage == 6!
    rejected_states = [
        k
        for k, s in visited.items()
        if int(s["record"]["stage"]) == 2 and s["record"].get("returned") is True and int(s["record"]["rev"]) <= 6
    ]
    if not rejected_states:
        failures.append("FAIL liveness-rejected-reaches-stage6: model never reached any rejected stage-2 state")

    for start_k in rejected_states:
        seen = {start_k}
        bfs = deque([start_k])
        reached_stage_6 = False
        while bfs:
            u = bfs.popleft()
            if int(visited[u]["record"]["stage"]) == 6:
                reached_stage_6 = True
                break
            for _, v in adj.get(u, []):
                if v not in seen:
                    seen.add(v)
                    bfs.append(v)
        if not reached_stage_6:
            failures.append("FAIL liveness-rejected-reaches-stage6: rejected card at stage 2 could not reach stage 6")
            break

    # Filter if single property requested
    if target_prop != "all":
        prop_failures = [f for f in failures if target_prop in f]
        if prop_failures:
            for pf in prop_failures:
                print(pf)
            return 1
    elif failures:
        for f in failures:
            print(f)
        return 1

    print(
        f"EXHAUSTIVE pass ({target_prop}): visited {len(visited)} states, {pre_checked} guard cases, "
        f"{len(rejected_states)} rejected-recovery paths verified, 0 violations."
    )
    return 0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--prop", default="all")
    args = parser.parse_args()
    sys.exit(check_all(args.prop))


if __name__ == "__main__":
    main()
