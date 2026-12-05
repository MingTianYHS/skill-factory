import json
import tempfile
import unittest
from pathlib import Path

from common import sha256_tree, write_json
from migrate_manifest_v21 import build_migration


class ManifestMigrationTests(unittest.TestCase):
    def make_manifest(self, root, *, valid_hash=True):
        managed = root / "managed" / "sample"
        snapshot = managed / "versions" / "baseline" / "content"
        snapshot.mkdir(parents=True)
        (snapshot / "SKILL.md").write_text("baseline\n", encoding="utf-8")
        source = root / "source-skill"
        source.mkdir()
        (source / "SKILL.md").write_text("live source\n", encoding="utf-8")
        digest = sha256_tree(snapshot)
        manifest = {
            "schema_version": "2.0", "skill_id": "sample",
            "source_path": str(source), "source_scope": "user",
            "current_version_id": "baseline",
            "content_hash": digest if valid_hash else "0" * 64,
        }
        path = managed / "manifest.json"
        write_json(path, manifest)
        return path

    def test_migration_is_prepared_without_writing(self):
        with tempfile.TemporaryDirectory() as td:
            path = self.make_manifest(Path(td))
            before = path.read_text(encoding="utf-8")
            updated, report = build_migration(path)
            self.assertEqual(report["status"], "ready")
            self.assertEqual(updated["schema_version"], "2.1")
            self.assertTrue(updated["asset_id"].startswith("asset-"))
            self.assertEqual(path.read_text(encoding="utf-8"), before)

    def test_hash_mismatch_blocks_migration(self):
        with tempfile.TemporaryDirectory() as td:
            path = self.make_manifest(Path(td), valid_hash=False)
            updated, report = build_migration(path)
            self.assertEqual(report["status"], "blocked")
            self.assertEqual(updated["schema_version"], "2.0")


if __name__ == "__main__":
    unittest.main()
