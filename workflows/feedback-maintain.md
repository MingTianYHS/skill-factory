# Legacy feedback-maintain entry point

This file is retained for compatibility while the user-Skill maintenance workflow is separated from Factory self-maintenance. It is no longer the canonical end-to-end workflow for either mission.

## User-managed Skill evolution

Route ongoing observation, feedback triage, root-cause diagnosis, bounded improvements, regression evaluation, and outcome tracking to the **Skill Feedback Flywheel** package.

The Flywheel owns its own feedback and proposal records. It may use available feedback records and low-level scripts in this repository, but it must not assume that Creator shares a Workspace with it or that runtime telemetry is automatically available.

## Initial Skill creation

Route new reusable-need discovery, architecture, authoring, validation, initial approval, and initial delivery to **Skill Creator**. Creator's mission ends at verified initial delivery. It may emit a Skill Handoff; handoff does not automatically invoke the Flywheel or authorize future edits.

## Factory source maintenance

Factory source-code changes remain in [factory-self-improvement.md](factory-self-improvement.md) and the protected Factory candidate/approval/release lifecycle. Do not route Factory maintenance to the user-Skill Feedback Flywheel.

## Compatibility note

The existing CLI scripts and Workspace records are retained during this architecture transition. Their presence does not imply that the two new Skills share business state, that the package prototypes are independently installable, or that feedback collection is automatic.
