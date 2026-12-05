# Changelog

## 2.0.1

- Fixed a locale-dependent `UnicodeDecodeError` in the installer test on Windows with a non-UTF-8 default encoding; the copied `SKILL.md` is now read as UTF-8 explicitly.
- Fixed `compare_versions.py` to read files as UTF-8 explicitly, so non-ASCII Skill content is no longer misreported as binary on non-UTF-8 locales.
- Fixed `.gitignore` workspace negations so the workspace `.gitkeep` structure files are actually tracked by Git.
- Archived the completed v2.0.0 planning documents and build verification record under `docs/archive/v2.0.0/`.
- Initialized local Git version management for the package source.

## 2.0.0 — Functional lifecycle and dual feedback flywheels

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
