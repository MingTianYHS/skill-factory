import json
import tempfile
import unittest
from pathlib import Path

import install_skill_suite as installer
import package_skill_evolution as evolution_builder
import package_skill_suite as suite_builder


class SkillSuitePackagingTests(unittest.TestCase):
    def make_fixture(self, root):
        creator = root / "packages" / "skill-creator"
        evolution = root / "packages" / "skill-evolution"
        (creator / "references").mkdir(parents=True)
        (creator / "SKILL.md").write_text("---\nname: skill-creator\ndescription: Creator.\n---\n", encoding="utf-8")
        (creator / "references" / "create.md").write_text("# Create\n", encoding="utf-8")
        (evolution / "references").mkdir(parents=True)
        (evolution / "SKILL.md").write_text("---\nname: skill-evolution\ndescription: Evolution.\n---\n", encoding="utf-8")
        (evolution / "references" / "observe.md").write_text("# Observe\n", encoding="utf-8")
        schemas = root / "schemas"
        schemas.mkdir()
        (schemas / "skill-handoff.schema.json").write_text("{}", encoding="utf-8")
        for name in evolution_builder.SCHEMA_FILES:
            (schemas / name).write_text("{}", encoding="utf-8")
        scripts = root / "scripts"
        scripts.mkdir()
        for name in evolution_builder.SCRIPT_FILES:
            (scripts / name).write_text("# bundled dependency\n", encoding="utf-8")
        (scripts / "common.py").write_text("def has_symlink_component(path):\n    return False\n", encoding="utf-8")
        (scripts / "install_skill_evolution.py").write_text(
            "import json\ndef verify_package(root):\n"
            "    root = __import__('pathlib').Path(root)\n"
            "    return root, json.loads((root / 'PACKAGE-MANIFEST.json').read_text())\n",
            encoding="utf-8")
        (scripts / "install_skill_creator.py").write_text(
            "import json\ndef verify_package(root):\n"
            "    root = __import__('pathlib').Path(root)\n"
            "    return root, json.loads((root / 'PACKAGE-MANIFEST.json').read_text())\n",
            encoding="utf-8")
        (scripts / "install_skill_suite.py").write_text("# suite installer\n", encoding="utf-8")
        docs = root / "docs"
        docs.mkdir()
        (docs / "EVOLUTION_USER_GUIDE.md").write_text("# Guide\n", encoding="utf-8")

    def test_build_and_install_both_skills_as_one_transaction(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            self.make_fixture(root)
            output = root / "dist" / "skill-suite"
            archive = root / "dist" / "skill-suite.zip"
            suite_builder.build_suite(root, output, archive)
            self.assertTrue(archive.is_file())
            skills_root = Path(tmp) / "user" / ".agents" / "skills"
            result = installer.install_suite(output, skills_root)
            self.assertEqual([Path(p).name for p in result["installed"]], ["skill-creator", "skill-evolution"])
            self.assertTrue((skills_root / "skill-creator" / "SKILL.md").is_file())
            self.assertTrue((skills_root / "skill-evolution" / "SKILL.md").is_file())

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
