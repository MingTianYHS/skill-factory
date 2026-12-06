# Candidate and regression evaluation

Before editing, define the baseline test set and the new acceptance cases. After editing, run:
1. targeted tests for the reported issue or requested capability
2. regression tests for previously working behavior
3. trigger tests for positive, negative, and boundary prompts
4. metadata, structure, and local-reference validation
5. relevant script tests without executing untrusted Skill scripts as part of static inspection

Report exact baseline and candidate hashes, test-set version, pass/fail results, changed behavior, preserved behavior, evidence class, and limitations. Fixture results are not live Agent results. Tests do not automatically approve a release.
