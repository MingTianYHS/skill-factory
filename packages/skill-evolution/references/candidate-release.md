# Candidate, regression, approval, release, and rollback

The Evolution candidate lifecycle uses Git Worktrees and the repository's hash-bound Git release primitives. It is separate from the Factory's own self-maintenance lifecycle.

**Important:** A Git Worktree is not a copied repository or a separate candidate package. It is another working directory attached to the same Git repository and shares its object database and history. The Skill files inside that Worktree are the actual tracked Skill files on the candidate branch. Edit those files directly. The active checkout remains unchanged until approved promotion.

## 1. Accept a proposal and prepare the Git Worktree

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

The source repository must be clean, non-detached, and at the exact Git commit recorded by the proposal baseline. Project Skills remain parent-repository-managed; no nested Git repository is created. Candidate files live in a Git Worktree under the system temporary directory. The Worktree branch is created from the verified baseline; the live source checkout is not edited.

## 2. Edit the Skill itself and inspect the diff

Open the reported `candidate_content` directory and edit the Skill's real files there: `SKILL.md`, `references/`, `scripts/`, schemas, tests, and other authorized Skill files.

```bash
python scripts/evolution_candidate.py inspect --proposal-id FPR-0123456789ab
```

The inspect result reports the candidate branch/HEAD, current tree hash, tracked diff summary, and untracked files. Do not copy the Skill to another manually maintained directory. Keep all changes within the authorized Skill path.

## 3. Evaluate

```bash
python scripts/evolution_candidate.py evaluate \
  --proposal-id FPR-0123456789ab \
  --acceptance-evidence "Ran acceptance case A; expected final check observed" \
  --regression-evidence "Ran regression case B; previous behavior preserved"
```

Evaluation runs metadata, structure, and local-reference validators with timeouts. It also requires human-supplied acceptance and regression evidence. Those evidence descriptions are attestations, not independently executed test results; run any project-specific tests in an appropriately isolated environment and record exactly what was run. Untrusted Skill scripts are not executed by the static validators.

## 4. Approve the exact candidate

```bash
python scripts/evolution_candidate.py approve \
  --proposal-id FPR-0123456789ab \
  --approved-by "authorized-reviewer" \
  --allowed-root /path/to/approved/skills
```

Approval requires a passing evaluation for the exact current candidate hash and binds the repository, destination, base commit/branch, and allowed roots. The allowed root must contain the intended Skill destination. Any source change after approval invalidates the candidate hash.

## 5. Publish and rollback

```bash
python scripts/evolution_candidate.py release --proposal-id FPR-0123456789ab

python scripts/evolution_candidate.py rollback --release-id REL-0123456789ab
```

Release rechecks repository cleanliness, branch/HEAD, candidate hash, destination, and approval, then promotes the approved Git branch through the Git-native release path. Rollback creates a Git revert and refuses to overwrite later changes. Never force-push or force-reset.

## Important limits

- The current CLI implements the Worktree editing mode. A direct in-place branch mode is not yet implemented; do not claim it is available.
- A release operation changes the explicitly authorized target repository. Review the approval record and destination before running it.
- Approval and release are separate commands; neither happens automatically.
- Static validators plus human evidence notes do not prove live Agent behavior.
- If the live source moved after proposal creation, stop and re-intake/re-diagnose rather than rebasing the proposal silently.
- Factory self-maintenance remains a separate protected workflow.
