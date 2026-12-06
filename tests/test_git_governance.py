import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from git_ops import run_git
from git_migration_check import inspect_skill, skill_paths_for_root
from skills_git_manager import inspect as inspect_user_skill, locate_skill, main as skills_git_main


class GitGovernanceTests(unittest.TestCase):
    def make_skill(self, path):
        path.mkdir(parents=True)
        (path / "SKILL.md").write_text("---\nname: sample\n---\n", encoding="utf-8")
        return path

    def test_project_skill_stays_in_parent_repository(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "project"
            skill = self.make_skill(root / ".agents" / "skills" / "sample")
            run_git(root, ["init"])
            run_git(root, ["config", "user.name", "Test User"])
            run_git(root, ["config", "user.email", "test@example.invalid"])
            run_git(root, ["add", "-A"])
            run_git(root, ["commit", "-m", "initial"])
            result = inspect_skill(skill, "project")
            self.assertEqual(result["recommended_repository_type"], "project_parent_repo")
            self.assertEqual(result["status"], "ready_for_manual_review")
            self.assertEqual(inspect_user_skill(skill)["repository_type"], "parent_managed")

    def test_user_skill_without_parent_repo_is_candidate_for_standalone_repo(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "user-skills"
            skill = self.make_skill(root / "sample")
            result = inspect_skill(skill, "user")
            self.assertEqual(result["recommended_repository_type"], "standalone_skill_repo")
            self.assertEqual(result["status"], "ready_for_manual_review")
            self.assertEqual(inspect_user_skill(skill)["repository_type"], "not_initialized")
            self.assertEqual(locate_skill(root, "sample"), skill.resolve())

    def test_user_skill_inside_parent_repo_is_not_initialized_as_nested_repo(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "user-skills"
            skill = self.make_skill(root / "sample")
            run_git(root, ["init"])
            run_git(root, ["config", "user.name", "Test User"])
            run_git(root, ["config", "user.email", "test@example.invalid"])
            run_git(root, ["add", "-A"])
            run_git(root, ["commit", "-m", "initial"])
            result = inspect_skill(skill, "user")
            self.assertEqual(result["recommended_repository_type"], "parent_managed_repo")
            self.assertEqual(result["status"], "blocked")
            self.assertEqual(inspect_user_skill(skill)["repository_type"], "parent_managed")

    def test_migration_preflight_rejects_symlink_content(self):
        with tempfile.TemporaryDirectory() as td:
            skill = self.make_skill(Path(td) / "sample")
            target = Path(td) / "target.txt"
            target.write_text("data", encoding="utf-8")
            link = skill / "link.txt"
            try:
                link.symlink_to(target)
            except (OSError, NotImplementedError):
                self.skipTest("Symlinks unavailable")
            result = inspect_skill(skill, "user")
            self.assertEqual(result["status"], "blocked")

    def test_user_skill_git_manager_refuses_secret_commit(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "user-skills"
            skill = self.make_skill(root / "sample")
            run_git(skill, ["init"])
            run_git(skill, ["config", "user.name", "Test User"])
            run_git(skill, ["config", "user.email", "test@example.invalid"])
            run_git(skill, ["add", "-A"])
            run_git(skill, ["commit", "-m", "initial"])
            (skill / ".env.local").write_text("secret\n", encoding="utf-8")
            with patch("sys.argv", [
                "skills_git_manager.py", "--root", str(root),
                "commit", "--skill", "sample", "--message", "unsafe",
            ]):
                with self.assertRaisesRegex(SystemExit, "sensitive Skill paths"):
                    skills_git_main()
            self.assertNotIn(".env.local", run_git(skill, ["ls-files"]).stdout.splitlines())

    def test_project_preflight_scans_only_direct_skills_under_agents_skills(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "project"
            skill = self.make_skill(root / ".agents" / "skills" / "sample")
            self.make_skill(root / "other-folder" / "nested-skill")
            run_git(root, ["init"])
            run_git(root, ["config", "user.name", "Test User"])
            run_git(root, ["config", "user.email", "test@example.invalid"])
            run_git(root, ["add", "-A"])
            run_git(root, ["commit", "-m", "initial"])
            found = skill_paths_for_root(root, "project")
            self.assertEqual([p.resolve() for p in found], [skill.resolve()])
            result = inspect_skill(found[0], "project")
            self.assertEqual(result["recommended_repository_type"], "project_parent_repo")
            self.assertEqual(result["status"], "ready_for_manual_review")



    def test_workspace_placeholders_remain_tracked_but_runtime_files_are_ignored(self):
        repository = Path(__file__).resolve().parents[1]
        tracked = run_git(repository, ["ls-files", "--", "workspace"]).stdout.splitlines()
        self.assertTrue(any(path.endswith(".gitkeep") for path in tracked))
        runtime_file = repository / "workspace" / "ci-private-test.json"
        runtime_file.write_text('{"private":true}', encoding="utf-8")
        try:
            ignored = run_git(repository, ["check-ignore", "--", "workspace/ci-private-test.json"])
            self.assertTrue(ignored.stdout.strip())
        finally:
            runtime_file.unlink(missing_ok=True)


    def test_migration_preflight_blocks_credential_like_files(self):
        with tempfile.TemporaryDirectory() as td:
            skill = self.make_skill(Path(td) / "sample")
            ssh = skill / ".ssh"
            ssh.mkdir()
            (ssh / "id_ed25519").write_text("private key placeholder\n", encoding="utf-8")
            result = inspect_skill(skill, "user")
            self.assertEqual(result["status"], "blocked")
            sensitive = next(x for x in result["checks"] if x["name"] == "sensitive_paths")
            self.assertFalse(sensitive["passed"])


    def test_project_skill_nested_repository_is_blocked_by_preflight(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "project"
            skill = self.make_skill(root / ".agents" / "skills" / "sample")
            run_git(root, ["init"])
            run_git(root, ["config", "user.name", "Test User"])
            run_git(root, ["config", "user.email", "test@example.invalid"])
            run_git(root, ["add", "-A"])
            run_git(root, ["commit", "-m", "parent project"])
            run_git(skill, ["init"])
            run_git(skill, ["config", "user.name", "Test User"])
            run_git(skill, ["config", "user.email", "test@example.invalid"])
            run_git(skill, ["add", "-A"])
            run_git(skill, ["commit", "-m", "nested Skill repo"])
            result = inspect_skill(skill, "project")
            self.assertEqual(result["status"], "blocked")
            boundary = next(x for x in result["checks"] if x["name"] == "repository_boundary")
            self.assertFalse(boundary["passed"])

if __name__ == "__main__":
    unittest.main()
