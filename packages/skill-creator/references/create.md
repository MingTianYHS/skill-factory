# Create a new Skill

1. Capture the user's goal, intended users, task context, positive and negative triggers, inputs, outputs, quality criteria, constraints, permissions, data sensitivity, and failure cost.
2. Ask one focused clarification only when a missing fact blocks a sound design.
3. Identify repeatable steps and distinguish stable patterns from incidental details. If no reusable pattern exists, recommend not creating a Skill.
4. Analyze domain cohesion, task boundaries, workflow coupling, tool requirements, reuse, and independent governance needs.
5. Select the smallest testable architecture. Use one Skill with modular workflows when intent and lifecycle remain cohesive; split only when trigger, permission, owner, or release boundaries are materially distinct.
6. Draft the minimum useful package: focused `SKILL.md`, only necessary workflows, references, assets, schemas, and deterministic scripts.
7. Build positive, negative, and boundary trigger examples and representative behavior tests.
8. Validate metadata, structure, local references, trigger selection, behavior, and safety assumptions.
9. Present the file tree, architecture rationale, candidate diff, evidence, risks, limitations, and rollback plan.
10. Wait for explicit approval of the exact candidate and destination before release.

Never use this workflow to modify the source Skill used as a reference.
