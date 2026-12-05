# Discovery

1. Run `python scripts/dsh_roots.py` and inspect the printed roots.
2. Run `python scripts/discover_skills.py --include-dsh-defaults --output workspace/inventory/skills.json`.
3. Add known custom roots with repeated `--root` arguments.
4. Review inaccessible roots, duplicate names, warnings, and source paths.
5. Sync the snapshot to Registry: `python scripts/registry.py sync-inventory --input workspace/inventory/skills.json`.
6. Report findings. Do not import, edit, or execute discovered content.

Discovery is one-level by design, matching DSH's filesystem Skill layout. It is not a recursive disk search.
