#!/usr/bin/env python3
"""Manage user-level Skills as separate Git repositories without descending into projects."""
import argparse
from pathlib import Path

from git_ops import GitError, discover_repo, get_status, run_git
from common import iter_skill_files


DEFAULT_ROOT = Path.home() / ".agents" / "skills"


def _skills(root: Path):
    if not root.is_dir():
        raise GitError(f"User Skills root does not exist: {root}")
    for child in sorted(root.iterdir(), key=lambda p: p.name.casefold()):
        if child.is_symlink() or not child.is_dir() or not (child / "SKILL.md").is_file():
            continue
        yield child


def _repo_for(skill: Path):
    try:
        info = discover_repo(skill)
    except GitError:
        return None, None
    return info, get_status(info.root)


def _identity_configured(skill: Path):
    run_git(skill, ["var", "GIT_AUTHOR_IDENT"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(DEFAULT_ROOT), help="User-level Skills root (direct children only)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    sub.add_parser("status")
    init = sub.add_parser("init")
    init.add_argument("--skill", required=True)
    commit = sub.add_parser("commit")
    commit.add_argument("--skill", required=True)
    commit.add_argument("--message", required=True)
    commit.add_argument("--dry-run", action="store_true")
    verify = sub.add_parser("verify")
    verify.add_argument("--skill", required=True)
    args = parser.parse_args()
    root = Path(args.root).expanduser().resolve()
    skills = {p.name: p for p in _skills(root)}

    if args.command in {"list", "status"}:
        rows = []
        for name, path in skills.items():
            info, status = _repo_for(path)
            if info is None:
                rows.append(f"{name}: not a Git repository")
            elif info.root != path.resolve():
                rows.append(f"{name}: parent-managed by {info.root} (no nested repository)")
            else:
                rows.append(
                    f"{name}: repo={info.root} branch={status.branch} "
                    f"HEAD={status.head[:12]} dirty={status.dirty}"
                )
        print("\n".join(rows) if rows else "No direct-child Skills found.")
        return

    if args.skill not in skills:
        raise SystemExit(f"Skill not found as a direct child of {root}: {args.skill}")
    skill = skills[args.skill]
    info, status = _repo_for(skill)

    if args.command == "init":
        if info is not None:
            if info.root == skill.resolve():
                print(f"Already a standalone Skill repository: {skill}")
                return
            raise SystemExit(
                f"Refusing to create a nested repository. This Skill is managed by parent repository {info.root}"
            )
        try:
            run_git(skill, ["var", "GIT_AUTHOR_IDENT"])
        except GitError as exc:
            raise SystemExit(
                "Git author identity is not configured. Set user.name and user.email in your own Git config first."
            ) from exc
        run_git(skill, ["init"])
        print(f"Initialized standalone Skill repository: {skill}")
        return

    if info is None or info.root != skill.resolve():
        detail = str(info.root) if info else "no repository"
        raise SystemExit(f"Expected a standalone Skill repository at {skill}; detected {detail}")

    if args.command == "verify":
        tracked = run_git(skill, ["ls-files", "--", "workspace", "runtime", "logs", "secrets", "credentials"]).stdout.splitlines()
        if tracked:
            raise SystemExit("Runtime or sensitive paths are tracked; inspect before continuing:\n" + "\n".join(tracked))
        print(f"Verified standalone Skill repository: {skill}\nHEAD: {status.head}\nWorking tree clean: {not status.dirty}")
        return

    if args.command == "commit":
        if args.dry_run:
            print(run_git(skill, ["status", "--short"]).stdout or "No changes.")
            return
        _identity_configured(skill)
        forbidden_suffixes = (".pem", ".key", ".p12", ".pfx", ".token")
        forbidden_names = {".env", "id_rsa", "id_ed25519", "credentials.json", "secrets.json"}
        for path in iter_skill_files(skill, exclude_runtime_data=False):
            parts = path.relative_to(skill).parts
            if path.name in forbidden_names or path.name.endswith(forbidden_suffixes):
                raise SystemExit(f"Refusing to commit sensitive file: {path.relative_to(skill)}")
            if path.name.startswith(".env.") and path.name != ".env.example":
                raise SystemExit(f"Refusing to commit environment secret: {path.relative_to(skill)}")
            if any(part in {"secrets", "credentials"} for part in parts):
                raise SystemExit(f"Refusing to commit sensitive directory: {path.relative_to(skill)}")
        run_git(skill, ["add", "-A", "--", "."])
        staged = run_git(skill, ["diff", "--cached", "--name-only"]).stdout.splitlines()
        if not staged:
            print("No changes to commit.")
            return
        run_git(skill, ["commit", "-m", args.message])
        print(run_git(skill, ["log", "-1", "--oneline"]).stdout.strip())


if __name__ == "__main__":
    main()
