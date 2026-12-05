#!/usr/bin/env python3
"""Run non-executing static checks against one exact managed candidate."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from common import sha256_tree, utc_now, write_json, safe_component
ROOT = Path(__file__).resolve().parent.parent

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--skill-id", required=True); ap.add_argument("--candidate-id", required=True)
    ap.add_argument("--accept-static-review", action="store_true", help="Acknowledge heuristic review signals after inspecting them")
    ap.add_argument("--review-note", default="")
    a = ap.parse_args()
    try: safe_component(a.skill_id, "skill-id"); safe_component(a.candidate_id, "candidate-id")
    except ValueError as exc: ap.error(str(exc))
    candidate = ROOT / "workspace/managed" / a.skill_id / "candidates" / a.candidate_id
    content = candidate / "content"
    manifest_path = candidate / "candidate.json"
    if not content.is_dir() or not manifest_path.is_file(): raise SystemExit("Candidate not found")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    digest = sha256_tree(content)
    if digest != manifest.get("candidate_hash"): raise SystemExit("Candidate hash mismatch; refresh candidate before evaluation")
    commands = [
        ("skill_metadata", [sys.executable, str(ROOT / "scripts/validate_skill.py"), "--skill", str(content)], "json"),
        ("skill_structure", [sys.executable, str(ROOT / "scripts/validate_structure.py"), "--skill", str(content)], "text"),
        ("local_references", [sys.executable, str(ROOT / "scripts/validate_references.py"), "--skill", str(content)], "text")
    ]
    checks = []
    for name, cmd, output_type in commands:
        result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
        parsed = None
        passed = result.returncode == 0
        if output_type == "json":
            try:
                parsed = json.loads(result.stdout)
                if parsed.get("status") == "needs_review" and a.accept_static_review and a.review_note.strip():
                    passed = passed and True
                else:
                    passed = passed and parsed.get("status") == "passed"
            except Exception:
                passed = False
        checks.append({"name": name, "passed": passed, "returncode": result.returncode,
                       "result": parsed, "stdout": result.stdout[-8000:], "stderr": result.stderr[-8000:]})
    evaluation = {"schema_version": "2.0", "evaluation_id": "EVAL-" + a.candidate_id,
                  "skill_id": a.skill_id, "candidate_id": a.candidate_id,
                  "candidate_hash": digest, "status": "passed" if all(x["passed"] for x in checks) else "failed",
                  "checks": checks, "created_at": utc_now(),
                  "static_review_accepted": bool(a.accept_static_review and a.review_note.strip()),
                  "review_note": a.review_note.strip() or None,
                  "limitations": ["Static validation only; imported Skill scripts are not executed.",
                                  "This does not prove live DSH Agent triggering or behavior."]}
    write_json(candidate / "evaluation.json", evaluation)
    print(json.dumps(evaluation, ensure_ascii=False, indent=2))
    if evaluation["status"] != "passed": raise SystemExit(2)

if __name__ == "__main__": main()
