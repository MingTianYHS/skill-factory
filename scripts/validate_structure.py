#!/usr/bin/env python3
"""Lightweight Skill structure checks; heuristic, not a full spec validator."""
import argparse
import re
from pathlib import Path

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill", required=True)
    args = ap.parse_args()
    root = Path(args.skill).resolve()
    main_file = root / "SKILL.md"
    errors, warnings = [], []
    if not main_file.is_file():
        errors.append("Missing top-level SKILL.md")
    else:
        text = main_file.read_text(encoding="utf-8", errors="replace")
        if not text.startswith("---\n"):
            errors.append("SKILL.md must begin with YAML frontmatter")
        else:
            parts = text.split("---", 2)
            front = parts[1] if len(parts) > 1 else ""
            for key in ("name:", "description:"):
                if not re.search(rf"(?m)^{re.escape(key)}\s*\S", front):
                    errors.append(f"Frontmatter missing non-empty {key[:-1]}")
        if len(text.splitlines()) > 500:
            warnings.append("SKILL.md exceeds 500 lines (review heuristic, not a hard limit)")
    for dirname in ("workflows", "references", "scripts", "assets"):
        d = root / dirname
        if d.exists() and not any(p.is_file() for p in d.rglob("*")):
            warnings.append(f"{dirname}/ exists but contains no files")
    for w in warnings:
        print(f"WARNING: {w}")
    for e in errors:
        print(f"ERROR: {e}")
    if errors:
        raise SystemExit(1)
    print("Structure validation passed.")

if __name__ == "__main__":
    main()
