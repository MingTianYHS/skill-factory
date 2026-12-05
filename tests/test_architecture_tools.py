import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class ArchitectureToolTests(unittest.TestCase):
    def test_complex_profile_recommends_modular_single_entry(self):
        out = subprocess.check_output([
            sys.executable, str(ROOT / "scripts/analyze_complexity.py"),
            "--complexity", "complex", "--tools", "some",
            "--domain", "mixed", "--frequency", "often"
        ], text=True)
        data = json.loads(out)
        self.assertEqual(data["architecture"], "modular_complex_skill")
        self.assertEqual(data["entrypoint"], "single_skill")
        self.assertEqual(data["recommendations"]["references"], "domain_scoped")
        self.assertIn("regression", data["recommendations"]["testing"])

    def test_reference_validator_detects_missing_link(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "SKILL.md").write_text("---\\nname: x\\ndescription: y\\n---\\n[missing](references/nope.md)\\n")
            p = subprocess.run([sys.executable, str(ROOT / "scripts/validate_references.py"), "--skill", td],
                               capture_output=True, text=True)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("missing reference", p.stdout)

    def test_reference_validator_accepts_existing_link(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "SKILL.md").write_text("---\\nname: x\\ndescription: y\\n---\\n[ok](references/ok.md)\\n")
            (root / "references").mkdir()
            (root / "references/ok.md").write_text("# ok\\n")
            p = subprocess.run([sys.executable, str(ROOT / "scripts/validate_references.py"), "--skill", td],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

if __name__ == "__main__":
    unittest.main()
