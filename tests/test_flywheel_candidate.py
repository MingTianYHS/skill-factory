import json
import tempfile
import unittest
from pathlib import Path

import flywheel_candidate as candidate


class FlywheelCandidateTests(unittest.TestCase):
    def test_proposal_status_transitions_are_gated(self):
        proposal = {"status": "draft", "history": []}
        with self.assertRaisesRegex(ValueError, "Invalid proposal transition"):
            candidate.update_proposal(proposal, Path("unused"), "candidate_created", "x", "x")

    def test_source_scope_rejects_unknown_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            with self.assertRaisesRegex(ValueError, "source_scope"):
                candidate.prepare_candidate(
                    proposal_id="FPR-123456789abc", repository=repo, skill_path=".",
                    source_scope="unknown", accepted_by="user"
                )

    def test_release_requires_approved_proposal(self):
        # Release helper must fail closed when no candidate/approval record exists.
        with tempfile.TemporaryDirectory() as tmp:
            old = candidate.WORKSPACE
            candidate.WORKSPACE = Path(tmp)
            try:
                with self.assertRaisesRegex(ValueError, "not found"):
                    candidate.release_candidate("FPR-123456789abc")
            finally:
                candidate.WORKSPACE = old


if __name__ == "__main__":
    unittest.main()
