# Package and install Skill Feedback Flywheel

The package builder assembles the Skill entrypoint, workflows, operator guide, all five Flywheel CLIs, required Git/validation support scripts, and their schemas into a self-contained directory and ZIP. It uses only the Python standard library.

## Build

Run from the Skill Factory repository root:

```bash
python scripts/package_feedback_flywheel.py
```

Default outputs:

- `dist/skill-feedback-flywheel/`
- `dist/skill-feedback-flywheel.zip`

The builder refuses to overwrite existing outputs and writes a SHA-256 file manifest. It does not include Workspace data, credentials, or user feedback records. After the full CI matrix passes, GitHub Actions also builds the ZIP and uploads it as a workflow artifact (14-day retention); open the successful CI run's Artifacts section to retrieve that exact tested package.

## Install

Extract the ZIP, then run the installer from the Skill Factory repository:

```bash
python scripts/install_feedback_flywheel.py \
  --source ./skill-feedback-flywheel \
  --skills-root "$HOME/.agents/skills"
```

On Windows PowerShell, for example:

```powershell
python scripts/install_feedback_flywheel.py --source ".\skill-feedback-flywheel" --skills-root "$env:USERPROFILE\.agents\skills"
```

The package ZIP includes its own installer. From the extracted package directory, run `python scripts/install_feedback_flywheel.py --source .` (or run the same installer from the Factory repository and point `--source` at the extracted package). The installer verifies the package manifest and every file hash, refuses symlinked paths, and never overwrites an existing installation. To upgrade, preserve the old installation separately, review/backup its Flywheel workspace, then use an explicit controlled replacement process; the current installer intentionally does not perform in-place upgrades.

After installation, refresh/reopen DSH and confirm `skill-feedback-flywheel` is visible. Run the CLI commands from the installed package root. The package's local `workspace/flywheel/` holds its records; back it up as sensitive user data.

## Included tools

- `scripts/flywheel_intake.py`
- `scripts/flywheel_triage.py`
- `scripts/flywheel_diagnose.py`
- `scripts/flywheel_proposal.py`
- `scripts/flywheel_candidate.py`

The package includes `USER_GUIDE.md` with the end-to-end operating procedure. It does not include a passive DSH telemetry connector or claim automatic runtime observation.
