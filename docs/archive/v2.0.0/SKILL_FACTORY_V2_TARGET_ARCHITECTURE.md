# Skill Factory v2.0 — Target Architecture

**Status:** Final target architecture and implementation contract  
**Baseline:** Skill Factory v1.2  
**Operating principle:** DSH-First · Filesystem-First · Skill-Native · AI Executes, Human Governs

## 1. Product definition

Skill Factory is a filesystem-first AI Agent Skill lifecycle engineering system. It creates, discovers, imports, validates, evaluates, versions, improves, and governs Skills stored in user-level and project-level `.agents/skills` directories.

It is not an Agent runtime, a plugin marketplace, a cross-platform deployment orchestrator, or a service that must run continuously. DSH is the primary host used to operate Skill Factory. Skills remain ordinary filesystem assets and should be reusable by any Agent that supports the same Skill convention and compatible runtime capabilities.

### Product promise

- Build reusable Skills from explicit requirements and examples.
- Manage Skills as versioned, traceable assets across user and project scopes.
- Evaluate structure, references, triggering, behavior, boundaries, and regressions with honest evidence labels.
- Turn feedback into evidence-backed optimization proposals and isolated candidates.
- Require explicit human approval for changes to protected/live Skill locations.
- Improve Skill Factory itself through a separate, protected self-improvement loop.

## 2. Architecture principles and non-goals

1. **DSH-First:** prioritize reliable discovery and workflows in the user's DSH environment. Do not claim live runtime integration until verified.
2. **Filesystem-First:** canonical live Skill locations are user-level and project-level `.agents/skills` directories.
3. **Skill-Native:** Skill Factory remains a Skill package: `SKILL.md`, workflows, references, templates, schemas, and local Python scripts.
4. **AI Executes, Human Governs:** AI may analyze, draft, test, compare, and recommend. Human approval is required before protected release operations.
5. **Immutable evidence:** evaluations and feedback refer to exact Skill versions/content hashes and, where available, run identifiers.
6. **Candidate isolation:** optimization never edits a live source in place; it works on an isolated candidate.
7. **Honest capability claims:** fixture checks are not live Agent tests; static heuristics are not security certification; a successful copy is not proof of runtime discovery.
8. **Local-first and proportionate:** Python + Markdown + JSON/JSONL + Git are sufficient initially. No microservices, message queues, Kubernetes, or always-on server are required.
9. **Two feedback loops, separate governance:** managed-Skill improvement and Factory self-improvement share engineering primitives but never share release authority or target identity.

### Explicit non-goals for v2.0

- Automatically converting Skills between every Agent vendor's proprietary format.
- Reproducing each Agent runtime's private catalog, precedence, or tool-execution internals.
- Automatically collecting complete Agent conversations or private user data.
- Executing arbitrary scripts bundled with imported Skills during discovery, import, audit, or evaluation.
- Automatically approving or publishing a candidate.

## 3. Skill storage and scope model

### Canonical scopes

| Scope | Default Windows path | Purpose |
|---|---|---|
| User | `%USERPROFILE%\.agents\skills` | Reusable Skills available across projects |
| Project | `<project-root>\.agents\skills` | Skills specific to one project |

On other operating systems, use the equivalent home-directory `.agents/skills` path and project-local `.agents/skills` path.

Project root resolution: nearest ancestor containing `.git`; if none exists, use the current working directory and show that fallback to the user. Custom roots must be explicit and recorded as custom locations.

### Scope rules

- A Skill's identity is not its directory path. The same logical Skill may be observed at more than one source location.
- A project Skill may intentionally shadow a user Skill with the same name in a host runtime. Skill Factory must report duplicate names and possible shadowing, but must not claim exact DSH precedence unless verified in that DSH installation.
- Discovery is read-only. Import creates a managed snapshot; it does not move or edit the source.
- Release destination is selected explicitly for every release: user scope, project scope, or another explicitly configured root.
- Project-specific Skills should not be silently promoted to user scope.

## 4. Logical architecture

```text
DSH Agent (primary host)
        |
        v
Skill Interface Layer
  SKILL.md / Workflows / References / Templates
        |
        v
AI Orchestration Layer
  Requirement Analyst / Architect / Builder
  Evaluator / Optimizer / Release Coordinator
        |
        v
Lifecycle Engineering Core
  Discovery / Import / Registry / Version
  Candidate / Diff / Evaluation / Proposal
  Approval / Release / Reconciliation
        |
        +-------------------------------+
        |                               |
        v                               v
Feedback & Improvement             Engineering Execution
  Managed Skill Flywheel             Python scripts
  Factory Self-Improvement            Validators / Test runner
  Evidence / Trend analysis           Hash / Git / Diff
        |                               |
        +---------------+---------------+
                        v
                Local Data & Assets
  User .agents/skills / Project .agents/skills
  Managed snapshots / Registry / Event log
  Feedback / Evaluations / Proposals / Reports
```

### Layer responsibilities

**A. Skill Interface Layer**
- `SKILL.md` is the single entry point and routing contract.
- Workflows define repeatable human/AI procedures.
- References contain policy and design guidance loaded progressively.
- Templates standardize proposals, feedback, evaluation plans, and reports.

**B. AI Orchestration Layer**
- Requirement Analyst: clarify task, audience, trigger, exclusions, and success criteria.
- Skill Architect: decide one Skill vs multiple Skills and Prompt vs Script vs Tool boundaries.
- Skill Builder: draft Skill files and supporting resources.
- Skill Evaluator: plan and interpret static, fixture, and live tests.
- Skill Optimizer: diagnose evidence and create minimal candidate changes.
- Release Coordinator: prepare diff, risk, approval request, and release verification.

These are responsibility roles, not a requirement for six separate agents or models. Start with one orchestrated DSH workflow.

**C. Lifecycle Engineering Core**
- Deterministic scripts own filesystem inspection, hashing, copying, validation, diffs, JSON/JSONL records, and safe state transitions.
- AI owns semantic interpretation, requirement synthesis, architecture reasoning, and proposal drafting.
- The boundary between AI judgment and deterministic execution must be explicit.

**D. Feedback & Improvement Layer**
- Maintains two separate feedback streams and their respective proposals/candidates.
- Aggregates recurring evidence; a single anecdote may be recorded but should not automatically trigger an optimization.
- Tracks expected improvement and post-release outcome where evidence is available.

**E. Engineering Execution Layer**
- Static validators, reference checker, fixture evaluator, regression runner, hash/diff, and Git helper.
- Live DSH behavior tests are a separately configured future capability and must have a controlled environment and explicit permissions.

**F. Local Data & Assets Layer**
- User and project Skill roots are source-of-truth locations for released assets.
- Factory workspace stores managed snapshots and governance records.
- Keep personal feedback minimal and redacted; do not store full private conversations or secrets.

## 5. Lifecycle model

### Managed Skill lifecycle

```text
Discovered -> Imported -> Managed -> Candidate -> Evaluated
                                      |              |
                                      v              v
                                   Rejected       Approved -> Released
                                      ^                         |
                                      |                         v
                                      +-------------------- Maintained
```

`external_change`, `failed`, and `archived` are explicit reconciliation/exception states. A transition records actor, timestamp, reason, and linked object IDs.

### Separate object states

Do not overload one `status` field to represent all concepts:
- Skill lifecycle state: discovered/imported/managed/archived.
- Candidate state: draft/ready/evaluated/rejected/approved/released.
- Evaluation state: passed/failed/blocked/not_run, plus evidence type.
- Proposal state: draft/under_review/accepted/rejected/superseded.
- Release state: prepared/approved/published/verified/failed/rolled_back.

Approval is bound to an exact candidate hash, exact destination, and exact diff. Any change after approval invalidates that approval.

## 6. Canonical domain model

| Object | Required identity / key fields | Purpose |
|---|---|---|
| LogicalSkill | `skill_id`, `name`, `scope_policy` | Stable identity independent of source path |
| SourceLocation | `location_id`, `skill_id`, `scope`, `path`, `observed_hash` | One observed user/project/custom location |
| SkillVersion | `version_id`, `skill_id`, `content_hash`, `snapshot_path`, `created_at` | Immutable managed content snapshot |
| RunRecord | `run_id`, `subject_type`, `subject_id`, `version_id`, `task_ref`, `evidence_type` | Optional minimal execution context |
| Feedback | `feedback_id`, `subject_type`, `subject_id`, `version_id`, `run_id`, `outcome`, `category`, `summary` | Redacted observation linked to exact subject/version |
| Evaluation | `evaluation_id`, `subject_id`, `version_id/candidate_id`, `content_hash`, `test_set_id`, `evidence_type`, `result` | Reproducible quality evidence |
| Proposal | `proposal_id`, `subject_type`, `subject_id`, `base_version_id`, `evidence_refs`, `change_rationale`, `risk`, `test_plan` | Explainable proposed change |
| Candidate | `candidate_id`, `proposal_id`, `base_hash`, `candidate_hash`, `content_path`, `state` | Isolated working copy |
| Approval | `approval_id`, `candidate_id`, `candidate_hash`, `destination`, `diff_hash`, `approver`, `decision` | Human authorization for exact change |
| Release | `release_id`, `candidate_id`, `approval_id`, `destination`, `published_hash`, `verification` | Auditable publish result |
| FactoryBuild | `factory_version_id`, `content_hash`, `self_change_proposal_id` | Factory itself as a protected managed subject |

`subject_type` is `skill` or `factory`. This is the key distinction that allows shared feedback infrastructure without mixing the two flywheels.

## 7. The two feedback flywheels

### Flywheel A — managed Skill creation and continuous improvement

```text
Requirement + examples
  -> Architecture decision
  -> Draft Skill
  -> Static / trigger / behavior / boundary evaluation
  -> Human review and release
  -> Real usage and explicit feedback
  -> Feedback triage and pattern analysis
  -> Optimization proposal
  -> Isolated candidate
  -> Regression + targeted evaluation
  -> Human approval
  -> Release and outcome observation
  -> next iteration
```

Required capabilities:
1. Creation captures intended users, positive/negative triggers, inputs/outputs, exclusions, success criteria, constraints, and representative examples.
2. Evaluation separates structure, references, trigger quality, behavior, boundary handling, regression, and safety review.
3. Feedback is linked to the exact Skill version and run ID where available. If run ID is unavailable, mark it as manually reported; do not fabricate one.
4. Analysis groups repeated patterns by Skill/version/category/outcome and preserves individual evidence references.
5. Optimizer creates a proposal; it does not edit live source.
6. Candidate is compared with the exact baseline, evaluated, reviewed, and explicitly approved.
7. Post-release observation checks whether the target failure mode improved and whether regressions appeared.

### Flywheel B — Skill Factory self-improvement

```text
Factory used to create/manage Skills
  -> Factory run feedback and operational events
  -> Factory-specific issue analysis
  -> Factory improvement proposal
  -> isolated Factory candidate / branch
  -> Factory test suite + regression + self-check
  -> independent human review
  -> explicit Factory upgrade approval
  -> release new Factory version
  -> observe new-version outcomes
  -> next iteration
```

Factory feedback categories include: discovery_gap, workflow_ambiguity, creation_quality, evaluation_gap, script_bug, data_integrity, safety_guardrail, release_usability, documentation_gap, and other.

### Isolation and anti-recursion rules
- Factory feedback records use `subject_type=factory`; ordinary Skill feedback uses `subject_type=skill`.
- A Factory self-change must not use the normal managed-Skill release path to bypass Factory protection.
- The currently running Factory installation is never overwritten by its own workflow.
- Self-improvement produces a candidate in a separate working copy or Git branch.
- A self-change must pass the Factory's own tests plus targeted regression tests; critical safety, data-integrity, and approval code receives mandatory human review.
- Factory release requires a human-approved upgrade package and a verified rollback path.
- The Factory cannot modify its own approval records or mark its own proposal approved.

## 8. Feedback quality and privacy policy

- Record concise, redacted summaries, not full transcripts.
- Do not collect feedback silently. Use explicit user input, test outcomes, or configured/authorized telemetry.
- Never record passwords, API keys, tokens, private credentials, or unnecessary personal information.
- Distinguish observed facts, user opinion, AI inference, and test evidence.
- Record confidence and evidence type; do not treat a self-reported success as a measured success rate.
- Repeated patterns should be evaluated with sample size and recency context; avoid overfitting to one report.
- Permit feedback correction/supersession and document retention/export policy before adding automated collection.

## 9. Evaluation model

Evaluation dimensions:
- Static: required files, frontmatter, naming, structure, references.
- Trigger: positive, negative, and boundary prompts; whether the Skill should activate.
- Behavior: task-specific expected outcomes and constraints.
- Boundary: refusal, exclusions, missing inputs, ambiguous requests, and escalation behavior.
- Regression: previously passing examples remain passing.
- Safety: untrusted content handling, permissions, secrets, destructive operations, and data minimization.
- Runtime: only when an explicitly configured live DSH adapter and controlled test environment exist.

Every report states its evidence class: `static`, `fixture`, `human_review`, or `live_runtime`. Never combine them into an unlabeled generic pass score. A fixture result is not evidence of live DSH behavior.

## 10. Workspace and repository layout

```text
skill-factory/
  SKILL.md
  README.md
  BUILD_STATUS.md
  workflows/
  references/
  templates/
  schemas/
  scripts/
  tests/
  docs/
  workspace/                 # local runtime data; normally excluded from Git
    inventory/
    managed/
    candidates/
    registry/
    feedback/
      skills.jsonl
      factory.jsonl
    evaluations/
    proposals/
      skills/
      factory/
    reports/
    releases/
```

Keep Factory source/version history separate from managed Skill data. The Factory package may be installed in the user's `.agents/skills/skill-factory` directory, while workspace data should live in a clearly configured local data directory so reinstalling/upgrading the Skill does not overwrite records.

## 11. CLI / script contract (target)

The exact command names may evolve, but commands should follow these responsibilities:

| Capability | Target command | Safety contract |
|---|---|---|
| Discover | `discover_skills.py --include-standard-roots` | Read-only; report scope and duplicates |
| Import | `import_skill.py` | Copy only from explicit allowed roots |
| Validate | `validate_skill.py`, `validate_references.py`, `validate_structure.py` | No execution of imported scripts |
| Record Skill feedback | `record_feedback.py --subject-type skill` | Redacted, exact version, run ID if available |
| Record Factory feedback | `record_feedback.py --subject-type factory` | Separate stream and Factory version |
| Analyze feedback | `analyze_feedback.py --subject-type ...` | Aggregate evidence; no mutation of Skill files |
| Draft proposal | `proposal.py create ...` | Proposal only; no approval |
| Create candidate | `candidate.py create ...` | Immutable base; isolated copy |
| Evaluate | `run_evaluations.py` | Bind result to exact candidate hash and evidence type |
| Approve | `approval.py record ...` | Human action; exact hash/diff/destination |
| Release | `release.py publish ...` | Verify approval and hashes; no implicit overwrite |
| Factory self-check | `factory_check.py` | Run package tests and safety checks |
| Factory upgrade | `factory_upgrade.py` | Separate candidate, approval, backup, verification, rollback |

Commands not yet implemented must be documented as target interfaces, not advertised as existing features.

## 12. Implementation roadmap

### Phase 0 — Architecture and safety baseline
- Freeze this target architecture and object vocabulary.
- Confirm user/project root discovery behavior on the actual Windows + DSH installation.
- Separate Factory source code from runtime workspace data.
- Add regression tests for existing v1.2 behavior before refactoring.

### Phase 1 — v1.3 filesystem and domain foundation
- Make `.agents/skills` the default user/project discovery and install convention.
- Make scope visible in inventory: user/project/custom; preserve source path and observed hash.
- Introduce stable `LogicalSkill` identity separate from `SourceLocation`.
- Add schema versions and migration tooling for current registry and feedback records.
- Preserve current import/candidate/hash safeguards.

### Phase 2 — v1.4 creation and managed-Skill flywheel
- Strengthen creation workflow and reusable positive/negative/boundary test case templates.
- Expand feedback schema and link feedback to exact version, run, and evaluation evidence.
- Add deterministic feedback aggregation and triage reports.
- Add Proposal records and proposal-to-candidate linking.
- Keep optimization as candidate-only; human approval remains mandatory.

### Phase 3 — v1.5 evaluation and evidence quality
- Add evaluation test-set identity, evidence type, dimension-level results, and regression linkage.
- Improve fixture runner and test report formats.
- Add optional manual live-test protocol for DSH; do not claim automated live execution until adapter is built and verified.
- Add post-release outcome review against the proposal's expected improvement.

### Phase 4 — v1.6 Factory self-improvement
- Register Factory as `subject_type=factory` with its own versions and hashes.
- Add Factory-specific feedback stream and issue categories.
- Add isolated self-improvement proposal/candidate workflow.
- Add Factory test suite, protected files, approval records, backup and rollback procedure.
- Prevent self-approval and in-place self-overwrite.

### Phase 5 — v2.0 integrated lifecycle product
- Unified dashboard/reporting over scopes, versions, feedback, evaluations, proposals, candidates, and releases.
- Two operational flywheels with separate metrics and permissions.
- End-to-end traceability from requirement/feedback to proposal, candidate, evaluation, approval, and release.
- Optional lightweight UI only if CLI + DSH workflow prove insufficient.

## 13. Migration from v1.2

1. Back up the entire existing Factory folder and `workspace/` before any migration.
2. Preserve existing Skill IDs, source paths, hashes, and event logs.
3. Convert existing feedback entries to `subject_type=skill`; mark missing evidence fields as unknown rather than inventing values.
4. Add source scope classification from the observed path; use `custom` when it cannot be safely inferred.
5. Do not automatically move or rewrite user/project Skills during migration.
6. Keep existing baseline and candidate snapshots immutable.
7. Register Factory itself as a separate protected subject only after its own baseline hash and test result are recorded.
8. Validate migrated record counts and hashes before switching the active installation.

## 14. Release gates for v2.0

A v2.0 release is acceptable only when:
- User and project `.agents/skills` discovery is tested on Windows and a non-Windows environment.
- Duplicate names and potential shadowing are reported without inventing runtime precedence.
- Registry migration preserves IDs, hashes, and event history.
- Feedback can be recorded separately for Skill and Factory subjects.
- Feedback analysis produces traceable evidence summaries and does not modify source assets.
- Proposals, candidates, evaluations, approvals, and releases are linked by stable IDs and exact hashes.
- Candidate mutation after approval invalidates the approval.
- Live source hash changes block release pending reconciliation.
- Factory self-improvement cannot overwrite the active Factory or self-approve.
- Rollback is tested on a disposable fixture installation.
- Tests clearly label static, fixture, human-review, and live-runtime evidence.
- Documentation accurately states implemented, partial, and unimplemented capabilities.

## 15. Final architectural decision

Skill Factory remains a DSH-operated, Skill-native, filesystem-first lifecycle engineering system. Its central responsibility is the lifecycle and continuous improvement of Skills stored in user/project `.agents/skills` roots. Cross-platform runtime conversion is not a core v2.0 requirement; compatibility checks are added only when a concrete need and verified runtime contract exist.

The product has two first-class, separately governed feedback flywheels: one for managed Skills and one for Skill Factory itself. Both are evidence-driven, candidate-based, hash-bound, auditable, and human-approved at release.
