#!/usr/bin/env python3
"""Git Worktree-based Factory candidate, approval, promotion, and revert lifecycle."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import uuid
from pathlib import Path, PurePosixPath

from common import sha256_tree, iter_skill_files, utc_now, write_json, append_jsonl, safe_component
from git_ops import (
    GitError, discover_repo, get_status, require_clean, run_git,
    create_worktree, merge_ff, revert_commit, same_repository, reject_ignored_paths,
)


RUNTIME_EXCLUDES = [
    ":!workspace", ":!runtime", ":!logs", ":!cache", ":!tmp", ":!temp",
    ":!__pycache__", ":!.pytest_cache", ":!.venv", ":!venv",
    ":!secrets", ":!credentials",
]


def _candidate_dir(workspace: Path, candidate_id: str) -> Path:
    return Path(workspace) / "factory" / "candidates" / candidate_id


def _load_candidate(workspace: Path, candidate_id: str) -> tuple[Path, dict]:
    base = _candidate_dir(workspace, candidate_id)
    manifest_path = base / "factory-candidate.json"
    if not manifest_path.is_file():
        raise GitError(f"Git-native Factory candidate not found: {base}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("lifecycle") != "git_worktree":
        raise GitError("Candidate is not a Git Worktree lifecycle record")
    return base, manifest


def _load_release(workspace: Path, release_id: str) -> tuple[Path, dict]:
    path = Path(workspace) / "factory" / "releases" / f"{release_id}.json"
    if not path.is_file():
        raise GitError(f"Factory release record not found: {path}")
    return path, json.loads(path.read_text(encoding="utf-8"))


def _repo_identity(repo: Path) -> tuple[str, str]:
    info = discover_repo(repo)
    status = get_status(info.root)
    return str(info.root), status.head


def _hash_json(data: dict) -> str:
    encoded = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _validate_sensitive_paths(worktree: Path) -> None:
    forbidden_suffixes = (".pem", ".key", ".p12", ".pfx", ".token")
    forbidden_names = {".env", "id_rsa", "id_ed25519", "known_hosts", "authorized_keys", "credentials.json", "secrets.json"}
    for path in iter_skill_files(
        worktree, exclude_runtime_data=False,
        exclude_dirs={"workspace", "runtime", "logs", "cache", "tmp", "temp",
                      "__pycache__", ".pytest_cache", ".venv", "venv"},
    ):
        rel = path.relative_to(worktree).as_posix()
        parts = PurePosixPath(rel).parts
        if any(part in {"workspace", "runtime", "logs", "cache", "tmp", "temp",
                        "__pycache__", ".pytest_cache", ".venv", "venv"} for part in parts):
            continue
        name = path.name
        if name in forbidden_names or name.endswith(forbidden_suffixes):
            raise GitError(f"Sensitive file must not enter a Factory source commit: {rel}")
        if name.startswith(".env.") and name != ".env.example":
            raise GitError(f"Environment secret file must not enter a Factory source commit: {rel}")
        if any(part in {"secrets", "credentials", ".ssh"} for part in parts):
            raise GitError(f"Sensitive directory must not enter a Factory source commit: {rel}")


def prepare(*, repo: Path, proposal_id: str, workspace: Path, base_ref: str = "main") -> dict:
    safe_component(proposal_id, "proposal-id")
    repo = Path(repo).expanduser().resolve()
    info = discover_repo(repo)
    if info.root != repo:
        raise GitError(f"--repo must be the Git repository root, not a subdirectory: {info.root}")
    require_clean(repo)
    status = get_status(repo)
    if status.branch != base_ref:
        raise GitError(f"Factory must be on target branch {base_ref!r} before prepare; current branch is {status.branch!r}")
    run_git(repo, ["check-ref-format", "--branch", base_ref])
    base_commit = run_git(repo, ["rev-parse", "--verify", f"refs/heads/{base_ref}"]).stdout.strip()
    base_tree = run_git(repo, ["rev-parse", f"{base_commit}^{{tree}}"]).stdout.strip()
    candidate_root = _candidate_dir(workspace, proposal_id)
    if candidate_root.exists():
        raise GitError(f"Candidate already exists: {candidate_root}")
    repo_key = hashlib.sha256(str(repo).casefold().encode("utf-8")).hexdigest()[:16]
    worktree_root = Path(tempfile.gettempdir()) / "skill-factory-git-worktrees" / repo_key
    worktree = worktree_root / proposal_id
    branch = f"sf/factory/{proposal_id}"
    if worktree.exists():
        raise GitError(f"Worktree path already exists: {worktree}")
    create_worktree(repo, worktree, branch, base_commit)
    record = {
        "schema_version": "2.1", "lifecycle": "git_worktree",
        "candidate_id": proposal_id, "repository_root": str(repo),
        "target_ref": base_ref, "base_commit": base_commit, "base_tree": base_tree,
        "candidate_branch": branch, "candidate_worktree": str(worktree),
        "candidate_commit": base_commit, "candidate_hash": None,
        "status": "prepared", "created_at": utc_now(),
        "workspace_policy": "Workspace and runtime data are excluded from candidate commits and hashes.",
    }
    try:
        write_json(candidate_root / "factory-candidate.json", record)
        append_jsonl(Path(workspace) / "registry" / "events.jsonl", {
            "event_id": "EVT-" + uuid.uuid4().hex[:12], "event": "factory_candidate_prepared",
            "candidate_id": proposal_id, "base_commit": base_commit,
            "candidate_branch": branch, "created_at": utc_now(),
        })
    except Exception:
        # The worktree is retained for diagnosis if its registration could not be written.
        raise
    return record


def _run_checks(worktree: Path) -> list[dict]:
    import subprocess
    import sys
    commands = [
        ([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], "unit_tests"),
        ([sys.executable, "-m", "compileall", "-q", "scripts", "tests"], "python_compile"),
        ([sys.executable, "scripts/validate_skill.py", "--skill", str(worktree)], "skill_metadata"),
        ([sys.executable, "scripts/validate_structure.py", "--skill", str(worktree)], "skill_structure"),
        ([sys.executable, "scripts/validate_references.py", "--skill", str(worktree)], "local_references"),
    ]
    env = os.environ.copy()
    scripts_path = str(worktree / "scripts")
    env["PYTHONPATH"] = scripts_path + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    checks = []
    for command, name in commands:
        try:
            result = subprocess.run(command, cwd=worktree, text=True, capture_output=True,
                                    timeout=300, shell=False, env=env)
        except subprocess.TimeoutExpired as exc:
            checks.append({"name": name, "passed": False, "timed_out": True,
                           "timeout_seconds": 300,
                           "stdout": (exc.stdout or "")[-12000:] if isinstance(exc.stdout, str) else "",
                           "stderr": (exc.stderr or "")[-12000:] if isinstance(exc.stderr, str) else ""})
            continue
        passed = result.returncode == 0
        parsed = None
        review_required = False
        if name == "skill_metadata":
            try:
                parsed = json.loads(result.stdout)
                review_required = parsed.get("status") == "needs_review"
                passed = passed and parsed.get("status") in ("passed", "needs_review")
            except Exception:
                passed = False
        checks.append({"name": name, "passed": passed, "timed_out": False,
                       "returncode": result.returncode, "review_required": review_required,
                       "parsed": parsed, "stdout": result.stdout[-12000:],
                       "stderr": result.stderr[-12000:]})
    return checks



def _is_runtime_path(path: str) -> bool:
    parts = PurePosixPath(path.replace("\\", "/")).parts
    runtime = {"workspace", "runtime", "logs", "cache", "tmp", "temp",
               "__pycache__", ".pytest_cache", ".venv", "venv"}
    return any(part in runtime for part in parts)


def _stage_candidate_source(worktree: Path) -> list[str]:
    # Stage explicit source file paths rather than relying on Git pathspec exclusions,
    # whose parsing differs across Git for Windows versions.
    source_files = [
        path.relative_to(worktree).as_posix()
        for path in iter_skill_files(worktree, exclude_runtime_data=True)
    ]
    tracked_raw = run_git(worktree, ["ls-files", "-z"]).stdout
    tracked_files = [path for path in tracked_raw.split("\0") if path]
    untracked_source = sorted(set(source_files) - set(tracked_files))
    reject_ignored_paths(worktree, untracked_source)
    paths = sorted(set(path for path in source_files + tracked_files if not _is_runtime_path(path)))
    if paths:
        run_git(worktree, ["add", "-A", "--", *paths])
    staged_raw = run_git(worktree, ["diff", "--cached", "--name-only", "-z"]).stdout
    staged = [path for path in staged_raw.split("\0") if path]
    if any(_is_runtime_path(path) for path in staged):
        raise GitError("Runtime/Workspace paths appeared in the candidate staging area")
    return staged

def validate(*, candidate_id: str, workspace: Path) -> dict:
    base, manifest = _load_candidate(workspace, candidate_id)
    worktree = Path(manifest["candidate_worktree"]).resolve()
    repo = Path(manifest["repository_root"]).resolve()
    if not same_repository(worktree, repo):
        raise GitError("Candidate Worktree no longer belongs to the registered Factory repository")
    status = get_status(worktree)
    if status.branch != manifest["candidate_branch"]:
        raise GitError("Candidate Worktree is on an unexpected branch")
    if manifest["status"] in {"approved", "promoting", "released", "reverted"}:
        raise GitError(f"Candidate state {manifest['status']} is immutable")
    _validate_sensitive_paths(worktree)
    candidate_hash_before = sha256_tree(worktree, exclude_runtime_data=True)
    checks = _run_checks(worktree)
    try:
        diff_check = run_git(worktree, ["diff", "--check"])
        staged_check = run_git(worktree, ["diff", "--cached", "--check"])
        checks.append({"name": "git_diff_check", "passed": True, "stdout": diff_check.stdout + staged_check.stdout})
    except GitError as exc:
        checks.append({"name": "git_diff_check", "passed": False, "stderr": str(exc)})
    passed = all(x.get("passed") for x in checks)
    if not passed:
        result = {
            "schema_version": "2.1", "candidate_id": candidate_id,
            "candidate_hash": candidate_hash_before, "passed": False,
            "checks": checks, "validated_at": utc_now(),
            "limitation": "Tests execute candidate Python code with timeout and Worktree isolation, not an OS-level sandbox.",
        }
        write_json(base / "validation.json", result)
        manifest["status"] = "needs_changes"
        manifest["last_validation_hash"] = _hash_json(result)
        write_json(base / "factory-candidate.json", manifest)
        return result

    # Stage an explicit, deterministic source file list; Workspace/runtime files are excluded.
    staged_paths = _stage_candidate_source(worktree)
    if not staged_paths and status.head == manifest["base_commit"]:
        raise GitError("Candidate has no source changes to validate and commit")
    if staged_paths:
        candidate_commit = run_git(worktree, ["commit", "-m", f"Factory candidate {candidate_id}: validated changes"]).stdout
        candidate_commit = run_git(worktree, ["rev-parse", "HEAD"]).stdout.strip()
    else:
        candidate_commit = run_git(worktree, ["rev-parse", "HEAD"]).stdout.strip()
    clean_status = get_status(worktree)
    if clean_status.dirty:
        raise GitError("Candidate Worktree remains dirty after candidate commit; inspect Workspace/runtime changes")
    candidate_hash_after = sha256_tree(worktree, exclude_runtime_data=True)
    if candidate_hash_after != candidate_hash_before:
        raise GitError("Candidate source hash changed while finalizing validation")
    result = {
        "schema_version": "2.1", "candidate_id": candidate_id,
        "candidate_hash": candidate_hash_after, "candidate_commit": candidate_commit,
        "base_commit": manifest["base_commit"], "passed": True,
        "checks": checks, "staged_paths": staged_paths, "validated_at": utc_now(),
        "limitation": "Tests execute candidate Python code with timeout and Worktree isolation, not an OS-level sandbox.",
    }
    result["validation_hash"] = _hash_json(result)
    write_json(base / "validation.json", result)
    manifest.update({
        "status": "validated", "candidate_commit": candidate_commit,
        "candidate_hash": candidate_hash_after, "validation_hash": result["validation_hash"],
        "validated_at": result["validated_at"],
    })
    write_json(base / "factory-candidate.json", manifest)
    return result


def approve(*, candidate_id: str, approved_by: str, review_note: str,
            workspace: Path) -> dict:
    base, manifest = _load_candidate(workspace, candidate_id)
    validation_path = base / "validation.json"
    if manifest.get("status") != "validated" or not validation_path.is_file():
        raise GitError("Candidate must pass validation before approval")
    validation = json.loads(validation_path.read_text(encoding="utf-8"))
    if not validation.get("passed") or validation.get("validation_hash") != manifest.get("validation_hash"):
        raise GitError("Validation evidence is missing, failed, or stale")
    repo = Path(manifest["repository_root"]).resolve()
    worktree = Path(manifest["candidate_worktree"]).resolve()
    status = get_status(worktree)
    if status.branch != manifest["candidate_branch"] or status.head != manifest["candidate_commit"] or status.dirty:
        raise GitError("Candidate Worktree changed after validation")
    if sha256_tree(worktree, exclude_runtime_data=True) != manifest["candidate_hash"]:
        raise GitError("Candidate source hash changed after validation")
    target_status = get_status(repo)
    if target_status.branch != manifest["target_ref"] or target_status.head != manifest["base_commit"] or target_status.dirty:
        raise GitError("Target branch changed or became dirty; prepare a new candidate from the new baseline")
    approval = {
        "schema_version": "2.1", "approval_id": "FAPR-" + uuid.uuid4().hex[:12],
        "candidate_id": candidate_id, "repository_root": str(repo),
        "target_ref": manifest["target_ref"], "candidate_branch": manifest["candidate_branch"],
        "base_commit": manifest["base_commit"], "candidate_commit": manifest["candidate_commit"],
        "candidate_hash": manifest["candidate_hash"],
        "validation_hash": manifest["validation_hash"],
        "approved_by": approved_by, "review_note": review_note.strip() or None,
        "approved_at": utc_now(), "status": "approved",
    }
    write_json(base / "approval.json", approval)
    manifest["status"] = "approved"
    manifest["approval_id"] = approval["approval_id"]
    manifest["approved_at"] = approval["approved_at"]
    write_json(base / "factory-candidate.json", manifest)
    return approval


def promote(*, candidate_id: str, approval_id: str, workspace: Path) -> dict:
    base, manifest = _load_candidate(workspace, candidate_id)
    approval_path = base / "approval.json"
    if not approval_path.is_file():
        raise GitError("Factory candidate has no approval record")
    approval = json.loads(approval_path.read_text(encoding="utf-8"))
    if approval.get("approval_id") != approval_id or approval.get("status") != "approved":
        raise GitError("Approval ID/status mismatch")
    repo = Path(manifest["repository_root"]).resolve()
    worktree = Path(manifest["candidate_worktree"]).resolve()
    if approval.get("candidate_commit") != manifest.get("candidate_commit") or approval.get("candidate_hash") != manifest.get("candidate_hash"):
        raise GitError("Approval no longer matches the candidate")
    candidate_status = get_status(worktree)
    if candidate_status.branch != manifest["candidate_branch"] or candidate_status.head != approval["candidate_commit"] or candidate_status.dirty:
        raise GitError("Candidate Worktree changed after approval")
    if sha256_tree(worktree, exclude_runtime_data=True) != approval["candidate_hash"]:
        raise GitError("Candidate source hash changed after approval")
    target_status = get_status(repo)
    if target_status.branch != approval["target_ref"] or target_status.head != approval["base_commit"] or target_status.dirty:
        raise GitError("Target branch changed or became dirty after approval")
    release_id = "FREL-" + uuid.uuid4().hex[:12]
    release_path = Path(workspace) / "factory" / "releases" / f"{release_id}.json"
    record = {
        "schema_version": "2.1", "release_id": release_id,
        "candidate_id": candidate_id, "approval_id": approval_id,
        "repository_root": str(repo), "target_ref": approval["target_ref"],
        "candidate_branch": approval["candidate_branch"],
        "base_commit": approval["base_commit"], "release_commit": approval["candidate_commit"],
        "candidate_hash": approval["candidate_hash"], "validation_hash": approval["validation_hash"],
        "approved_by": approval["approved_by"], "released_at": utc_now(),
        "status": "promoting",
    }
    write_json(release_path, record)
    try:
        merged = merge_ff(repo, approval["candidate_branch"])
        if merged != approval["candidate_commit"]:
            raise GitError("Promoted Factory HEAD differs from the approved candidate commit")
    except Exception as exc:
        record["status"] = "blocked"
        record["blocked_reason"] = str(exc)
        write_json(release_path, record)
        manifest["status"] = "blocked"
        write_json(base / "factory-candidate.json", manifest)
        raise
    record["status"] = "released"
    record["promoted_head"] = merged
    write_json(release_path, record)
    approval["status"] = "consumed"
    approval["consumed_at"] = utc_now()
    write_json(approval_path, approval)
    manifest["status"] = "released"
    manifest["release_id"] = release_id
    manifest["released_at"] = record["released_at"]
    write_json(base / "factory-candidate.json", manifest)
    append_jsonl(Path(workspace) / "registry" / "events.jsonl", {
        "event_id": "EVT-" + uuid.uuid4().hex[:12], "event": "factory_git_release",
        "release_id": release_id, "candidate_id": candidate_id,
        "release_commit": merged, "candidate_hash": approval["candidate_hash"],
        "approved_by": approval["approved_by"], "created_at": utc_now(),
    })
    return record


def rollback(*, release_id: str, workspace: Path, reason: str = "") -> dict:
    release_path, release = _load_release(workspace, release_id)
    if release.get("status") != "released":
        raise GitError("Factory release is not eligible for rollback")
    repo = Path(release["repository_root"]).resolve()
    require_clean(repo)
    status = get_status(repo)
    if status.branch != release["target_ref"]:
        raise GitError("Switch to the Factory target branch before rollback")
    run_git(repo, ["merge-base", "--is-ancestor", release["release_commit"], "HEAD"])
    revert_sha = revert_commit(repo, release["release_commit"],
                               f"Revert Factory release {release_id}: {reason or 'requested rollback'}")
    release.update({
        "status": "reverted", "revert_commit": revert_sha,
        "rollback_reason": reason.strip() or None, "rolled_back_at": utc_now(),
    })
    write_json(release_path, release)
    append_jsonl(Path(workspace) / "registry" / "events.jsonl", {
        "event_id": "EVT-" + uuid.uuid4().hex[:12], "event": "factory_git_rollback",
        "release_id": release_id, "revert_commit": revert_sha,
        "reason": reason.strip() or None, "created_at": utc_now(),
    })
    return release


def status(*, candidate_id: str, workspace: Path) -> dict:
    base, manifest = _load_candidate(workspace, candidate_id)
    worktree = Path(manifest["candidate_worktree"])
    result = dict(manifest)
    if worktree.is_dir():
        current = get_status(worktree)
        result["observed_candidate_branch"] = current.branch
        result["observed_candidate_head"] = current.head
        result["observed_candidate_dirty"] = current.dirty
    else:
        result["worktree_missing"] = True
    return result


def cleanup(*, candidate_id: str, workspace: Path) -> dict:
    base, manifest = _load_candidate(workspace, candidate_id)
    worktree = Path(manifest["candidate_worktree"]).resolve()
    repo = Path(manifest["repository_root"]).resolve()
    expected_root = (Path(tempfile.gettempdir()) / "skill-factory-git-worktrees").resolve()
    try:
        worktree.relative_to(expected_root)
    except ValueError as exc:
        raise GitError("Registered Worktree path is outside the approved temporary root") from exc
    if not worktree.is_dir():
        manifest["worktree_cleanup"] = "already_missing"
        write_json(base / "factory-candidate.json", manifest)
        return manifest
    if not same_repository(worktree, repo):
        raise GitError("Worktree does not belong to the registered Factory repository")
    require_clean(worktree)
    run_git(repo, ["worktree", "remove", str(worktree)])
    manifest["worktree_cleanup"] = "removed"
    manifest["worktree_cleaned_at"] = utc_now()
    write_json(base / "factory-candidate.json", manifest)
    return manifest
