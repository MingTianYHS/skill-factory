#!/usr/bin/env python3
"""Hash-bound human approval, publication, and guarded rollback for managed Skills."""
import argparse
import json
import os
import shutil
import uuid
from pathlib import Path
from common import sha256_tree, utc_now, write_json, append_jsonl, is_within, has_symlink_component, safe_component, sensitive_skill_files

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = ROOT / "workspace"

def reject_symlinks(root: Path):
    if root.is_symlink():
        raise SystemExit(f"Symlink path is not allowed: {root}")
    for p in root.rglob("*"):
        if p.is_symlink():
            raise SystemExit(f"Symlink inside package is not allowed: {p}")

def safe_swap(staged: Path, destination: Path, backup_sibling: Path | None):
    moved_old = False
    try:
        if destination.exists():
            os.replace(destination, backup_sibling)
            moved_old = True
        os.replace(staged, destination)
    except Exception:
        if moved_old and not destination.exists() and backup_sibling.exists():
            os.replace(backup_sibling, destination)
        raise

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    appr = sub.add_parser("approve", help="Record explicit approval for one exact candidate and destination")
    appr.add_argument("--skill-id", required=True); appr.add_argument("--candidate-id", required=True)
    appr.add_argument("--destination", required=True); appr.add_argument("--allowed-root", action="append", required=True)
    appr.add_argument("--approved-by", required=True); appr.add_argument("--expected-current-hash", default="")
    pub = sub.add_parser("publish", help="Publish only a previously approved exact candidate")
    pub.add_argument("--skill-id", required=True); pub.add_argument("--candidate-id", required=True)
    pub.add_argument("--approval-id", required=True)
    rb = sub.add_parser("rollback", help="Restore the pre-release snapshot if the released tree is unchanged")
    rb.add_argument("--release-id", required=True)
    a = ap.parse_args()
    try:
        if a.cmd in ("approve", "publish"):
            safe_component(a.skill_id, "skill-id"); safe_component(a.candidate_id, "candidate-id")
        else: safe_component(a.release_id, "release-id")
    except ValueError as exc: ap.error(str(exc))

    if a.cmd in ("approve", "publish"):
        candidate_dir = WORKSPACE / "managed" / a.skill_id / "candidates" / a.candidate_id
        content = candidate_dir / "content"
        manifest_path = candidate_dir / "candidate.json"
        if not content.is_dir() or not manifest_path.is_file():
            raise SystemExit(f"Candidate not found: {candidate_dir}")
        reject_symlinks(content)
        sensitive = sensitive_skill_files(content)
        if sensitive:
            raise SystemExit("Refusing to approve or publish credential-like candidate paths:\n" + "\n".join(sensitive))
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        actual_hash = sha256_tree(content)
        if actual_hash != manifest.get("candidate_hash"):
            raise SystemExit("Candidate content changed after manifest creation; refusing to continue")
        evaluation_path = candidate_dir / "evaluation.json"
        if not evaluation_path.is_file():
            raise SystemExit("Candidate must pass evaluate_candidate.py before approval or publication")
        evaluation = json.loads(evaluation_path.read_text(encoding="utf-8"))
        if evaluation.get("status") != "passed" or evaluation.get("candidate_hash") != actual_hash:
            raise SystemExit("Candidate evaluation is missing, failed, or stale")
        managed_manifest_path = WORKSPACE / "managed" / a.skill_id / "manifest.json"
        if not managed_manifest_path.is_file():
            raise SystemExit("Managed manifest is missing; import/reconcile the Skill before release")
        managed_manifest = json.loads(managed_manifest_path.read_text(encoding="utf-8"))
        current_version_id = managed_manifest.get("current_version_id") or managed_manifest.get("baseline_version_id") or "baseline"
        if manifest.get("base_version_id") != current_version_id:
            raise SystemExit("Candidate is based on a stale version; create a new candidate from the current version")
        if managed_manifest.get("content_hash") != manifest.get("base_hash"):
            raise SystemExit("Managed baseline hash differs from candidate base hash; reconcile before release")

    if a.cmd == "approve":
        raw_dest = Path(a.destination).expanduser()
        if has_symlink_component(raw_dest): raise SystemExit("Destination path contains a symlink component")
        dest = raw_dest.resolve()
        allowed = [Path(x).expanduser().resolve() for x in a.allowed_root]
        if not any(is_within(dest, root) for root in allowed):
            raise SystemExit("Destination is outside all explicitly allowed roots")
        if dest == dest.parent or dest.name in ("", ".", ".."):
            raise SystemExit("Unsafe destination")
        if dest.exists() and not dest.is_dir():
            raise SystemExit("Existing destination must be a directory")
        probe = dest
        while not probe.exists() and probe != probe.parent:
            probe = probe.parent
        try:
            from git_ops import discover_repo, GitError
            repo_info = discover_repo(probe)
        except GitError:
            repo_info = None
        if repo_info is not None:
            from git_release import approve_candidate
            source_record = managed_manifest.get("source") if isinstance(managed_manifest.get("source"), dict) else {}
            git_manifest = dict(manifest)
            git_manifest["source_scope"] = managed_manifest.get("source_scope") or source_record.get("scope") or ""
            git_approval = approve_candidate(
                repository=repo_info.root, destination=dest, allowed_roots=allowed,
                candidate_hash=actual_hash, candidate_id=a.candidate_id, skill_id=a.skill_id,
                approved_by=a.approved_by, evaluation=evaluation, manifest=git_manifest,
                expected_current_hash=a.expected_current_hash,
            )
            write_json(candidate_dir / "approval.json", git_approval)
            print(json.dumps(git_approval, ensure_ascii=False, indent=2))
            return
        current_hash = "absent"
        if dest.exists():
            if not dest.is_dir() or dest.is_symlink():
                raise SystemExit("Existing destination must be a real directory")
            reject_symlinks(dest)
            current_hash = sha256_tree(dest)
        expected = a.expected_current_hash or manifest.get("base_hash", "")
        if current_hash != expected:
            raise SystemExit(f"Destination baseline mismatch: expected {expected or '(unspecified)'}, observed {current_hash}")
        if current_hash != "absent" and current_hash != manifest.get("base_hash"):
            raise SystemExit("Existing destination must match the candidate's exact base hash")
        if current_hash == "absent" and a.expected_current_hash != "absent":
            raise SystemExit("Publishing to a new destination requires explicit --expected-current-hash absent")
        approval_id = "APR-" + uuid.uuid4().hex[:12]
        approval = {"schema_version": "2.0", "approval_id": approval_id,
                    "skill_id": a.skill_id, "candidate_id": a.candidate_id,
                    "candidate_hash": actual_hash, "destination": str(dest),
                    "expected_current_hash": current_hash, "approved_by": a.approved_by,
                    "static_review_accepted": evaluation.get("static_review_accepted", False),
                    "review_note": evaluation.get("review_note"),
                    "approved_at": utc_now(), "status": "approved"}
        write_json(candidate_dir / "approval.json", approval)
        print(json.dumps(approval, ensure_ascii=False, indent=2))
        return

    if a.cmd == "publish":
        approval_path = candidate_dir / "approval.json"
        if not approval_path.is_file(): raise SystemExit("No approval record; approval is required before publishing")
        approval = json.loads(approval_path.read_text(encoding="utf-8"))
        if approval.get("approval_id") != a.approval_id or approval.get("status") != "approved":
            raise SystemExit("Approval ID/status mismatch")
        if approval.get("candidate_hash") != actual_hash:
            raise SystemExit("Candidate hash no longer matches approved hash")
        if approval.get("repository_root"):
            from git_release import publish_candidate
            release = publish_candidate(
                repository=Path(approval["repository_root"]), candidate_content=content,
                approval_path=approval_path, approval=approval, skill_id=a.skill_id,
                candidate_id=a.candidate_id, candidate_hash=actual_hash, workspace_root=WORKSPACE,
            )
            print(json.dumps(release, ensure_ascii=False, indent=2))
            return
        raw_dest = Path(approval["destination"])
        if has_symlink_component(raw_dest): raise SystemExit("Approved destination now contains a symlink component")
        dest = raw_dest.resolve()
        if dest.exists():
            reject_symlinks(dest)
            current_hash = sha256_tree(dest)
        else:
            current_hash = "absent"
        if current_hash != approval.get("expected_current_hash"):
            raise SystemExit("Destination changed after approval; re-review and approve again")
        release_id = "REL-" + uuid.uuid4().hex[:12]
        dest.parent.mkdir(parents=True, exist_ok=True)
        staged = dest.parent / f".{dest.name}.skill-factory-{release_id}.staging"
        backup_sibling = dest.parent / f".{dest.name}.skill-factory-{release_id}.previous" if dest.exists() else None
        backup_store = WORKSPACE / "releases" / "backups" / release_id
        managed_root = WORKSPACE / "managed" / a.skill_id
        managed_manifest_path = managed_root / "manifest.json"
        managed_manifest = json.loads(managed_manifest_path.read_text(encoding="utf-8"))
        previous_version_id = managed_manifest.get("current_version_id") or managed_manifest.get("baseline_version_id") or "baseline"
        previous_managed_hash = managed_manifest.get("content_hash")
        previous_source_path = managed_manifest.get("source_path")
        new_version_id = "rel-" + release_id[4:].lower()
        version_dir = managed_root / "versions" / new_version_id
        if version_dir.exists(): raise SystemExit("Generated version ID already exists; refusing overwrite")
        version_content = version_dir / "content"
        try:
            shutil.copytree(content, version_content)
            version_record = {"schema_version": "2.0", "skill_id": a.skill_id,
                              "version_id": new_version_id, "parent_version_id": previous_version_id,
                              "content_hash": actual_hash, "source_release_id": release_id,
                              "created_at": utc_now(),
                              "files": sorted(p.relative_to(version_content).as_posix() for p in version_content.rglob("*") if p.is_file())}
            write_json(version_dir / "version.json", version_record)
            shutil.copytree(content, staged)
            reject_symlinks(staged)
            if sha256_tree(staged) != actual_hash:
                raise SystemExit("Staged copy hash mismatch")
            if dest.exists():
                shutil.copytree(dest, backup_store)
            safe_swap(staged, dest, backup_sibling)
            if sha256_tree(dest) != actual_hash:
                raise SystemExit("Post-publish verification failed")
            if backup_sibling and backup_sibling.exists():
                shutil.rmtree(backup_sibling)
        except Exception:
            if staged.exists(): shutil.rmtree(staged, ignore_errors=True)
            if backup_sibling and backup_sibling.exists():
                if dest.exists(): shutil.rmtree(dest, ignore_errors=True)
                os.replace(backup_sibling, dest)
            shutil.rmtree(version_dir, ignore_errors=True)
            raise
        managed_manifest["content_hash"] = actual_hash
        managed_manifest["current_version_id"] = new_version_id
        managed_manifest["current_version_hash"] = actual_hash
        managed_manifest["source_path"] = str(dest)
        managed_manifest["last_release_id"] = release_id
        managed_manifest["updated_at"] = utc_now()
        write_json(managed_manifest_path, managed_manifest)
        registry_path = WORKSPACE / "registry" / "skills.json"
        if registry_path.is_file():
            registry_data = json.loads(registry_path.read_text(encoding="utf-8"))
            registry_record = next((x for x in registry_data.get("skills", []) if x.get("skill_id") == a.skill_id), None)
            if registry_record:
                registry_record.update({"source_path": str(dest), "current_version_id": new_version_id,
                                        "current_version_hash": actual_hash, "status": "released", "updated_at": utc_now()})
                write_json(registry_path, registry_data)
        release = {"schema_version": "2.0", "release_id": release_id,
                   "skill_id": a.skill_id, "candidate_id": a.candidate_id,
                   "approval_id": a.approval_id, "destination": str(dest),
                   "released_hash": actual_hash, "previous_hash": current_hash,
                   "previous_version_id": previous_version_id, "new_version_id": new_version_id,
                   "previous_managed_hash": previous_managed_hash, "previous_source_path": previous_source_path,
                   "backup_path": str(backup_store) if backup_store.exists() else None,
                   "released_at": utc_now(), "status": "released"}
        write_json(WORKSPACE / "releases" / f"{release_id}.json", release)
        approval["status"] = "consumed"; approval["consumed_at"] = utc_now()
        write_json(approval_path, approval)
        append_jsonl(WORKSPACE / "registry" / "events.jsonl", {
            "event_id": "EVT-" + uuid.uuid4().hex[:12], "skill_id": a.skill_id,
            "event": "release", "release_id": release_id, "candidate_id": a.candidate_id,
            "version_id": new_version_id, "content_hash": actual_hash, "destination": str(dest), "actor": approval["approved_by"],
            "created_at": utc_now()})
        print(json.dumps(release, ensure_ascii=False, indent=2))
        return

    if a.cmd == "rollback":
        release_path = WORKSPACE / "releases" / f"{a.release_id}.json"
        if not release_path.is_file(): raise SystemExit("Release record not found")
        release = json.loads(release_path.read_text(encoding="utf-8"))
        if release.get("status") != "released": raise SystemExit("Release is not in a rollback-eligible state")
        if release.get("repository_root"):
            from git_release import rollback_release
            rolled_back = rollback_release(release_path=release_path, workspace_root=WORKSPACE)
            print(json.dumps(rolled_back, ensure_ascii=False, indent=2))
            return
        dest = Path(release["destination"])
        if has_symlink_component(dest): raise SystemExit("Release destination now contains a symlink component")
        if not dest.is_dir() or sha256_tree(dest) != release.get("released_hash"):
            raise SystemExit("Live destination has changed since release; refusing destructive rollback")
        backup = Path(release["backup_path"]) if release.get("backup_path") else None
        if release.get("previous_hash") == "absent" and backup is None:
            shutil.rmtree(dest)
            restored_hash = "absent"
        else:
            if backup is None or not backup.is_dir():
                raise SystemExit("Previous version backup is missing; automatic rollback is unavailable")
            reject_symlinks(backup)
            staged = dest.parent / f".{dest.name}.skill-factory-rollback-{a.release_id}.staging"
            backup_sibling = dest.parent / f".{dest.name}.skill-factory-rollback-{a.release_id}.released"
            shutil.copytree(backup, staged)
            safe_swap(staged, dest, backup_sibling)
            restored_hash = sha256_tree(dest)
            if restored_hash != release.get("previous_hash"):
                if dest.exists(): shutil.rmtree(dest, ignore_errors=True)
                if backup_sibling.exists(): os.replace(backup_sibling, dest)
                raise SystemExit("Rollback verification failed; original released content was restored")
            if backup_sibling.exists(): shutil.rmtree(backup_sibling)
        managed_manifest_path = WORKSPACE / "managed" / release["skill_id"] / "manifest.json"
        if managed_manifest_path.is_file():
            managed_manifest = json.loads(managed_manifest_path.read_text(encoding="utf-8"))
            managed_manifest["content_hash"] = restored_hash if restored_hash != "absent" else release.get("previous_managed_hash")
            managed_manifest["current_version_id"] = release.get("previous_version_id")
            managed_manifest["current_version_hash"] = managed_manifest["content_hash"]
            managed_manifest["source_path"] = str(dest) if restored_hash != "absent" else release.get("previous_source_path")
            managed_manifest["last_rollback_id"] = a.release_id
            managed_manifest["updated_at"] = utc_now()
            write_json(managed_manifest_path, managed_manifest)
        registry_path = WORKSPACE / "registry" / "skills.json"
        if registry_path.is_file():
            registry_data = json.loads(registry_path.read_text(encoding="utf-8"))
            registry_record = next((x for x in registry_data.get("skills", []) if x.get("skill_id") == release["skill_id"]), None)
            if registry_record:
                registry_record.update({"source_path": str(dest) if restored_hash != "absent" else release.get("previous_source_path"),
                                        "current_version_id": release.get("previous_version_id"),
                                        "current_version_hash": release.get("previous_managed_hash") if restored_hash == "absent" else restored_hash,
                                        "status": "managed", "updated_at": utc_now()})
                write_json(registry_path, registry_data)
        release["status"] = "rolled_back"; release["rolled_back_at"] = utc_now(); release["restored_hash"] = restored_hash
        write_json(release_path, release)
        append_jsonl(WORKSPACE / "registry" / "events.jsonl", {
            "event_id": "EVT-" + uuid.uuid4().hex[:12], "skill_id": release["skill_id"],
            "event": "rollback", "release_id": a.release_id, "restored_hash": restored_hash,
            "actor": "user", "created_at": utc_now()})
        print(f"Rolled back {a.release_id}; restored hash: {restored_hash}")

if __name__ == "__main__": main()
