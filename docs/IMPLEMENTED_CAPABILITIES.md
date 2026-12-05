# Skill Factory 2.0.0 — implemented capabilities and boundaries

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

## Host Agent responsibilities

The DSH Agent performs semantic tasks: clarifying user intent, designing Skill architecture, writing and editing candidate content, interpreting feedback, deciding whether evidence is sufficient, and presenting changes for approval. The scripts do not pretend to replace those reasoning tasks.

## Not implemented

- Live DSH runtime execution adapter and automated trigger/behavior tests.
- Automatic ingestion of runtime telemetry or private conversation histories.
- Cross-platform Skill format conversion or runtime adapters.
- Web dashboard, hosted registry, background scheduler, or multi-user permission service.
- Autonomous approval or release.
