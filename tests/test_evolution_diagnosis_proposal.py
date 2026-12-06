import json
import tempfile
import unittest
from pathlib import Path

import evolution_diagnose as diagnose
import evolution_proposal as proposal


class FlywheelDiagnosisProposalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.workspace = self.root / "workspace" / "evolution"
        for name in ("observations", "triage", "diagnoses"):
            (self.workspace / name).mkdir(parents=True)
        obs = {
            "observation_id": "OBS-123456789abc", "skill_id": "demo",
            "baseline_hash": "a" * 40
        }
        tri = {"observation_id": obs["observation_id"], "triage_id": "TRI-OBS-L1", "decision": "ready_for_diagnosis"}
        (self.workspace / "observations" / "demo.jsonl").write_text(json.dumps(obs) + "\n")
        (self.workspace / "triage" / "demo.jsonl").write_text(json.dumps(tri) + "\n")

    def tearDown(self):
        self.temp.cleanup()

    def test_non_skill_cause_cannot_be_proposal_eligible(self):
        rec = diagnose.build_diagnosis(
            skill_id="demo", observation_id="OBS-123456789abc", cause="external_tool",
            confidence="high", facts=["API returned an error"], hypotheses=[],
            reviewed_evidence=["ticket:1"], recommended_action="Fix connector",
            reviewer="reviewer", baseline_hash="a" * 40, workspace=self.workspace
        )
        self.assertFalse(rec["proposal_eligible"])

    def test_skill_cause_with_baseline_and_reviewed_evidence_is_eligible(self):
        rec = diagnose.build_diagnosis(
            skill_id="demo", observation_id="OBS-123456789abc", cause="skill_design",
            confidence="high", facts=["Instruction omits final check"], hypotheses=["Missing step"],
            reviewed_evidence=["repro:1"], recommended_action="Clarify final check",
            reviewer="reviewer", baseline_hash="a" * 40, workspace=self.workspace
        )
        self.assertTrue(rec["proposal_eligible"])
        diagnose.append_jsonl(self.workspace / "diagnoses" / "demo.jsonl", rec)
        draft = proposal.create_proposal(
            skill_id="demo", diagnosis_id=rec["diagnosis_id"], title="Add final check",
            problem="Final check is skipped", scope="Only final verification workflow",
            recommendation="Add an explicit final check step", acceptance=["Final check is run"],
            regression=["Existing valid tasks remain unchanged"], risk="Low",
            rollback="Revert candidate commit", author="reviewer", workspace=self.workspace
        )
        self.assertEqual(draft["status"], "draft")
        self.assertIsNone(draft["approval"])

    def test_diagnosis_requires_ready_triage(self):
        triage_file = self.workspace / "triage" / "demo.jsonl"
        triage_file.write_text(json.dumps({"observation_id": "OBS-123456789abc", "decision": "request_more_evidence"}))
        with self.assertRaisesRegex(ValueError, "no ready_for_diagnosis"):
            diagnose.build_diagnosis(
                skill_id="demo", observation_id="OBS-123456789abc", cause="skill_design",
                confidence="high", facts=["fact"], hypotheses=[], reviewed_evidence=["ref"],
                recommended_action="Change instructions", reviewer="reviewer",
                baseline_hash="a" * 40, workspace=self.workspace
            )

    def test_proposal_rejects_noneligible_diagnosis(self):
        (self.workspace / "diagnoses" / "demo.jsonl").write_text(json.dumps({
            "diagnosis_id": "DIA-no", "skill_id": "demo", "proposal_eligible": False
        }) + "\n")
        with self.assertRaisesRegex(ValueError, "not eligible"):
            proposal.create_proposal(
                skill_id="demo", diagnosis_id="DIA-no", title="x", problem="x", scope="x",
                recommendation="x", acceptance=["x"], regression=["x"], risk="x",
                rollback="x", author="x", workspace=self.workspace
            )



    def test_proposal_schema_is_loaded_and_enforced_by_record_generator(self):
        with self.assertRaisesRegex(ValueError, "missing required property"):
            proposal.validate_json_schema(
                {"schema_version": "2.0"},
                proposal.ROOT / "schemas" / "evolution-proposal.schema.json",
            )

if __name__ == "__main__":
    unittest.main()
