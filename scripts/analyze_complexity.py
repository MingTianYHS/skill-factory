#!/usr/bin/env python3
"""Rule-based architecture suggestion; advisory only, never generates or publishes a Skill."""
import argparse, json

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--complexity", choices=["simple", "moderate", "complex"], required=True)
    ap.add_argument("--tools", choices=["none", "some", "extensive"], default="none")
    ap.add_argument("--domain", choices=["single", "mixed"], default="single")
    ap.add_argument("--frequency", choices=["occasional", "often", "critical"], default="occasional")
    args = ap.parse_args()
    complex_case = args.complexity == "complex"
    result = {
        "inputs": vars(args),
        "architecture": "modular_complex_skill" if complex_case else ("workflow_skill" if args.complexity == "moderate" else "simple_skill"),
        "entrypoint": "single_skill",
        "recommendations": {
            "workflows": "multiple" if complex_case or args.domain == "mixed" else "optional",
            "references": "domain_scoped" if args.domain == "mixed" or complex_case else "as_needed",
            "prompts": "reusable_templates_only_when_repeated",
            "scripts": "selective_for_deterministic_operations" if args.tools != "none" else "only_if_determinism_requires",
            "tools": "authorized_external_integrations_as_needed" if args.tools != "none" else "not_required_by_profile",
            "testing": ["static", "trigger", "behavior", "regression"] if args.frequency != "occasional" or complex_case else ["static", "trigger", "behavior"],
            "split_into_independent_skills": "only_if_trigger_permission_ownership_or_lifecycle_boundaries_are_independent"
        },
        "caveat": "Advisory heuristic. Inspect task boundaries, workflow coupling, permissions, and real examples before finalizing."
    }
    print(json.dumps(result, indent=2))
if __name__ == "__main__":
    main()
