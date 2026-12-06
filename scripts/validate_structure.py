#!/usr/bin/env python3
"""Lightweight Skill structure checks; distributable profile enforces Factory conventions."""
import argparse
import re
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill", required=True)
    ap.add_argument("--distributable", action="store_true",
                    help="Require the repository's distributable Skill layout (references/, no workflows/)")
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
            if args.distributable:
                name = re.search(r"(?m)^name:\s*([a-z0-9-]+)\s*$", front)
                if not name:
                    errors.append("Distributable Skill name must be lowercase kebab-case")
                elif name.group(1) != root.name:
                    errors.append("Distributable Skill name must match its directory name")
        if len(text.splitlines()) > 500:
            warnings.append("SKILL.md exceeds 500 lines (review heuristic, not a hard limit)")
    if args.distributable:
        if (root / "workflows").exists():
            errors.append("Distributable Skills must use references/; workflows/ is not allowed in this repository profile")
        for nested in root.rglob("*"):
            if nested.is_symlink():
                errors.append(f"Distributable Skill contains a symlink: {nested.relative_to(root)}")
        references = root / "references"
        if not references.is_dir() or not any(p.is_file() for p in references.rglob("*")):
            errors.append("Distributable Skills must contain non-empty references/")
        allowed_dirs = {"references", "scripts", "schemas", "assets"}
        for item in root.iterdir() if root.exists() else ():
            if item.is_dir() and item.name not in allowed_dirs:
                errors.append(f"Unsupported top-level directory in distributable Skill: {item.name}/")
            if item.is_symlink():
                errors.append(f"Distributable Skill contains a symlink: {item.name}")
    for dirname in ("workflows", "references", "scripts", "assets", "schemas"):
        d = root / dirname
        if d.exists() and d.is_dir() and not any(p.is_file() for p in d.rglob("*")):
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
