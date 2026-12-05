# Progressive Disclosure

Use three layers:
1. Metadata: helps the host decide when the Skill is relevant.
2. Main instructions: always-needed operating rules and routing.
3. Supporting resources: detailed workflow, references, scripts, and assets loaded only when needed.

A reference is not automatically loaded merely because it is linked. The workflow must explicitly instruct the agent to read it, and the runtime must support file access. Avoid deep chains; prefer `SKILL.md → workflow → resource`.
