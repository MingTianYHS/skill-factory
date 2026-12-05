#!/usr/bin/env python3
"""Manage Git repositories for direct-child user-level Skills only."""
import argparse
import json
from pathlib import Path

from common import iter_skill_files, utc_now
from git_ops import GitError, discover_repo, get_status, run_git


DEFAULT_ROOT = Path.home() / ".agents" / "skills"


def locate_skill(root: Path, skill_name: str) -> Path:
    if not skill_name or Path(skill_name).name != skill_name or skill_name in {".", ".."}:
        raise GitError("Skill name must be a single direct-child directory name")
    skill = root / skill_name
    if skill.is_symlink() or not skill.is_dir() or not (skill / "SKILL.md").is_file():
        raise GitError(f"Not a direct-child Skill directory: {skill}")
    return skill.resolve()


def inspect(skill: Path) -> dict:
    try:
        repo = discover_repo(skill)
        status = get_status(repo.root)
        if repo.root != skill:
            kind = "parent_managed"
        else:
            kind = "standalone_skill_repo"
        return {
            "path": str(skill), "repository_root": str(repo.root),
            "repository_type": kind, "branch": status.branch, "head": status.head,
            "dirty": status.dirty, "staged": status.staged,
            "untracked": status.untracked, "ahead": status.ahead, "behind": status.behind,
        }
    except GitError:
        return {"path": str(skill), "repository_root": None,
                "repository_type": "not_initialized", "dirty": None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(DEFAULT_ROOT))
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan")
    init = sub.add_parser("init"); init.add_argument("--skill", required=True)
    status = sub.add_parser("status"); status.add_argument("--skill", required=True)
    commit = sub.add_parser("commit"); commit.add_argument("--skill", required=True); commit.add_argument("--message", required=True)
    args = parser.parse_args()
    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        raise SystemExit(f"User Skills root does not exist: {root}")

    if args.command == "scan":
        records = []
        for child in sorted(root.iterdir()):
            if child.is_dir() and not child.is_symlink() and (child / "SKILL.md").is_file():
                records.append(inspect(child.resolve()))
        print(json.dumps({"schema_version": "2.1", "root": str(root),
                          "count": len(records), "skills": records}, ensure_ascii=False, indent=2))
        return

    skill = locate_skill(root, args.skill)
    if args.command == "init":
        current = inspect(skill)
        if current["repository_type"] == "standalone_skill_repo":
            print(json.dumps(current, ensure_ascii=False, indent=2)); return
        if current["repository_type"] == "parent_managed":
            raise SystemExit(f"Refusing nested Git repository: Skill is already inside {current['repository_root']}")
        identity = run_git(skill, ["var", "GIT_AUTHOR_IDENT"]) if False else None
        result = __import__("subprocess").run(
            ["git", "-C", str(skill), "var", "GIT_AUTHOR_IDENT"],
            text=True, capture_output=True, timeout=15, shell=False
        )
        if result.returncode:
            raise SystemExit("Git author identity is not configured. Set user.name and user.email in your own Git config first.")
        run_git(skill, ["init"])
        print(json.dumps(inspect(skill), ensure_ascii=False, indent=2))
        return

    current = inspect(skill)
    if current["repository_type"] != "standalone_skill_repo":
        raise SystemExit("This operation requires a standalone repository rooted at the Skill directory; parent-managed Skills are never committed here")
    if args.command == "status":
        print(json.dumps(current, ensure_ascii=False, indent=2)); return
    # Commit is an explicit user command and is restricted to this Skill repository.
    list(iter_skill_files(skill))
    run_git(skill, ["add", "-A", "--", "."])
    staged = run_git(skill, ["diff", "--cached", "--name-only"]).stdout.splitlines()
    if not staged:
        print("No Skill changes to commit."); return
    run_git(skill, ["commit", "-m", args.message])
    print(json.dumps(inspect(skill), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
