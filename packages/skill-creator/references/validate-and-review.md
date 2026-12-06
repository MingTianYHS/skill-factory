# Validate and review a new Skill

Run the shared validators against the candidate:
- metadata validation
- structure validation
- local-reference validation
- script syntax and unit tests where applicable

Evaluate separately:
- trigger precision with positive, negative, and boundary prompts
- representative behavior for each major workflow
- security, permissions, and untrusted-input handling
- error handling and output quality

Report the exact candidate hash, test-set version, results, failures, evidence class, and limitations. Distinguish static checks, fixtures, human review, and live Agent tests. A passing static check is not proof of runtime behavior.

Present the complete diff and wait for explicit approval. Never auto-publish.
