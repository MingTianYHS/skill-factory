# Create a Skill

Use this workflow for new Skills and substantial redesigns.

## Phase 1 — Capture intent
Record the task/job to be done, intended user, positive and negative triggers, expected inputs/outputs, quality criteria, constraints, reuse frequency, failure cost, external systems, permissions, and data sensitivity.

Do not generate files until the task boundary is sufficiently clear. Ask one focused clarification when a missing detail blocks architecture selection.

## Phase 2 — Extract reusable patterns
Separate stable repeated steps from incidental details. Identify shared entry/routing needs, distinct workflows and their coupling, domain-specific versus shared knowledge, deterministic operations versus semantic judgment, and external capabilities/permissions.

If the task is one-off or has no stable reusable pattern, recommend not creating a Skill.

## Phase 3 — Architecture decision
Read `workflows/architecture-decision.md` and `references/skill-decomposition.md`.
Record in `architecture-decision.md`:
- selected architecture and alternatives considered
- why one Skill or multiple Skills
- workflow and domain boundaries
- Prompt / Script / Tool allocation
- progressive-disclosure plan
- risks and unresolved runtime assumptions

Use complexity, tool, domain, and reuse inputs as signals, not a mechanical score.

## Phase 4 — Draft minimum viable structure
Keep `SKILL.md` focused on metadata, trigger guidance, core rules, routing, and essential workflow. Add only directories that solve an identified need. Do not create empty placeholder modules just because a template contains them.

## Phase 5 — Validate and evaluate
Run:
1. `python scripts/validate_skill.py --skill <candidate-skill-dir>`
2. `python scripts/validate_references.py --skill <candidate-skill-dir>`
3. `python scripts/validate_structure.py --skill <candidate-skill-dir>`
4. Trigger evaluation using positive, negative, and boundary prompts.
5. Behavior evaluation for each major workflow.
6. Regression tests for existing behavior when modifying an existing Skill.

The bundled fixture runner validates static assertions only. Live-agent evaluation requires a configured DSH adapter and must be reported separately.

## Phase 6 — Review
Present architecture rationale, file tree, changed files, test evidence, known gaps, and rollback plan. Wait for explicit approval before publishing.
