import shutil
import tempfile
import unittest
from pathlib import Path

import install_skill_creator as installer
import package_skill_creator as builder


class SkillCreatorPackagingTests(unittest.TestCase):
    def test_build_verify_and_install_standalone_creator(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            package = root / "packages" / "skill-creator"
            (package / "references").mkdir(parents=True)
            (package / "SKILL.md").write_text("---\nname: skill-creator\ndescription: Creator.\n---\n", encoding="utf-8")
            (package / "references" / "create.md").write_text("# Create\n", encoding="utf-8")
            (root / "schemas").mkdir()
            (root / "schemas" / "skill-handoff.schema.json").write_text("{}", encoding="utf-8")
            scripts = root / "scripts"
            scripts.mkdir()
            actual_installer = Path(builder.ROOT) / "scripts" / "install_skill_creator.py"
            shutil.copy2(actual_installer, scripts / actual_installer.name)
            output = root / "dist" / "skill-creator"
            archive = root / "dist" / "skill-creator.zip"
            builder.build_package(root, output, archive)
            self.assertTrue(archive.is_file())
            verified, manifest = installer.verify_package(output)
            self.assertEqual(manifest["package_id"], "skill-creator")
            skills_root = Path(tmp) / "user" / ".agents" / "skills"
            result = installer.install_package(verified, skills_root)
            self.assertTrue(Path(result["installed"], "SKILL.md").is_file())
            with self.assertRaisesRegex(ValueError, "already exists"):
                installer.install_package(verified, skills_root)


if __name__ == "__main__":
    unittest.main()
