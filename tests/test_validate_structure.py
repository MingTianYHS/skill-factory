import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validate_structure.py"


class DistributableStructureTests(unittest.TestCase):
    def make_skill(self, root, name="skill-demo"):
        root.mkdir()
        (root / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: Example.\n---\n# Example\n", encoding="utf-8")
        (root / "references").mkdir()
        (root / "references" / "guide.md").write_text("# Guide\n", encoding="utf-8")

    def run_validator(self, root):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--skill", str(root), "--distributable"],
            capture_output=True, text=True, timeout=10)

    def test_valid_references_layout_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "skill-demo"
            self.make_skill(root)
            self.assertEqual(self.run_validator(root).returncode, 0)

    def test_skill_local_workflows_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "skill-demo"
            self.make_skill(root)
            (root / "workflows").mkdir()
            result = self.run_validator(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("workflows/", result.stdout)

    def test_skill_name_must_match_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "skill-demo"
            self.make_skill(root, "other-skill")
            result = self.run_validator(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("match its directory name", result.stdout)


if __name__ == "__main__":
    unittest.main()
