import tempfile
import unittest
from pathlib import Path

import migrate_evolution_workspace as migration


class EvolutionWorkspaceMigrationTests(unittest.TestCase):
    def test_dry_run_reports_hashes_without_copying(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "workspace" / "flywheel"
            source.mkdir(parents=True)
            (source / "observations.jsonl").write_text('{"observation_id":"OBS-1"}\n', encoding="utf-8")
            destination = root / "workspace" / "evolution"
            result = migration.migrate(source, destination)
            self.assertEqual(result["status"], "dry_run")
            self.assertFalse(destination.exists())
            self.assertEqual(result["file_count"], 1)
            self.assertEqual(len(result["files"]["observations.jsonl"]["sha256"]), 64)

    def test_apply_copies_exact_bytes_and_preserves_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "legacy"
            source.mkdir()
            original = b'{"observation_id":"OBS-abc","recorded_at":"2026-12-05T00:00:00Z"}\n'
            (source / "observations.jsonl").write_bytes(original)
            destination = root / "evolution"
            result = migration.migrate(source, destination, apply=True)
            self.assertEqual(result["status"], "copied_verified")
            self.assertEqual((destination / "observations.jsonl").read_bytes(), original)
            self.assertEqual((source / "observations.jsonl").read_bytes(), original)

    def test_existing_destination_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, destination = root / "old", root / "new"
            source.mkdir()
            destination.mkdir()
            marker = destination / "keep.txt"
            marker.write_text("keep", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "already exists"):
                migration.migrate(source, destination, apply=True)
            self.assertEqual(marker.read_text(encoding="utf-8"), "keep")

    def test_symlink_source_entries_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "old"
            source.mkdir()
            target = root / "target.txt"
            target.write_text("secret", encoding="utf-8")
            try:
                (source / "linked.txt").symlink_to(target)
            except (OSError, NotImplementedError):
                self.skipTest("Symlinks unavailable")
            with self.assertRaisesRegex(ValueError, "symlinks"):
                migration.migrate(source, root / "new")


if __name__ == "__main__":
    unittest.main()
