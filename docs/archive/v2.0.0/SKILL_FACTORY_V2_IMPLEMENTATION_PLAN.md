# Skill Factory v2.0 — Implementation Plan and Work Breakdown

This document is the original implementation work breakdown for the v2.0 target. The delivered package now implements a substantial subset; consult `IMPLEMENTED_CAPABILITIES.md`, `SKILL_FACTORY_V2_ACCEPTANCE_CRITERIA.md`, and `BUILD_STATUS.md` for the verified completion state and remaining gaps.

## Priority legend
- **P0:** safety/data integrity; required before broad use.
- **P1:** core lifecycle and feedback functionality.
- **P2:** quality, usability, and reporting improvements.
- **P3:** optional future capability.

## Workstream A — Filesystem and discovery

| ID | Priority | Implementation | Done when |
|---|---|---|---|
| A1 | P0 | Default user root is `Path.home()/.agents/skills`; project root is `<project>/.agents/skills` | Windows path resolves to the user's `.agents/skills` and project `.agents/skills` |
| A2 | P0 | Inventory records `scope=user/project/custom`, absolute path, provider, hash, and scan time | Every discovered item has a traceable source location |
| A3 | P1 | Duplicate-name and potential shadowing report | No claim about runtime precedence without a runtime test |
| A4 | P1 | Root configuration and explicit custom roots | Custom roots are visible and never silently scanned |
| A5 | P2 | Reconciliation report for missing/changed/relocated source | External changes are detected without modifying source |

## Workstream B — Domain model and registry

| ID | Priority | Implementation | Done when |
|---|---|---|---|
| B1 | P0 | Stable LogicalSkill ID separated from SourceLocation | One logical Skill can have multiple observed locations |
| B2 | P0 | Immutable SkillVersion with content hash | Existing snapshots cannot be silently rewritten |
| B3 | P0 | Explicit schema versions and migrations | v1.2 records migrate with counts/hashes preserved |
| B4 | P1 | Separate Candidate, Proposal, Evaluation, Approval, Release records | Each object has a stable ID and linked evidence |
| B5 | P1 | Append-only lifecycle events | Every transition records actor, reason, timestamp, object references |

## Workstream C — Creation and evaluation

| ID | Priority | Implementation | Done when |
|---|---|---|---|
| C1 | P1 | Creation brief template: task, audience, triggers, exclusions, examples, outputs, success criteria | New Skill has an explicit testable brief |
| C2 | P1 | Positive/negative/boundary case set | Every major workflow has representative cases |
| C3 | P1 | Architecture decision record | One-vs-many Skill and Prompt/Script/Tool rationale is recorded |
| C4 | P1 | Dimensioned evaluation report | Static, trigger, behavior, boundary, regression, safety are separate |
| C5 | P2 | Reusable regression suite per Skill | Candidate runs against baseline cases and reports deltas |

## Workstream D — Managed Skill feedback flywheel

| ID | Priority | Implementation | Done when |
|---|---|---|---|
| D1 | P0 | Feedback schema v2: subject type/id, exact version, optional run ID, outcome, category, summary, evidence type | Skill and Factory feedback can be distinguished |
| D2 | P1 | Feedback intake from explicit user reports and test results | No silent transcript collection |
| D3 | P1 | Deterministic aggregation by subject/version/category/outcome | Report shows counts, examples, recency, and evidence links |
| D4 | P1 | Proposal lifecycle | Proposal contains problem, evidence, expected benefit, risk, and test plan |
| D5 | P1 | Proposal-to-candidate link | Candidate records exact base version/hash and proposal ID |
| D6 | P1 | Post-release review | Proposal's target issue is checked after release where evidence exists |

## Workstream E — Factory self-improvement flywheel

| ID | Priority | Implementation | Done when |
|---|---|---|---|
| E1 | P0 | Factory is a protected subject with its own version/hash | Factory data is not mixed with managed Skill records |
| E2 | P1 | Factory-specific feedback categories and event stream | Operational issues are recorded separately |
| E3 | P1 | Self-improvement proposal/candidate workflow | Candidate is built in a separate working copy or Git branch |
| E4 | P0 | Protected self-upgrade gate | Active Factory cannot self-overwrite or self-approve |
| E5 | P0 | Factory test and rollback procedure | Upgrade is blocked if tests fail; rollback is tested |
| E6 | P2 | Factory health report | Reports recurring issues and trend evidence without auto-modifying source |

## Workstream F — Approval, release, and audit

| ID | Priority | Implementation | Done when |
|---|---|---|---|
| F1 | P0 | Approval bound to candidate hash + diff hash + destination | Any post-approval change invalidates approval |
| F2 | P0 | Source baseline reconciliation before release | External source changes block release |
| F3 | P0 | Explicit user confirmation at release boundary | No automatic publish from test success |
| F4 | P1 | Post-copy hash verification | Release status is verified only after destination hash matches |
| F5 | P1 | Backup and rollback metadata | Prior version can be restored and verified |

## Workstream G — Test, packaging, and documentation

| ID | Priority | Implementation | Done when |
|---|---|---|---|
| G1 | P0 | Unit tests for path resolution, scope classification, migration, hash binding, approval invalidation | Safety-critical behavior is regression tested |
| G2 | P1 | Integration tests using temporary user/project roots | No test writes to real user Skill directories |
| G3 | P1 | Test labels for static/fixture/human/live evidence | Reports cannot imply fixture == live runtime |
| G4 | P1 | README install and upgrade guidance for `.agents/skills` | Default matches actual user convention |
| G5 | P2 | Human-readable lifecycle and feedback reports | User can inspect why a change was proposed and released |

## Recommended build order

1. **P0 safety and path foundation:** A1, A2, B1-B3, D1, E1, E4, F1-F3, G1.
2. **Managed Skill flywheel:** C1-C4, D2-D5, B4-B5.
3. **Evidence and release maturity:** C5, D6, F4-F5, G2-G3.
4. **Factory self-improvement:** E2-E5, then E6.
5. **v2.0 usability:** A3-A5, G4-G5, reports and optional UI evaluation.

## Scope control

Do not build a multi-platform conversion engine, hosted service, web dashboard, or autonomous live Agent test runner before the filesystem, registry, feedback, candidate, and approval contracts are stable. Those are optional extensions, not prerequisites for the core product.
