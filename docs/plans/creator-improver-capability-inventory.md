# Current capability inventory for Creator / Improver split

**Snapshot ref:** `feature/git-native-v2.1.0` at `b50ef99286b731ff41ced8bd1a4229ab5ea69173`.
**Purpose:** classify the current package before moving files. This is an ownership map, not a claim that the packages have already been split.

Legend: **Creator**, **Improver**, **Shared**, **Factory-only**, **Compatibility/transition**.

## 1. User-facing entry point and workflows

| Current path | Target owner | Notes |
|---|---|---|
| `SKILL.md` | Compatibility/transition | Current single entry point. Keep until two independent package entry points and install migration are tested. |
| `workflows/create.md` | Creator | New Skill requirement discovery, architecture, drafting, validation, review. |
| `workflows/architecture-decision.md` | Creator | New Skill decomposition decision. Reuse principles, but Creator owns the decision workflow. |
| `workflows/optimize.md` | Improver | Existing Skill diagnosis and evidence-backed changes. |
| `workflows/audit.md` | Improver | Audit is primarily an input to improvement; read-only and evidence-focused. |
| `workflows/evaluate.md` | Shared | Generic evaluation protocol; each Skill supplies its own test intent and acceptance criteria. |
| `workflows/discovery.md` | Shared | Read-only inventory and source identification. |
| `workflows/import.md` | Shared | Safe import and baseline registration, not creation or improvement by itself. |
| `workflows/feedback-maintain.md` | Split by responsibility | Feedback intake/analysis and release mechanics are shared; diagnosis and change proposal belong to Improver; Creator may use common release after creating a new package. |
| `workflows/factory-self-improvement.md` | Factory-only | Privileged Factory maintenance. Must not be renamed or routed as user Skill improvement. |

## 2. References and policies

| Current path | Target owner | Notes |
|---|---|---|
| `references/optimization-policy.md` | Improver | Minimal, evidence-backed change and preservation of known-good behavior. |
| `references/quality-rubric.md` | Shared | Common quality dimensions; criteria may be specialized per task. |
| `references/testing-methodology.md` | Shared | General test design principles. |
| `references/testing-policy.md` | Shared | Evidence and execution boundaries. |
| `references/trigger-design.md` | Creator + Improver | Creator authors triggers; Improver diagnoses and tests trigger regressions. Canonical source should be shared. |
| `references/skill-decomposition.md` | Creator | Architecture/decomposition guidance. |
| `references/skill-design-principles.md` | Creator | Design principles for new Skills; Improver may consult read-only. |
| `references/skill-engineering-principles.md` | Shared | Cross-lifecycle engineering principles. |
| `references/skill-structure-standards.md` | Shared | Common package format and validation rules. |
| `references/progressive-disclosure.md` | Creator + Improver | Shared canonical guidance for modular instructions and references. |
| `references/prompt-vs-script.md` | Creator + Improver | Shared canonical allocation guidance. |
| `references/reference-management.md` | Shared | Reference hygiene and local-link rules. |
| `references/security-policy.md` | Shared | Untrusted input, secrets, execution, and publication safety. |
| `references/versioning-policy.md` | Shared | Version and release policy. |

## 3. Scripts and deterministic tooling

| Current path | Target owner | Notes |
|---|---|---|
| `scripts/create_skill.py` | Creator | Scaffold only; semantic authoring remains Agent work. |
| `scripts/analyze_complexity.py` | Creator | Architecture signal, not an automatic architecture generator. |
| `scripts/discover_skills.py`, `scripts/dsh_roots.py` | Shared | Read-only discovery and root resolution. |
| `scripts/import_skill.py` | Shared | Safe import/baseline registration. |
| `scripts/registry.py` | Shared | Shared identity and record storage; verify schema compatibility before extraction. |
| `scripts/common.py` | Shared | Hashing, traversal, validation primitives. |
| `scripts/candidate.py` | Shared | Candidate mechanics; callers define whether candidate is new or an improvement. |
| `scripts/evaluate_candidate.py`, `scripts/run_evaluations.py` | Shared | Execution framework; Creator and Improver define different test suites. |
| `scripts/validate_skill.py`, `scripts/validate_structure.py`, `scripts/validate_references.py` | Shared | Deterministic validators. |
| `scripts/record_feedback.py`, `scripts/analyze_feedback.py` | Shared | Evidence intake and aggregation; interpretation/diagnosis belongs to Improver. |
| `scripts/proposal_manager.py` | Shared | Proposal records and state transitions. |
| `scripts/check_external_changes.py`, `scripts/version_manager.py`, `scripts/compare_versions.py` | Shared | Existing-source integrity and immutable version operations, chiefly invoked by Improver. |
| `scripts/release_manager.py`, `scripts/git_release.py`, `scripts/git_ops.py` | Shared | Approval, Git-native release, rollback, and safe Git primitives. |
| `scripts/factory_cycle.py`, `scripts/factory_git_cycle.py` | Factory-only | Protected Factory code candidate/upgrade workflow. |
| `scripts/git_manager.py`, `scripts/skills_git_manager.py`, `scripts/git_migration_check.py`, `scripts/migrate_manifest_v21.py` | Shared | Repository governance and migration. |
| `scripts/install_global.py` | Compatibility/transition | Current single-package installer. Must be redesigned only after standalone package and upgrade semantics are specified. |

## 4. Data and schemas

| Current path / data | Target owner | Notes |
|---|---|---|
| `schemas/skill.schema.json` | Shared | Canonical Skill metadata validation. |
| `schemas/feedback.schema.json` | Shared | Preserve feedback compatibility. |
| `schemas/proposal.schema.json` | Shared | Preserve proposal compatibility. |
| `workspace/inventory/` | Shared | Discovery records; inspect path ownership before multi-package install. |
| `workspace/managed/` | Shared | Existing managed Skill snapshots/candidates/releases must not be moved or reset by packaging. |
| `workspace/feedback/`, `workspace/analysis/` | Shared | Common evidence and proposal history. |
| `workspace/registry/` | Shared | Single identity/audit authority; avoid duplicate registries if both Skills installed. |
| `workspace/factory/` | Factory-only | Protected Factory candidates, approvals, backups, and lifecycle records. |

## 5. Design risks identified before extraction

1. **Shared workspace ownership:** two installed Skills must resolve one canonical workspace without relying on current working directory or undocumented DSH environment variables.
2. **Standalone packaging:** neither Skill may import a sibling package path that is absent when installed alone.
3. **Installer compatibility:** the current installer targets one `skill-factory` directory. A two-package installer/update flow must not overwrite either package or existing workspace.
4. **Command contracts:** existing scripts and CLI flags are user-facing compatibility surfaces. Extract shared code behind wrappers before renaming commands.
5. **Feedback semantics:** feedback aggregation is shared evidence infrastructure; only Improver should own the semantic diagnosis and decide what to change.
6. **Evaluation ownership:** common evaluator mechanics do not imply identical Creator and Improver acceptance suites.
7. **Factory maintenance:** `factory-self-improvement` remains isolated from the user-facing Improver workflow.
8. **Trigger collision:** the two Skills need explicit positive, negative, and boundary examples so a new-Skill request does not activate Improver and vice versa.

## 6. Extraction order

1. Freeze current behavior with existing CI and regression tests.
2. Specify Creator and Improver entry points and trigger suites without moving shared scripts.
3. Resolve workspace and packaging design with tests.
4. Extract shared Python code with compatibility wrappers.
5. Package and install each Skill independently in clean test roots.
6. Migrate existing user data through a dry-run, hash-verified procedure.
7. Complete Windows + DSH acceptance before production release.
