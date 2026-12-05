# Prompt vs Script vs Tool

Prompt/instructions: semantic interpretation, planning, ambiguous cases, prioritization, synthesis, and natural-language generation.

Script: deterministic, repeatable, testable operations such as parsing, calculations, file transformations, schema validation, hashing, and batch processing. Validate inputs and handle errors explicitly.

Tool/API: capabilities outside the local instruction package: external data, authenticated systems, databases, messaging, or controlled actions. Confirm authorization and report tool failures honestly.

Combined pattern: Prompt chooses the action and interprets results; Script performs deterministic local work; Tool accesses external systems. Do not use a prompt to fake deterministic calculations or a script to emulate semantic judgment.
