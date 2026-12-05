# Optimize a managed Skill

1. Identify a repeated, evidence-backed failure mode and the exact Skill/version.
2. Collect redacted feedback using `scripts/record_feedback.py`.
3. Aggregate observations with `scripts/analyze_feedback.py`; inspect the generated proposal and underlying evidence.
4. Confirm reproducibility and expected behavior. Frequency is not causation.
5. Run `scripts/check_external_changes.py --skill-id <id>`. If it reports an external change, reconcile through an immutable version snapshot before proceeding.
6. Create an isolated candidate with `scripts/candidate.py create --skill-id <id> --proposal-id <proposal-id> --base-version current`.
7. Make the smallest evidence-backed change inside the candidate's `content/` directory only.
8. Refresh the candidate manifest/hash with `scripts/candidate.py refresh`.
9. Run `scripts/evaluate_candidate.py`; add or update regression fixtures where appropriate.
10. Present the evidence, exact diff, candidate hash, evaluation, risks, and destination.
11. Wait for explicit human approval bound to the exact hash and destination; publish only that approval.
12. Record post-release feedback and compare subsequent outcomes. Do not claim improvement without evidence.
