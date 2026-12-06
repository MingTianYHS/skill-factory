#!/usr/bin/env python3
"""Git-Worktree candidate, regression evidence, approval, release, and rollback for Flywheel proposals."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

from common import has_symlink_component, is_within, iter_skill_files, parse_frontmatter, safe_component, sensitive_skill_files, sha256_tree, utc_now, write_json
from git_ops import (
    GitError, create_worktree, discover_repo, get_status, require_clean,
    resolve_managed_path, run_git,
)

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = ROOT / "workspace" / "flywheel"


def proposal_file(proposal_id):
    safe_component(proposal_id, "proposal id")
    return WORKSPACE / "proposals" / (proposal_id + ".json")


def candidate_dir(proposal_id):
    safe_component(proposal_id, "proposal id")
    return WORKSPACE / "candidates" / proposal_id


def load_proposal(proposal_id):
    path = proposal_file(proposal_id)
    if has_symlink_component(path) or not path.is_file() or path.is_symlink():
        raise ValueError("Flywheel proposal not found or unsafe")
    return json.loads(path.read_text(encoding="utf-8")), path


def update_proposal(proposal, path, status, actor, note):
    old = proposal.get("status")
    allowed = {
        "draft": {"accepted", "declined"},
        "accepted": {"candidate_created", "closed"},
        "candidate_created": {"evaluated", "closed"},
        "evaluated": {"approved", "closed"},
        "approved": {"released", "closed"},
        "released": {"closed"},
        "declined": {"closed"},
        "closed": set(),
    }
    if status not in allowed.get(old, set()):
        raise ValueError(f"Invalid proposal transition: {old} -> {status}")
    proposal["status"] = status
    proposal.setdefault("history", []).append({
        "status": status, "previous_status": old, "actor": actor,
        "note": note, "at": utc_now(),
    })
    proposal["updated_at"] = utc_now()
    write_json(path, proposal)


def load_candidate(proposal_id):
    folder = candidate_dir(proposal_id)
    path = folder / "candidate.json"
    if has_symlink_component(folder) or has_symlink_component(path) or not path.is_file() or path.is_symlink():
        raise ValueError("Flywheel candidate not found or unsafe")
    record = json.loads(path.read_text(encoding="utf-8"))
    worktree = Path(record["candidate_worktree"])
    temp_root = Path(tempfile.gettempdir()) / "skill-factory-flywheel-worktrees"
    if has_symlink_component(worktree) or not is_within(worktree, temp_root) or not worktree.is_dir():
        raise ValueError("Candidate Worktree is outside the managed temporary root or is unsafe")
    repository = Path(record["repository_root"]).resolve(strict=True)
    if discover_repo(worktree).common_git_dir != discover_repo(repository).common_git_dir:
        raise ValueError("Candidate Worktree no longer belongs to the recorded source repository")
    relative = record.get("target_relative_path")
    if relative == ".":
        expected_content = worktree
    else:
        relative_path = PurePosixPath(relative) if isinstance(relative, str) else PurePosixPath("/")
        if relative_path.is_absolute() or "\\" in relative or ":" in relative or not relative_path.parts or any(part in {"..", ".", ".git"} for part in relative_path.parts):
            raise ValueError("Candidate target path is not a safe repository-relative path")
        expected_content = worktree.joinpath(*relative_path.parts)
        if not is_within(expected_content, worktree):
            raise ValueError("Candidate target path escapes its Worktree")
    if Path(record["candidate_content"]).resolve() != expected_content.resolve():
        raise ValueError("Candidate content path does not match its recorded Worktree scope")
    if has_symlink_component(expected_content) or not expected_content.is_dir():
        raise ValueError("Candidate content path is missing or unsafe")
    return folder, record, path


def prepare_candidate(*, proposal_id, repository, skill_path, source_scope, accepted_by):
    if source_scope not in {"user", "project"}:
        raise ValueError("source_scope must be user or project")
    proposal, proposal_path = load_proposal(proposal_id)
    if proposal.get("status") != "draft":
        raise ValueError("Only a draft proposal can be explicitly accepted for candidate creation")
    if not accepted_by.strip():
        raise ValueError("accepted_by is required")
    raw_repo = Path(repository).expanduser()
    if has_symlink_component(raw_repo):
        raise ValueError("Repository path contains a symlink")
    repo = raw_repo.resolve(strict=True)
    info = discover_repo(repo)
    if info.root != repo:
        raise ValueError("--repo must be the Git repository root")
    require_clean(repo)
    status = get_status(repo)
    if status.branch == "(detached)":
        raise ValueError("Cannot create a candidate from detached HEAD")
    if status.head != proposal.get("baseline_hash"):
        raise ValueError("Live repository HEAD differs from proposal baseline; re-triage and re-diagnose against the current source")
    if source_scope == "user":
        if skill_path not in (".", ""):
            raise ValueError("Standalone user Skill repositories must use --skill-path .")
        relative = "."
    else:
        relative = resolve_managed_path(repo, Path(skill_path), allow_repo_root=False)
        parts = PurePosixPath(relative).parts
        if len(parts) != 3 or parts[:2] != (".agents", "skills") or parts[2] != proposal["skill_id"]:
            raise ValueError("Project Skill path must be the direct .agents/skills/<skill-id> directory")
    source = repo if relative == "." else repo.joinpath(*PurePosixPath(relative).parts)
    if not source.is_dir() or source.is_symlink() or not (source / "SKILL.md").is_file():
        raise ValueError("Skill source must be a real directory containing SKILL.md")
    if has_symlink_component(source / "SKILL.md"):
        raise ValueError("Skill SKILL.md path contains a symlink")
    metadata = parse_frontmatter((source / "SKILL.md").read_text(encoding="utf-8"))
    declared_id = metadata.get("id") or metadata.get("skill_id")
    if declared_id and declared_id != proposal.get("skill_id"):
        raise ValueError("Skill identity in SKILL.md does not match the proposal identity")
    validate_candidate_tree(source)
    source_hash = sha256_tree(source)
    proposal["source_tree_hash"] = source_hash
    folder = candidate_dir(proposal_id)
    if has_symlink_component(folder) or folder.exists():
        raise ValueError("Candidate record already exists for this proposal")
    repo_key = hashlib.sha256(str(repo).casefold().encode("utf-8")).hexdigest()[:16]
    worktree = Path(tempfile.gettempdir()) / "skill-factory-flywheel-worktrees" / repo_key / proposal_id
    branch = f"sf/flywheel/{proposal['skill_id']}/{proposal_id}"
    create_worktree(repo, worktree, branch, status.head)
    content = worktree if relative == "." else worktree.joinpath(*PurePosixPath(relative).parts)
    record = {
        "schema_version": "1.0", "candidate_id": proposal_id,
        "proposal_id": proposal_id, "skill_id": proposal["skill_id"],
        "repository_root": str(repo), "source_scope": source_scope,
        "target_relative_path": relative, "base_branch": status.branch,
        "base_commit": status.head, "base_tree_hash": source_hash,
        "candidate_branch": branch, "candidate_worktree": str(worktree),
        "candidate_content": str(content), "candidate_hash": sha256_tree(content),
        "status": "prepared", "created_at": utc_now(),
    }
    try:
        write_json(folder / "candidate.json", record)
        update_proposal(proposal, proposal_path, "accepted", accepted_by, "Explicit user acceptance recorded for exact proposal")
        proposal["candidate_id"] = proposal_id
        proposal["candidate_branch"] = branch
        proposal["candidate_base_commit"] = status.head
        update_proposal(proposal, proposal_path, "candidate_created", accepted_by, "Isolated Git Worktree candidate prepared")
    except Exception:
        # Do not silently delete a registered Worktree; preserve it for explicit recovery.
        raise
    return record


def validate_candidate_tree(content):
    forbidden_runtime_dirs = {"workspace", "runtime", "logs", "cache", "tmp", "temp", "__pycache__", ".pytest_cache", ".venv", "venv"}
    for item in iter_skill_files(content):
        if any(part in forbidden_runtime_dirs for part in item.relative_to(content).parts):
            raise ValueError(f"Runtime/workspace data must not enter a Skill candidate: {item.relative_to(content)}")
    sensitive = sensitive_skill_files(content)
    if sensitive:
        raise ValueError("Credential-like paths are prohibited in a Skill candidate: " + ", ".join(sensitive))


def inspect_candidate(proposal_id):
    folder, record, path = load_candidate(proposal_id)
    content = Path(record["candidate_content"])
    validate_candidate_tree(content)
    actual = sha256_tree(content)
    repo = Path(record["candidate_worktree"])
    status = get_status(repo)
    return {
        "candidate_id": proposal_id, "candidate_hash": actual,
        "hash_matches_record": actual == record.get("candidate_hash"),
        "branch": status.branch, "head": status.head, "dirty": status.dirty,
        "diff_stat": run_git(repo, ["diff", "--stat"]).stdout.strip(),
        "untracked": run_git(repo, ["ls-files", "--others", "--exclude-standard"]).stdout.splitlines(),
    }


def evaluate_candidate(proposal_id, acceptance_evidence, regression_evidence):
    folder, record, path = load_candidate(proposal_id)
    content = Path(record["candidate_content"])
    repo = Path(record["candidate_worktree"])
    if not content.is_dir() or has_symlink_component(content):
        raise ValueError("Candidate content path is missing or unsafe")
    acceptance_evidence = [x.strip() for x in acceptance_evidence if x.strip()]
    regression_evidence = [x.strip() for x in regression_evidence if x.strip()]
    if not acceptance_evidence or not regression_evidence:
        raise ValueError("Provide non-empty acceptance and regression evidence; describe the actual checks performed")
    commands = [
        ("skill_metadata", [sys.executable, str(ROOT / "scripts/validate_skill.py"), "--skill", str(content)]),
        ("skill_structure", [sys.executable, str(ROOT / "scripts/validate_structure.py"), "--skill", str(content)]),
        ("local_references", [sys.executable, str(ROOT / "scripts/validate_references.py"), "--skill", str(content)]),
    ]
    checks = []
    for name, command in commands:
        try:
            result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True,
                                    timeout=120, shell=False)
            checks.append({"name": name, "passed": result.returncode == 0,
                           "returncode": result.returncode, "stdout": result.stdout[-6000:],
                           "stderr": result.stderr[-6000:]})
        except subprocess.TimeoutExpired:
            checks.append({"name": name, "passed": False, "timed_out": True, "timeout_seconds": 120})
    digest = sha256_tree(content)
    status = "passed" if all(x["passed"] for x in checks) else "failed"
    evaluation = {
        "schema_version": "1.0", "evaluation_id": "FWE-" + proposal_id,
        "proposal_id": proposal_id, "skill_id": record["skill_id"],
        "candidate_hash": digest, "status": status, "checks": checks,
        "acceptance_evidence": [x.strip() for x in acceptance_evidence if x.strip()],
        "regression_evidence": [x.strip() for x in regression_evidence if x.strip()],
        "evidence_mode": "human_supplied_attestation",
        "limitations": [
            "The listed acceptance and regression evidence is supplied by the human operator and is not executed or independently verified by this CLI.",
            "Static validators do not prove live DSH Agent triggering or runtime behavior.",
            "Candidate scripts are not executed by these validators.",
        ],
        "created_at": utc_now(),
    }
    write_json(folder / "evaluation.json", evaluation)
    record["candidate_hash"] = digest
    record["status"] = "evaluated" if status == "passed" else "evaluation_failed"
    record["evaluated_at"] = utc_now()
    write_json(path, record)
    proposal, proposal_path = load_proposal(proposal_id)
    if status == "passed":
        update_proposal(proposal, proposal_path, "evaluated", "operator", "Static validation passed and human evidence references recorded")
    return evaluation


def approve_candidate(proposal_id, approved_by, allowed_roots):
    folder, record, path = load_candidate(proposal_id)
    proposal, proposal_path = load_proposal(proposal_id)
    evaluation_path = folder / "evaluation.json"
    if proposal.get("status") != "evaluated" or not evaluation_path.is_file():
        raise ValueError("Proposal must be evaluated before approval")
    evaluation = json.loads(evaluation_path.read_text(encoding="utf-8"))
    content = Path(record["candidate_content"])
    validate_candidate_tree(content)
    digest = sha256_tree(content)
    if evaluation.get("status") != "passed" or evaluation.get("candidate_hash") != digest:
        raise ValueError("Evaluation does not pass for the exact current candidate hash")
    from git_release import approve_candidate as git_approve
    destination = Path(record["repository_root"]) if record["target_relative_path"] == "." else Path(record["repository_root"]) / Path(record["target_relative_path"])
    manifest = {
        "asset_id": record["skill_id"], "source_scope": record["source_scope"],
        "base_hash": record["base_tree_hash"],
    }
    approval = git_approve(
        repository=Path(record["repository_root"]), destination=destination,
        allowed_roots=[Path(x) for x in allowed_roots], candidate_hash=digest,
        candidate_id=proposal_id, skill_id=record["skill_id"],
        approved_by=approved_by, evaluation=evaluation, manifest=manifest,
        expected_current_hash=record["base_tree_hash"],
    )
    write_json(folder / "approval.json", approval)
    record["status"] = "approved"
    record["candidate_hash"] = digest
    record["approved_at"] = utc_now()
    write_json(path, record)
    update_proposal(proposal, proposal_path, "approved", approved_by, "Approval bound to exact candidate hash and destination")
    return approval


def release_candidate(proposal_id):
    folder, record, path = load_candidate(proposal_id)
    proposal, proposal_path = load_proposal(proposal_id)
    approval_path = folder / "approval.json"
    if proposal.get("status") != "approved" or not approval_path.is_file():
        raise ValueError("Explicit hash-bound approval is required before release")
    approval = json.loads(approval_path.read_text(encoding="utf-8"))
    from git_release import publish_candidate
    result = publish_candidate(
        repository=Path(record["repository_root"]),
        candidate_content=Path(record["candidate_content"]),
        approval_path=approval_path, approval=approval,
        skill_id=record["skill_id"], candidate_id=proposal_id,
        candidate_hash=record["candidate_hash"], workspace_root=WORKSPACE,
    )
    record["status"] = "released"
    record["release_id"] = result["release_id"]
    record["released_at"] = utc_now()
    write_json(path, record)
    update_proposal(proposal, proposal_path, "released", approval.get("approved_by", "operator"), "Published approved exact candidate")
    return result


def rollback_release(release_id):
    safe_component(release_id, "release id")
    release_path = WORKSPACE / "releases" / (release_id + ".json")
    if not release_path.is_file() or release_path.is_symlink():
        raise ValueError("Flywheel release record not found or unsafe")
    from git_release import rollback_release as git_rollback
    result = git_rollback(release_path=release_path, workspace_root=WORKSPACE)
    proposal_id = result.get("candidate_id")
    if proposal_id:
        proposal, proposal_path = load_proposal(proposal_id)
        if proposal.get("status") == "released":
            update_proposal(proposal, proposal_path, "closed", "operator", "Release was rolled back")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    prep = sub.add_parser("prepare")
    prep.add_argument("--proposal-id", required=True); prep.add_argument("--repo", required=True)
    prep.add_argument("--skill-path", required=True); prep.add_argument("--source-scope", choices=["user", "project"], required=True)
    prep.add_argument("--accept-proposal", action="store_true", required=True)
    prep.add_argument("--accepted-by", required=True)
    ins = sub.add_parser("inspect"); ins.add_argument("--proposal-id", required=True)
    ev = sub.add_parser("evaluate"); ev.add_argument("--proposal-id", required=True)
    ev.add_argument("--acceptance-evidence", action="append", required=True)
    ev.add_argument("--regression-evidence", action="append", required=True)
    appr = sub.add_parser("approve"); appr.add_argument("--proposal-id", required=True)
    appr.add_argument("--approved-by", required=True); appr.add_argument("--allowed-root", action="append", required=True)
    rel = sub.add_parser("release"); rel.add_argument("--proposal-id", required=True)
    rb = sub.add_parser("rollback"); rb.add_argument("--release-id", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "prepare":
            result = prepare_candidate(proposal_id=args.proposal_id, repository=args.repo,
                                       skill_path=args.skill_path, source_scope=args.source_scope,
                                       accepted_by=args.accepted_by)
        elif args.command == "inspect":
            result = inspect_candidate(args.proposal_id)
        elif args.command == "evaluate":
            result = evaluate_candidate(args.proposal_id, args.acceptance_evidence, args.regression_evidence)
        elif args.command == "approve":
            result = approve_candidate(args.proposal_id, args.approved_by, args.allowed_root)
        elif args.command == "release":
            result = release_candidate(args.proposal_id)
        else:
            result = rollback_release(args.release_id)
    except (ValueError, OSError, GitError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
