import json
import tempfile
import unittest
from pathlib import Path

import evolution_triage as triage
import evolution_intake as intake


class FlywheelTriageTests(unittest.TestCase):
    def observation(self, **changes):
        value = intake.build_observation(
            "The final check is sometimes omitted",
            skill_id="demo-skill",
            expected="Run final check",
            actual="Final check did not run",
            evidence_refs=["case:123"],
            version_id="1.2.0",
            run_id="run-9",
        )
        value.update(changes)
        return value

    def test_sufficient_context_allows_diagnosis_only(self):
        result = triage.assess(self.observation())
        self.assertEqual(result["decision"], "ready_for_diagnosis")
        self.assertFalse(result["proposal_allowed"])

    def test_missing_expected_actual_or_reference_requests_more(self):
        for changes, expected in [
            ({"expected_behavior": None}, "expected_behavior"),
            ({"actual_behavior": None}, "actual_behavior"),
            ({"evidence_references": []}, "evidence_reference"),
        ]:
            result = triage.assess(self.observation(**changes))
            self.assertEqual(result["decision"], "request_more_evidence")
            self.assertIn(expected, result["missing_context"])
            self.assertFalse(result["proposal_allowed"])

    def test_missing_version_and_run_are_warnings_not_fabricated(self):
        result = triage.assess(self.observation(version_id=None, run_id=None))
        self.assertEqual(result["decision"], "ready_for_diagnosis")
        self.assertIn("version_id_not_provided", result["verification_required"])
        self.assertIn("run_id_not_provided", result["verification_required"])

    def test_invalid_source_capture_pair_rejected(self):
        result = triage.assess(self.observation(capture_mode="integration"))
        self.assertEqual(result["decision"], "invalid_observation")

    def test_malformed_enum_types_are_rejected_without_crashing(self):
        result = triage.assess(self.observation(source_type=["not", "a", "string"]))
        self.assertEqual(result["decision"], "invalid_observation")

    def test_invalid_skill_id_does_not_become_an_output_path(self):
        line = json.dumps(self.observation(skill_id="../escape"))
        record = triage.triage_line(line, 1)
        self.assertEqual(record["decision"], "invalid_observation")
        self.assertIsNone(record["skill_id"])

    def test_naive_timestamps_are_rejected(self):
        result = triage.assess(self.observation(recorded_at="2026-12-05T10:00:00"))
        self.assertEqual(result["decision"], "invalid_observation")

    def test_unknown_category_does_not_become_a_root_cause(self):
        result = triage.assess(self.observation(category="unclassified"))
        self.assertEqual(result["decision"], "ready_for_diagnosis")
        self.assertFalse(result["proposal_allowed"])

    def test_jsonl_process_writes_separate_triage_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            obsdir = root / "workspace" / "evolution" / "observations"
            outdir = root / "workspace" / "evolution" / "triage"
            obsdir.mkdir(parents=True)
            source = obsdir / "demo-skill.jsonl"
            source.write_text(json.dumps(self.observation()), encoding="utf-8")
            result = triage.process_file(source, outdir, repo_root=root)
            self.assertEqual(result[0]["decision"], "ready_for_diagnosis")
            stored = json.loads((outdir / "demo-skill.jsonl").read_text(encoding="utf-8"))
            self.assertFalse(stored["proposal_allowed"])
            self.assertTrue(source.exists())

    def test_input_outside_evolution_root_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outside = root / "observations.jsonl"
            outside.write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "inside workspace/evolution/observations"):
                triage.process_file(outside, root / "workspace/evolution/triage", repo_root=root)


if __name__ == "__main__":
    unittest.main()
