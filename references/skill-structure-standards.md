# Skill Structure Standards

The interoperable core is a `SKILL.md` with YAML frontmatter including `name` and `description`. Optional directories such as `references/`, `scripts/`, and `assets/` are organizational conventions; do not assume every runtime treats every convention identically.

Practical guidance:
- Keep the main file focused on triggers, core rules, routing, and essential steps.
- Treat 500 lines as a review heuristic, not a format requirement.
- Split by task or knowledge boundary, not arbitrary line count.
- Keep file names descriptive and paths relative to the referring Markdown file.
- Do not create directories with no concrete use.
- Validate every referenced local file.
