#!/usr/bin/env python3
"""Create a non-destructive Skill package scaffold in a user or project .agents/skills root."""
import argparse
from pathlib import Path
from common import safe_id

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "templates" / "skill-template" / "SKILL.md"

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--name", required=True)
    ap.add_argument("--description", required=True)
    ap.add_argument("--scope", choices=["user", "project"], required=True)
    ap.add_argument("--project-root", default="")
    ap.add_argument("--output-root", default="")
    a = ap.parse_args()
    if len(a.description) > 1024 or "\n" in a.description:
        ap.error("Description must be a single line of at most 1024 characters")
    slug = safe_id(a.name)
    if a.output_root:
        root = Path(a.output_root).expanduser().resolve()
    elif a.scope == "user":
        root = Path.home() / ".agents" / "skills"
    else:
        if not a.project_root:
            ap.error("--project-root is required for project scope")
        root = Path(a.project_root).expanduser().resolve() / ".agents" / "skills"
    target = root / slug
    if target.exists():
        raise SystemExit(f"Refusing to overwrite existing Skill: {target}")
    text = TEMPLATE.read_text(encoding="utf-8")
    text = text.replace("{{SKILL_NAME}}", slug).replace("{{SKILL_DESCRIPTION}}", a.description.replace('"', '\\"'))
    target.mkdir(parents=True, exist_ok=False)
    try:
        (target / "SKILL.md").write_text(text, encoding="utf-8")
        (target / "references").mkdir()
        (target / "workflows").mkdir()
    except Exception:
        import shutil
        shutil.rmtree(target, ignore_errors=True)
        raise
    print(f"Skill scaffold created: {target}")
    print("Next: complete SKILL.md and any references/workflows, then run validate_skill.py and validate_references.py.")

if __name__ == "__main__": main()
