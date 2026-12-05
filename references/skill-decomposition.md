# Skill Decomposition

Keep one Skill with multiple workflows when users enter through a shared intent, workflows share core rules, and governance/release ownership is common.

Split into separate Skills when triggers are independent and collide, tasks have distinct users/permissions/data boundaries, workflows have separate owners or release cadence, one description becomes too broad to trigger reliably, or modules share little logic and are maintained independently.

Mixed domains alone are not sufficient evidence to split. Prefer a shared router plus domain-specific workflow/reference modules until evaluation demonstrates the need for independent Skills.
