# Build status — Skill Factory 2.0.0

## Implemented in this package

- DSH-first, filesystem-first Skill discovery for project and user `.agents/skills` roots plus explicit custom roots.
- Non-destructive Skill scaffold creation for user or project scope.
- Explicit allowed-root import into immutable managed baseline snapshots.
- External source hash checking; external changes are reported and recorded in the Registry when initialized.
- Immutable version snapshots and current-version pointers for reconciled Skill content.
- Isolated candidate creation and candidate hash refresh after edits.
- Static candidate evaluation: Skill metadata, structure, and local Markdown references; no managed Skill scripts are executed.
- Feedback v2 recording for separate `skill` and `factory` subjects, with minimal summaries and basic secret-pattern rejection.
- Feedback aggregation by subject/category and evidence-linked optimization proposal drafts.
- Proposal listing, inspection, and status history.
- Hash-bound human approval for an exact candidate and destination.
- Guarded Skill publication with staging, pre-release backup, post-copy hash verification, and release records.
- Guarded Skill rollback that refuses to overwrite post-release external changes.
- Factory self-improvement candidate preparation, refresh, repository test/compile/static validation, hash-bound approval, upgrade, backup, workspace preservation, and guarded rollback.
- Updated Skill instructions and workflows for both feedback flywheels.
- Expanded automated tests covering feedback separation, analysis, scaffold creation, version reconciliation, candidate evaluation, release, and rollback.

## Explicit limitations

- Live DSH Agent execution adapter is not implemented. Static/fixture tests do not establish runtime trigger or behavior quality.
- DSH catalog provider precedence and runtime internals are not claimed as verified.
- Feedback is explicitly recorded; this package does not silently harvest private Agent conversations or runtime traces.
- Feedback analysis groups records and drafts proposals; it does not infer causation or autonomously rewrite Skill content.
- AI authoring/diagnosis is performed by the host Agent using the workflows; Python scripts provide deterministic storage, validation, hashing, and lifecycle operations.
- Factory upgrades must be run from a separate updater/staging copy targeting a dedicated installed copy. The updater refuses a Git working tree target or a target inside its own package.
- Factory upgrade requires DSH to be refreshed/reopened after installation to reload the changed Skill.
- Cross-platform runtime conversion is intentionally out of scope; `.agents/skills` is a shared storage convention, not a guarantee of identical runtime behavior.

## Verification commands

```bash
python -m unittest discover -s tests -v
python -m py_compile scripts/*.py
python scripts/validate_skill.py --skill .
python scripts/validate_references.py --skill .
python scripts/validate_structure.py --skill .
```

## Final build verification

- Automated test suite: 13/13 passed.
- Python bytecode compilation: passed.
- Markdown reference validation: passed.
- Skill package structure validation: passed.
- Factory self-upgrade integration: v1.2.1 target upgraded to v2.0.0, existing `workspace/` marker preserved, then rolled back to v1.2.1 with workspace preserved.
- Static `validate_skill.py` reports `needs_review` for expected heuristic signals in the Factory's own subprocess/network-capable scripts; the Factory validation flow records this and requires a human review note before approval.
- Final test suite after installer coverage was added: 14/14 tests passed.
