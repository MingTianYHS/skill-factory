import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CREATOR_ROOT = Path(__file__).resolve().parents[1] / "skills" / "skill-creator"
CREATOR_SCRIPTS = CREATOR_ROOT / "scripts"
# Do not create __pycache__ inside the canonical source tree during tests.
sys.dont_write_bytecode = True
sys.path.insert(0, str(CREATOR_SCRIPTS))

from validate_handoff import validate_handoff_file, validate_instance  # noqa: E402


def valid_handoff():
    return {
        "schema_version": "1.0",
        "handoff_id": "HOF-2026-001",
        "skill_id": "example-skill",
        "name": "Example Skill",
        "initial_version": "1.0.0",
        "source_scope": "user",
        "source_path": "C:/Users/test/.agents/skills/example-skill",
        "baseline_hash": "a" * 64,
        "purpose": "Perform a repeatable example task.",
        "expected_behaviors": ["Produce a structured result."],
        "validation_evidence": [{
            "test": "positive trigger fixture",
            "outcome": "passed",
            "evidence_class": "fixture",
            "note": "Fixture completed as expected.",
        }],
        "known_limitations": ["Live DSH validation has not been run."],
        "created_at": "2026-12-06T12:00:00Z",
    }


class CreatorHandoffValidationTests(unittest.TestCase):
    def test_valid_handoff_uses_bundled_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "handoff.json"
            path.write_text(json.dumps(valid_handoff()), encoding="utf-8")
            result = validate_handoff_file(path)
            self.assertEqual(result["handoff_id"], "HOF-2026-001")

    def test_invalid_enum_and_missing_required_fields_are_rejected(self):
        record = valid_handoff()
        record["source_scope"] = "machine"
        del record["purpose"]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "handoff.json"
            path.write_text(json.dumps(record), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "validation failed"):
                validate_handoff_file(path)

    def test_invalid_uri_and_timestamp_are_rejected(self):
        record = valid_handoff()
        record["repository_url"] = "not-a-uri"
        record["created_at"] = "2026-12-06"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "handoff.json"
            path.write_text(json.dumps(record), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "valid uri|valid date-time"):
                validate_handoff_file(path)

    def test_additional_properties_are_rejected(self):
        record = valid_handoff()
        record["write_permission"] = True
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "handoff.json"
            path.write_text(json.dumps(record), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unexpected properties"):
                validate_handoff_file(path)

    def test_unknown_schema_keyword_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "unsupported JSON Schema keywords"):
            validate_instance("anything", {"type": "string", "minItems": 1})

    def test_cli_entrypoint_validates_handoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "handoff.json"
            path.write_text(json.dumps(valid_handoff()), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(CREATOR_SCRIPTS / "validate_handoff.py"),
                 "--handoff", str(path)],
                text=True, capture_output=True, timeout=15,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('"valid": true', result.stdout)


if __name__ == "__main__":
    unittest.main()
