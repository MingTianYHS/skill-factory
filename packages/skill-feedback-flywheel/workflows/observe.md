# Observe outcomes and collect feedback

## 1. Evidence-source contract

Use only evidence that is actually available. The current implementation has **no verified passive DSH runtime telemetry integration** and no always-on execution observer. Do not claim that user runs, conversations, tool calls, or outcomes are automatically collected.

| Source class | What can be obtained | Acquisition mode today | What it cannot establish |
|---|---|---|---|
| User feedback | User's expected outcome, perceived result, correction, pain point, and consent to investigate | User must report it or supply a redacted note | Objective root cause or complete execution context |
| User-supplied run evidence | Redacted input/output excerpt, run identifier, timestamp, tool error, or reproduction steps | User must provide the artifact/context; ask only for the minimum needed | Other runs, hidden host state, or events not included in the artifact |
| Repository/Git state | Current files, commit, diff, branch, dirty state, content hash, and history | On-demand inspection when repository access is explicitly available | Whether a particular real user run succeeded or whether users are satisfied |
| Test/evaluation results | Trigger fixtures, behavior fixtures, regression results, validator output | Generated only when the relevant tests are deliberately run | Unrepresented real-world contexts or user sentiment |
| Human review | Instruction clarity, safety boundaries, architecture concerns, and qualitative findings | Reviewer must inspect and record a finding | Runtime behavior not exercised by the review |
| Runtime integration | Explicitly instrumented events exposed by a documented, authorized integration | **Not currently verified or assumed**; enable only after technical and privacy review | Anything outside the integration's documented event coverage |

A tool-generated artifact is not the same as passive observation. Git state is inspectable on demand; tests produce evidence only when run. There is no current basis for saying the Factory automatically sees every DSH execution.

## 2. Intake procedure

1. Identify the Skill and establish that the user is authorized to request its maintenance.
2. Ask whether the report concerns a specific run or a general usability/quality observation.
3. Capture the user's expected behavior and the observed result in a short, redacted summary.
4. If available, record Skill version/baseline, run ID, date/time, and a minimal reproduction or error excerpt. Do not invent missing identifiers; leave them unknown and mark the evidence incomplete.
5. Ask for the smallest missing artifact only if it changes diagnosis. Do not request full conversations, credentials, unrelated personal data, or entire logs.
6. Preserve the source artifact separately from the diagnosis. Record whether it is user-reported, user-supplied, test-generated, reviewer-authored, or tool-inspected.
7. Use `schemas/flywheel-observation.schema.json` for normalized observation records. Store references to evidence artifacts rather than embedding private raw payloads.
8. If source identity or baseline is unknown, do read-only identification first. Do not propose edits until the current source and baseline are verified.

## 3. What must be user-provided

The user is the authoritative source for:
- whether the result met their actual goal and what they expected instead
- missing business context, constraints, preferences, or success criteria not encoded in the Skill
- subjective friction, confusing wording, usefulness, and impact
- consent to inspect supplied private run material and authorization to modify/publish the Skill
- any run context or artifacts not exposed by an explicitly connected and verified integration

Do not infer user satisfaction from a technically successful tool call.

## 4. What tests can discover

Tests can discover only behavior covered by their fixtures and assertions:
- positive, negative, and boundary trigger behavior
- deterministic script/validator failures
- known workflow examples and expected output constraints
- regressions against previously passing cases
- safety and permission boundary violations represented in the test set

Tests cannot independently discover all real user needs, satisfaction, unseen contexts, or the cause of an unobserved production failure. Record test-set identity and evidence class.

## 5. What can be inspected on demand

When authorized access exists, inspect current repository state, commit/hash, diffs, release records, validation results, and existing redacted feedback/proposal records. State the inspection time and scope. Lack of access is not evidence that no changes or failures occurred.

## 6. Classification and privacy

Keep outcome observation separate from root-cause diagnosis. Classify the source and evidence completeness before assigning a cause. A failed run may result from Skill design, user input, external tools, model/host execution, or unknown causes.

Store concise summaries and stable references only. Redact secrets, credentials, personal data, and unnecessary private content. Never store full conversations or raw runtime payloads in committed files. Do not enable runtime collection without an explicit integration contract, user authorization, retention policy, and security/privacy review.

## 7. Minimum normalized record

The observation schema captures:
- Skill identity and optional known version/run identifiers
- source type and acquisition mode
- observation time and record time
- outcome and issue category
- concise summary, expected behavior, and actual behavior
- evidence references, completeness, and whether the summary was redacted

An observation is not a diagnosis, proposal, approval, or instruction to change the Skill. Frequency is a triage signal, not proof of causation.
