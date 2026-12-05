# Skill Factory 2.0.0 — Acceptance status

This is the release-gate status for the delivered package. “Implemented” means executable code exists and has been tested in this package. “Partial” means the workflow exists but some automation/evidence dimensions remain manual. “Deferred” means intentionally outside this build.

## 1. Filesystem behavior

| Criterion | Status | Evidence / boundary |
|---|---|---|
| Windows user root defaults to `%USERPROFILE%\\.agents\\skills` | Implemented | `dsh_roots.py`, `discover_skills.py` |
| Project root uses nearest `.git`, with visible current-directory fallback | Implemented | `dsh_roots.py` |
| Custom roots are explicit | Implemented | repeated `--root` |
| Discovery is read-only and does not execute Skill scripts | Implemented | `discover_skills.py` |
| Duplicate names across roots are reported without guessing runtime precedence | Implemented | inventory warnings |
| Inventory records scope, source path/root, hash, provider, and timestamp | Implemented | discovery + registry sync |
| Full DSH catalog precedence is verified | Deferred | Requires live DSH runtime verification |

## 2. Identity, version, and migration

| Criterion | Status | Evidence / boundary |
|---|---|---|
| Immutable content snapshots with hashes | Implemented | `import_skill.py`, `version_manager.py`, release snapshots |
| Current-version pointer and version listing | Implemented | `version_manager.py`, managed manifest |
| External change detection and explicit reconciliation snapshot | Implemented | `check_external_changes.py`, `version_manager.py` |
| Stable LogicalSkill identity independent of name/path | Partial | Current `skill_id` is normalized from the imported name; full identity/location separation remains a future migration |
| Full v1.2 registry and feedback migration utility | Partial | Registry loader upgrades schema marker and analyzer accepts legacy feedback fields; no dedicated audited migration report |

## 3. Creation and evaluation

| Criterion | Status | Evidence / boundary |
|---|---|---|
| User/project Skill scaffold creation | Implemented | `create_skill.py`; refuses overwrite |
| Intent, trigger, exclusion, example, architecture, and output design | Implemented as Agent workflow | `workflows/create.md`, architecture decision workflow |
| Static metadata, structure, and local-reference candidate evaluation | Implemented | `evaluate_candidate.py` |
| Evaluation bound to candidate ID and content hash | Implemented | `evaluation.json` and release gate |
| Positive/negative/boundary trigger test execution | Partial | Defined in workflow and human review; no live DSH harness |
| Dimensioned behavior, safety, and regression delta report | Partial | Static checks exist; full per-dimension behavioral suite is not implemented |
| Live DSH execution evaluation | Deferred | No runtime adapter |

## 4. Managed Skill feedback flywheel

| Criterion | Status | Evidence / boundary |
|---|---|---|
| Separate `skill` subject feedback with exact version/run IDs | Implemented | `record_feedback.py`; required for Skill feedback |
| Separate Factory subject feedback | Implemented | `record_feedback.py --subject-type factory` |
| Redacted summary and basic secret-pattern rejection | Implemented | `record_feedback.py` |
| Aggregation with source feedback references | Implemented | `analyze_feedback.py` |
| Evidence-linked proposal draft generation | Implemented | `workspace/analysis/proposals/` |
| Proposal status history and guarded transitions | Implemented | `proposal_manager.py` |
| Candidate linked to exact proposal and base hash | Partial | Candidate stores proposal ID/base version/hash; cross-object enforcement is workflow-led |
| Automated causal diagnosis, expected-benefit scoring, and test-plan generation | Partial | AI/human review required; analyzer produces triage recommendations and required next steps |
| Post-release measurement of original issue | Deferred | Requires follow-up feedback/metrics and an explicit review workflow |

## 5. Factory self-improvement flywheel

| Criterion | Status | Evidence / boundary |
|---|---|---|
| Factory feedback stored separately | Implemented | feedback `subject_type=factory` |
| Isolated Factory candidate and refresh | Implemented | `factory_cycle.py prepare/refresh` |
| Unit tests, compile, and static validation before approval | Implemented | `factory_cycle.py validate` |
| Hash-bound human approval for exact installed target | Implemented | `factory_cycle.py approve` |
| Active updater cannot target its own package or a Git working tree | Implemented | explicit path guards |
| Factory upgrade preserves installed `workspace/` and keeps backup | Implemented | `factory_cycle.py upgrade` |
| Guarded Factory rollback with hash verification | Implemented | `factory_cycle.py rollback` |
| Background self-monitoring and automatic telemetry | Deferred | Feedback is explicit; no background agent or runtime telemetry collection |

## 6. Approval, release, and audit

| Criterion | Status | Evidence / boundary |
|---|---|---|
| Approval binds candidate hash and exact destination | Implemented | approval record |
| Candidate changes after approval invalidate publication | Implemented | publish rechecks candidate hash |
| Destination changes after approval block publication | Implemented | publish rechecks live hash |
| Candidate must have a passing, current static evaluation | Implemented | release gate |
| Release copies are staged and post-copy hash verified | Implemented | `release_manager.py publish` |
| Release creates immutable version snapshot and advances current version | Implemented | version directory + manifest pointer |
| Rollback restores prior source and version pointer | Implemented | guarded rollback |
| Separate diff hash in approval record | Partial | content hash is authoritative; a dedicated diff hash is not stored |
| Automatic registry state machine for every object transition | Partial | append-only events and proposal status history exist; not every state is centrally orchestrated |

## 7. Privacy and security

| Criterion | Status | Evidence / boundary |
|---|---|---|
| Full conversations not stored by default | Implemented | explicit minimal feedback record |
| Basic secret-like feedback values rejected | Implemented | secret-pattern filter; not a general DLP system |
| Imported Skill content treated as untrusted data | Implemented as mandatory Agent policy | `SKILL.md`, security references |
| Discovery/import/static evaluation do not execute imported scripts | Implemented | static validators only |
| Symlink checks on import, snapshots, release, and Factory upgrade paths | Implemented | path/package guards |
| Workspace excluded from default Git commits | Implemented | `git_manager.py`, `.gitignore` |

## 8. Verification run for this package

- `python -m unittest discover -s tests -v` — 14 tests passed.
- `python -m py_compile scripts/*.py` — passed.
- `python scripts/validate_references.py --skill .` — passed.
- `python scripts/validate_structure.py --skill .` — passed.
- Factory self-improvement integration test — prepare, validate, approve, upgrade, preserve workspace, rollback — passed.
- `validate_skill.py` returns `needs_review` for expected subprocess/network heuristic signals in the Factory's own Python scripts. This is not a hard failure; Factory approval requires a human review note.

## 9. Deferred by design

- Live DSH Agent runtime adapter and behavior tests.
- Automatic runtime telemetry/private conversation harvesting.
- Full LogicalSkill/SourceLocation identity migration.
- Web dashboard, hosted registry, multi-user permissions, scheduler, or cross-platform conversion engine.
