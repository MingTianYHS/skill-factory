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
