#!/usr/bin/env python3
"""Create a new Skill scaffold in an isolated candidate directory, never in its install destination."""
import argparse
import shutil
from pathlib import Path

from common import has_symlink_component, safe_id

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "templates" / "skill-template" / "SKILL.md"


def _overlaps(left: Path, right: Path) -> bool:
    return left == right or left in right.parents or right in left.parents


def create_candidate(*, name, description, scope, project_root=None,
                     output_root=None, factory_root=ROOT):
    if scope not in {"user", "project"}:
        raise ValueError("scope must be user or project")
    if len(description) > 1024 or "\n" in description or "\r" in description:
        raise ValueError("Description must be a single line of at most 1024 characters")
    slug = safe_id(name)
    if scope == "user":
        destination_root = Path.home().resolve() / ".agents" / "skills"
    else:
        if not project_root:
            raise ValueError("project_root is required for project scope")
        destination_root = Path(project_root).expanduser().resolve() / ".agents" / "skills"

    destination = (destination_root / slug).resolve()
    if destination.exists():
        raise FileExistsError(f"Refusing to create a candidate for an existing Skill: {destination}")

    candidate_root = (
        Path(output_root).expanduser() if output_root
        else Path(factory_root).expanduser() / "workspace" / "candidates"
    )
    if has_symlink_component(candidate_root):
        raise ValueError("Candidate staging root contains a symlink")
    candidate_root = candidate_root.resolve()
    candidate = candidate_root / slug
    if _overlaps(candidate, destination) or destination_root.resolve() in candidate.parents:
        raise ValueError("Candidate staging path must be separate from the final Skill destination")
    if candidate.exists():
        raise FileExistsError(f"Candidate already exists; refusing to overwrite: {candidate}")
    template = Path(factory_root).expanduser().resolve() / "templates" / "skill-template" / "SKILL.md"
    if not template.is_file():
        raise FileNotFoundError(f"Skill scaffold template is missing: {template}")

    text = template.read_text(encoding="utf-8")
    text = text.replace("{{SKILL_NAME}}", slug).replace(
        "{{SKILL_DESCRIPTION}}", description.replace('"', '\\"')
    )
    candidate_root.mkdir(parents=True, exist_ok=True)
    candidate.mkdir(parents=False, exist_ok=False)
    try:
        (candidate / "SKILL.md").write_text(text, encoding="utf-8")
    except Exception:
        shutil.rmtree(candidate, ignore_errors=True)
        raise

    return {
        "candidate": str(candidate),
        "skill_id": slug,
        "scope": scope,
        "proposed_destination": str(destination),
        "status": "candidate",
        "files": ["SKILL.md"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True)
    parser.add_argument("--description", required=True)
    parser.add_argument("--scope", choices=["user", "project"], required=True)
    parser.add_argument("--project-root", default="")
    parser.add_argument(
        "--output-root", default="",
        help="Candidate staging root (default: Skill Factory workspace/candidates); never an install destination",
    )
    args = parser.parse_args()
    try:
        result = create_candidate(
            name=args.name,
            description=args.description,
            scope=args.scope,
            project_root=args.project_root,
            output_root=args.output_root or None,
        )
    except (FileExistsError, FileNotFoundError, ValueError, OSError) as exc:
        parser.error(str(exc))
    import json
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print("This is an isolated candidate, not an installed Skill.")
    print("Complete design, validation, and explicit approval of this exact candidate before delivery.")


if __name__ == "__main__":
    main()
