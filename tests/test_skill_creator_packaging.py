import shutil
import tempfile
import unittest
from pathlib import Path

import install_skill_creator as installer
import package_skill_creator as builder


class SkillCreatorPackagingTests(unittest.TestCase):
    def test_handoff_schema_consumer_is_required_for_install_and_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            source = root / "skills" / "skill-creator"
            source.parent.mkdir(parents=True)
            shutil.copytree(Path(builder.ROOT) / "skills" / "skill-creator", source)
            validator = source / "scripts" / "validate_handoff.py"
            self.assertTrue(validator.is_file())
            validator.unlink()

            with self.assertRaisesRegex(ValueError, "validate_handoff.py"):
                installer.verify_package(source)
            with self.assertRaisesRegex(ValueError, "validate_handoff.py"):
                builder.build_package(
                    root, root / "dist" / "skill-creator",
                    root / "dist" / "skill-creator.zip"
                )

    def test_canonical_source_build_and_direct_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            source = Path(builder.ROOT) / "skills" / "skill-creator"
            local_source = root / "skills" / "skill-creator"
            root.mkdir()
            local_source.parent.mkdir(parents=True)
            shutil.copytree(source, local_source)
            (local_source / "workspace" / "private").mkdir(parents=True)
            (local_source / "workspace" / "private" / "feedback.jsonl").write_text("sensitive\n", encoding="utf-8")
            (local_source / "scripts" / "__pycache__").mkdir()
            (local_source / "scripts" / "__pycache__" / "stale.pyc").write_bytes(b"bytecode")
            output = root / "dist" / "skill-creator"
            archive = root / "dist" / "skill-creator.zip"
            builder.build_package(root, output, archive)
            self.assertTrue(archive.is_file())
            self.assertFalse((output / "workspace").exists())
            self.assertFalse((output / "scripts" / "__pycache__").exists())
            verified, manifest = installer.verify_package(output)
            self.assertEqual(manifest["package_id"], "skill-creator")
            package_root = Path(tmp) / "package-install" / ".agents" / "skills"
            result = installer.install_package(verified, package_root)
            self.assertTrue(Path(result["installed"], "SKILL.md").is_file())
            direct_root = Path(tmp) / "direct-install" / ".agents" / "skills"
            direct = installer.install_package(local_source, direct_root)
            direct_installed = Path(direct["installed"])
            self.assertTrue((direct_installed / "PACKAGE-MANIFEST.json").is_file())
            self.assertFalse((direct_installed / "workspace").exists())
            self.assertFalse((direct_installed / "scripts" / "__pycache__").exists())
            with self.assertRaisesRegex(ValueError, "already exists"):
                installer.install_package(local_source, direct_root)

            (local_source / "credentials").mkdir()
            (local_source / "credentials" / "api-token.json").write_text("secret", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Credential-like"):
                installer.verify_package(local_source)
            with self.assertRaisesRegex(ValueError, "Credential-like"):
                builder.build_package(
                    root, root / "dist" / "rejected-creator",
                    root / "dist" / "rejected-creator.zip"
                )


if __name__ == "__main__":
    unittest.main()
