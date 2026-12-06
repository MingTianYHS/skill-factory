import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import evolution_candidate as candidate
from git_ops import run_git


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

    def test_prepare_creates_isolated_worktree_from_exact_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "skill-repo"
            repo.mkdir()
            subprocess.run(["git", "init", str(repo)], check=True, capture_output=True)
            run_git(repo, ["config", "user.email", "test@example.invalid"])
            run_git(repo, ["config", "user.name", "Flywheel Test"])
            (repo / "SKILL.md").write_text("---\\nname: Demo\\n---\\n# Demo\\n", encoding="utf-8")
            run_git(repo, ["add", "SKILL.md"])
            run_git(repo, ["commit", "-m", "baseline"])
            baseline = run_git(repo, ["rev-parse", "HEAD"]).stdout.strip()
            workspace = root / "workspace" / "evolution"
            proposals = workspace / "proposals"
            proposals.mkdir(parents=True)
            proposal_id = "FPR-123456789abc"
            (proposals / (proposal_id + ".json")).write_text(json.dumps({
                "proposal_id": proposal_id, "skill_id": "demo", "baseline_hash": baseline,
                "status": "draft", "history": []
            }), encoding="utf-8")
            old_workspace = candidate.WORKSPACE
            candidate.WORKSPACE = workspace
            try:
                record = candidate.prepare_candidate(
                    proposal_id=proposal_id, repository=repo, skill_path=".",
                    source_scope="user", accepted_by="test-reviewer"
                )
                self.assertTrue(Path(record["candidate_content"], "SKILL.md").is_file())
                self.assertEqual(run_git(repo, ["rev-parse", "HEAD"]).stdout.strip(), baseline)
                saved = json.loads((proposals / (proposal_id + ".json")).read_text(encoding="utf-8"))
                self.assertEqual(saved["status"], "candidate_created")
                run_git(repo, ["worktree", "remove", "--force", record["candidate_worktree"]])
                run_git(repo, ["branch", "-D", record["candidate_branch"]])
            finally:
                candidate.WORKSPACE = old_workspace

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
