# Git-Native lifecycle — v2.1.0

**Status:** implementation branch; use feature/git-native-v2.1.0 for evaluation.  
**Baseline:** v2.0.1. This document describes the current branch's Git-native paths; it does not claim production release readiness.

## Core ownership model

- **Factory source:** one normal Git repository. workspace/ is runtime state and must not be committed.
- **Project Skill:** a directory such as .agents/skills/<skill-name> committed by the project repository. Never initialize a nested repository inside it.
- **User Skill:** a direct child of ~/.agents/skills/ may be an independent Git repository. The global manager scans direct children only and does not recurse into project trees.
- **Unmanaged/experimental Skill:** can remain a directory. Repository migration is an explicit decision, not an automatic side effect.

Git commits are the authoritative source history. Candidate and approval records live in the local Workspace. A release fast-forwards the approved commit; rollback creates a revert commit. No operation in this workflow uses force-push, reset-hard, or history rewriting.

## Shared Git primitives

scripts/git_ops.py provides bounded Git command execution, repository and Worktree discovery, dirty-state checks, path containment, explicit path staging, branch/Worktree creation, fast-forward promotion, and revert. Git author identity comes from the user's existing Git configuration; the Factory does not rewrite it.

The content hash in scripts/common.py includes all regular files, including files larger than 5 MiB; excludes only root Git metadata; and rejects symlinks, nested Git metadata, and non-regular files. Runtime exclusions are explicit and used only for Factory runtime/source hashing.

## Ordinary Skill release

release_manager.py keeps the existing human approval and evaluation gates. When the approved destination belongs to a Git repository, it routes to git_release.py:

1. approve binds the candidate hash, destination path, repository HEAD, and branch. The repository must be clean.
2. publish creates an isolated release Worktree from that exact baseline, copies the candidate into the approved path, rejects symlinks, sensitive files, and Git-ignored files, stages only the approved Skill path, creates a release commit, and fast-forwards the original branch.
3. rollback creates a revert commit. It preserves later unrelated commits and refuses to proceed on a dirty working tree or if the release commit is not an ancestor of the current HEAD.

Project Skills are path-scoped: a release under .agents/skills/<name> may not stage sibling project files. Standalone user Skill repositories use the repository root as their target.

Example commands remain the same as the ordinary release flow:

```bash
python scripts/release_manager.py approve --skill-id <id> --candidate-id <candidate> --destination "<skill-path>" --allowed-root "<allowed-root>" --approved-by "<reviewer>"
python scripts/release_manager.py publish --skill-id <id> --candidate-id <candidate> --approval-id <approval-id>
python scripts/release_manager.py rollback --release-id <release-id>
```

For destinations outside a Git repository, the legacy directory-based publisher remains available. It is not the Git-native release path.

## Factory Git Worktree lifecycle

The Factory's own Git-native cycle is selected by factory_cycle.py prepare --repo. It requires the real Factory repository root, a clean working tree, and the target branch already checked out (default main).

```bash
python scripts/factory_cycle.py prepare --proposal-id <id> --repo "<factory-repository>" --base-ref main
```

Edit files only in the candidate_worktree path printed by prepare. Then run:

```bash
python scripts/factory_cycle.py validate --candidate-id <id>
python scripts/factory_cycle.py approve --candidate-id <id> --approved-by "<reviewer>" --review-note "<review note>"
python scripts/factory_cycle.py promote --candidate-id <id> --approval-id <approval-id>
python scripts/factory_cycle.py rollback --factory-release-id <release-id> --reason "<reason>"
python scripts/factory_cycle.py cleanup --candidate-id <id>
```

- Validation runs the repository unit tests, Python compilation, Skill metadata/structure/reference checks, and Git diff checks. Each command has a 300-second timeout.
- Validation commits the source-only candidate changes on the candidate branch. Workspace/runtime paths are excluded from candidate hashes and commits.
- Approval binds the candidate commit, candidate hash, validation evidence hash, and exact target baseline commit.
- Promotion is fast-forward-only. If the target branch moves or becomes dirty after approval, promotion is blocked.
- Rollback uses git revert; Workspace feedback and event records remain outside the revert.
- Python tests run with Worktree isolation and timeouts, **not** an OS-level sandbox.

refresh is not supported for Git Worktree candidates. Edit the Worktree and validate again before approval; after approval the candidate is immutable.

## User-level Skills Git manager

Use scripts/skills_git_manager.py for direct children of ~/.agents/skills/:

```bash
python scripts/skills_git_manager.py list
python scripts/skills_git_manager.py status-all
python scripts/skills_git_manager.py init --skill <direct-child-name>
python scripts/skills_git_manager.py status --skill <name>
python scripts/skills_git_manager.py commit --skill <name> --message "<message>"
python scripts/skills_git_manager.py fetch-all
python scripts/skills_git_manager.py pull-all
python scripts/skills_git_manager.py push --skill <name> --dry-run
```

The manager only inspects direct-child Skill directories. It refuses to initialize a nested repository when a Skill is already inside a parent repository. Pull is fast-forward-only and skips dirty, divergent, or locally-ahead repositories. Push requires a clean tree and configured upstream. Credential-like files and directories are rejected before commit.

Use --root <path> to point at another user Skills root. Do not pass a project root here.

## Migration

Preflight is read-only:

```bash
python scripts/git_migration_check.py --user-root "<user-skills-root>" --project-root "<project-root>"
```

It scans direct Skill children only and reports repository ownership, content integrity, dirty state, and manual-review readiness. A project Skill inside its project repository remains parent-managed; a user Skill inside a parent repository is not eligible for nested Git initialization.

Manifest migration is explicit and hash-verified:

```bash
python scripts/migrate_manifest_v21.py --skill-id <id> --workspace "<workspace>"
python scripts/migrate_manifest_v21.py --skill-id <id> --workspace "<workspace>" --apply
```

The first command is a preview. --apply writes only if the managed snapshot hash matches its recorded baseline. Review blocked reports and reconcile them manually; do not bypass the hash check.

## CI and release gate

.github/workflows/ci.yml runs on Windows and Ubuntu with Python 3.10 and 3.12. It compiles Python sources, runs unit tests, and validates Skill metadata, structure, and local references.

A green CI matrix is necessary but not sufficient for release. Production readiness still requires review of the complete diff, migration rehearsal against representative user/project Skills, and manual Windows + DSH Agent acceptance.
