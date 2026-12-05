#!/usr/bin/env python3
"""Manage standalone repositories for direct-child user-level Skills only."""
import argparse
import hashlib
import json
from pathlib import Path

from common import iter_skill_files, has_symlink_component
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
        recent = run_git(repo.root, ["log", "-1", "--format=%h %s"]).stdout.strip()
        asset_seed = f"user{chr(0)}{str(skill.resolve()).casefold()}".encode("utf-8")
        return {
            "asset_id": "asset-" + hashlib.sha256(asset_seed).hexdigest()[:20],
            "name": skill.name, "path": str(skill), "repository_root": str(repo.root),
            "repository_type": kind, "branch": status.branch, "head": status.head,
            "head_short": status.head[:12], "dirty": status.dirty, "staged": status.staged,
            "untracked": status.untracked, "upstream": status.upstream,
            "ahead": status.ahead, "behind": status.behind, "recent_commit": recent,
        }
    except GitError as exc:
        return {"name": skill.name, "path": str(skill),
                "repository_root": None, "repository_type": "not_initialized",
                "error": str(exc)}


def direct_skills(root: Path):
    for child in sorted(root.iterdir()):
        if child.is_dir() and not child.is_symlink() and (child / "SKILL.md").is_file():
            yield child.resolve()


def standalone_repositories(root: Path):
    for skill in direct_skills(root):
        record = inspect(skill)
        if record["repository_type"] == "standalone_skill_repo":
            yield skill, record


def emit(records):
    print(json.dumps({"schema_version": "2.1", "skills": records,
                      "count": len(records)}, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(DEFAULT_ROOT))
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    sub.add_parser("scan")
    sub.add_parser("status-all")
    sub.add_parser("fetch-all")
    sub.add_parser("pull-all")
    sub.add_parser("log-all")
    init = sub.add_parser("init"); init.add_argument("--skill", required=True)
    status = sub.add_parser("status"); status.add_argument("--skill", required=True)
    commit = sub.add_parser("commit"); commit.add_argument("--skill", required=True); commit.add_argument("--message", required=True)
    push = sub.add_parser("push"); push.add_argument("--skill", required=True); push.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    raw_root = Path(args.root).expanduser()
    if has_symlink_component(raw_root):
        raise SystemExit("User Skills root contains a symlink component")
    root = raw_root.resolve()
    if not root.is_dir():
        raise SystemExit(f"User Skills root does not exist: {root}")

    if args.command in {"list", "scan", "status-all"}:
        emit([inspect(skill) for skill in direct_skills(root)])
        return

    if args.command in {"fetch-all", "pull-all", "log-all"}:
        results = []
        for skill, record in standalone_repositories(root):
            try:
                if args.command == "log-all":
                    results.append(record)
                    continue
                if args.command == "fetch-all":
                    try:
                        run_git(skill, ["remote", "get-url", "origin"])
                    except GitError:
                        results.append({**record, "operation": "fetch", "result": "skipped", "reason": "origin remote is not configured"})
                        continue
                    run_git(skill, ["fetch", "origin"])
                    results.append({**inspect(skill), "operation": "fetch", "result": "fetched"})
                    continue
                # pull-all: fetch then fast-forward only; never stash, reset, or resolve divergence.
                current = get_status(skill)
                if current.dirty:
                    results.append({**record, "operation": "pull", "result": "skipped", "reason": "working tree is dirty"})
                    continue
                if not current.upstream:
                    results.append({**record, "operation": "pull", "result": "skipped", "reason": "no upstream configured"})
                    continue
                remote, remote_branch = current.upstream.split("/", 1)
                run_git(skill, ["fetch", remote])
                current = get_status(skill)
                if current.ahead and current.behind:
                    reason = "local and upstream branches have diverged"
                    results.append({**inspect(skill), "operation": "pull", "result": "skipped", "reason": reason})
                elif current.behind:
                    run_git(skill, ["merge", "--ff-only", current.upstream])
                    results.append({**inspect(skill), "operation": "pull", "result": "fast_forwarded"})
                elif current.ahead:
                    results.append({**inspect(skill), "operation": "pull", "result": "skipped", "reason": "local branch is ahead; push explicitly"})
                else:
                    results.append({**inspect(skill), "operation": "pull", "result": "up_to_date"})
            except GitError as exc:
                results.append({**record, "operation": args.command, "result": "error", "reason": str(exc)})
        emit(results)
        return

    skill = locate_skill(root, args.skill)
    current = inspect(skill)
    if args.command == "init":
        if current["repository_type"] == "standalone_skill_repo":
            print(json.dumps(current, ensure_ascii=False, indent=2)); return
        if current["repository_type"] == "parent_managed":
            raise SystemExit(f"Refusing nested Git repository: Skill is already inside {current['repository_root']}")
        try:
            run_git(skill, ["var", "GIT_AUTHOR_IDENT"])
        except GitError as exc:
            raise SystemExit("Git author identity is not configured. Set user.name and user.email in your own Git config first.") from exc
        run_git(skill, ["init"])
        print(json.dumps(inspect(skill), ensure_ascii=False, indent=2))
        return

    if current["repository_type"] != "standalone_skill_repo":
        raise SystemExit("This operation requires a standalone repository rooted at the Skill directory; parent-managed Skills are never managed here")
    if args.command == "status":
        print(json.dumps(current, ensure_ascii=False, indent=2)); return
    if args.command == "commit":
        for path in iter_skill_files(skill, exclude_runtime_data=False):
            parts = path.relative_to(skill).parts
            name = path.name
            if name in {".env", "id_rsa", "id_ed25519", "credentials.json", "secrets.json"}:
                raise SystemExit(f"Refusing to commit sensitive file: {path.relative_to(skill)}")
            if name.endswith((".pem", ".key", ".p12", ".pfx", ".token")):
                raise SystemExit(f"Refusing to commit sensitive file: {path.relative_to(skill)}")
            if name.startswith(".env.") and name != ".env.example":
                raise SystemExit(f"Refusing to commit environment secret: {path.relative_to(skill)}")
            if any(part in {"secrets", "credentials"} for part in parts):
                raise SystemExit(f"Refusing to commit sensitive directory: {path.relative_to(skill)}")
        run_git(skill, ["add", "-A", "--", "."])
        staged = run_git(skill, ["diff", "--cached", "--name-only"]).stdout.splitlines()
        if not staged:
            print("No Skill changes to commit."); return
        run_git(skill, ["commit", "-m", args.message])
        print(json.dumps(inspect(skill), ensure_ascii=False, indent=2))
        return
    if args.command == "push":
        if current.get("dirty"):
            raise SystemExit("Refusing push while the working tree is dirty")
        upstream = current.get("upstream")
        if not upstream:
            raise SystemExit("No upstream configured; configure a remote tracking branch before push")
        remote, remote_branch = upstream.split("/", 1)
        if current.get("behind", 0):
            raise SystemExit("Upstream contains commits not present locally; pull/review before push")
        if not current.get("ahead", 0):
            print("Nothing to push; local branch is not ahead of upstream.")
            return
        command = ["push"]
        if args.dry_run:
            command.append("--dry-run")
        command.extend([remote, f"HEAD:refs/heads/{remote_branch}"])
        print(f"Push target: {remote}/{remote_branch}")
        run_git(skill, command)
        print(json.dumps(inspect(skill), ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
