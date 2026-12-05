import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from git_ops import run_git, GitError
from factory_git_cycle import prepare, validate, approve, promote, rollback, cleanup
from factory_cycle import copy_project


class FactoryGitCycleTests(unittest.TestCase):
    def make_repo(self, root):
        root.mkdir(parents=True)
        run_git(root, ["init", "-b", "main"])
        run_git(root, ["config", "user.name", "Test User"])
        run_git(root, ["config", "user.email", "test@example.invalid"])
        (root / "SKILL.md").write_text("---\nname: skill-factory\n---\n", encoding="utf-8")
        (root / "README.md").write_text("base\n", encoding="utf-8")
        (root / ".gitignore").write_text("workspace/\n__pycache__/\nignored.txt\n", encoding="utf-8")
        run_git(root, ["add", "-A"])
        run_git(root, ["commit", "-m", "initial"])
        return root

    def validate_with_mock(self, candidate_id, workspace, passed=True):
        with patch("factory_git_cycle._run_checks", return_value=[
            {"name": "mocked_checks", "passed": passed, "timed_out": False}
        ]):
            return validate(candidate_id=candidate_id, workspace=workspace)

    def test_prepare_validate_approve_promote_and_revert(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_repo(Path(td) / "factory")
            workspace = Path(td) / "workspace"
            record = prepare(repo=root, proposal_id="PROP-1", workspace=workspace, base_ref="main")
            worktree = Path(record["candidate_worktree"])
            (worktree / "README.md").write_text("candidate\n", encoding="utf-8")
            validated = self.validate_with_mock("PROP-1", workspace)
            self.assertTrue(validated["passed"])
            approval = approve(candidate_id="PROP-1", approved_by="test", review_note="reviewed", workspace=workspace)
            release = promote(candidate_id="PROP-1", approval_id=approval["approval_id"], workspace=workspace)
            self.assertEqual(release["status"], "released")
            self.assertEqual((root / "README.md").read_text(encoding="utf-8"), "candidate\n")
            feedback = workspace / "feedback" / "after-release.json"
            feedback.parent.mkdir(parents=True)
            feedback.write_text('{"new":"feedback"}', encoding="utf-8")
            later_work = root / "later-user-work.txt"
            later_work.write_text("keep this later change\n", encoding="utf-8")
            run_git(root, ["add", "later-user-work.txt"])
            run_git(root, ["commit", "-m", "later unrelated user work"])
            rolled = rollback(release_id=release["release_id"], workspace=workspace, reason="test rollback")
            self.assertEqual(rolled["status"], "reverted")
            self.assertEqual((root / "README.md").read_text(encoding="utf-8"), "base\n")
            self.assertTrue(feedback.is_file())
            self.assertEqual(later_work.read_text(encoding="utf-8"), "keep this later change\n")
            self.assertTrue(rolled.get("revert_commit"))
            cleanup(candidate_id="PROP-1", workspace=workspace)

    def test_failed_validation_cannot_be_approved(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_repo(Path(td) / "factory")
            workspace = Path(td) / "workspace"
            record = prepare(repo=root, proposal_id="PROP-2", workspace=workspace, base_ref="main")
            (Path(record["candidate_worktree"]) / "README.md").write_text("bad\n", encoding="utf-8")
            result = self.validate_with_mock("PROP-2", workspace, passed=False)
            self.assertFalse(result["passed"])
            with self.assertRaises(GitError):
                approve(candidate_id="PROP-2", approved_by="test", review_note="", workspace=workspace)
            (Path(record["candidate_worktree"]) / "README.md").write_text("base\n", encoding="utf-8")
            cleanup(candidate_id="PROP-2", workspace=workspace)

    def test_candidate_change_after_validation_invalidates_approval(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_repo(Path(td) / "factory")
            workspace = Path(td) / "workspace"
            record = prepare(repo=root, proposal_id="PROP-3", workspace=workspace, base_ref="main")
            (Path(record["candidate_worktree"]) / "README.md").write_text("candidate\n", encoding="utf-8")
            self.validate_with_mock("PROP-3", workspace)
            (Path(record["candidate_worktree"]) / "README.md").write_text("tampered\n", encoding="utf-8")
            with self.assertRaises(GitError):
                approve(candidate_id="PROP-3", approved_by="test", review_note="", workspace=workspace)
            (Path(record["candidate_worktree"]) / "README.md").write_text("candidate\n", encoding="utf-8")
            cleanup(candidate_id="PROP-3", workspace=workspace)

    def test_target_advance_after_approval_blocks_promote(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_repo(Path(td) / "factory")
            workspace = Path(td) / "workspace"
            record = prepare(repo=root, proposal_id="PROP-4", workspace=workspace, base_ref="main")
            (Path(record["candidate_worktree"]) / "README.md").write_text("candidate\n", encoding="utf-8")
            self.validate_with_mock("PROP-4", workspace)
            approval = approve(candidate_id="PROP-4", approved_by="test", review_note="", workspace=workspace)
            (root / "later.txt").write_text("later\n", encoding="utf-8")
            run_git(root, ["add", "later.txt"])
            run_git(root, ["commit", "-m", "later target change"])
            with self.assertRaises(GitError):
                promote(candidate_id="PROP-4", approval_id=approval["approval_id"], workspace=workspace)
            cleanup(candidate_id="PROP-4", workspace=workspace)

    def test_cleanup_refuses_dirty_worktree(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_repo(Path(td) / "factory")
            workspace = Path(td) / "workspace"
            record = prepare(repo=root, proposal_id="PROP-5", workspace=workspace, base_ref="main")
            (Path(record["candidate_worktree"]) / "README.md").write_text("dirty\n", encoding="utf-8")
            with self.assertRaises(GitError):
                cleanup(candidate_id="PROP-5", workspace=workspace)
            (Path(record["candidate_worktree"]) / "README.md").write_text("base\n", encoding="utf-8")
            cleanup(candidate_id="PROP-5", workspace=workspace)

    def test_validation_rejects_git_ignored_untracked_candidate_file(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_repo(Path(td) / "factory")
            workspace = Path(td) / "workspace"
            record = prepare(repo=root, proposal_id="PROP-IGNORED", workspace=workspace, base_ref="main")
            worktree = Path(record["candidate_worktree"])
            (worktree / "README.md").write_text("candidate\n", encoding="utf-8")
            (worktree / "ignored.txt").write_text("must not be silently omitted\n", encoding="utf-8")
            with patch("factory_git_cycle._run_checks", return_value=[
                {"name": "mocked_checks", "passed": True, "timed_out": False}
            ]):
                with self.assertRaisesRegex(GitError, "Git-ignored file"):
                    validate(candidate_id="PROP-IGNORED", workspace=workspace)
            (worktree / "README.md").write_text("base\n", encoding="utf-8")
            (worktree / "ignored.txt").unlink()
            cleanup(candidate_id="PROP-IGNORED", workspace=workspace)



    def test_legacy_factory_candidate_copy_excludes_runtime_and_credentials(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / "source"
            source.mkdir()
            (source / "SKILL.md").write_text("---\nname: skill-factory\n---\n", encoding="utf-8")
            (source / "main.py").write_text("print('ok')\n", encoding="utf-8")
            for folder in ("workspace", "runtime", "secrets", "credentials", ".venv"):
                (source / folder).mkdir()
                (source / folder / "private.txt").write_text("private\n", encoding="utf-8")
            (source / ".env.local").write_text("secret\n", encoding="utf-8")
            destination = Path(td) / "candidate"
            copy_project(source, destination)
            self.assertTrue((destination / "main.py").is_file())
            for folder in ("workspace", "runtime", "secrets", "credentials", ".venv"):
                self.assertFalse((destination / folder).exists())
            self.assertFalse((destination / ".env.local").exists())

if __name__ == "__main__":
    unittest.main()
