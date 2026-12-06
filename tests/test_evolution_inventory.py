import tempfile
import unittest
from pathlib import Path

from evolution_inventory import inventory_skill


class EvolutionInventoryTests(unittest.TestCase):
    def test_inventories_custom_hidden_unknown_and_binary_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "demo"
            (root / "prompts").mkdir(parents=True)
            (root / "config").mkdir()
            (root / "workspace").mkdir()
            (root / "SKILL.md").write_text("---\\nname: demo\\ndescription: test\\n---\\n", encoding="utf-8")
            (root / "prompts" / ".hidden.prompt").write_text("hidden", encoding="utf-8")
            (root / "config" / "settings.unknown").write_text("opaque config", encoding="utf-8")
            (root / "config" / "image.bin").write_bytes(b"\\x00\\x01\\xff")
            (root / "workspace" / "session.json").write_text("{}", encoding="utf-8")
            (root / ".env").write_text("TOKEN=do-not-print", encoding="utf-8")
            result = inventory_skill(root)
            by_path = {entry["path"]: entry for entry in result["files"]}
            self.assertEqual(by_path["prompts/.hidden.prompt"]["content_kind"], "text")
            self.assertIn("config/settings.unknown", by_path)
            self.assertEqual(by_path["config/image.bin"]["content_kind"], "binary")
            self.assertEqual(by_path["workspace/session.json"]["diagnosis"], "protected")
            self.assertEqual(by_path[".env"]["diagnosis"], "protected")
            self.assertNotIn("TOKEN=do-not-print", str(result))
            self.assertEqual(result["summary"]["file_count"], 6)

    def test_git_ignored_source_file_is_explicitly_classified(self):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "demo"
            root.mkdir()
            subprocess.run(["git", "init", str(root)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(root), "config", "user.name", "Test"], check=True)
            subprocess.run(["git", "-C", str(root), "config", "user.email", "test@example.invalid"], check=True)
            (root / "SKILL.md").write_text("---\\nname: demo\\ndescription: test\\n---\\n", encoding="utf-8")
            (root / ".gitignore").write_text("*.ignored\\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(root), "add", "SKILL.md", ".gitignore"], check=True)
            subprocess.run(["git", "-C", str(root), "commit", "-m", "baseline"], check=True, capture_output=True)
            (root / "extra.ignored").write_text("not committed", encoding="utf-8")
            result = inventory_skill(root, repository=root, skill_path=".")
            entry = next(x for x in result["files"] if x["path"] == "extra.ignored")
            self.assertEqual(entry["git_status"], "ignored")
            self.assertIsNone(entry["diagnosis"])


if __name__ == "__main__":
    unittest.main()
