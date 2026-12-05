#!/usr/bin/env python3
"""Aggregate feedback and create evidence-linked optimization proposal drafts."""
import argparse
import json
import re
import uuid
from collections import defaultdict
from pathlib import Path
from common import utc_now, write_json

ROOT = Path(__file__).resolve().parent.parent
RECOMMENDATIONS = {
    "instruction_ambiguity": "Clarify the relevant instruction, decision rule, or expected output; add a counterexample.",
    "missing_context": "Identify required context and add an explicit context-gathering step or fallback.",
    "tool_failure": "Document tool preconditions, failure handling, and a safe fallback path.",
    "quality_issue": "Add a measurable quality criterion and a representative regression fixture.",
    "safety_issue": "Review the safety boundary and add a refusal/escalation test before changing behavior.",
    "trigger_issue": "Refine the description and trigger examples; add positive and negative trigger cases.",
    "missing_capability": "Confirm the capability is reusable, then add a scoped workflow or reference rather than broadening instructions indiscriminately.",
    "workflow_friction": "Locate the unnecessary step or unclear handoff and simplify the workflow with a regression check.",
    "regression": "Reproduce the regression, compare against the last known-good version, and add a permanent regression test.",
    "false_positive": "Add a negative example and tighten the condition that activates the behavior.",
    "false_negative": "Add a positive example and inspect whether the trigger or prerequisite is too restrictive.",
    "other": "Review the observation and determine whether it indicates a reproducible, actionable issue."
}

def safe_slug(s):
    return re.sub(r"[^a-z0-9._-]+", "-", str(s).lower()).strip("-")[:48] or "subject"

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", default=str(ROOT / "workspace/feedback/feedback.jsonl"))
    ap.add_argument("--output-dir", default=str(ROOT / "workspace/analysis"))
    ap.add_argument("--min-count", type=int, default=1)
    ap.add_argument("--subject-type", choices=["skill", "factory", "all"], default="all")
    a = ap.parse_args()
    if a.min_count < 1:
        ap.error("--min-count must be >= 1")
    src = Path(a.input)
    if not src.exists():
        raise SystemExit(f"Feedback file not found: {src}")
    records, malformed = [], []
    for line_no, line in enumerate(src.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
            st = rec.get("subject_type", "skill")
            sid = rec.get("subject_id") or rec.get("skill_id")
            if st not in ("skill", "factory") or not sid or not rec.get("category"):
                raise ValueError("missing subject/category")
            rec["subject_type"], rec["subject_id"] = st, sid
            records.append(rec)
        except Exception as exc:
            malformed.append({"line": line_no, "error": str(exc)})
    groups = defaultdict(list)
    for rec in records:
        if a.subject_type != "all" and rec["subject_type"] != a.subject_type:
            continue
        groups[(rec["subject_type"], rec["subject_id"], rec["category"])].append(rec)

    outdir = Path(a.output_dir)
    proposal_dir = outdir / "proposals"
    proposal_dir.mkdir(parents=True, exist_ok=True)
    proposals, summaries = [], []
    for (subject_type, subject_id, category), items in sorted(groups.items()):
        if len(items) < a.min_count:
            continue
        outcomes = defaultdict(int)
        for item in items:
            outcomes[item.get("outcome", "observation")] += 1
        evidence = [{"feedback_id": x.get("feedback_id"), "version_id": x.get("version_id"),
                     "run_id": x.get("run_id"), "outcome": x.get("outcome"),
                     "summary": x.get("summary"), "created_at": x.get("created_at")} for x in items]
        pid = "PROP-" + uuid.uuid4().hex[:10]
        proposal = {
            "schema_version": "2.0", "proposal_id": pid,
            "subject_type": subject_type, "subject_id": subject_id,
            "category": category, "status": "draft",
            "title": f"Review {category.replace('_', ' ')} feedback for {subject_id}",
            "problem_statement": f"{len(items)} feedback observation(s) were recorded in category '{category}'.",
            "recommendation": RECOMMENDATIONS.get(category, RECOMMENDATIONS["other"]),
            "evidence_count": len(items), "outcome_counts": dict(outcomes),
            "evidence": evidence, "risk": "unassessed",
            "required_next_steps": ["Human reviews evidence and confirms reproducibility",
                                    "Define intended behavior and acceptance tests",
                                    "Create an isolated candidate; do not edit the released source directly",
                                    "Run evaluation and regression tests before approval"],
            "created_at": utc_now(),
            "analysis_limitations": "Frequency grouping is triage evidence, not proof of causation or a recommendation to change behavior automatically."
        }
        write_json(proposal_dir / f"{pid}.json", proposal)
        proposals.append(proposal)
        summaries.append({"subject_type": subject_type, "subject_id": subject_id,
                          "category": category, "count": len(items), "outcomes": dict(outcomes),
                          "proposal_id": pid})

    report = {"schema_version": "2.0", "analysis_id": "AN-" + uuid.uuid4().hex[:10],
              "created_at": utc_now(), "input": str(src.resolve()),
              "records_read": len(records), "groups": summaries,
              "proposal_count": len(proposals), "malformed_lines": malformed,
              "limitations": "This tool aggregates explicitly recorded feedback only. It does not inspect private conversations, infer user intent, or autonomously modify Skills."}
    write_json(outdir / "latest.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
