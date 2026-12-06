# Package and install Skill Creator

Skill Creator is a self-contained Agent Skill package. Its package includes the entrypoint, the four focused reference documents, the Skill Handoff JSON Schema, and its own manifest-verifying installer.

## Build

Run from the Skill Factory repository root:

```bash
python scripts/package_skill_creator.py
```

Default outputs are `dist/skill-creator/` and `dist/skill-creator.zip`. The builder refuses to overwrite existing outputs and records SHA-256 hashes for every package file.

## Install

Extract the ZIP and run the installer included in the package:

```bash
python scripts/install_skill_creator.py --source ./skill-creator
```

The default destination is `~/.agents/skills/skill-creator`; use `--skills-root` to select another Skills root. The installer verifies the manifest and file hashes, rejects symlinks, and refuses to overwrite an existing installation.

Creator is a finite creation process. Installing it does not install Skill Evolution or create a shared Workspace.
