#!/usr/bin/env python3
"""Create and inspect immutable snapshots of a managed Skill source."""
import argparse
import json
import shutil
import uuid
from pathlib import Path
from common import safe_id, sha256_tree, sha256_file, utc_now, write_json, append_jsonl, is_within, has_symlink_component, safe_component, iter_skill_files, sensitive_skill_files
ROOT = Path(__file__).resolve().parent.parent

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    snap = sub.add_parser("snapshot"); snap.add_argument("--skill-id", required=True); snap.add_argument("--version-id", required=True)
    snap.add_argument("--source", default=""); snap.add_argument("--allowed-root", action="append", required=True)
    ls = sub.add_parser("list"); ls.add_argument("--skill-id", required=True)
    a = ap.parse_args()
    try:
        safe_component(a.skill_id, "skill-id")
        if a.cmd == "snapshot": safe_component(a.version_id, "version-id")
    except ValueError as exc: ap.error(str(exc))
    managed = ROOT / "workspace/managed" / a.skill_id
    manifest_path = managed / "manifest.json"
    if not manifest_path.is_file(): raise SystemExit("Managed Skill not found; import it first")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    versions = managed / "versions"
    if a.cmd == "list":
        items = []
        for f in sorted(versions.glob("*/version.json")):
            items.append(json.loads(f.read_text(encoding="utf-8")))
        print(json.dumps(items, ensure_ascii=False, indent=2)); return
    version_id = safe_id(a.version_id)
    target = versions / version_id
    if target.exists(): raise SystemExit("Version IDs are immutable and cannot be overwritten")
    raw_source = Path(a.source).expanduser() if a.source else Path(manifest["source_path"])
    if has_symlink_component(raw_source): raise SystemExit("Source path contains a symlink component")
    source = raw_source.resolve()
    allowed = [Path(x).expanduser().resolve() for x in a.allowed_root]
    if not any(is_within(source, r) for r in allowed): raise SystemExit("Source is outside all allowed roots")
    if source.is_symlink() or not source.exists(): raise SystemExit("Source missing or symlinked")
    if source.is_file():
        if source.name != "SKILL.md": raise SystemExit("Single-file source must be SKILL.md")
        files = [source]
    elif (source / "SKILL.md").is_file():
        sensitive = sensitive_skill_files(source)
        if sensitive:
            raise SystemExit("Refusing to snapshot credential-like Skill paths:\n" + "\n".join(sensitive))
        files = list(iter_skill_files(source, exclude_runtime_data=(a.skill_id == "skill-factory")))
    else: raise SystemExit("Source must be a Skill directory or SKILL.md")
    total_size = 0
    for p in files:
        if p.is_symlink(): raise SystemExit(f"Symlink not allowed: {p}")
        if p.is_file():
            total_size += p.stat().st_size
    if total_size > 50 * 1024 * 1024: raise SystemExit("Skill package exceeds 50 MiB total limit")
    target.mkdir(parents=True)
    content = target / "content"
    content.mkdir()
    try:
        if source.is_file(): shutil.copy2(source, content / "SKILL.md")
        else:
            for p in files:
                if p.is_file():
                    dest = content / p.relative_to(source); dest.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, dest)
        digest = sha256_tree(content, exclude_runtime_data=(a.skill_id == "skill-factory"))
        version = {"schema_version": "2.0", "skill_id": a.skill_id, "version_id": version_id,
                   "source_path": str(source), "content_hash": digest, "created_at": utc_now(),
                   "files": sorted(p.relative_to(content).as_posix() for p in content.rglob("*") if p.is_file())}
        write_json(target / "version.json", version)
        manifest["content_hash"] = digest
        manifest["source_path"] = str(source)
        manifest["current_version_id"] = version_id
        manifest["current_version_hash"] = digest
        manifest["last_snapshot_at"] = utc_now()
        write_json(manifest_path, manifest)
        registry_path = ROOT / "workspace/registry/skills.json"
        if registry_path.is_file():
            registry = json.loads(registry_path.read_text(encoding="utf-8"))
            record = next((x for x in registry.get("skills", []) if x.get("skill_id") == a.skill_id), None)
            if record:
                old = record.get("status")
                record.update({"current_version_id": version_id, "current_version_hash": digest,
                               "status": "managed", "updated_at": utc_now()})
                write_json(registry_path, registry)
                append_jsonl(ROOT / "workspace/registry/events.jsonl", {
                    "event_id": "EVT-" + uuid.uuid4().hex[:10], "skill_id": a.skill_id,
                    "from": old, "to": "managed", "version_id": version_id, "content_hash": digest,
                    "reason": "User reconciled source into a new immutable version snapshot",
                    "actor": "user", "created_at": utc_now()})
        print(json.dumps(version, ensure_ascii=False, indent=2))
    except Exception:
        shutil.rmtree(target, ignore_errors=True); raise

if __name__ == "__main__": main()
