# Creator architecture decision

Assess:
- task boundaries and domain cohesion
- trigger overlap and false-activation risk
- workflow coupling and shared entry requirements
- tool/API requirements and permissions
- data sensitivity and failure cost
- reuse frequency and expected maintenance

Rules:
1. A one-off task without a repeatable pattern does not need a Skill.
2. A cohesive task with several steps usually remains one Skill with modular workflows.
3. Add references for large or specialized knowledge and load them progressively.
4. Use scripts for deterministic, repeatable operations with explicit input validation and tests.
5. Split into independent Skills only when triggers, permissions, owners, or lifecycles materially differ.
6. Prefer the smallest architecture that can be tested and maintained.

Record assumptions, alternatives, selected architecture, directory tree, Prompt/Script/Tool allocation, reference-loading map, test plan, and unresolved runtime dependencies.
