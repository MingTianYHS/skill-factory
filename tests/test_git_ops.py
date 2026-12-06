import tempfile
import unittest
from pathlib import Path

from git_ops import (
    GitError, create_branch, create_commit, discover_repo, get_status,
    reject_ignored_paths, resolve_managed_path, require_clean, run_git, stage_paths,
)


class GitOpsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        run_git(self.repo, ["init"])
        run_git(self.repo, ["config", "user.name", "Test User"])
        run_git(self.repo, ["config", "user.email", "test@example.invalid"])
        (self.repo / "README.md").write_text("base\n", encoding="utf-8")
        stage_paths(self.repo, ["README.md"])
        create_commit(self.repo, "initial")

    def tearDown(self):
        self.tmp.cleanup()

    def test_discover_repo_and_status(self):
        info = discover_repo(self.repo / "README.md")
        self.assertEqual(info.root, self.repo.resolve())
        self.assertIn(get_status(self.repo).branch, ("main", "master"))
        self.assertFalse(get_status(self.repo).dirty)

    def test_stage_only_explicit_paths(self):
        (self.repo / "README.md").write_text("changed\n", encoding="utf-8")
        (self.repo / "private.txt").write_text("private\n", encoding="utf-8")
        stage_paths(self.repo, ["README.md"])
        staged = run_git(self.repo, ["diff", "--cached", "--name-only"]).stdout.splitlines()
        self.assertEqual(staged, ["README.md"])

    def test_reject_outside_managed_path(self):
        with self.assertRaises(GitError):
            resolve_managed_path(self.repo, self.repo.parent / "outside")

    def test_reject_git_metadata_path(self):
        with self.assertRaises(GitError):
            resolve_managed_path(self.repo, ".git/config")

    def test_create_branch(self):
        create_branch(self.repo, "test/branch")
        self.assertEqual(get_status(self.repo).branch, "test/branch")

    def test_require_clean_rejects_tracked_changes_but_can_allow_untracked(self):
        (self.repo / "untracked.txt").write_text("data", encoding="utf-8")
        require_clean(self.repo, allow_untracked=True)
        (self.repo / "README.md").write_text("changed", encoding="utf-8")
        with self.assertRaises(GitError):
            require_clean(self.repo, allow_untracked=True)



    def test_reject_ignored_paths_blocks_new_ignored_files_but_allows_tracked_files(self):
        (self.repo / ".gitignore").write_text("*.ignored\\n", encoding="utf-8")
        (self.repo / "tracked.ignored").write_text("tracked source\\n", encoding="utf-8")
        run_git(self.repo, ["add", ".gitignore"])
        run_git(self.repo, ["add", "-f", "tracked.ignored"])
        create_commit(self.repo, "track ignored source")
        reject_ignored_paths(self.repo, ["tracked.ignored"])
        (self.repo / "new.ignored").write_text("new source\\n", encoding="utf-8")
        with self.assertRaisesRegex(GitError, "Git-ignored file"):
            reject_ignored_paths(self.repo, ["new.ignored"])

if __name__ == "__main__":
    unittest.main()
