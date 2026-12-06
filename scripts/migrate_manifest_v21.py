#!/usr/bin/env python3
"""Explicit, hash-verified migration of one managed manifest to schema 2.1."""
import argparse
import hashlib
import json
from pathlib import Path

from common import sha256_tree, sha256_file, utc_now, write_json, is_within
from git_ops import GitError, discover_repo, get_status


def stable_asset_id(scope: str, source_path: Path) -> str:
    seed = f"{scope}{chr(0)}{str(source_path.resolve()).casefold()}".encode("utf-8")
    return "asset-" + hashlib.sha256(seed).hexdigest()[:20]


def repository_metadata(source: Path, scope: str, skill_id: str) -> dict:
    try:
        info = discover_repo(source)
        status = get_status(info.root)
        relative = source.resolve().relative_to(info.root).as_posix()
        if source.resolve() == info.root:
            kind = "factory_repo" if skill_id == "skill-factory" else "user_skill_repo" if scope == "user" else "nested_skill_repo_violation"
        elif scope == "project" and relative.startswith(".agents/skills/"):
            kind = "project_parent_repo"
        else:
            kind = "parent_managed_repo"
        remote = None
        try:
            from git_ops import run_git
            remote = run_git(info.root, ["remote", "get-url", "origin"]).stdout.strip() or None
        except GitError:
            pass
        return {"repository_root": str(info.root), "repository_type": kind,
                "relative_path": relative, "commit": status.head,
                "branch": status.branch, "remote_url": remote,
                "working_tree_clean": not status.dirty}
    except GitError:
        return {"repository_root": None, "repository_type": "unmanaged_skill",
                "relative_path": None, "commit": None, "branch": None,
                "remote_url": None, "working_tree_clean": None}


def build_migration(manifest_path: Path) -> tuple[dict, dict]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    skill_id = manifest.get("skill_id") or manifest_path.parent.name
    scope = manifest.get("source_scope") or manifest.get("scope") or "unknown"
    source_raw = manifest.get("source_path") or (manifest.get("source") or {}).get("path")
    if not source_raw:
        return manifest, {"status": "blocked", "reason": "Manifest has no source_path"}
    source = Path(source_raw).expanduser()
    if not source.exists() or source.is_symlink():
        return manifest, {"status": "blocked", "reason": "Recorded source is missing or symlinked"}
    source = source.resolve()
    current_version = manifest.get("current_version_id") or manifest.get("version_id") or "baseline"
    version_root = manifest_path.parent / "versions" / current_version
    snapshot = version_root / "content" if (version_root / "content").is_dir() else version_root
    if not snapshot.is_dir():
        return manifest, {"status": "blocked", "reason": f"Managed snapshot is missing: {snapshot}"}
    expected = manifest.get("current_version_hash") or manifest.get("content_hash")
    snapshot_hash = sha256_tree(snapshot, exclude_runtime_data=(skill_id == "skill-factory"))
    if not expected or snapshot_hash != expected:
        return manifest, {
            "status": "blocked", "reason": "Managed snapshot hash does not match the manifest; reconcile before migration",
            "expected_snapshot_hash": expected, "observed_snapshot_hash": snapshot_hash,
        }
    if source.is_dir():
        source_hash = sha256_tree(source, exclude_runtime_data=(skill_id == "skill-factory"))
        source_hash_algorithm = "sha256-tree-v2"
    else:
        source_hash = sha256_file(source)
        source_hash_algorithm = "sha256-file-v1"
    repo = repository_metadata(source if source.is_dir() else source.parent, scope, skill_id)
    updated = dict(manifest)
    asset_id = manifest.get("asset_id") or stable_asset_id(scope, source)
    imported_at = manifest.get("imported_at") or utc_now()
    updated.update({
        "schema_version": "2.1", "asset_id": asset_id,
        "source": {
            "path": str(source), "scope": scope,
            "repository_root": repo["repository_root"],
            "repository_type": repo["repository_type"],
            "relative_path": repo["relative_path"], "commit": repo["commit"],
            "branch": repo["branch"], "remote_url": repo["remote_url"],
            "working_tree_clean": repo["working_tree_clean"],
            "imported_at": imported_at,
        },
        "source_hash": source_hash,
        "source_hash_algorithm": source_hash_algorithm,
        "hash_algorithm": "sha256-tree-v2",
        "migrated_at": utc_now(),
    })
    report = {
        "status": "ready", "skill_id": skill_id, "asset_id": asset_id,
        "snapshot_path": str(snapshot), "expected_snapshot_hash": expected,
        "observed_snapshot_hash": snapshot_hash, "source_hash": source_hash,
        "repository": repo, "changed": updated != manifest,
    }
    return updated, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill-id", required=True)
    parser.add_argument("--workspace", default=str(Path(__file__).resolve().parent.parent / "workspace"))
    parser.add_argument("--apply", action="store_true", help="Write only after snapshot hash verification succeeds")
    args = parser.parse_args()
    managed = Path(args.workspace).expanduser() / "managed" / args.skill_id
    manifest_path = managed / "manifest.json"
    if not manifest_path.is_file():
        raise SystemExit(f"Managed manifest not found: {manifest_path}")
    updated, report = build_migration(manifest_path)
    if args.apply and report["status"] == "ready" and report.get("changed"):
        write_json(manifest_path, updated)
        report["status"] = "migrated"
        report["written"] = True
    else:
        report["written"] = False
        if args.apply and report["status"] != "ready":
            raise SystemExit(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
