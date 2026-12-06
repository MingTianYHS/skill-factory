import shutil
import tempfile
import unittest
from pathlib import Path

import package_skill_evolution as builder
import install_skill_evolution as installer


class EvolutionPackagingTests(unittest.TestCase):
    def test_canonical_source_build_and_direct_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            source = Path(builder.ROOT) / "skills" / "skill-evolution"
            local_source = root / "skills" / "skill-evolution"
            root.mkdir()
            local_source.parent.mkdir(parents=True)
            shutil.copytree(source, local_source)
            output = root / "dist" / "skill-evolution"
            archive = root / "dist" / "skill-evolution.zip"
            builder.build_package(root, output, archive)
            self.assertTrue(archive.is_file())
            verified, manifest = installer.verify_package(output)
            self.assertEqual(manifest["package_id"], "skill-evolution")
            package_root = Path(tmp) / "package-install" / ".agents" / "skills"
            installed = installer.install_package(verified, package_root)
            self.assertTrue(Path(installed["installed"], "SKILL.md").is_file())
            direct_root = Path(tmp) / "direct-install" / ".agents" / "skills"
            direct = installer.install_package(source, direct_root)
            self.assertTrue((Path(direct["installed"]) / "PACKAGE-MANIFEST.json").is_file())
            with self.assertRaisesRegex(ValueError, "already exists"):
                installer.install_package(source, direct_root)


if __name__ == "__main__":
    unittest.main()
