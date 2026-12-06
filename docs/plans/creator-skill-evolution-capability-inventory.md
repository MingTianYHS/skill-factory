# Current capability inventory for Creator / Skill Evolution split

**Snapshot ref:** `feature/git-native-v2.1.0` at `cc020f7aeaee7bb33e8ae5ea705e7f68980290e5`.  
**Purpose:** classify current capabilities by business owner and record implementation status. The Evolution now has a self-contained package builder/installer for its manual-operation prototype; this is not a claim of production readiness or passive telemetry.

Legend: **Creator**, **Skill Evolution**, **Reusable low-level tooling**, **Factory-only**, **Compatibility/transition**.

## 1. User-facing entry point and workflows

| Current path | Target owner | Notes |
|---|---|---|
| Root `SKILL.md` | Compatibility/transition | Existing Factory entry point remains until package installation and upgrade semantics are tested. |
| `workflows/create.md`, `workflows/architecture-decision.md` | Creator | Finite need discovery, architecture, authoring, validation, initial release, handoff. |
| `workflows/optimize.md`, `workflows/audit.md` | Skill Evolution | Existing Skill inspection, diagnosis, bounded improvement; audit remains read-only. |
| `workflows/evaluate.md` | Reusable low-level tooling / compatibility | Generic evaluation mechanics; acceptance criteria are owned by the caller. |
| `workflows/discovery.md`, `workflows/import.md` | Reusable low-level tooling | Read-only identification and safe baseline registration. |
| `workflows/feedback-maintain.md` | Compatibility/transition | Mixed legacy workflow becomes a router only; new user-Skill loop belongs to Evolution, Factory maintenance stays separate. |
| `workflows/factory-self-improvement.md` | Factory-only | Privileged Factory source maintenance; never route as user Skill evolution. |

## 2. References and policies

| Current path | Target owner | Notes |
|---|---|---|
| `references/optimization-policy.md` | Skill Evolution | Evidence-backed minimal change and preservation of established behavior. |
| `references/quality-rubric.md` | Reusable low-level guidance | Common quality dimensions; task-specific acceptance remains caller-owned. |
| `references/testing-methodology.md`, `references/testing-policy.md` | Reusable low-level guidance | Test design and evidence classification. |
| `references/trigger-design.md` | Creator + Evolution | Creator authors triggers; Evolution tests trigger regressions. Reuse as guidance, not shared business state. |
| `references/skill-decomposition.md`, `references/skill-design-principles.md` | Creator | New-Skill architecture; Evolution may consult read-only when diagnosing. |
| `references/skill-engineering-principles.md`, `references/skill-structure-standards.md` | Reusable low-level guidance | Cross-cutting engineering conventions and package standards. |
| `references/progressive-disclosure.md`, `references/prompt-vs-script.md` | Creator + Evolution | Reusable design guidance; no runtime coupling implied. |
| `references/reference-management.md`, `references/security-policy.md`, `references/versioning-policy.md` | Reusable low-level guidance | Common safety and maintenance constraints. |

## 3. Scripts and deterministic tooling

| Current path | Target owner | Notes |
|---|---|---|
| `scripts/create_skill.py`, `scripts/analyze_complexity.py` | Creator | Scaffolding and architecture signals only; semantic design remains Agent work. |
| `scripts/discover_skills.py`, `scripts/dsh_roots.py`, `scripts/import_skill.py` | Reusable low-level tooling | Discovery, root resolution, safe import/baseline registration. |
| `scripts/registry.py` | Reusable mechanism; storage ownership TBD | Do not infer a shared business Workspace from the current central registry. Storage boundaries require explicit design. |
| `scripts/common.py` | Reusable low-level tooling | Hashing, traversal, validation primitives. |
| `scripts/candidate.py` | Reusable mechanism | Candidate mechanics; each caller owns its candidate purpose and business record. |
| `scripts/evaluate_candidate.py`, `scripts/run_evaluations.py` | Reusable mechanism | Execution framework; caller defines test intent and acceptance. |
| `scripts/validate_skill.py`, `scripts/validate_structure.py`, `scripts/validate_references.py` | Reusable low-level tooling | Deterministic validators. |
| `scripts/evolution_intake.py`, `scripts/evolution_triage.py`, `scripts/evolution_diagnose.py`, `scripts/evolution_proposal.py`, `scripts/evolution_candidate.py`, `scripts/package_feedback_evolution.py`, `scripts/install_feedback_evolution.py` | Skill Evolution | Canonical user-initiated intake, deterministic evidence gate, human-reviewed diagnosis, gated proposal, and Worktree lifecycle prototype. Runtime telemetry is not included. |
| `scripts/record_feedback.py`, `scripts/analyze_feedback.py` | Skill Evolution business capability with reusable mechanics | Feedback records and analysis serve the continuing user-Skill loop. Factory subject handling remains isolated. |
| `scripts/proposal_manager.py` | Skill Evolution | User-Skill diagnosis and improvement proposals; do not share proposal state with Creator by default. |
| `scripts/check_external_changes.py`, `scripts/version_manager.py`, `scripts/compare_versions.py` | Skill Evolution with reusable mechanisms | Existing-source integrity and immutable baseline/version operations. |
| `scripts/release_manager.py`, `scripts/git_release.py`, `scripts/git_ops.py` | Reusable low-level tooling | Approval, Git-native release, rollback, safe Git primitives; callers own their business decisions. |
| `scripts/factory_cycle.py`, `scripts/factory_git_cycle.py` | Factory-only | Protected Factory source candidate/upgrade workflow. |
| `scripts/git_manager.py`, `scripts/skills_git_manager.py`, `scripts/git_migration_check.py`, `scripts/migrate_manifest_v21.py` | Reusable low-level tooling | Repository governance and explicit migration; not a shared Skill business workflow. |
| `scripts/install_global.py` | Compatibility/transition | Current single-package installer. Rework only after each package's independent install/upgrade contract is specified. |

## 4. Data and schemas

| Current path / data | Target owner | Notes |
|---|---|---|
| `schemas/skill.schema.json` | Reusable low-level tooling | Canonical Skill metadata validation. |
| `schemas/feedback.schema.json`, `schemas/proposal.schema.json` | Skill Evolution / Factory-specific streams | Preserve legacy records; do not combine Factory and user-Skill business loops. |
| `schemas/skill-handoff.schema.json` | Boundary contract | Minimal descriptive handoff only; not a shared registry or permission token. |
| `workspace/inventory/` | Compatibility/transition | Existing discovery records; future ownership and storage resolution must be explicit. |
| `workspace/managed/` | Existing managed-Skill data; migration TBD | Preserve snapshots/candidates/releases; do not automatically move or reset. |
| `workspace/feedback/`, `workspace/analysis/` | Existing feedback/proposal history; migration TBD | Future Evolution-owned business records; preserve existing history during any migration. |
| `workspace/registry/` | Existing identity/audit records; migration TBD | Do not duplicate or relocate until data ownership and compatibility are tested. |
| `workspace/factory/` | Factory-only | Protected Factory candidates, approvals, backups, and lifecycle records. |

## 5. Feedback evidence-source status

| Evidence source | Available today | Acquisition | Boundary |
|---|---|---|---|
| User feedback | Yes, when reported | Explicit user input | Does not independently prove root cause |
| User-supplied run evidence | Yes, when supplied | User provides redacted excerpt/context | Covers only the supplied run/material |
| Git/repository state | On demand, with access | Explicit inspection | Does not show user satisfaction or unobserved runs |
| Tests/evaluations | When executed | Deliberate test run | Covers only represented fixtures/assertions |
| Human review | When performed | Reviewer inspection | Qualitative; not a runtime execution trace |
| Passive DSH runtime telemetry | Not verified | No current automatic source established | Do not claim or depend on it |

`schemas/evolution-observation.schema.json`, `schemas/evolution-triage.schema.json`, `schemas/evolution-diagnosis.schema.json`, `schemas/evolution-proposal.schema.json`, and `schemas/evolution-candidate.schema.json` define the Evolution record contracts. The new `scripts/evolution_intake.py` is the canonical manual intake prototype; `evolution_triage.py`, `evolution_diagnose.py`, `evolution_proposal.py`, and `evolution_candidate.py` implement the staged Evolution path. Existing `scripts/record_feedback.py` remains a legacy feedback recorder with its own required version/run identifiers and `workspace/feedback/feedback.jsonl` destination; it is not proof of a live runtime collector and is not yet the canonical standalone Evolution intake implementation.

## 6. Design risks before extraction

1. **Legacy storage ownership:** current Workspace paths are centralized. This does not mean the new Skills should share a business Workspace; migration must preserve old records and define new ownership deliberately.
2. **Independent package operation:** neither package may rely on the other's directory or undeclared sibling imports.
3. **Feedback evidence availability:** automatic runtime observation is not established. Specify real available sources and graceful manual intake.
4. **Root-cause attribution:** distinguish Skill defects from user input, external tools, host/model execution, and unknown causes.
5. **Handoff integrity:** Handoff records identify an initial baseline but never replace live hash verification or user authorization.
6. **Purpose preservation:** routine Evolution improvements cannot materially redefine the Skill's mission.
7. **Installer compatibility:** current installer targets one `skill-factory` directory. Do not change it until package install and upgrade semantics are tested.
8. **Factory isolation:** Factory maintenance stays on its own protected lifecycle.
9. **Trigger collision:** test positive, negative, and boundary examples independently for Creator and Evolution.

## 6. Extraction order

1. Freeze the mission boundary and Handoff contract.
2. Specify the two independent Skill entry points and triggers.
3. Identify which deterministic mechanisms can be reused without shared business state.
4. Design separate data ownership and package installation/upgrade behavior.
5. Add standalone-package and routing tests before moving scripts.
6. Migrate legacy data only through a dry-run, hash-verified, reversible procedure.
7. Complete Windows + DSH acceptance before production release.
