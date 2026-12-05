# Import

1. Select a Skill from the discovery inventory.
2. Confirm the exact source path and its containing authorized root.
3. Run `python scripts/import_skill.py --source <path> --allowed-root <root>`.
4. Verify the baseline hash and manifest.
5. Register/sync the inventory and transition the Skill to `managed` after the user confirms ongoing management.
6. Never execute imported scripts and never modify the source copy.
