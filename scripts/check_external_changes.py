#!/usr/bin/env python3
"""Compare a managed Skill's live source with its recorded baseline hash."""
import argparse
import json
import uuid
from pathlib import Path
from common import sha256_tree, sha256_file, utc_now, append_jsonl, write_json, safe_component
ROOT = Path(__file__).resolve().parent.parent

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--skill-id", required=True)
    a = ap.parse_args()
    try: safe_component(a.skill_id, "skill-id")
    except ValueError as exc: ap.error(str(exc))
    managed = ROOT / "workspace/managed" / a.skill_id
    manifest_path = managed / "manifest.json"
    if not manifest_path.is_file(): raise SystemExit("Managed manifest not found; import the Skill first")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    source = Path(manifest["source_path"])
    if not source.exists() or source.is_symlink(): raise SystemExit("Recorded source is missing or is a symlink")
    if source.is_dir() and any(p.is_symlink() for p in source.rglob("*")):
        raise SystemExit("Recorded source contains symlinks; review and reconcile manually")
    actual = sha256_tree(source, exclude_runtime_data=(a.skill_id == "skill-factory")) if source.is_dir() else sha256_file(source)
    expected = manifest["content_hash"]
    status = "unchanged" if actual == expected else "external_change"
    result = {"schema_version": "2.0", "skill_id": a.skill_id, "source_path": str(source),
              "expected_hash": expected, "observed_hash": actual, "status": status, "checked_at": utc_now()}
    if status == "external_change":
        registry_path = ROOT / "workspace/registry/skills.json"
        if registry_path.is_file():
            registry = json.loads(registry_path.read_text(encoding="utf-8"))
            record = next((x for x in registry.get("skills", []) if x.get("skill_id") == a.skill_id), None)
            if record:
                old = record.get("status")
                record["status"] = "external_change"
                record["observed_hash"] = actual
                record["external_change_detected_at"] = utc_now()
                write_json(registry_path, registry)
                append_jsonl(ROOT / "workspace/registry/events.jsonl", {
                    "event_id": "EVT-" + uuid.uuid4().hex[:10], "skill_id": a.skill_id,
                    "from": old, "to": "external_change", "reason": "Live source hash differs from managed baseline",
                    "expected_hash": expected, "observed_hash": actual, "actor": "system", "created_at": utc_now()})
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if status == "external_change": raise SystemExit(3)

if __name__ == "__main__": main()
