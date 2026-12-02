# language: Python 3.11, file: backend/sync_docs.py, target: Windows 11
"""Synchronizes public/ frontend files and subdirectories into docs/ for 100% GitHub Pages parity."""
from __future__ import annotations

import os
import shutil

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLIC_DIR = os.path.join(ROOT_DIR, "public")
DOCS_DIR = os.path.join(ROOT_DIR, "docs")


def sync_public_to_docs() -> list[str]:
    os.makedirs(DOCS_DIR, exist_ok=True)
    synced: list[str] = []
    for name in sorted(os.listdir(PUBLIC_DIR)):
        src = os.path.join(PUBLIC_DIR, name)
        dst = os.path.join(DOCS_DIR, name)
        if os.path.isfile(src):
            shutil.copy2(src, dst)
            synced.append(name)
        elif os.path.isdir(src):
            if os.path.isdir(dst):
                shutil.rmtree(dst)
            shutil.copytree(src, dst)
            synced.append(f"{name}/")
    nojekyll = os.path.join(DOCS_DIR, ".nojekyll")
    if not os.path.isfile(nojekyll):
        with open(nojekyll, "w", encoding="utf-8") as f:
            f.write("\n")
    return synced


if __name__ == "__main__":
    files = sync_public_to_docs()
    print(f"Synced {len(files)} entries from public/ -> docs/: {', '.join(files)}")
