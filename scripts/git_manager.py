#!/usr/bin/env python3
"""Factory-repository Git manager; Workspace is never staged or committed."""
import argparse
from pathlib import Path

from git_ops import GitError, discover_repo, get_status, run_git
from common import sensitive_skill_files


ROOT = Path(__file__).resolve().parent.parent
SAFE = [
    "SKILL.md", "README.md", "CHANGELOG.md", "VERSION", ".gitignore",
    ".gitattributes", ".github", "scripts", "workflows", "references",
    "schemas", "templates", "tests", "docs",
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    sub.add_parser("status")
    diff = sub.add_parser("diff"); diff.add_argument("--cached", action="store_true")
    sub.add_parser("verify")
    commit = sub.add_parser("commit"); commit.add_argument("--message", required=True)
    commit.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if args.command == "init":
        try:
            run_git(ROOT, ["var", "GIT_AUTHOR_IDENT"])
        except GitError as exc:
            raise SystemExit("Git author identity is not configured. Set user.name and user.email in your own Git config first.") from exc
        try:
            discover_repo(ROOT)
            print(f"Factory repository already initialized: {ROOT}")
        except GitError:
            run_git(ROOT, ["init"])
            print(f"Factory Git repository initialized: {ROOT}")
        return

    try:
        info = discover_repo(ROOT)
    except GitError as exc:
        raise SystemExit("Factory is not inside a Git repository; run git_manager.py init first") from exc

    if args.command == "status":
        result = get_status(info.root)
        print(run_git(info.root, ["status", "--short"]).stdout or "Working tree clean")
        print(f"branch={result.branch} HEAD={result.head} dirty={result.dirty}")
        return
    if args.command == "diff":
        command = ["diff"] + (["--cached"] if args.cached else [])
        print(run_git(info.root, command).stdout or "No diff.")
        return
    if args.command == "verify":
        tracked_workspace = run_git(info.root, ["ls-files", "--", "workspace"]).stdout.splitlines()
        if tracked_workspace:
            raise SystemExit("Workspace files are tracked by Git and must be migrated out before release:\n" + "\n".join(tracked_workspace))
        status = get_status(info.root)
        print(f"Repository: {info.root}\nBranch: {status.branch}\nHEAD: {status.head}\nWorkspace tracked: 0")
        return

    sensitive = sensitive_skill_files(ROOT)
    if sensitive:
        raise SystemExit("Sensitive paths must be removed from the Factory source tree before commit:\n" + "\n".join(sensitive))

    staged_before = run_git(info.root, ["diff", "--cached", "--name-only"]).stdout.splitlines()
    unsafe_pre_staged = [p for p in staged_before if not any(p == root or p.startswith(root.rstrip("/") + "/") for root in SAFE)]
    if unsafe_pre_staged:
        raise SystemExit("Unrelated paths are already staged; commit or unstage them separately before Factory commit:\n" + "\n".join(unsafe_pre_staged))
    if args.dry_run:
        status = run_git(info.root, ["status", "--short", "--", *SAFE]).stdout
        print("Factory source changes that would be considered:\n" + (status or "(none)"))
        return
    run_git(info.root, ["add", "-A", "--", *SAFE])
    staged = run_git(info.root, ["diff", "--cached", "--name-only"]).stdout.splitlines()
    unsafe = [p for p in staged if not any(p == root or p.startswith(root.rstrip("/") + "/") for root in SAFE)]
    if unsafe:
        raise SystemExit("Staged paths escaped the Factory source allowlist:\n" + "\n".join(unsafe))
    if not staged:
        print("No approved Factory source changes staged.")
        return
    print("Staged Factory source files:\n" + "\n".join(staged))
    run_git(info.root, ["commit", "-m", args.message])
    print(run_git(info.root, ["log", "-1", "--oneline"]).stdout.strip())


if __name__ == "__main__":
    main()
