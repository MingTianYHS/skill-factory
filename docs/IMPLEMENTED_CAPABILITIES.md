# Skill Factory 2.1.0 — implemented capabilities and boundaries

This document distinguishes executable code from host-Agent responsibilities and unimplemented runtime integrations.

| Capability | Implementation | Boundary |
|---|---|---|
| User/project Skill discovery | `discover_skills.py`, `dsh_roots.py` | Filesystem discovery; not proof of DSH runtime precedence |
| Skill scaffold | `create_skill.py` | Generates a starter package; AI still authors the actual skill behavior |
| Import | `import_skill.py` | Copies from explicitly allowed roots; source remains unchanged |
| External change detection | `check_external_changes.py` | Hash comparison against managed manifest |
| Immutable versions | `version_manager.py` | Snapshot and explicit current-version update |
| Candidate isolation | `candidate.py` | Candidate edits happen only in managed workspace |
| Candidate evaluation | `evaluate_candidate.py` | Metadata/structure/reference checks; no live Agent execution |
| Feedback capture | `record_feedback.py` | Explicit minimal records; no automatic private conversation harvesting |
| Feedback analysis | `analyze_feedback.py` | Grouping and evidence-linked proposal drafts; not causal inference |
| Proposal management | `proposal_manager.py` | Proposal status history; AI/human must review content |
| Skill release | `release_manager.py` | Exact hash/destination approval, staging, backup, verification |
| Skill rollback | `release_manager.py rollback` | Refuses rollback after external destination changes |
| Factory self-improvement | `factory_cycle.py` | Separate candidate, repository tests, approval, upgrade, backup, rollback |
| Shared Git operations | `git_ops.py` | Bounded Git commands, Worktree discovery, explicit staging, fast-forward, revert |
| Git-native Skill release | `git_release.py`, `release_manager.py` | Applies only to destinations inside a Git repository; non-Git destinations retain legacy directory publication |
| Git-native Factory cycle | `factory_git_cycle.py`, `factory_cycle.py --repo` | Worktree candidate, source-only commit, hash-bound validation/approval, fast-forward promotion, revert rollback |
| User Skills Git governance | `skills_git_manager.py` | Direct children only; parent-managed Skills are never nested; fast-forward-only pull |
| Git migration preflight | `git_migration_check.py` | Read-only direct-child scan; project Skills are located under `.agents/skills/` |
| Manifest migration | `migrate_manifest_v21.py` | Explicit preview/apply; requires managed snapshot hash verification |
| Creator standalone package | `package_skill_creator.py`, `install_skill_creator.py` | Self-contained ZIP, SHA-256 manifest verification, symlink rejection, non-overwriting install |
| Evolution standalone package | `package_skill_evolution.py`, `install_skill_evolution.py` | Bundles manual lifecycle CLIs, schemas, references, validators, and legacy workspace migration; no passive telemetry |
| Combined Skill Suite | `package_skill_suite.py`, `install_skill_suite.py` | Bundles two independently installable Skills; preflights both destinations and rolls back partial copies |
| Evolution workspace migration | `migrate_evolution_workspace.py` | Dry-run by default; copy-only, per-file SHA-256 verification; never deletes or overwrites legacy data |
| Distributable structure profile | `validate_structure.py --distributable` | Requires references/, rejects Skill-local workflows/, checks name/directory alignment |

## Host Agent responsibilities

The DSH Agent performs semantic tasks: clarifying user intent, designing Skill architecture, writing and editing candidate content, interpreting feedback, deciding whether evidence is sufficient, and presenting changes for approval. The scripts do not pretend to replace those reasoning tasks.

## Remaining release gates and limitations

- Manual Windows + DSH Agent acceptance and migration rehearsal are still required before production release.
- Candidate Python tests run with timeouts and Git Worktree isolation, not an OS-level sandbox.
- Git-managed release promotion requires a clean repository and unchanged approved baseline; conflicting or advanced target branches are blocked for re-review.
- Live DSH runtime execution adapter and automated trigger/behavior tests.
- Automatic ingestion of runtime telemetry or private conversation histories.
- Cross-platform Skill format conversion or runtime adapters.
- Web dashboard, hosted registry, background scheduler, or multi-user permission service.
- Autonomous approval or release.
