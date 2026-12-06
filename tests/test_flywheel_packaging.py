import tempfile
import unittest
from pathlib import Path

import package_feedback_flywheel as builder
import install_feedback_flywheel as installer


class FlywheelPackagingTests(unittest.TestCase):
    def test_build_verify_and_install_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            (root / "packages" / "skill-feedback-flywheel" / "workflows").mkdir(parents=True)
            (root / "packages" / "skill-feedback-flywheel" / "SKILL.md").write_text("---\nname: skill-feedback-flywheel\ndescription: Test package.\n---\n", encoding="utf-8")
            for name in builder.SCRIPT_FILES:
                path = root / "scripts" / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("# test\n", encoding="utf-8")
            for name in builder.SCHEMA_FILES:
                path = root / "schemas" / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("{}", encoding="utf-8")
            (root / "docs").mkdir()
            (root / "docs" / "FEEDBACK_FLYWHEEL_USER_GUIDE.md").write_text("# Guide\n", encoding="utf-8")
            output = Path(tmp) / "dist" / "skill-feedback-flywheel"
            archive = Path(tmp) / "dist" / "skill-feedback-flywheel.zip"
            result = builder.build_package(root, output, archive)
            self.assertTrue(archive.is_file())
            verified, manifest = installer.verify_package(output)
            self.assertEqual(manifest["package_id"], "skill-feedback-flywheel")
            skills_root = Path(tmp) / "user" / ".agents" / "skills"
            installed = installer.install_package(verified, skills_root)
            self.assertTrue(Path(installed["installed"], "SKILL.md").is_file())
            with self.assertRaisesRegex(ValueError, "already exists"):
                installer.install_package(verified, skills_root)


if __name__ == "__main__":
    unittest.main()
