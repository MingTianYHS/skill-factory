#!/usr/bin/env python3
"""Protected self-improvement workflow for Skill Factory: prepare, validate, approve, upgrade, rollback."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path
from common import sha256_file, sha256_tree, utc_now, write_json, append_jsonl, has_symlink_component, safe_component, iter_skill_files

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = ROOT / "workspace"
EXCLUDE_DIRS = {".git", "__pycache__", "workspace", "runtime", "logs", "cache", "tmp", "temp", "secrets", "credentials", ".ssh", ".pytest_cache", ".venv", "venv"}
EXCLUDE_FILES = {"*.pyc", "*.pyo"}

def project_hash(root: Path) -> str:
    """Use the shared complete-file hash policy for Factory source trees."""
    return sha256_tree(root, exclude_runtime_data=True)

def reject_symlinks(root: Path):
    if root.is_symlink(): raise SystemExit(f"Symlink not allowed in Factory package: {root}")
    try:
        for _ in iter_skill_files(root, exclude_runtime_data=True):
            pass
    except ValueError as exc:
        raise SystemExit(f"Unsafe Factory source tree: {exc}") from exc

def copy_project(source: Path, dest: Path):
    reject_symlinks(source)
    def ignore(directory, names):
        sensitive_names = {".env", ".DS_Store", "Thumbs.db", "id_rsa", "id_ed25519", "known_hosts", "authorized_keys", "credentials.json", "secrets.json"}
        ignored = set()
        for name in names:
            if name in EXCLUDE_DIRS or name.endswith((".pyc", ".pyo")):
                ignored.add(name)
            elif name in sensitive_names or name.endswith((".pem", ".key", ".p12", ".pfx", ".token")):
                ignored.add(name)
            elif name.startswith(".env.") and name != ".env.example":
                ignored.add(name)
        return ignored
    shutil.copytree(source, dest, ignore=ignore, symlinks=False)

def run_validation(candidate: Path):
    checks = []
    commands = [
        ([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], "unit_tests"),
        ([sys.executable, "-m", "compileall", "-q", "scripts", "tests"], "python_compile"),
        ([sys.executable, "scripts/validate_skill.py", "--skill", str(candidate)], "factory_skill_metadata"),
        ([sys.executable, "scripts/validate_structure.py", "--skill", str(candidate)], "factory_skill_structure"),
        ([sys.executable, "scripts/validate_references.py", "--skill", str(candidate)], "factory_skill_references")
    ]
    for command, name in commands:
        try:
            result = subprocess.run(command, cwd=candidate, text=True, capture_output=True, timeout=300)
        except subprocess.TimeoutExpired as exc:
            checks.append({"name": name, "passed": False, "review_required": False,
                           "returncode": None, "timed_out": True,
                           "stdout": (exc.stdout or "")[-12000:] if isinstance(exc.stdout, str) else "",
                           "stderr": (exc.stderr or "")[-12000:] if isinstance(exc.stderr, str) else "",
                           "timeout_seconds": 300})
            continue
        passed = result.returncode == 0
        review_required = False
        parsed = None
        if name == "factory_skill_metadata":
            try:
                parsed = json.loads(result.stdout)
                review_required = parsed.get("status") == "needs_review"
                passed = passed and parsed.get("status") in ("passed", "needs_review")
            except Exception:
                passed = False
        checks.append({"name": name, "passed": passed, "review_required": review_required,
                       "parsed": parsed, "returncode": result.returncode,
                       "stdout": result.stdout[-12000:], "stderr": result.stderr[-12000:]})
    return {"passed": all(x["passed"] for x in checks),
            "review_required": any(x.get("review_required") for x in checks), "checks": checks}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    prep = sub.add_parser("prepare"); prep.add_argument("--proposal-id", required=True); prep.add_argument("--source", default=str(ROOT)); prep.add_argument("--baseline-target", default="", help="Legacy directory-swap baseline (deprecated)"); prep.add_argument("--repo", default="", help="Git-Native Factory repository root"); prep.add_argument("--base-ref", default="main", help="Target branch for Git-Native promotion")
    ref = sub.add_parser("refresh"); ref.add_argument("--candidate-id", required=True); ref.add_argument("--reason", required=True)
    val = sub.add_parser("validate"); val.add_argument("--candidate-id", required=True)
    appr = sub.add_parser("approve"); appr.add_argument("--candidate-id", required=True); appr.add_argument("--target", default=""); appr.add_argument("--approved-by", required=True); appr.add_argument("--review-note", default="")
    up = sub.add_parser("upgrade", aliases=["promote"]); up.add_argument("--candidate-id", required=True); up.add_argument("--approval-id", required=True)
    rb = sub.add_parser("rollback"); rb.add_argument("--factory-release-id", required=True); rb.add_argument("--reason", default="")
    st = sub.add_parser("status"); st.add_argument("--candidate-id", required=True)
    cl = sub.add_parser("cleanup"); cl.add_argument("--candidate-id", required=True)
    a = ap.parse_args()
    try:
        if a.cmd == "prepare": safe_component(a.proposal_id, "proposal-id")
        elif a.cmd == "rollback": safe_component(a.factory_release_id, "factory-release-id")
        else: safe_component(a.candidate_id, "candidate-id")
    except ValueError as exc: ap.error(str(exc))

    if a.cmd == "prepare":
        if a.repo:
            from factory_git_cycle import prepare as git_prepare
            result = git_prepare(repo=Path(a.repo), proposal_id=a.proposal_id,
                                 workspace=WORKSPACE, base_ref=a.base_ref)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return
        source = Path(a.source).expanduser().resolve()
        if has_symlink_component(source): raise SystemExit("Factory source path contains a symlink component")
        if not (source / "SKILL.md").is_file() or "name: skill-factory" not in (source / "SKILL.md").read_text(encoding="utf-8"):
            raise SystemExit("Source must be a Skill Factory directory containing its SKILL.md")
        reject_symlinks(source)
        baseline_target = Path(a.baseline_target).expanduser().resolve() if a.baseline_target else source
        if has_symlink_component(baseline_target): raise SystemExit("Factory baseline target path contains a symlink component")
        if not baseline_target.is_dir() or not (baseline_target / "SKILL.md").is_file():
            raise SystemExit("Baseline target must be an existing Factory installation")
        if "name: skill-factory" not in (baseline_target / "SKILL.md").read_text(encoding="utf-8"):
            raise SystemExit("Baseline target is not a Skill Factory installation")
        if (baseline_target / ".git").exists(): raise SystemExit("Baseline target cannot be a Git working tree")
        reject_symlinks(baseline_target)
        cid = a.proposal_id
        base = WORKSPACE / "factory" / "candidates" / cid
        if base.exists(): raise SystemExit(f"Factory candidate already exists: {base}")
        base.mkdir(parents=True)
        try:
            content = base / "content"
            copy_project(source, content)
            manifest = {"schema_version": "2.0", "candidate_id": cid,
                        "source_path": str(source), "baseline_target_path": str(baseline_target),
                        "base_hash": project_hash(baseline_target),
                        "candidate_hash": project_hash(content), "status": "candidate",
                        "created_at": utc_now(), "protection": "Factory candidate is isolated; active source is never edited by prepare."}
            write_json(base / "factory-candidate.json", manifest)
            print(json.dumps(manifest, ensure_ascii=False, indent=2))
        except Exception:
            shutil.rmtree(base, ignore_errors=True); raise
        return

    if a.cmd == "rollback":
        rel_path = WORKSPACE / "factory" / "releases" / f"{a.factory_release_id}.json"
        if not rel_path.is_file(): raise SystemExit("Factory release record not found")
        rel = json.loads(rel_path.read_text(encoding="utf-8"))
        if rel.get("repository_root"):
            from factory_git_cycle import rollback as git_rollback
            result = git_rollback(release_id=a.factory_release_id, workspace=WORKSPACE, reason=a.reason)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return
        if rel.get("status") != "released": raise SystemExit("Factory release is not rollback eligible")
        target, backup = Path(rel["target"]), Path(rel["backup_path"])
        if has_symlink_component(target): raise SystemExit("Active Factory path now contains a symlink component")
        if not target.is_dir() or project_hash(target) != rel.get("released_hash"):
            raise SystemExit("Active Factory changed since upgrade; refusing destructive rollback")
        if not backup.is_dir(): raise SystemExit("Factory backup missing")
        reject_symlinks(backup)
        if project_hash(backup) != rel.get("previous_hash"):
            raise SystemExit("Factory backup missing or hash mismatch")
        staged = target.parent / f".{target.name}.{a.factory_release_id}.rollback-staging"
        previous = target.parent / f".{target.name}.{a.factory_release_id}.rollback-current"
        copy_project(backup, staged)
        # Roll back code only. Preserve the currently active Workspace, including
        # feedback and release events created after the original upgrade.
        if (target / "workspace").is_dir():
            shutil.copytree(target / "workspace", staged / "workspace", dirs_exist_ok=True)
        os.replace(target, previous)
        try:
            os.replace(staged, target)
            if project_hash(target) != rel["previous_hash"]:
                raise SystemExit("Factory rollback verification failed")
        except Exception:
            if target.exists(): shutil.rmtree(target, ignore_errors=True)
            if previous.exists(): os.replace(previous, target)
            if staged.exists(): shutil.rmtree(staged, ignore_errors=True)
            raise
        shutil.rmtree(previous, ignore_errors=True)
        rel["status"] = "rolled_back"; rel["rolled_back_at"] = utc_now(); write_json(rel_path, rel)
        print(f"Factory rollback complete: {a.factory_release_id}")
        return

    if a.cmd in ("status", "cleanup"):
        candidate_manifest = WORKSPACE / "factory" / "candidates" / a.candidate_id / "factory-candidate.json"
        if not candidate_manifest.is_file():
            raise SystemExit(f"Factory candidate not found: {a.candidate_id}")
        candidate_record = json.loads(candidate_manifest.read_text(encoding="utf-8"))
        if candidate_record.get("lifecycle") != "git_worktree":
            raise SystemExit("status/cleanup are available only for Git Worktree candidates")
        from factory_git_cycle import status as git_status, cleanup as git_cleanup
        result = git_status(candidate_id=a.candidate_id, workspace=WORKSPACE) if a.cmd == "status" else git_cleanup(candidate_id=a.candidate_id, workspace=WORKSPACE)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    candidate_dir = WORKSPACE / "factory" / "candidates" / a.candidate_id
    manifest_path = candidate_dir / "factory-candidate.json"
    if not manifest_path.is_file(): raise SystemExit(f"Factory candidate not found: {candidate_dir}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("lifecycle") == "git_worktree":
        from factory_git_cycle import validate as git_validate, approve as git_approve, promote as git_promote
        if a.cmd == "refresh":
            raise SystemExit("Git Worktree candidates are edited in their candidate Worktree; refresh is not supported")
        if a.cmd == "validate":
            result = git_validate(candidate_id=a.candidate_id, workspace=WORKSPACE)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            if not result.get("passed"): raise SystemExit(2)
            return
        if a.cmd == "approve":
            result = git_approve(candidate_id=a.candidate_id, approved_by=a.approved_by,
                                 review_note=a.review_note, workspace=WORKSPACE)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return
        if a.cmd in ("upgrade", "promote"):
            result = git_promote(candidate_id=a.candidate_id, approval_id=a.approval_id, workspace=WORKSPACE)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return
    content = candidate_dir / "content"
    candidate_hash = project_hash(content)
    if a.cmd == "refresh":
        if (candidate_dir / "approval.json").exists(): raise SystemExit("Approved Factory candidates are immutable; create a new candidate")
        old_hash = manifest.get("candidate_hash")
        manifest["candidate_hash"] = candidate_hash
        manifest.setdefault("history", []).append({"event": "refresh", "previous_hash": old_hash,
                                                   "new_hash": candidate_hash, "reason": a.reason, "at": utc_now()})
        manifest["updated_at"] = utc_now()
        write_json(manifest_path, manifest)
        for stale in (candidate_dir / "validation.json", candidate_dir / "approval.json"):
            if stale.exists(): stale.unlink()
        print(json.dumps(manifest, ensure_ascii=False, indent=2))
        return
    if candidate_hash != manifest.get("candidate_hash"):
        raise SystemExit("Factory candidate changed without refreshing its manifest; refusing operation")

    if a.cmd == "validate":
        result = run_validation(content)
        result.update({"schema_version": "2.0", "candidate_id": a.candidate_id,
                       "candidate_hash": candidate_hash, "validated_at": utc_now(),
                       "limitation": "Automated repository tests do not prove live DSH Agent runtime behavior."})
        write_json(candidate_dir / "validation.json", result)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if not result["passed"]: raise SystemExit(2)
        return

    if a.cmd == "approve":
        validation_path = candidate_dir / "validation.json"
        if not validation_path.is_file(): raise SystemExit("Validate the candidate before approval")
        validation = json.loads(validation_path.read_text(encoding="utf-8"))
        if not validation.get("passed") or validation.get("candidate_hash") != candidate_hash:
            raise SystemExit("Candidate validation is missing, failed, or stale")
        if validation.get("review_required") and not a.review_note.strip():
            raise SystemExit("Static review signals were found; inspect them and provide --review-note before approval")
        raw_target = Path(a.target).expanduser()
        if has_symlink_component(raw_target): raise SystemExit("Upgrade target path contains a symlink component")
        target = raw_target.resolve()
        if target == target.parent or not target.is_dir(): raise SystemExit("Upgrade target must be an existing directory")
        try:
            target.relative_to(ROOT)
            raise SystemExit("Upgrade target cannot be inside the running Factory package; run the updater from a separate staging copy")
        except ValueError:
            pass
        if ROOT == target:
            raise SystemExit("Upgrade target must be separate from the running Factory package")
        skill_file = target / "SKILL.md"
        if not skill_file.is_file() or "name: skill-factory" not in skill_file.read_text(encoding="utf-8"):
            raise SystemExit("Upgrade target is not a Skill Factory installation")
        if (target / ".git").exists():
            raise SystemExit("Refusing in-place upgrade of a Git working tree; use a dedicated installed copy as the upgrade target")
        reject_symlinks(target)
        current_hash = project_hash(target)
        if current_hash != manifest.get("base_hash"):
            raise SystemExit("Upgrade target differs from the candidate baseline; prepare a candidate from the intended target")
        approval_id = "FAPR-" + uuid.uuid4().hex[:10]
        approval = {"schema_version": "2.0", "approval_id": approval_id,
                    "candidate_id": a.candidate_id, "candidate_hash": candidate_hash,
                    "target": str(target), "expected_current_hash": current_hash,
                    "approved_by": a.approved_by, "review_note": a.review_note.strip() or None,
                    "approved_at": utc_now(), "status": "approved"}
        write_json(candidate_dir / "approval.json", approval)
        print(json.dumps(approval, ensure_ascii=False, indent=2))
        return

    if a.cmd in ("upgrade", "promote"):
        approval_path = candidate_dir / "approval.json"
        if not approval_path.is_file(): raise SystemExit("Factory upgrade requires explicit approval")
        approval = json.loads(approval_path.read_text(encoding="utf-8"))
        if approval.get("approval_id") != a.approval_id or approval.get("status") != "approved": raise SystemExit("Approval ID/status mismatch")
        if approval.get("candidate_hash") != candidate_hash: raise SystemExit("Candidate hash differs from approved hash")
        target = Path(approval["target"])
        if not target.is_dir(): raise SystemExit("Active Factory target is missing")
        reject_symlinks(target)
        if project_hash(target) != approval.get("expected_current_hash"):
            raise SystemExit("Active Factory changed after approval; refusing upgrade")
        release_id = "FREL-" + uuid.uuid4().hex[:10]
        backup = WORKSPACE / "factory" / "backups" / release_id
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(target, backup, ignore=lambda d, ns: {n for n in ns if n in {".git", "__pycache__", ".pytest_cache"} or n.endswith((".pyc", ".pyo"))})
        staged = target.parent / f".{target.name}.{release_id}.staging"
        previous = target.parent / f".{target.name}.{release_id}.previous"
        try:
            copy_project(content, staged)
            # Preserve Factory-managed data across code upgrades; workspace is intentionally not part of code candidates.
            if (target / "workspace").is_dir():
                shutil.copytree(target / "workspace", staged / "workspace", dirs_exist_ok=True)
            if project_hash(staged) != candidate_hash: raise SystemExit("Staged Factory hash mismatch")
            os.replace(target, previous)
            try:
                os.replace(staged, target)
            except Exception:
                os.replace(previous, target)
                raise
            if project_hash(target) != candidate_hash: raise SystemExit("Post-upgrade verification failed")
            shutil.rmtree(previous, ignore_errors=True)
        except Exception:
            if staged.exists(): shutil.rmtree(staged, ignore_errors=True)
            if previous.exists():
                if target.exists(): shutil.rmtree(target, ignore_errors=True)
                if not target.exists(): os.replace(previous, target)
            raise
        release = {"schema_version": "2.0", "factory_release_id": release_id,
                   "candidate_id": a.candidate_id, "approval_id": a.approval_id,
                   "target": str(target), "backup_path": str(backup),
                   "previous_hash": approval["expected_current_hash"],
                   "released_hash": candidate_hash, "released_at": utc_now(), "status": "released"}
        write_json(WORKSPACE / "factory" / "releases" / f"{release_id}.json", release)
        approval["status"] = "consumed"; approval["consumed_at"] = utc_now(); write_json(approval_path, approval)
        append_jsonl(WORKSPACE / "registry" / "events.jsonl", {"event_id": "EVT-" + uuid.uuid4().hex[:10],
                    "event": "factory_upgrade", "factory_release_id": release_id,
                    "candidate_id": a.candidate_id, "content_hash": candidate_hash,
                    "actor": approval["approved_by"], "created_at": utc_now()})
        print(json.dumps(release, ensure_ascii=False, indent=2))
        return


if __name__ == "__main__": main()
