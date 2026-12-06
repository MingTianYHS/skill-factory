# Diagnose feedback and decide whether to improve the Skill

Classify the likely cause and confidence:
- **Skill design/instruction/trigger:** instructions, workflow, examples, or trigger conditions plausibly caused the outcome.
- **User input/context:** required information was missing, contradictory, or outside stated assumptions.
- **External tool/service:** an API, connector, website, or dependency failed or changed.
- **Model/host execution:** the Agent/runtime failed to follow otherwise adequate instructions or lacks a required capability.
- **Unknown/insufficient evidence:** observations cannot support attribution.

Then reproduce or inspect the example where possible; compare behavior with declared purpose; separate facts, hypotheses, and unrelated cleanup; decide whether a Skill change, user guidance, tool remediation, or more evidence is appropriate; define acceptance and regression cases before editing.

If a proposed change materially alters the Skill's mission, stop and recommend a new Skill rather than changing the existing one. Frequency is not causation.
