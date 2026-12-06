# Skill Factory 2.2.0 — implemented capabilities and boundaries

This document describes the merged 2.2.0 development baseline. It distinguishes executable code from host-Agent responsibilities and runtime integrations that remain unverified.

| Capability | Implementation | Boundary |
|---|---|---|
| User/project Skill discovery | `discover_skills.py`, `dsh_roots.py` | Filesystem discovery; not proof of DSH runtime precedence |
| Skill scaffold | `create_skill.py` | Generates a starter package; AI still authors the actual Skill behavior |
| Import and external change detection | `import_skill.py`, `check_external_changes.py` | Explicitly scoped source import and hash comparison |
| Immutable versions | `version_manager.py` | Snapshot and explicit current-version update |
| Legacy managed candidate lifecycle | `candidate.py`, `evaluate_candidate.py` | Managed-workspace candidate and static metadata/structure/reference checks |
| Feedback capture and analysis | `record_feedback.py`, `analyze_feedback.py` | Explicit minimal records and evidence-linked proposal drafts; not causal inference or passive telemetry |
| Proposal management | `proposal_manager.py` | Proposal state history; AI/human must review content |
| Skill release and rollback | `release_manager.py`, `git_release.py` | Exact hash/destination approval, guarded publication, and rollback |
| Factory self-improvement | `factory_cycle.py`, `factory_git_cycle.py` | Separate protected candidate, tests, human approval, upgrade, backup, and rollback |
| Shared Git operations | `git_ops.py` | Bounded Git commands, Worktree discovery, explicit staging, fast-forward, and revert |
| User Skills Git governance | `skills_git_manager.py` | Direct children only; parent-managed Skills are never nested; fast-forward-only pull |
| Git migration preflight | `git_migration_check.py` | Read-only direct-child scan; project Skills are located under `.agents/skills/` |
| Manifest migration | `migrate_manifest_v21.py` | Explicit preview/apply; requires managed snapshot hash verification |
| Shared Skill architecture standard | `standards/skill-architecture.md`, bundled copies in both Skills | Shared mission/trigger/layer/decomposition rules; standalone copies do not depend on repository-root files |
| Skill Creator | `skills/skill-creator/` | Canonical self-contained source; direct-source install; optional SHA-256 ZIP builder; creation and initial delivery only |
| Creator Handoff validation | `skills/skill-creator/scripts/validate_handoff.py` + `schemas/skill-handoff.schema.json` | Executable consumer validates the bundled schema's supported subset; unsupported keywords fail closed; validation does not grant permissions or prove the live destination remains unchanged |
| Skill Evolution architecture diagnosis | `skills/skill-evolution/references/improve.md` | Inspects metadata/triggers, SKILL.md, references, scripts/tools, schemas, tests, architecture, and environment before selecting change layers |
| Git-native Skill Evolution editing | `skills/skill-evolution/scripts/evolution_candidate.py` | Worktree is default; opt-in in-place branch editing; exact hash/commit/destination approval; one-commit Skill-scoped in-place release; guarded revert |
| Skill Evolution | `skills/skill-evolution/` | Canonical self-contained source includes manual lifecycle CLIs, schemas, Git helpers, validators, guide, and direct-source installer; installer requires `evolution_inventory.py`; no passive telemetry |
| Source and ZIP package security | Both Skill builders/installers | Excludes workspace, logs, bytecode, and caches; rejects symlinks and credential-like paths; refuses overwrites |
| Combined Skill Suite | `package_skill_suite.py`, `install_skill_suite.py` | Optional distribution bundle; preflights both destinations and rolls back partial copies; not a third Skill or shared Workspace |
| Evolution workspace migration | `skills/skill-evolution/scripts/migrate_evolution_workspace.py` | Dry-run by default; copy-only, per-file SHA-256 verification; never deletes or overwrites legacy data |
| Distributable structure profile | `validate_structure.py --distributable` | Requires references/, rejects Skill-local workflows/, checks name/directory alignment |

## Host Agent responsibilities

The DSH Agent performs semantic tasks: clarifying user intent, designing Skill architecture, writing and editing Skill content, interpreting feedback, deciding whether evidence is sufficient, and presenting changes for approval. Deterministic scripts perform bounded validation and Git/filesystem operations; they do not replace semantic judgment.

## Evidence levels and remaining release gates

- **L1 static** and **L2 deterministic** checks are covered by validators, unit tests, package tests, and the Windows/Linux × Python 3.10/3.12 CI matrix.
- **L3 Agent behavior** — positive/negative/boundary trigger selection and representative live Agent task behavior — remains outstanding.
- **L4 live host** — Windows + DSH installation, discovery, activation, permissions, and end-to-end acceptance — remains outstanding.
- Candidate Python tests use timeouts and Git Worktree isolation, not an OS-level sandbox.
- Git-managed release promotion requires a clean repository and unchanged approved baseline; conflicting or advanced target branches are blocked for re-review.
- Passive DSH telemetry, automatic private-conversation ingestion, cross-platform runtime adapters, hosted registry/dashboard, background scheduler, and multi-user permission service are not implemented or claimed.
- Autonomous approval or release is not supported.
