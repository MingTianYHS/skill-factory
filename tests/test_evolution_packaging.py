import shutil
import tempfile
import unittest
from pathlib import Path

import package_skill_evolution as builder
import install_skill_evolution as installer


class EvolutionPackagingTests(unittest.TestCase):
    def test_installer_requires_whole_tree_inventory_engine(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "skill-evolution"
            shutil.copytree(Path(builder.ROOT) / "skills" / "skill-evolution", source)
            inventory_script = source / "scripts" / "evolution_inventory.py"
            self.assertTrue(inventory_script.is_file())
            inventory_script.unlink()
            with self.assertRaisesRegex(ValueError, "evolution_inventory.py"):
                installer.verify_package(source)

    def test_canonical_source_build_and_direct_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            source = Path(builder.ROOT) / "skills" / "skill-evolution"
            local_source = root / "skills" / "skill-evolution"
            root.mkdir()
            local_source.parent.mkdir(parents=True)
            shutil.copytree(source, local_source)
            (local_source / "workspace" / "evolution").mkdir(parents=True)
            (local_source / "workspace" / "evolution" / "feedback.jsonl").write_text("sensitive\n", encoding="utf-8")
            (local_source / "scripts" / "__pycache__").mkdir()
            (local_source / "scripts" / "__pycache__" / "stale.pyc").write_bytes(b"bytecode")
            output = root / "dist" / "skill-evolution"
            archive = root / "dist" / "skill-evolution.zip"
            builder.build_package(root, output, archive)
            self.assertTrue(archive.is_file())
            self.assertFalse((output / "workspace").exists())
            self.assertFalse((output / "scripts" / "__pycache__").exists())
            verified, manifest = installer.verify_package(output)
            self.assertEqual(manifest["package_id"], "skill-evolution")
            package_root = Path(tmp) / "package-install" / ".agents" / "skills"
            installed = installer.install_package(verified, package_root)
            self.assertTrue(Path(installed["installed"], "SKILL.md").is_file())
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
                    root, root / "dist" / "rejected-evolution",
                    root / "dist" / "rejected-evolution.zip"
                )


if __name__ == "__main__":
    unittest.main()
