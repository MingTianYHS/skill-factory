# Produce a Skill Handoff

Create a Handoff only after the initial release has been verified at its approved destination.

Include the minimum information needed by a future maintainer:
- schema version and unique handoff identifier
- Skill ID, name, and initial version
- source scope (user, project, or external) and source path
- repository URL and baseline commit when applicable
- verified content hash
- declared purpose and expected behaviors
- initial validation evidence with test names and outcomes
- known limitations and suggested observation signals
- creation timestamp

Validate against `schemas/skill-handoff.schema.json`. Do not include secrets, credentials, full conversations, private runtime payloads, or speculative telemetry endpoints.

A Handoff is descriptive metadata only. It does not authorize access, grant write permission, invoke another Skill, or prove the baseline is still current. The receiving maintainer independently verifies source identity, ownership, repository state, hash, and user authorization.

If no ongoing maintenance process is selected, deliver the Skill normally. Creator's mission does not remain open waiting for a Flywheel.
