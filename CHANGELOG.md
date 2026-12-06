# Changelog

## Unreleased

- Standardize Creator and Evolution package layouts around `references/`; rename Evolution CLIs, schemas, tests, and workspace namespace.
- Add independent Creator and Evolution ZIP packages plus a combined Suite distribution and preflighted transactional installer.
- Add explicit, copy-only, SHA-256-verified migration from legacy `workspace/flywheel/` records to `workspace/evolution/`.
- Extend CI with distributable Skill validation and all three package builds.


- Allow Feedback Intake to inspect an external Skill only when the user explicitly supplies its allowed root, enabling the packaged Evolution to operate on separately installed Skills.


- Add self-contained Skill Evolution package assembly, SHA-256 manifest verification, ZIP output, and non-overwriting installer with packaging tests.


- Add a Git Worktree-based Evolution candidate lifecycle with static validation, human-supplied acceptance/regression evidence, hash-bound approval, Git-native release, and guarded rollback.


- Add human-reviewed Evolution diagnosis and gated, bounded improvement proposal CLIs with dedicated schemas and tests.


- Add deterministic Evidence Triage with observation-contract checks, evidence completeness decisions, and a hard gate preventing triage from authorizing proposals.
- Add a dedicated triage schema, CLI workflow, tests, and CI coverage.

- Add a user-initiated, observation-only Feedback Intake CLI with bounded Skill path inspection, conservative redaction, optional context, and Evolution-specific JSONL storage.
- Add intake contract tests and document that heuristic classification is not root-cause diagnosis.


## 2.1.0 — Git-Native lifecycle (in development)

- Added a privacy-minimized Evolution observation schema and explicit evidence-source contract; passive DSH runtime telemetry remains unverified and is not assumed.

- Added independent Skill Creator and Skill Evolution package specifications with a finite creation-to-handoff boundary and ongoing evidence-driven evolution loop.
- Added a minimal Skill Handoff JSON Schema; automatic telemetry, standalone packaging, and full lifecycle extraction remain unimplemented.
- Kept Factory self-maintenance separate and converted the legacy feedback-maintain workflow into a compatibility router.

- Added shared Git operations with bounded commands, repository/Worktree discovery, explicit staging, fast-forward promotion, and revert support.
- Added Git-native Skill release and rollback for standalone user Skill repositories and project-parent-managed Skills.
- Added Factory Git Worktree candidate, validation, approval, promotion, and revert lifecycle.
- Added read-only repository migration preflight and hash-verified v2.1 manifest migration.
- Added direct-child user Skills Git management; parent-managed project Skills are not initialized as nested repositories.
- Hardened content hashing for large files, Git metadata, nested repositories, symlinks, and runtime Workspace separation.
- Added credential-like path checks and rejection of Git-ignored candidate files rather than force-adding them.
- Added Windows/Linux CI for Python 3.10 and 3.12.
- Production readiness remains gated on full diff review, migration rehearsal, and manual Windows + DSH Agent acceptance.

## 2.0.1

- Fixed a locale-dependent `UnicodeDecodeError` in the installer test on Windows with a non-UTF-8 default encoding; the copied `SKILL.md` is now read as UTF-8 explicitly.
- Fixed `compare_versions.py` to read files as UTF-8 explicitly, so non-ASCII Skill content is no longer misreported as binary on non-UTF-8 locales.
- Fixed `.gitignore` workspace negations so the workspace `.gitkeep` structure files are actually tracked by Git.
- Archived the completed v2.0.0 planning documents and build verification record under `docs/archive/v2.0.0/`.
- Initialized local Git version management for the package source.

## 2.0.0 — Functional lifecycle and dual feedback evolution loops

- Added Skill scaffold creation for user/project `.agents/skills` roots.
- Added Feedback v2 records with separate managed-Skill and Factory subjects.
- Added feedback aggregation and evidence-linked proposal drafts.
- Added proposal inspection and status history.
- Added external-change detection and immutable version snapshots.
- Added candidate refresh and static candidate evaluation.
- Added hash-bound human approval, staged publication, backups, verification, and guarded rollback for managed Skills.
- Added protected Factory self-improvement candidates, validation, approval, upgrade, workspace preservation, and rollback.
- Updated workflows, usage instructions, security boundaries, and acceptance documentation.
- Added integration tests for feedback, analysis, scaffold creation, reconciliation, candidate evaluation, release, and rollback.

## 1.2.1

- User/project `.agents/skills` alignment and v2.0 architecture planning documents.
- Release publication now creates an immutable managed version snapshot and advances the current-version pointer; rollback restores the previous version pointer.
- Factory upgrade preparation supports a distinct baseline target, enabling an explicit v1.2/v1.2.1-to-v2.0.0 package upgrade from a separate staging directory.
