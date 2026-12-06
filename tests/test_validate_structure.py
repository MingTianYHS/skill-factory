import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validate_structure.py"


class DistributableStructureTests(unittest.TestCase):
    def make_skill(self, root, name="skill-demo", references=True):
        root.mkdir()
        (root / "SKILL.md").write_text(
            f"---\\nname: {name}\\ndescription: Example.\\n---\\n# Example\\n", encoding="utf-8")
        if references:
            (root / "references").mkdir()
            (root / "references" / "guide.md").write_text("# Guide\\n", encoding="utf-8")

    def run_validator(self, root):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--skill", str(root), "--distributable"],
            capture_output=True, text=True, timeout=10)

    def test_references_layout_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "skill-demo"
            self.make_skill(root)
            self.assertEqual(self.run_validator(root).returncode, 0)

    def test_support_directories_are_optional_and_custom_layout_is_allowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "skill-demo"
            self.make_skill(root, references=False)
            (root / "prompts").mkdir()
            (root / "prompts" / "rules.prompt").write_text("rules", encoding="utf-8")
            (root / "config").mkdir()
            (root / "config" / "settings.toml").write_text("enabled = true", encoding="utf-8")
            (root / "workflows").mkdir()
            (root / "workflows" / "workflow.md").write_text("# Workflow", encoding="utf-8")
            result = self.run_validator(root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_skill_name_must_match_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "skill-demo"
            self.make_skill(root, "other-skill")
            result = self.run_validator(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("match its directory name", result.stdout)


if __name__ == "__main__":
    unittest.main()
