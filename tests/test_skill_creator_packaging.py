import shutil
import tempfile
import unittest
from pathlib import Path

import install_skill_creator as installer
import package_skill_creator as builder


class SkillCreatorPackagingTests(unittest.TestCase):
    def test_canonical_source_build_and_direct_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            source = Path(builder.ROOT) / "skills" / "skill-creator"
            local_source = root / "skills" / "skill-creator"
            root.mkdir()
            local_source.parent.mkdir(parents=True)
            shutil.copytree(source, local_source)
            output = root / "dist" / "skill-creator"
            archive = root / "dist" / "skill-creator.zip"
            builder.build_package(root, output, archive)
            self.assertTrue(archive.is_file())
            verified, manifest = installer.verify_package(output)
            self.assertEqual(manifest["package_id"], "skill-creator")
            package_root = Path(tmp) / "package-install" / ".agents" / "skills"
            result = installer.install_package(verified, package_root)
            self.assertTrue(Path(result["installed"], "SKILL.md").is_file())
            direct_root = Path(tmp) / "direct-install" / ".agents" / "skills"
            direct = installer.install_package(source, direct_root)
            self.assertTrue((Path(direct["installed"]) / "PACKAGE-MANIFEST.json").is_file())
            with self.assertRaisesRegex(ValueError, "already exists"):
                installer.install_package(source, direct_root)


if __name__ == "__main__":
    unittest.main()
