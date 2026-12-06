# Architecture Decision Records

## ADR-001 — DSH-first, filesystem-first product

**Decision:** DSH is the primary host. User and project `.agents/skills` are canonical Skill roots.  
**Reason:** This matches the user's actual workflow and allows the same Skill files to be reused by compatible Agents without maintaining platform-specific copies.  
**Consequence:** Runtime-specific compatibility is checked only when needed; cross-platform conversion is not a core subsystem.

## ADR-002 — Skill Factory remains Skill-native

**Decision:** Keep `SKILL.md + workflows + references + templates + schemas + Python scripts`.  
**Reason:** The existing v1.2 package already uses this structure and DSH is the primary operating environment.  
**Consequence:** Do not introduce a web service or microservice architecture as a prerequisite.

## ADR-003 — Two separately governed feedback evolution loops

**Decision:** Keep the user-Skill feedback/evolution loop separate from the privileged Factory self-maintenance loop. They may reuse low-level record and analysis mechanisms, but they have distinct subjects, candidate paths, approvals, and release targets.  
**Reason:** Factory must learn from its own operation without allowing ordinary Skill workflows to bypass Factory release protection.  
**Consequence:** Factory self-upgrade remains isolated and requires its own tests, human approval, backup, and rollback.

## ADR-004 — Candidate-first and hash-bound release

**Decision:** All modifications occur in isolated candidates. Approval binds the exact candidate hash, diff hash, and destination.  
**Reason:** Prevent stale approval, accidental overwrite, and unnoticed external edits.  
**Consequence:** Any content change after approval invalidates approval and requires re-review.

## ADR-005 — Evidence classes are explicit

**Decision:** Static checks, fixture tests, human review, and live runtime tests are reported separately.  
**Reason:** The current fixture evaluator does not invoke a live DSH Agent.  
**Consequence:** No generic quality score may conceal the evidence source or imply unverified runtime compatibility.

## ADR-006 — Creator hands off to an independent Skill Evolution

**Status:** Accepted; Creator and Evolution standalone packages, the combined Suite distribution, and explicit workspace migration are implemented on the v2.1.0 development branch. Windows + DSH acceptance remains outstanding.

**Decision:** Separate the one-time creation mission from the ongoing evolution mission:
- **Skill Creator** discovers a reusable need, decides whether a Skill is warranted, designs and builds a new Skill, validates it, obtains approval, publishes its initial version, and issues a compact Skill Handoff. Its mission ends at verified delivery.
- **Skill Evolution** observes an already-existing Skill over time, gathers available feedback, distinguishes likely root causes, diagnoses evidence-backed opportunities, proposes bounded changes, validates regressions, obtains approval, publishes approved versions, and observes outcomes.
- The two Skills own separate workflows and business records. They do not share a business Workspace or require one another at runtime.
- Their only defined lifecycle handoff is an optional, versioned Skill Handoff contract. The Evolution can also onboard Skills created elsewhere; Creator does not require the Evolution to be installed.
- Git, hashing, Worktrees, validators, approval checks, release, rollback, and audit primitives may be reused as low-level tools or libraries. This does not imply shared business state, a mandatory third Shared Skill, or an undeclared sibling-package dependency.

**Reason:** Creation has a finite acceptance point: a new Skill has been designed, tested, approved, and delivered. Ongoing evolution is a different operating responsibility driven by real-world observations and preservation of the Skill's established purpose. A shared workflow or workspace would couple two missions that should be independently usable.

**Consequences:**
- Creator owns creation-time requirements, architecture decisions, initial tests, initial release evidence, and the handoff record. It does not own routine post-release monitoring or iterative maintenance.
- The Evolution owns its own feedback intake, observations, diagnosis, proposals, regression evidence, approvals, release records, and outcome tracking.
- A handoff is descriptive metadata, not an authorization to inspect private runtime data, edit a source tree, or publish. The receiving workflow re-verifies identity, ownership, source path, repository state, baseline hash, and user authorization.
- Feedback is not automatically a Skill defect. The Evolution must distinguish instruction/design issues from user-input gaps, external-tool failures, and model/runtime execution failures.
- The Evolution must preserve the Skill's declared purpose. A material change of mission is a proposal to create a distinct Skill, not an ordinary improvement.
- No automatic telemetry or DSH inter-Skill invocation is assumed. Feedback sources must be explicitly available (user reports, supplied logs, tests, or documented runtime integrations).
- Factory self-maintenance remains a third, privileged concern and is not the user-Skill Evolution.
- Existing v2.1.0 Git-Native safety invariants remain unchanged.

See `docs/plans/creator-feedback-evolution-architecture.md` for the responsibility model, handoff contract, migration plan, and acceptance gates.


## ADR-007 — Git-native Skill Evolution with guarded direct edits

**Status:** Accepted and implemented in the local candidate CLI. Worktree is the default; opt-in in-place branch mode requires explicit live-checkout acknowledgment, clean baseline checks, a single Skill-scoped commit, commit/hash-bound approval, fast-forward release, and guarded revert.

**Decision:** For a Skill stored in a Git repository, Evolution edits the Skill's actual tracked files on a Git branch. The default is a Git Worktree created from the verified baseline; an explicitly authorized in-place branch workflow may be used when the worktree is clean and no active Agent is expected to read the changing files. A Worktree is another working directory of the same Git repository, not a second repository or a long-lived duplicate Skill.

**Reason:** Evolution's product responsibility is to improve the Skill itself. Git already supplies the authoritative history, branches, diffs, commits, and rollback foundation. A separate copied candidate package adds synchronization and deployment complexity without being necessary for version control.

**Guardrails:**
- Verify repository, Skill path, owner authorization, branch, clean/dirty state, and exact baseline before editing.
- Never discard uncommitted user changes, force-reset, overwrite unrelated files, or push without explicit authorization.
- Record Skill identity/path, baseline commit, working branch/worktree, changed paths, before/after hashes, diff, tests, approval, release commit, and rollback reference.
- Keep review and approval separate from editing. Approval binds the exact diff/content hash and destination; any subsequent change invalidates it.
- If the target is not a Git repository, explain the limitation and request authorization before initializing Git or offer a documented non-Git fallback.
- If a live Agent may concurrently read the Skill, prefer a Worktree and switch/update the live checkout only through an approved release step.

## ADR-008 — One shared architecture vocabulary for Creator and Evolution

**Status:** Accepted; shared standard and Creator integration added in this branch.

**Decision:** Creator and Evolution use one architecture standard and one set of layer names: metadata/triggers, `SKILL.md` instructions, references, scripts/tools, schemas/records, tests/evals, and runtime/environment assumptions. The canonical standard lives at `standards/skill-architecture.md`; each standalone Skill bundles the standard it needs inside its own directory.

**Reason:** A Skill should not be designed one way at creation and diagnosed using a different mental model during maintenance. Standalone installation must not depend on repository-root files.

**Consequences:** Creator makes the architecture decision before drafting. Evolution inspects all relevant layers before deciding whether a change belongs in one layer or several. Shared terminology does not require shared business records, a shared Workspace, or combined installation.

## ADR-009 — Evidence-driven layered validation

**Status:** Accepted.

**Decision:** Report four evidence levels independently: L1 static structure/metadata/references/schemas; L2 deterministic script and integration tests; L3 Agent trigger and behavior evaluations; L4 live-host installation, discovery, activation, permissions, and end-to-end tests.

**Reason:** Passing a lower-level test cannot establish behavior at a higher level. In particular, static checks and unit tests do not prove DSH Agent activation or live workflow success.

**Consequences:** Each Skill must state which levels were run, what they prove, what failed, and what remains unverified. A release claim must not imply evidence that was not collected.
