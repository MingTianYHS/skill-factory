# Testing Methodology

Four layers:
1. Static: frontmatter, required files, references, script syntax, schemas.
2. Trigger: positive, negative, and boundary prompts; routing correctness.
3. Behavior: workflow completion, output rubric, correct resources, tool/script handling, error recovery.
4. Regression: re-run stable cases after changes and check cross-workflow side effects.

Start with at least three realistic examples per major workflow where feasible, then add failures and boundary cases. Track test-set version and candidate content hash. Fixture tests are not live-agent tests.
