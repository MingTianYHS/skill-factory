# Skill Factory self-improvement

This is a separate, protected lifecycle from ordinary managed Skills.

1. Record Factory-specific observations with `record_feedback.py --subject-type factory`.
2. Analyze Factory feedback separately using `analyze_feedback.py --subject-type factory`.
3. Review the proposal and confirm the issue against Factory operation, tests, or user corrections.
4. Prepare a Factory candidate from a separate source/updater copy using `factory_cycle.py prepare --source <candidate-source> --baseline-target <installed-factory>`. The candidate source can be the extracted new package or a reviewed staging copy; the baseline target is the currently installed Factory whose hash must still match at approval time.
5. Edit only the candidate's `content/`; never edit the active Factory as part of the proposal.
6. Refresh the candidate hash, then run `factory_cycle.py validate`. This runs the repository test suite, Python compilation, and Factory Skill static checks.
7. Review all test output and any static review warnings. Approval is a human decision, not an automatic consequence of passing tests.
8. Approve the exact candidate hash and exact installed Factory target.
9. Upgrade only a dedicated installed copy. The updater directory must be separate from the target, and the target must not be a Git working tree.
10. The upgrade preserves the target `workspace/`, records a backup, and verifies the new code hash. Close/reopen DSH to reload the updated Skill.
11. Close DSH before applying the directory swap to avoid file-lock issues; reopen DSH after upgrade. If needed, rollback only when the active Factory still matches the released hash and the backup hash verifies.

The self-improvement workflow never self-approves, never silently overwrites the running source, and never deletes managed Skill data.
