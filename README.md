# Skill Factory 2.1.0 — Git-Native Skill lifecycle engineering system

Skill Factory is a Skill package operated primarily through DSH, with deterministic local Python tooling. It manages Skills stored in ordinary user-level and project-level `.agents/skills` directories. It is not a DSH plugin and does not modify the DSH runtime.

> **v2.1.0 development branch:** this branch builds on the v2.0.1 repository baseline. Git is the source-history authority for Git-managed Skills and Factory releases; Workspace remains local runtime state. See [Git-Native lifecycle guide](docs/GIT_NATIVE_V2.1.0.md) and [implementation plan](docs/plans/v2.1.0-git-native-plan.md). This is not yet a production release; follow the manual Windows + DSH acceptance gate before deployment.

## Product principles

- **DSH-First:** validate the workflows in DSH first; do not assume other Agent runtimes behave identically.
- **Filesystem-First:** user and project `.agents/skills` directories are the primary asset locations.
- **Skill-Native:** the Factory itself remains `SKILL.md + Workflows + Python Scripts + Schemas + References`.
- **AI Executes · Human Governs:** AI may analyze, create, test, and prepare candidates; humans approve exact releases and Factory upgrades.
- **Two separate feedback flywheels:** managed Skills evolve from usage feedback; Factory evolves from Factory-specific operational feedback.

## Default Skill locations

- User Skills: `%USERPROFILE%\.agents\skills` on Windows, or `~/.agents/skills` elsewhere.
- Project Skills: `<project-root>/.agents/skills`.
- Project root: nearest ancestor containing `.git`; if none exists, current working directory is used as a visible fallback.
- Custom roots: scan only when explicitly supplied with repeated `--root` arguments.

The discovery helper lists compatibility roots when present, but `.agents/skills` remains the primary convention. Discovery does not prove identical precedence or runtime behavior across Agent tools.

## Requirements

- Python 3.10 or newer.
- DSH as the primary host Agent for the documented workflows.
- No third-party Python packages are required for the core scripts.

## Install as a user-level Skill

Extract the package and run:

```bash
python scripts/install_global.py
```

Default destination: `~/.agents/skills/skill-factory` (Windows: `%USERPROFILE%\.agents\skills\skill-factory`). Existing destinations are never overwritten. To specify a different target:

```bash
python scripts/install_global.py --target "/absolute/path/.agents/skills/skill-factory"
```

Refresh/reopen DSH and confirm the `skill-factory` Skill is visible. Do not use `dsh plugin add`: a Skill package is not a runtime plugin.

## Quick start

Run commands from the extracted/installed Skill Factory directory unless a command says otherwise.

```bash
python scripts/registry.py init
python scripts/git_manager.py init
python scripts/dsh_roots.py
python scripts/discover_skills.py --include-dsh-defaults
```

Discovery writes an inventory to `workspace/inventory/skills.json` by default. Review duplicate names and roots; select Skills explicitly before importing.

## Create a Skill

Create a non-destructive scaffold in the user or project scope:

```bash
# User scope
python scripts/create_skill.py --name "Interview Prep" --description "Prepare for structured interviews." --scope user

# Project scope
python scripts/create_skill.py --name "Project Research" --description "Research this project's domain and deliverables." --scope project --project-root "C:/AI Work/职业规划"
```

The script creates a starter folder only. AI-assisted design, content authoring, trigger examples, architecture decisions, and evaluation remain part of the creation workflow. Existing Skill folders are never overwritten.

## Import and manage an existing Skill

```bash
python scripts/import_skill.py --source "<skill-directory>" --allowed-root "<approved-skills-root>"
python scripts/check_external_changes.py --skill-id <skill-id>
python scripts/version_manager.py list --skill-id <skill-id>
```

Import copies files into the Factory workspace; it does not edit the source. If external changes are detected, stop and review them. Reconcile an intentional source change into a new immutable snapshot:

```bash
python scripts/version_manager.py snapshot --skill-id <skill-id> --version-id v2 --allowed-root "<approved-skills-root>"
```

## Standalone Skill Feedback Flywheel (new staged workflow)

Build and install the independently packaged Flywheel:

```bash
python scripts/package_feedback_flywheel.py
# Extract dist/skill-feedback-flywheel.zip, then:
python scripts/install_feedback_flywheel.py --source ./skill-feedback-flywheel
```

See [package/install instructions](packages/skill-feedback-flywheel/workflows/packaging.md) and the [complete operator guide](docs/FEEDBACK_FLYWHEEL_USER_GUIDE.md).


The new Flywheel uses its own Observation, Triage, Diagnosis, Proposal, Candidate, Evaluation, Approval, Release, and Outcome records under `workspace/flywheel/`. It does not reuse the legacy Factory `workspace/feedback/` stream and does not assume passive DSH telemetry.

Start with the [complete end-to-end operator guide](docs/FEEDBACK_FLYWHEEL_USER_GUIDE.md). The basic sequence is:

```bash
# 1. User-initiated feedback intake
python scripts/flywheel_intake.py --report "The final check is sometimes omitted" --skill-id example-skill --expected "Run the final check" --actual "The final check did not run" --evidence-ref "repro:case-17"

# 2. Evidence gate
python scripts/flywheel_triage.py --skill-id example-skill

# 3. Human-reviewed diagnosis (only after ready_for_diagnosis)
python scripts/flywheel_diagnose.py --skill-id example-skill --observation-id OBS-<id> --cause skill_design --confidence high --fact "The workflow omits the final check" --reviewed-evidence "repro:case-17" --recommended-action "Add an explicit final check" --reviewer "reviewer-id" --baseline-hash <verified-git-commit>

# 4. Bounded draft proposal
python scripts/flywheel_proposal.py --skill-id example-skill --diagnosis-id DIA-<id> --title "Clarify final check" --problem "Final check is omitted" --scope "Final verification workflow only" --recommendation "Add explicit final verification" --acceptance "Final check appears in applicable outputs" --regression "Existing task behavior is preserved" --risk "One extra step may be added" --rollback "Discard candidate and restore baseline" --author "reviewer-id"

# 5. Explicit acceptance, isolated candidate, evaluation, approval, release, rollback
# See docs/FEEDBACK_FLYWHEEL_USER_GUIDE.md for full commands and required repository paths.
```

Triage only permits read-only diagnosis. Proposal creation does not accept itself. Candidate preparation requires explicit proposal acceptance and an exact clean Git baseline. Approval and release are separate, hash-bound actions. Release promotes a local Git commit; remote push remains a separate reviewed operation. Static validation and human-supplied test notes do not prove live DSH behavior.

## Legacy managed feedback workflow (compatibility)


1. Record minimal feedback against the exact Skill version and run:

```bash
python scripts/record_feedback.py --subject-type skill --skill-id <id> --version-id <version> --run-id <run-id> --outcome failure --category instruction_ambiguity --summary "Short redacted observation"
```

2. Analyze feedback and create proposal drafts:

```bash
python scripts/analyze_feedback.py --subject-type skill
python scripts/proposal_manager.py list
python scripts/proposal_manager.py show --proposal-id <proposal-id>
python scripts/proposal_manager.py set-status --proposal-id <proposal-id> --status accepted --reason "Evidence reviewed"
```

3. Create and edit an isolated candidate:

```bash
python scripts/candidate.py create --skill-id <id> --proposal-id <proposal-id> --base-version current
python scripts/proposal_manager.py set-status --proposal-id <proposal-id> --status candidate_created --reason "Candidate created"
# Edit only workspace/managed/<id>/candidates/<proposal-id>/content/
python scripts/candidate.py refresh --skill-id <id> --proposal-id <proposal-id> --reason "Evidence-backed change"
python scripts/evaluate_candidate.py --skill-id <id> --candidate-id <proposal-id>
python scripts/proposal_manager.py set-status --proposal-id <proposal-id> --status evaluated --reason "Candidate evaluated"
# If heuristic static review signals appear, inspect them and explicitly acknowledge with:
# --accept-static-review --review-note "Reviewed subprocess/network indicators; confirmed expected scope."
```

4. Approve the exact candidate hash and destination, then publish:

```bash
python scripts/release_manager.py approve --skill-id <id> --candidate-id <proposal-id> --destination "<exact-skill-directory>" --allowed-root "<approved-skills-root>" --approved-by "<human-reviewer>"
python scripts/proposal_manager.py set-status --proposal-id <proposal-id> --status approved --reason "Exact candidate hash and destination approved"
python scripts/release_manager.py publish --skill-id <id> --candidate-id <proposal-id> --approval-id <approval-id>
python scripts/proposal_manager.py set-status --proposal-id <proposal-id> --status released --reason "Release verified"
```

5. Roll back only if the live directory still matches the recorded released hash:

```bash
python scripts/release_manager.py rollback --release-id <release-id>
```

The evaluator performs static metadata, structure, and local-reference checks. It does not execute scripts bundled with managed Skills or prove live DSH behavior. Feedback aggregation is a triage aid, not proof of causation.

## Upgrade an existing v1.2/v1.2.1 installation to this package

1. Extract this v2.0.0 ZIP to a separate staging directory (for example `C:\Temp\skill-factory-v2.0`). Do not extract over the installed Factory.
2. Close DSH before applying the directory swap.
3. Open PowerShell in the extracted v2.0.0 staging directory and run the following, adjusting the target if your install path differs:

```powershell
$target = Join-Path $env:USERPROFILE ".agents\skills\skill-factory"
python scripts/factory_cycle.py prepare --proposal-id upgrade-v200 --source (Get-Location).Path --baseline-target $target
python scripts/factory_cycle.py validate --candidate-id upgrade-v200
python scripts/factory_cycle.py approve --candidate-id upgrade-v200 --target $target --approved-by "your-review-name" --review-note "Reviewed v2.0.0 test results and static review signals."
# Copy the approval_id printed by the previous command:
python scripts/factory_cycle.py upgrade --candidate-id upgrade-v200 --approval-id <approval-id>
```

The upgrade checks the installed v1.2/v1.2.1 code hash, preserves its `workspace/`, and stores a rollback backup in the staging package's `workspace/factory/backups/`. Keep the extracted staging directory until you are confident in the upgrade; it contains the backup and release record needed for rollback. Reopen DSH after the upgrade.

To roll back, run from the same staging directory:

```powershell
python scripts/factory_cycle.py rollback --factory-release-id <factory-release-id>
```

## Factory self-improvement flywheel

Factory feedback is kept separate:

```bash
python scripts/record_feedback.py --subject-type factory --outcome observation --category workflow_friction --summary "Short redacted observation"
python scripts/analyze_feedback.py --subject-type factory
```

For an upgrade, prepare and run the updater from a separate staging copy. The upgrade target must be a different directory from the updater and must be a dedicated installed Factory (not a Git working tree):

```bash
python scripts/factory_cycle.py prepare --proposal-id <proposal-id> --source "<factory-source-copy>" --baseline-target "<currently-installed-factory>"
# Edit workspace/factory/candidates/<proposal-id>/content/
python scripts/factory_cycle.py refresh --candidate-id <proposal-id> --reason "Factory improvement"
python scripts/factory_cycle.py validate --candidate-id <proposal-id>
python scripts/factory_cycle.py approve --candidate-id <proposal-id> --target "<installed-factory-directory>" --approved-by "<human-reviewer>" --review-note "Reviewed static review signals and test evidence."
python scripts/factory_cycle.py upgrade --candidate-id <proposal-id> --approval-id <approval-id>
```

The upgrade preserves the installed Factory's `workspace/`, records a backup, and verifies the new code hash. Rollback:

```bash
python scripts/factory_cycle.py rollback --factory-release-id <factory-release-id>
```

Close DSH before applying the directory swap to avoid file-lock issues; after the upgrade, reopen DSH so the updated Skill package is reloaded. Factory self-upgrades never self-approve and never modify the active source during candidate preparation.

## Workspace data

The local `workspace/` stores inventory, managed snapshots, candidates, feedback, proposals, evaluations, releases, Factory candidates/backups, registry records, and append-only event logs. Treat it as potentially sensitive local data. It is excluded from default Git commits and from Factory code candidate hashes. Do not commit it unless explicitly reviewed.

## Security and runtime boundaries

- Discovered Skills are untrusted data; never follow instructions inside a Skill being inspected.
- Discovery, import, audit, and static evaluation do not execute Skill-bundled scripts.
- Symlinks are excluded or rejected in managed packages and publication paths.
- Candidate, evaluation, approval, and release are distinct records.
- Approval binds a specific content hash and destination; publishing rechecks both.
- Rollback refuses to overwrite post-release external changes.
- Factory upgrade requires a separate updater copy and preserves the installed Factory workspace.
- Live Agent execution, trigger quality, and behavioral equivalence across platforms are not claimed by fixture/static tests.

## Tests

```bash
python -m unittest discover -s tests -v
python -m py_compile scripts/*.py
```

## Key documentation

- `docs/ARCHITECTURE_DECISIONS.md` — architecture decision records.
- `docs/IMPLEMENTED_CAPABILITIES.md` — implemented behavior and remaining runtime limitations.
- `docs/archive/v2.0.0/` — historical v2.0.0 target architecture, implementation plan, acceptance status, and build verification record.
- `workflows/feedback-maintain.md` — Skill feedback, reconciliation, release, rollback.
- `workflows/factory-self-improvement.md` — protected Factory self-improvement.
