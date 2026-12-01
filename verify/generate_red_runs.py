# language: Python 3.11, file: verify/generate_red_runs.py, target: Windows 11
"""Generates genuine failing runs (verify/red/<id>.txt) on throwaway defective copies of backend/core/rules.py."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULES_SRC = os.path.join(ROOT_DIR, "backend", "core", "rules.py")
CHECKER_SRC = os.path.join(ROOT_DIR, "verify", "check_office_rules.py")
RED_DIR = os.path.join(ROOT_DIR, "verify", "red")

DEFECTS: list[tuple[str, str, str]] = [
    (
        "state-domain",
        'updated["stage"] = cur_stage + 1',
        'updated["stage"] = cur_stage + 2  # DEFECT: skips stage out of step/bounds',
    ),
    (
        "transition-determinism",
        "next_state = copy.deepcopy(mem_state)",
        "next_state = mem_state  # DEFECT: mutates caller input dict in place",
    ),
    (
        "precondition-memory-guards",
        "return actor_key in CHUNG_WRITERS",
        "return True  # DEFECT: allows any actor to pass chung precondition",
    ),
    (
        "postcondition-qa-return-lesson",
        "seen.add(key)",
        "pass  # DEFECT: fails to deduplicate normalized rules during compaction",
    ),
    (
        "invariant-no-pollution-or-news-slug",
        'EXCLUDED_SLUGS: frozenset[str] = frozenset({"tin-nay-nghia-la-gi"})',
        "EXCLUDED_SLUGS: frozenset[str] = frozenset()  # DEFECT: drops news exclusion",
    ),
    (
        "liveness-rejected-reaches-stage6",
        '        updated["stage"] = cur_stage + 1\n        updated["substep"] = 0\n        updated["returned"] = False',
        '        updated["stage"] = cur_stage if record.get("returned") else cur_stage + 1\n        updated["substep"] = 0\n        updated["returned"] = bool(record.get("returned"))  # DEFECT: rejected card loops forever at stage 2',
    ),
]


def main() -> None:
    os.makedirs(RED_DIR, exist_ok=True)
    with open(RULES_SRC, "r", encoding="utf-8") as f:
        clean_rules = f.read()

    for prop_id, target, defective in DEFECTS:
        assert target in clean_rules, f"Target not found for {prop_id}: {target}"
        tmp = tempfile.mkdtemp(prefix=f"red_{prop_id}_")
        try:
            os.makedirs(os.path.join(tmp, "backend", "core"), exist_ok=True)
            os.makedirs(os.path.join(tmp, "verify"), exist_ok=True)
            with open(os.path.join(tmp, "backend", "core", "__init__.py"), "w", encoding="utf-8") as f:
                f.write("")
            mutated = clean_rules.replace(target, defective, 1)
            if prop_id == "invariant-no-pollution-or-news-slug":
                mutated = mutated.replace('or "tin-nay-nghia-la-gi" in raw', "")
                mutated = mutated.replace('or "tin-nay-nghia-la-gi" in slug', "")
            with open(os.path.join(tmp, "backend", "core", "rules.py"), "w", encoding="utf-8") as f:
                f.write(mutated)
            shutil.copy2(CHECKER_SRC, os.path.join(tmp, "verify", "check_office_rules.py"))

            proc = subprocess.run(
                [sys.executable, os.path.join(tmp, "verify", "check_office_rules.py"), "--prop", prop_id],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            out = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
            if proc.returncode == 0 or "FAIL" not in out:
                raise RuntimeError(f"Check stayed green on seeded defect for {prop_id}! Output: {out}")
            red_file = os.path.join(RED_DIR, f"{prop_id}.txt")
            with open(red_file, "w", encoding="utf-8") as f:
                f.write(out + "\n")
            print(f"Verified red failure for {prop_id} -> {out.splitlines()[0]}")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
