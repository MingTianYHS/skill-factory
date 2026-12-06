import shutil
import tempfile
import unittest
from pathlib import Path

import install_skill_suite as installer
import package_skill_suite as suite_builder


class SkillSuitePackagingTests(unittest.TestCase):
    def make_fixture(self, root):
        repo = Path(__file__).resolve().parents[1]
        skills = root / "skills"
        skills.mkdir(parents=True)
        shutil.copytree(repo / "skills" / "skill-creator", skills / "skill-creator")
        shutil.copytree(repo / "skills" / "skill-evolution", skills / "skill-evolution")
        for skill_id in ("skill-creator", "skill-evolution"):
            skill = skills / skill_id
            (skill / "workspace" / "private").mkdir(parents=True)
            (skill / "workspace" / "private" / "feedback.jsonl").write_text("sensitive\n", encoding="utf-8")
            (skill / "scripts" / "__pycache__").mkdir()
            (skill / "scripts" / "__pycache__" / "stale.pyc").write_bytes(b"bytecode")
        scripts = root / "scripts"
        scripts.mkdir()
        shutil.copy2(repo / "scripts" / "install_skill_suite.py", scripts / "install_skill_suite.py")

    def test_build_and_install_both_skills_as_one_transaction(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            self.make_fixture(root)
            output = root / "dist" / "skill-suite"
            archive = root / "dist" / "skill-suite.zip"
            suite_builder.build_suite(root, output, archive)
            self.assertTrue(archive.is_file())
            for skill_id in ("skill-creator", "skill-evolution"):
                built_skill = output / "skills" / skill_id
                self.assertFalse((built_skill / "workspace").exists())
                self.assertFalse((built_skill / "scripts" / "__pycache__").exists())
            skills_root = Path(tmp) / "user" / ".agents" / "skills"
            result = installer.install_suite(output, skills_root)
            self.assertEqual([Path(p).name for p in result["installed"]], ["skill-creator", "skill-evolution"])
            self.assertTrue((skills_root / "skill-creator" / "SKILL.md").is_file())
            self.assertTrue((skills_root / "skill-evolution" / "SKILL.md").is_file())
            for skill_id in ("skill-creator", "skill-evolution"):
                installed_skill = skills_root / skill_id
                self.assertFalse((installed_skill / "workspace").exists())
                self.assertFalse((installed_skill / "scripts" / "__pycache__").exists())

    def test_preflight_prevents_partial_install_when_one_destination_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            self.make_fixture(root)
            output = root / "dist" / "skill-suite"
            suite_builder.build_suite(root, output)
            skills_root = Path(tmp) / "user" / ".agents" / "skills"
            skills_root.mkdir(parents=True)
            (skills_root / "skill-evolution").mkdir()
            with self.assertRaisesRegex(ValueError, "refusing partial installation"):
                installer.install_suite(output, skills_root)
            self.assertFalse((skills_root / "skill-creator").exists())


if __name__ == "__main__":
    unittest.main()
