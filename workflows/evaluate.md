# Evaluate a Skill

Keep evaluation dimensions separate.

## Static validation
Check frontmatter, required structure, links/references, scripts' syntax, and unsafe assumptions. Static checks do not prove behavior or security.

## Trigger evaluation
Use positive, negative, and boundary prompts. Measure correct activation, false activation, and routing accuracy for overlapping workflows.

## Behavior evaluation
For each major workflow, verify task completion, output quality, correct reference loading, tool/script behavior, error handling, and constraint adherence.

## Regression evaluation
Re-run previously passing cases after every meaningful change. Include cross-workflow tests to detect unintended coupling.

## Reporting
Report test set version, candidate hash, pass/fail counts, failures, limitations, and whether tests were fixture-only or live-agent. Never label fixture assertions as live-agent evaluation.
