import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import flywheel_intake as intake


class FlywheelIntakeTests(unittest.TestCase):
    def test_natural_language_and_limited_classification(self):
        rec = intake.build_observation("有时会遗漏最后的检查步骤", skill_id="reporter")
        self.assertEqual(rec["category"], "quality_issue")
        self.assertEqual(rec["outcome"], "partial")
        self.assertEqual(rec["source_type"], "user_feedback")

    def test_unknown_identity_is_not_guessed(self):
        with self.assertRaisesRegex(ValueError, "identity is missing"):
            intake.build_observation("结果不符合预期")

    def test_explicit_identity_must_match_skill_frontmatter(self):
        with patch.object(intake, "inspect_skill", return_value={"skill_id": "actual-skill"}):
            with self.assertRaisesRegex(ValueError, "conflicts"):
                intake.build_observation("report", skill_id="other-skill", skill_path=".")

    def test_optional_version_and_run_remain_null(self):
        rec = intake.build_observation("普通反馈", skill_id="example")
        self.assertIsNone(rec["version_id"])
        self.assertIsNone(rec["run_id"])
        self.assertEqual(rec["evidence_completeness"], "insufficient")

    def test_observed_at_requires_timezone_aware_datetime(self):
        with self.assertRaisesRegex(ValueError, "timezone"):
            intake.build_observation("report", skill_id="example", observed_at="2026-12-05T10:00:00")

    def test_secret_and_url_query_redaction(self):
        value = intake.redact_text("api_key=abc123 https://example.test/path?token=xyz&x=1")
        self.assertNotIn("abc123", value)
        self.assertNotIn("xyz", value)
        self.assertIn("[REDACTED]", value)

    def test_semantic_source_capture_contract(self):
        rec = intake.build_observation("普通反馈", skill_id="example")
        rec["capture_mode"] = "integration"
        with self.assertRaisesRegex(ValueError, "conflicts"):
            intake.validate_observation(rec)

    def test_append_jsonl_and_no_source_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / "skill"
            skill.mkdir()
            (skill / "SKILL.md").write_text("---\nname: Example\nid: example\n---\n", encoding="utf-8")
            before = (skill / "SKILL.md").read_bytes()
            with patch.object(intake.subprocess, "run") as run:
                run.side_effect = [
                    type("R", (), {"stdout": str(root), "strip": lambda self: str(root)})(),
                    type("R", (), {"stdout": "", "strip": lambda self: ""})(),
                    type("R", (), {"stdout": "a" * 40, "strip": lambda self: "a" * 40})(),
                ]
                context = {
                    "skill_name": "Example", "skill_id": "example", "baseline_hash": "a" * 40,
                    "dirty": False, "source_reference": "skill"
                }
                with patch.object(intake, "inspect_skill", return_value=context):
                    rec = intake.build_observation("遗漏检查步骤", skill_path=skill, repo_root=root)
            out = root / "observations.jsonl"
            intake.append_jsonl(out, rec)
            stored = json.loads(out.read_text(encoding="utf-8").strip())
            self.assertEqual(stored["skill_id"], "example")
            self.assertEqual(before, (skill / "SKILL.md").read_bytes())

    def test_explicit_allowed_root_supports_external_skill_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / "external-skill"
            skill.mkdir()
            (skill / "SKILL.md").write_text("---\\nname: External\\nid: external\\n---\\n", encoding="utf-8")
            from types import SimpleNamespace
            with patch.object(intake.subprocess, "run", side_effect=[
                SimpleNamespace(stdout=str(root)),
                SimpleNamespace(stdout=""),
                SimpleNamespace(stdout="b" * 40),
            ]):
                context = intake.inspect_skill(skill, root)
            self.assertEqual(context["skill_id"], "external")
            self.assertEqual(context["baseline_hash"], "b" * 40)

    def test_path_boundary_rejects_outside_repo(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            outside = Path(tmp) / "outside"
            root.mkdir()
            outside.mkdir()
            (outside / "SKILL.md").write_text("---\nname: Out\nid: out\n---\n")
            with self.assertRaisesRegex(ValueError, "inside the repository"):
                intake.inspect_skill(outside, root)


if __name__ == "__main__":
    unittest.main()
