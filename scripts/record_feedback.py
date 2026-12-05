#!/usr/bin/env python3
"""Record privacy-minimized feedback for a managed Skill or Skill Factory itself."""
import argparse
import re
import uuid
from pathlib import Path
from common import append_jsonl, utc_now

ROOT = Path(__file__).resolve().parent.parent
OUTCOMES = ["success", "partial", "failure", "observation"]
CATEGORIES = [
    "instruction_ambiguity", "missing_context", "tool_failure", "quality_issue",
    "safety_issue", "trigger_issue", "missing_capability", "workflow_friction",
    "regression", "false_positive", "false_negative", "other"
]
SECRET_PATTERN = re.compile(r"(?i)(api[_-]?key|password|secret|access[_-]?token|bearer)\s*[:=]")

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--subject-type", choices=["skill", "factory"], default="skill")
    ap.add_argument("--subject-id", default="")
    ap.add_argument("--skill-id", default="", help="Backward-compatible alias for --subject-id")
    ap.add_argument("--version-id", default="")
    ap.add_argument("--run-id", default="")
    ap.add_argument("--outcome", choices=OUTCOMES, required=True)
    ap.add_argument("--category", choices=CATEGORIES, required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--source", choices=["user", "runtime", "test", "review", "factory_operation"], default="user")
    ap.add_argument("--workspace", default=str(ROOT / "workspace"))
    a = ap.parse_args()

    subject_id = a.subject_id or a.skill_id or ("skill-factory" if a.subject_type == "factory" else "")
    if a.subject_type == "factory":
        if subject_id != "skill-factory": ap.error("Factory feedback subject-id is fixed as skill-factory")
        subject_id = "skill-factory"
    if not subject_id:
        ap.error("--subject-id (or --skill-id) is required for subject-type=skill")
    if a.subject_type == "skill" and (not a.version_id or not a.run_id):
        ap.error("Skill feedback requires --version-id and --run-id")
    if len(a.summary) > 500:
        ap.error("Summary must be <=500 characters")
    if SECRET_PATTERN.search(a.summary):
        ap.error("Possible secret detected; redact before recording")

    now = utc_now()
    rec = {
        "schema_version": "2.0", "feedback_id": "FB-" + uuid.uuid4().hex[:12],
        "subject_type": a.subject_type, "subject_id": subject_id,
        "skill_id": subject_id if a.subject_type == "skill" else None,
        "version_id": a.version_id or None, "run_id": a.run_id or None,
        "outcome": a.outcome, "category": a.category, "summary": a.summary,
        "source": a.source, "created_at": now
    }
    path = Path(a.workspace).expanduser() / "feedback" / "feedback.jsonl"
    append_jsonl(path, rec)
    print(f"Feedback recorded: {rec['feedback_id']} ({a.subject_type}:{subject_id})")
    print(f"Stored: {path.resolve()}")

if __name__ == "__main__":
    main()
