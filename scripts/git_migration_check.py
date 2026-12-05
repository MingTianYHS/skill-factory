#!/usr/bin/env python3
"""Read-only preflight for Git-Native Skill repository migration."""
import argparse
import json
from pathlib import Path

from common import sha256_tree, utc_now, iter_skill_files, has_symlink_component, sensitive_skill_files
from git_ops import GitError, discover_repo, get_status


def inspect_skill(path: Path, scope: str) -> dict:
    raw_path = path.expanduser()
    path_has_symlink = has_symlink_component(raw_path)
    path = raw_path.resolve()
    item = {
        "path": str(path), "scope": scope, "name": path.name,
        "status": "blocked", "recommended_repository_type": None,
        "repository_root": None, "repository_head": None,
        "working_tree_clean": None, "content_hash": None,
        "checks": [], "warnings": [],
    }
    if path_has_symlink or not path.is_dir() or not (path / "SKILL.md").is_file():
        item["checks"].append({"name": "skill_root", "passed": False, "detail": "Expected a real directory containing SKILL.md"})
        return item
    item["checks"].append({"name": "skill_root", "passed": True})
    try:
        item["content_hash"] = sha256_tree(path)
        list(iter_skill_files(path))
        sensitive = sensitive_skill_files(path)
        item["checks"].append({
            "name": "sensitive_paths", "passed": not sensitive,
            "detail": "Credential-like paths found: " + ", ".join(sensitive) if sensitive else "No known credential-like paths found",
        })
        if sensitive:
            item["warnings"].append("Remove or explicitly review credential-like files before repository migration.")
        item["checks"].append({"name": "content_integrity", "passed": True})
    except (ValueError, OSError) as exc:
        item["checks"].append({"name": "content_integrity", "passed": False, "detail": str(exc)})
        return item
    try:
        info = discover_repo(path)
        status = get_status(info.root)
        item.update({
            "repository_root": str(info.root), "repository_head": status.head,
            "working_tree_clean": not status.dirty,
        })
        if info.root == path:
            if scope == "project":
                item["recommended_repository_type"] = "nested_project_skill_repo_violation"
                item["checks"].append({
                    "name": "repository_boundary", "passed": False,
                    "detail": "Project Skills must remain directories in the parent project repository; remove the nested Git repository after preserving any needed history",
                })
            else:
                item["recommended_repository_type"] = "standalone_skill_repo"
                item["checks"].append({"name": "repository_boundary", "passed": True, "detail": "User Skill directory is the repository root"})
        elif scope == "project" and path.is_relative_to(info.root):
            relative = path.relative_to(info.root).as_posix()
            if relative.startswith(".agents/skills/"):
                item["recommended_repository_type"] = "project_parent_repo"
                item["checks"].append({"name": "repository_boundary", "passed": True, "detail": "Skill remains managed by its project parent repository"})
            else:
                item["recommended_repository_type"] = "parent_managed_repo"
                item["warnings"].append("Project Skill is not under .agents/skills; confirm its intended ownership.")
                item["checks"].append({"name": "repository_boundary", "passed": False, "detail": f"Unexpected project-relative path: {relative}"})
        else:
            item["recommended_repository_type"] = "parent_managed_repo"
            item["checks"].append({"name": "repository_boundary", "passed": False, "detail": f"Skill is inside parent repository {info.root}; do not initialize a nested repository"})
        item["checks"].append({"name": "working_tree", "passed": not status.dirty, "detail": "Commit or stash changes before migration" if status.dirty else "Clean"})
        if status.dirty:
            item["warnings"].append("Repository has staged, modified, or untracked files; migration must not proceed automatically.")
    except GitError:
        if scope == "user":
            item["recommended_repository_type"] = "standalone_skill_repo"
            item["checks"].append({"name": "repository_boundary", "passed": True, "detail": "No enclosing repository found; standalone Skill repository is suitable"})
            item["checks"].append({"name": "working_tree", "passed": True, "detail": "No existing repository to migrate"})
        else:
            item["recommended_repository_type"] = "project_parent_repo"
            item["checks"].append({"name": "repository_boundary", "passed": False, "detail": "No parent repository found; confirm project root before initializing Git"})
            item["warnings"].append("Project Skill without a detected parent repository needs an explicit project-root decision.")
    item["status"] = "ready_for_manual_review" if all(x["passed"] for x in item["checks"]) else "blocked"
    return item



def skill_paths_for_root(root: Path, scope: str):
    """Return only direct Skill children of the explicitly selected ownership root."""
    root = Path(root).expanduser().resolve()
    if scope == "user":
        skill_root = root
    else:
        conventional = root / ".agents" / "skills"
        if conventional.is_dir():
            skill_root = conventional
        elif root.name == "skills" and root.parent.name == ".agents":
            skill_root = root
        else:
            return []
    return [
        child for child in sorted(skill_root.iterdir())
        if child.is_dir() and not child.is_symlink() and (child / "SKILL.md").is_file()
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-root", action="append", default=[])
    parser.add_argument("--project-root", action="append", default=[])
    parser.add_argument("--output", default="")
    args = parser.parse_args()
    roots = [("user", Path(x)) for x in args.user_root] + [("project", Path(x)) for x in args.project_root]
    if not roots:
        parser.error("Provide at least one --user-root or --project-root")
    records = []
    for scope, root in roots:
        root = root.expanduser().resolve()
        if not root.is_dir():
            records.append({"path": str(root), "scope": scope, "status": "blocked",
                            "checks": [{"name": "root_exists", "passed": False}]})
            continue
        for child in skill_paths_for_root(root, scope):
            records.append(inspect_skill(child, scope))
    report = {
        "schema_version": "2.1", "generated_at": utc_now(),
        "mode": "read_only_preflight", "source_modified": False,
        "summary": {
            "total": len(records),
            "ready_for_manual_review": sum(x.get("status") == "ready_for_manual_review" for x in records),
            "blocked": sum(x.get("status") == "blocked" for x in records),
        },
        "skills": records,
    }
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        output = Path(args.output).expanduser()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
