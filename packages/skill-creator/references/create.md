# Create a new Skill

1. **Capture the need.** Record the user's goal, intended users, task context, expected outcome, repeat frequency, positive and negative triggers, inputs, outputs, quality criteria, constraints, permissions, data sensitivity, and failure cost.
2. **Clarify only blockers.** Ask one focused question when a missing fact prevents a sound architecture or safety decision. Record assumptions for non-blocking gaps.
3. **Validate reusability.** Separate stable repeatable steps from incidental details. If no reusable pattern exists, recommend not creating a Skill.
4. **Define the mission boundary.** State purpose, in-scope tasks, exclusions, ownership, and expected maintenance lifecycle. This becomes the preservation boundary for future Evolution.
5. **Complete the architecture decision before drafting.** Follow `architecture-decision.md` and the shared `skill-architecture-standard.md`. Decide trigger boundaries, cohesion, one-vs-many Skills, Prompt/reference/script/tool allocation, dependencies, and environment.
6. **Design the package.** Specify the directory tree and each file's responsibility. Ensure the Skill is self-contained when independently installed; do not rely on undeclared repository-root or sibling-package files.
7. **Define verification before implementation.** Create positive, negative, boundary, and representative behavior cases. Separate L1 static, L2 deterministic, L3 Agent-behavior, and L4 live-host evidence.
8. **Draft the minimum useful package.** Write a focused `SKILL.md`; add only necessary references, scripts, schemas, tests/evals, and assets. Keep semantic judgment in instructions and deterministic operations in tested scripts.
9. **Validate the result.** Check metadata, structure, local references, schema validity, script syntax/tests, trigger selection, representative behavior, and safety assumptions as applicable.
10. **Review and deliver.** Present the architecture rationale, tree, candidate diff, evidence classes, failures, risks, limitations, dependencies, and rollback plan. Wait for explicit approval of the exact candidate and destination before release.
11. **Verify delivery.** Confirm the published files and destination after the release operation. Report only evidence actually observed.

Never use this workflow to modify the source Skill used as a reference. For ongoing maintenance of an existing Skill, route to Skill Evolution.
