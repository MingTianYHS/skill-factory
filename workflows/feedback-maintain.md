# Feedback, version reconciliation, approval, release, and rollback

## A. Record feedback

Record only a short, redacted observation. Never store full conversations, credentials, personal data, or unneeded execution payloads.

Managed Skill feedback must identify the exact Skill version and run:

```bash
python scripts/record_feedback.py --subject-type skill --skill-id <id> --version-id <version> --run-id <run-id> --outcome failure --category instruction_ambiguity --summary "Short redacted observation"
```

Factory feedback uses a separate subject stream and does not require a Skill version:

```bash
python scripts/record_feedback.py --subject-type factory --outcome observation --category workflow_friction --summary "Short redacted observation"
```

## B. Analyze feedback and create proposal drafts

```bash
python scripts/analyze_feedback.py --subject-type all
python scripts/proposal_manager.py list
python scripts/proposal_manager.py show --proposal-id <proposal-id>
python scripts/proposal_manager.py set-status --proposal-id <proposal-id> --status accepted --reason "Evidence reviewed; proceed to candidate"
```

The analyzer groups recorded observations by subject and category, preserves feedback IDs and version/run references, and writes proposal drafts under `workspace/analysis/proposals/`. Frequency is triage evidence, not proof of causation. An AI or human reviewer must confirm the problem and define acceptance tests.

## C. Check external source changes

Before creating a candidate or publishing:

```bash
python scripts/check_external_changes.py --skill-id <id>
```

Exit code 3 means the live source differs from the managed baseline. Stop; do not overwrite it. Review the external change and create a new immutable snapshot to reconcile it:

```bash
python scripts/version_manager.py snapshot --skill-id <id> --version-id <new-version> --allowed-root "<approved-root>"
python scripts/version_manager.py list --skill-id <id>
```

Snapshots are immutable. A new snapshot updates the current version pointer and baseline hash only after an explicit user operation.

## D. Create, edit, and evaluate a candidate

```bash
python scripts/candidate.py create --skill-id <id> --proposal-id <proposal-id> --base-version current
python scripts/proposal_manager.py set-status --proposal-id <proposal-id> --status candidate_created --reason "Isolated candidate created"
```

Edit only `workspace/managed/<id>/candidates/<proposal-id>/content/`. After edits, refresh the candidate hash:

```bash
python scripts/candidate.py refresh --skill-id <id> --proposal-id <proposal-id> --reason "Evidence-backed change summary"
python scripts/evaluate_candidate.py --skill-id <id> --candidate-id <proposal-id>
python scripts/proposal_manager.py set-status --proposal-id <proposal-id> --status evaluated --reason "Candidate evaluation completed"
# If heuristic static review signals appear, inspect them and rerun with explicit acknowledgement:
python scripts/evaluate_candidate.py --skill-id <id> --candidate-id <proposal-id> --accept-static-review --review-note "Reviewed subprocess/network indicators; confirmed expected scope."
```

The evaluator runs metadata, structure, and local-reference checks without executing Skill-bundled scripts. A passing static evaluation is not proof of live DSH runtime behavior.

## E. Human approval and publication

Approval binds the exact candidate hash, expected live hash, destination, and approver:

```bash
python scripts/release_manager.py approve --skill-id <id> --candidate-id <proposal-id> --destination "<exact-skill-directory>" --allowed-root "<approved-skills-root>" --approved-by "<human-reviewer>"
python scripts/proposal_manager.py set-status --proposal-id <proposal-id> --status approved --reason "Exact candidate hash and destination approved"
```

Review the returned `approval_id`, then publish that exact approval:

```bash
python scripts/release_manager.py publish --skill-id <id> --candidate-id <proposal-id> --approval-id <approval-id>
python scripts/proposal_manager.py set-status --proposal-id <proposal-id> --status released --reason "Approved release verified"
```

Publishing rechecks the candidate and live destination hashes, stages the copy, verifies the post-publish hash, and records a backup and release event. Approval does not imply successful publication.

## F. Rollback

```bash
python scripts/release_manager.py rollback --release-id <release-id>
```

Rollback is refused if the live destination has changed since the release or if a verified backup is unavailable.

## G. Factory self-improvement flywheel

Factory feedback is recorded with `--subject-type factory`, analyzed separately, and turned into a Factory candidate. Prepare a candidate from a separate updater/staging copy; the upgrade target must be a different directory from the running updater package:

```bash
python scripts/factory_cycle.py prepare --proposal-id <proposal-id> --source "<factory-source-copy>" --baseline-target "<currently-installed-factory>"
# Edit workspace/factory/candidates/<proposal-id>/content/
python scripts/factory_cycle.py refresh --candidate-id <proposal-id> --reason "Factory improvement"
python scripts/factory_cycle.py validate --candidate-id <proposal-id>
python scripts/factory_cycle.py approve --candidate-id <proposal-id> --target "<installed-factory-directory>" --approved-by "<human-reviewer>" --review-note "Reviewed static review signals and test evidence."
python scripts/factory_cycle.py upgrade --candidate-id <proposal-id> --approval-id <approval-id>
```

The target must be a dedicated installed Factory directory, not a Git working tree and not the running updater directory. The upgrade preserves the target's `workspace/` data and keeps a verified backup. Roll back with:

```bash
python scripts/factory_cycle.py rollback --factory-release-id <factory-release-id>
```

The Factory never edits its active source during candidate preparation. A human must review and approve the exact candidate and target. Close DSH before applying the directory swap to avoid file-lock issues; reopen DSH afterward so the updated Skill package is reloaded.
