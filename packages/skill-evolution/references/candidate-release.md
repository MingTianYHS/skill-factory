# Candidate, regression, approval, release, and rollback

The Evolution candidate lifecycle uses Git Worktrees and the repository's hash-bound Git release primitives. It is separate from the Factory's own self-maintenance lifecycle.

## 1. Accept a proposal and prepare an isolated candidate

For a standalone user Skill repository:

```bash
python scripts/evolution_candidate.py prepare \
  --proposal-id FPR-0123456789ab \
  --repo /path/to/skill-repository \
  --skill-path . \
  --source-scope user \
  --accept-proposal \
  --accepted-by "your-reviewer-id"
```

For a project Skill directly under `.agents/skills/<skill-id>` in its parent repository, use `--source-scope project` and that exact relative path.

The source repository must be clean, non-detached, and at the exact Git commit recorded by the proposal baseline. Project Skills remain parent-repository-managed; no nested Git repository is created. Candidate files live in an isolated Git Worktree under the system temporary directory. The live Skill source is not edited.

## 2. Inspect and evaluate

```bash
python scripts/evolution_candidate.py inspect --proposal-id FPR-0123456789ab

python scripts/evolution_candidate.py evaluate \
  --proposal-id FPR-0123456789ab \
  --acceptance-evidence "Ran acceptance case A; expected final check observed" \
  --regression-evidence "Ran regression case B; previous behavior preserved"
```

Edit only the candidate Worktree. Evaluation runs metadata, structure, and local-reference validators with timeouts. It also requires human-supplied acceptance and regression evidence. Those evidence descriptions are attestations, not independently executed test results; run any project-specific tests in an appropriately isolated environment and record exactly what was run. Untrusted Skill scripts are not executed by the static validators.

## 3. Approve the exact candidate

```bash
python scripts/evolution_candidate.py approve \
  --proposal-id FPR-0123456789ab \
  --approved-by "authorized-reviewer" \
  --allowed-root /path/to/approved/skills
```

Approval requires a passing evaluation for the exact current candidate hash and binds the repository, destination, base commit/branch, and allowed roots. The allowed root must contain the intended Skill destination. Any source change after approval invalidates the candidate hash.

## 4. Publish and rollback

```bash
python scripts/evolution_candidate.py release --proposal-id FPR-0123456789ab

python scripts/evolution_candidate.py rollback --release-id REL-0123456789ab
```

Release rechecks repository cleanliness, branch/HEAD, candidate hash, destination, and approval, then promotes through the Git-native release path. Rollback creates a Git revert and refuses to overwrite later changes. Never force-push or force-reset.

## Important limits

- A release operation changes the explicitly authorized target repository. Review the approval record and destination before running it.
- Approval and release are separate commands; neither happens automatically.
- Static validators plus human evidence notes do not prove live Agent behavior.
- If the live source moved after proposal creation, stop and re-intake/re-diagnose rather than rebasing the proposal silently.
- Factory self-maintenance remains a separate protected workflow.
