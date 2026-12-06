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
