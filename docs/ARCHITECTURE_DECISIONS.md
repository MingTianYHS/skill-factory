# Architecture Decision Records

## ADR-001 — DSH-first, filesystem-first product

**Decision:** DSH is the primary host. User and project `.agents/skills` are canonical Skill roots.  
**Reason:** This matches the user's actual workflow and allows the same Skill files to be reused by compatible Agents without maintaining platform-specific copies.  
**Consequence:** Runtime-specific compatibility is checked only when needed; cross-platform conversion is not a core subsystem.

## ADR-002 — Skill Factory remains Skill-native

**Decision:** Keep `SKILL.md + workflows + references + templates + schemas + Python scripts`.  
**Reason:** The existing v1.2 package already uses this structure and DSH is the primary operating environment.  
**Consequence:** Do not introduce a web service or microservice architecture as a prerequisite.

## ADR-003 — Two separately governed feedback flywheels

**Decision:** Build one flywheel for managed Skills and one for Factory self-improvement. Both share record/analysis primitives but use distinct subject types, feedback streams, candidate paths, approvals, and release targets.  
**Reason:** Factory must learn from its own operation without allowing ordinary Skill workflows to bypass Factory release protection.  
**Consequence:** Factory self-upgrade is a privileged, isolated workflow with mandatory tests, human approval, backup, and rollback.

## ADR-004 — Candidate-first and hash-bound release

**Decision:** All modifications occur in isolated candidates. Approval binds the exact candidate hash, diff hash, and destination.  
**Reason:** Prevent stale approval, accidental overwrite, and unnoticed external edits.  
**Consequence:** Any content change after approval invalidates approval and requires re-review.

## ADR-005 — Evidence classes are explicit

**Decision:** Static checks, fixture tests, human review, and live runtime tests are reported separately.  
**Reason:** The current v1.2 fixture evaluator does not invoke a live DSH Agent.  
**Consequence:** No generic quality score may conceal the evidence source or imply unverified runtime compatibility.


## ADR-006 — Separate Skill creation from Skill improvement

**Status:** Accepted; implementation is staged behind the v2.1.0 Git-Native foundation.

**Decision:** Provide two independently invocable Skills: Skill Creator for producing new Skills from reusable needs, and Skill Improver for diagnosing and improving existing Skills. Both use one shared lifecycle implementation for discovery, snapshots, candidates, validation, approval, Git release, rollback, and audit records.

**Reason:** Creation and improvement have different baselines, risks, and acceptance criteria. Creation is judged by requirement coverage and the quality of a new package. Improvement is judged by resolving a specific issue while preserving established behavior and passing regression tests.

**Consequences:**
- Creator must not overwrite an existing Skill or mutate a Skill used only as a reference.
- Improver must establish the exact baseline, define acceptance/regression tests before editing, and prefer minimal evidence-backed changes over rewrites.
- Factory self-improvement remains a separate privileged maintenance workflow; it is not the user-facing Skill Improver.
- Shared lifecycle code is canonical and maintained once. Independently installable artifacts must not rely on undeclared sibling directories; packaging must include or explicitly depend on a versioned shared runtime.
- Existing v2.1.0 Git-Native behavior and Workspace records remain compatible during migration.
- The split is not production-complete until independent installation, migration rehearsal, Windows/Linux CI, and real Windows + DSH acceptance pass.

See `docs/plans/creator-improver-separation.md` for the responsibility matrix, package proposal, migration phases, invariants, and definition of done.
