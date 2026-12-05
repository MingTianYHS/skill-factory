# Architecture Decision Workflow

## Inputs
Capture four primary dimensions:
- Complexity: simple / moderate / complex
- Tool requirements: none / some / extensive
- Domain cohesion: single / mixed
- Usage frequency: occasional / often / critical

Also inspect task boundaries, trigger overlap, workflow coupling, permission boundaries, data sensitivity, and failure cost.

## Decision rules
1. One-off task with low reuse: do not create a Skill.
2. Simple, cohesive task: one `SKILL.md`; avoid extra files.
3. Several steps but one cohesive task: one Skill with workflow files.
4. Large or specialized knowledge: add references by topic/domain and load them only when needed.
5. Deterministic repeated operations: add scripts with input validation and tests.
6. External-system access: use an available authorized Tool/API; do not imitate external access with prompt text.
7. Mixed domains do not automatically mean multiple Skills. Keep one entry Skill when intent, lifecycle, and routing are shared.
8. Split into independent Skills when trigger boundaries, permissions, owners, release cycles, or task lifecycles are materially different.
9. If many workflows share a common entry and rules, use one entry Skill plus modular workflows.
10. Prefer the smallest architecture that can be tested and maintained.

## Output
Write an `architecture-decision.md` containing inputs/assumptions, selected architecture, rejected alternatives, directory tree with rationale, Prompt/Script/Tool allocation, reference loading map, test plan, and unresolved runtime dependencies.

## Example: complex + some tools + mixed domains + often
Default recommendation: one modular entry Skill, multiple workflows, domain-scoped references, reusable prompts only where helpful, selective scripts for deterministic operations, and authorized tools for external capabilities. Split domains into independent Skills only if evidence shows independent triggers or governance boundaries.
