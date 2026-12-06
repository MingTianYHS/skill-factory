# Skill Creator / Skill Evolution architecture plan

**Status:** Accepted architecture direction; Creator and Evolution standalone packages, combined Suite distribution, and copy-only workspace migration are implemented on the development branch. Live DSH acceptance remains outstanding.  
**Target:** Post-v2.1.0 architecture evolution on `feature/git-native-v2.1.0`.  
**Compatibility baseline:** Existing v2.1.0 Git-Native release and repository-governance behavior remains authoritative.

## 1. Decision

Separate two different missions into independently invocable Skills:

- **Skill Creator** — a finite, creation-time process: discover a reusable need, design and build a new Skill, validate it, obtain approval, publish its initial version, and hand it off.
- **Skill Evolution** — a continuing, post-delivery process: observe an existing Skill's available outcomes, collect feedback, diagnose root causes, propose bounded improvements, validate regressions, obtain approval, release, and learn from subsequent outcomes.

Creator's mission ends when the new Skill is verified as delivered and its handoff record is produced. The Evolution does not need to have been installed for Creator to complete. The Evolution may independently onboard Skills created by other tools or people.

This is not a requirement for shared business workflows or a shared Workspace. It is also not a rewrite of the Git-Native foundation.

## 2. Lifecycle boundary

| Dimension | Skill Creator | Skill Evolution |
|---|---|---|
| Time horizon | Finite; ends at initial delivery | Ongoing; repeats while the Skill is maintained |
| Starting point | User need, task pattern, examples | Existing Skill and available observations/feedback |
| Baseline | New target; references are read-only | Exact existing source/version/hash |
| Main responsibility | Decide, design, construct, validate, deliver | Observe, diagnose, propose, improve, evaluate outcomes |
| Acceptance | Reusable need covered; package and representative behavior validated | Specific evidence-backed issue addressed; established behavior preserved |
| Output | Initial released Skill + optional Skill Handoff | New approved version, evidence, and next observation plan |
| Owned business data | Creation requirements, architecture rationale, initial test evidence, handoff | Feedback, observations, diagnoses, proposals, regression evidence, release/outcome history |

## 3. Creator owns

1. Clarify the need, intended users, trigger situations, exclusions, inputs, outputs, constraints, permissions, and failure cost.
2. Determine whether the task is a reusable pattern worth a Skill.
3. Analyze cohesion, task boundaries, workflow coupling, and the smallest suitable architecture.
4. Draft instructions, workflows, references, assets, schemas, and scripts.
5. Build positive, negative, and boundary trigger examples and representative behavior tests.
6. Validate the package and present architecture rationale, risks, evidence, and exact candidate diff.
7. Obtain approval for the exact candidate and destination, then publish the initial version.
8. Verify the release and emit a compact Skill Handoff when the user wants one or when the receiving maintenance process requires it.

Creator does not own routine feedback collection, ongoing outcome observation, or iterative maintenance after handoff. It never edits an existing Skill merely because that Skill was used as a read-only reference.

## 4. Skill Evolution owns

1. Establish the identity and ownership scope of an existing Skill; verify its current source and baseline.
2. Observe only evidence sources that are explicitly available: user feedback, supplied run notes/logs, tests, reviews, or documented integrations.
3. Record concise, redacted observations; do not assume automatic runtime telemetry exists.
4. Classify likely root cause before proposing a Skill edit:
   - Skill instruction/design/trigger gap
   - incomplete or ambiguous user input
   - external tool/service failure
   - model or host-runtime execution failure
   - insufficient evidence / unknown
5. Confirm reproducibility and separate facts from hypotheses. Frequency is a triage signal, not proof of causation.
6. Preserve the Skill's declared mission. If the requested change materially changes its purpose, recommend a new Skill rather than repurposing it.
7. Define acceptance and regression tests before editing; create an isolated candidate from the exact baseline.
8. Make the smallest evidence-backed change; run targeted tests and relevant regressions.
9. Present exact diffs, hashes, evidence classes, risks, and unresolved gaps; wait for approval of the exact candidate and destination.
10. Publish only the approved candidate through the existing safe release path, then observe whether the expected outcome improved.

The Evolution is not an unrestricted auto-rewriter. It does not self-approve, silently publish, or treat every failed run as a defect in the Skill.

## 5. Feedback evidence availability and intake

The current codebase does not establish passive DSH runtime telemetry. The Evolution's initial real-world input is therefore explicit user feedback and user-supplied, redacted run evidence. Repository/Git state can be inspected on demand when access is available; it describes source state, not user outcomes. Tests and evaluations produce evidence only for the fixtures and assertions actually run. Human review is a separate qualitative evidence class. A future runtime integration is a separate capability requiring a documented event contract, authorization, retention rules, and security/privacy review; it must not be implied by the existing `runtime` source enum.

Use `schemas/evolution-observation.schema.json` as the normalized, privacy-minimized observation contract. The staged prototype adds deterministic triage (`evolution_triage.py`), human-reviewed diagnosis (`evolution_diagnose.py`), gated draft proposals (`evolution_proposal.py`), and a Git Worktree/hash-bound candidate and release path (`evolution_candidate.py`). These tools do not add passive DSH telemetry; acceptance/regression evidence supplied to candidate evaluation remains human-attested unless a separately executed test harness produces machine evidence. Unknown version/run identifiers remain unknown rather than being invented. Store references to evidence artifacts, not raw conversations or private payloads. User satisfaction, expected outcomes, business context, and permission to inspect or change are user-provided facts, not inferable telemetry.

## 6. Minimal Skill Handoff contract

Handoff is an optional, versioned description of the delivered Skill, not a shared database or permission grant. The initial schema is `schemas/skill-handoff.schema.json`.

The contract should contain only what a future maintainer needs to identify and establish a baseline:
- schema version and handoff identifier
- Skill identity and name
- initial version and content hash
- source scope and source path
- repository URL and baseline commit when applicable
- declared purpose and expected behaviors
- initial validation evidence (test names and outcomes)
- known limitations and suggested observation signals
- creation timestamp

Do not include secrets, credentials, full conversations, private runtime payloads, or assumptions about access to telemetry. A receiving Evolution must re-check the live source and permissions; a handoff hash is a reference baseline, not proof that the source is unchanged today.

## 6. Independence and reuse model

- Creator and Evolution are independently invocable and independently useful.
- Neither package imports the other or relies on a sibling directory.
- The Evolution can onboard an externally created Skill without a Creator handoff; missing handoff fields are established through its own read-only inspection and user clarification.
- Creator can complete and release a Skill without invoking or installing the Evolution.
- Each package owns its own business records and workspace boundaries. Do not create a shared business Workspace merely to connect them.
- Low-level deterministic tools may be reused: Git command wrappers, path-boundary checks, content hashing, Worktree operations, validators, approval verification, release/revert, and audit primitives. Reuse may be implemented as library code or packaged copies; it must be explicit, versioned, and testable, not an undeclared runtime dependency.
- No mandatory third Shared Skill is introduced by this decision.

## 7. Factory maintenance is separate

The Factory's own source-code maintenance is not the user Skill Evolution. Keep `workflows/factory-self-improvement.md` and the protected Factory candidate/approval/release workflow separate.

The legacy `workflows/feedback-maintain.md` mixed user-Skill feedback, release operations, and Factory self-maintenance. During transition it must act only as a compatibility router; new user-Skill evolution guidance belongs to the Skill Evolution package, while Factory maintenance remains in its dedicated workflow.

## 8. Capability ownership inventory

See `docs/plans/creator-feedback-evolution-capability-inventory.md`. The inventory classifies current files as Creator, Skill Evolution, reusable low-level tooling, Factory-only, or compatibility/transition. It is an ownership map, not proof that code has already been extracted or that the new packages are independently installable.

## 9. Migration sequence

### Phase A — Freeze the boundary
- Record the finite Creator mission and continuing Evolution mission.
- Define the Skill Handoff schema and validation rules.
- Inventory current workflows, scripts, schemas, and Workspace records by business ownership.

### Phase B — Independent package specifications
- Give each package a focused entry point, workflow router, trigger examples, and explicit exclusions.
- Remove the implication that the two packages share business workflows or Workspace.
- State that Evolution may onboard Skills without Creator handoff and Creator may finish without Evolution.

### Phase C — Explicit low-level reuse
- Map the actual dependencies of candidate, validation, Git, approval, release, and rollback tooling.
- Reuse only deterministic mechanisms with explicit interfaces and versioning.
- Keep current CLI compatibility while package/runtime boundaries are tested.
- Do not extract a shared runtime solely to satisfy a presumed need for common business state.

### Phase D — Data and installation migration
- Design each package's data ownership and storage resolution independently.
- Preserve existing registries, snapshots, feedback, proposals, approvals, and release history during any future migration.
- Test each package in a clean installation root; test both installed together for path collisions, not for a shared business Workspace.
- Never automatically rewrite or delete a user's installed Skill directories.

### Phase E — Acceptance and release
- Keep existing Windows/Linux CI green.
- Test Creator and Evolution trigger boundaries independently.
- Verify standalone packaging and explicit low-level dependency behavior.
- Complete real Windows + DSH acceptance and representative migration rehearsal before production claims.

## 10. Non-negotiable invariants

1. No silent overwrite of an existing Skill.
2. No source edits during discovery, audit, diagnosis, or candidate preparation.
3. Approval binds the exact candidate and destination; edits invalidate approval.
4. No auto-approval or auto-publication.
5. No force-push, hard reset, or history rewrite in release/rollback.
6. Rollback preserves later unrelated work and feedback records.
7. No nested Git repository for project Skills.
8. No credentials, secrets, or full private conversations in records or commits.
9. Distinguish static, fixture, human-review, and live-host evidence.
10. Do not assume automatic telemetry or undocumented DSH APIs.
11. Do not let routine optimization silently change a Skill's declared purpose.
12. Keep Factory self-maintenance isolated from user-Skill evolution.

## 11. Definition of done

- Creator has a clear finite lifecycle ending in verified initial delivery and optional handoff.
- Skill Evolution has an independent ongoing observation-to-outcome loop.
- Handoff schema is documented and validated, with no secrets or private conversation payloads.
- Neither package depends on the other's runtime or business Workspace.
- Evolution can onboard Skills that have no Creator handoff.
- Creator can complete without Evolution.
- Low-level tool reuse has explicit interfaces and no sibling-path assumptions.
- Existing v2.1.0 Git-Native invariants and records remain intact.
- Windows/Linux CI, standalone packaging, migration rehearsal, and real Windows + DSH acceptance pass before production release.
