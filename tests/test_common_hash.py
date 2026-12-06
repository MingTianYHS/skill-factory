import tempfile
import unittest
from pathlib import Path

from common import sha256_tree, sensitive_skill_files


class TreeHashTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_large_file_is_included(self):
        before = sha256_tree(self.root)
        (self.root / "large.bin").write_bytes(b"x" * (5 * 1024 * 1024 + 1))
        self.assertNotEqual(before, sha256_tree(self.root))

    def test_git_metadata_is_excluded(self):
        (self.root / "source.txt").write_text("source", encoding="utf-8")
        before = sha256_tree(self.root)
        git = self.root / ".git"
        git.mkdir()
        (git / "config").write_text("metadata", encoding="utf-8")
        self.assertEqual(before, sha256_tree(self.root))


    def test_nested_git_metadata_is_rejected(self):
        (self.root / "nested").mkdir()
        (self.root / "nested" / ".git").mkdir()
        with self.assertRaisesRegex(ValueError, "Nested Git metadata"):
            sha256_tree(self.root)

    def test_git_worktree_pointer_file_is_excluded(self):
        (self.root / "source.txt").write_text("source", encoding="utf-8")
        before = sha256_tree(self.root)
        (self.root / ".git").write_text("gitdir: ../.git/worktrees/example\n", encoding="utf-8")
        self.assertEqual(before, sha256_tree(self.root))

    def test_symlink_is_rejected(self):
        target = self.root / "target.txt"
        target.write_text("data", encoding="utf-8")
        link = self.root / "link.txt"
        try:
            link.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks are unavailable on this platform")
        with self.assertRaises(ValueError):
            sha256_tree(self.root)

    def test_sensitive_paths_are_detected_but_workspace_is_ignored(self):
        (self.root / ".env.local").write_text("secret", encoding="utf-8")
        (self.root / "workspace").mkdir()
        (self.root / "workspace" / "credentials.json").write_text("runtime", encoding="utf-8")
        findings = sensitive_skill_files(self.root)
        self.assertEqual(findings, [".env.local"])


if __name__ == "__main__":
    unittest.main()
