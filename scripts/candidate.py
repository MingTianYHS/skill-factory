#!/usr/bin/env python3
"""Create or refresh an isolated Skill candidate based on an immutable managed version."""
import argparse
import json
import shutil
from pathlib import Path
from common import sha256_tree, utc_now, write_json, safe_component
ROOT = Path(__file__).resolve().parent.parent

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("create"); c.add_argument("--skill-id", required=True); c.add_argument("--proposal-id", required=True); c.add_argument("--base-version", default="baseline")
    r = sub.add_parser("refresh"); r.add_argument("--skill-id", required=True); r.add_argument("--proposal-id", required=True); r.add_argument("--reason", required=True)
    a = ap.parse_args()
    try:
        safe_component(a.skill_id, "skill-id")
        if a.cmd == "create": safe_component(a.proposal_id, "proposal-id")
        else: safe_component(a.proposal_id, "proposal-id")
        if a.cmd == "create": safe_component(a.base_version, "base-version")
    except ValueError as exc: ap.error(str(exc))
    root = ROOT / "workspace" / "managed" / a.skill_id
    if a.cmd == "create":
        requested = a.base_version
        if requested == "current":
            manifest_path = root / "manifest.json"
            if not manifest_path.is_file(): raise SystemExit("Managed manifest not found")
            requested = json.loads(manifest_path.read_text(encoding="utf-8")).get("current_version_id") or "baseline"
        version_root = root / "versions" / requested
        source = version_root / "content" if (version_root / "content").is_dir() else version_root
        if not source.is_dir(): raise SystemExit(f"Base version not found: {source}")
        target = root / "candidates" / a.proposal_id
        if target.exists(): raise SystemExit(f"Candidate already exists: {target}")
        target.mkdir(parents=True)
        try:
            shutil.copytree(source, target / "content")
            manifest = {"schema_version": "2.0", "skill_id": a.skill_id,
                        "candidate_id": a.proposal_id, "base_version_id": requested,
                        "base_hash": sha256_tree(source), "candidate_hash": sha256_tree(target / "content"),
                        "status": "candidate", "created_at": utc_now(), "history": []}
            write_json(target / "candidate.json", manifest)
            print(json.dumps(manifest, ensure_ascii=False, indent=2))
        except Exception:
            shutil.rmtree(target, ignore_errors=True); raise
        return
    target = root / "candidates" / a.proposal_id
    content, manifest_path = target / "content", target / "candidate.json"
    if not content.is_dir() or not manifest_path.is_file(): raise SystemExit(f"Candidate not found: {target}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("status") not in ("candidate", "evaluated"):
        raise SystemExit("Only an unapproved candidate can be refreshed")
    if (target / "approval.json").exists(): raise SystemExit("Candidate already has an approval record; create a new candidate instead")
    old_hash = manifest.get("candidate_hash")
    new_hash = sha256_tree(content)
    manifest["candidate_hash"] = new_hash
    manifest["status"] = "candidate"
    manifest.setdefault("history", []).append({"event": "refresh", "previous_hash": old_hash,
                                               "new_hash": new_hash, "reason": a.reason,
                                               "at": utc_now()})
    manifest["updated_at"] = utc_now()
    write_json(manifest_path, manifest)
    stale_eval = target / "evaluation.json"
    if stale_eval.exists(): stale_eval.unlink()
    print(json.dumps(manifest, ensure_ascii=False, indent=2))

if __name__ == "__main__": main()
