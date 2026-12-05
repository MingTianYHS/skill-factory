import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable

class FeedbackEngineTests(unittest.TestCase):
    def run_script(self, name, *args, expected=0):
        result = subprocess.run([PYTHON, str(ROOT / "scripts" / name), *map(str, args)],
                                cwd=ROOT, text=True, capture_output=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def test_skill_and_factory_feedback_recording_and_analysis(self):
        with tempfile.TemporaryDirectory() as td:
            workspace = Path(td) / "workspace"
            self.run_script("record_feedback.py", "--subject-type", "skill", "--skill-id", "resume-helper",
                            "--version-id", "v1", "--run-id", "run-1", "--outcome", "failure",
                            "--category", "instruction_ambiguity", "--summary", "Output instructions were unclear.",
                            "--workspace", workspace)
            self.run_script("record_feedback.py", "--subject-type", "factory", "--outcome", "observation",
                            "--category", "workflow_friction", "--summary", "Discovery requires too many manual steps.",
                            "--workspace", workspace)
            records = [json.loads(x) for x in (workspace / "feedback/feedback.jsonl").read_text().splitlines()]
            self.assertEqual(records[0]["subject_type"], "skill")
            self.assertEqual(records[1]["subject_type"], "factory")
            self.assertEqual(records[1]["subject_id"], "skill-factory")
            out = Path(td) / "analysis"
            self.run_script("analyze_feedback.py", "--input", workspace / "feedback/feedback.jsonl", "--output-dir", out)
            report = json.loads((out / "latest.json").read_text())
            self.assertEqual(report["proposal_count"], 2)
            proposals = list((out / "proposals").glob("PROP-*.json"))
            self.assertEqual(len(proposals), 2)
            subjects = {json.loads(p.read_text())["subject_type"] for p in proposals}
            self.assertEqual(subjects, {"skill", "factory"})

    def test_feedback_rejects_possible_secret(self):
        with tempfile.TemporaryDirectory() as td:
            result = subprocess.run([PYTHON, str(ROOT / "scripts/record_feedback.py"),
                                     "--subject-type", "factory", "--outcome", "observation",
                                     "--category", "other", "--summary", "api_key=abc", "--workspace", td],
                                    text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Possible secret", result.stderr)



    def test_installer_uses_explicit_target_and_refuses_overwrite(self):
        import shutil
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "user" / ".agents" / "skills" / "skill-factory"
            self.run_script("install_global.py", "--target", target)
            self.assertTrue((target / "SKILL.md").is_file())
            self.assertIn("name: skill-factory", (target / "SKILL.md").read_text(encoding="utf-8"))
            result = subprocess.run([PYTHON, str(ROOT / "scripts/install_global.py"), "--target", str(target)],
                                    cwd=ROOT, text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("refusing to overwrite", result.stderr.lower())

    def test_discovery_records_scope_hash_and_duplicate_names(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "skills"
            for folder in ("one", "two"):
                skill = root / folder
                skill.mkdir(parents=True)
                (skill / "SKILL.md").write_text("---\nname: shared-skill\ndescription: A shared skill.\n---\n# Skill\n")
            output = Path(td) / "inventory.json"
            self.run_script("discover_skills.py", "--root", root, "--output", output)
            inventory = json.loads(output.read_text())
            self.assertEqual(inventory["count"], 2)
            self.assertTrue(all(x["scope"] == "custom" for x in inventory["skills"]))
            self.assertTrue(all(len(x["content_hash"]) == 64 for x in inventory["skills"]))
            self.assertTrue(all(any("Duplicate name" in warning for warning in x["warnings"]) for x in inventory["skills"]))

    def test_create_skill_scaffold_is_non_destructive(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / ".agents" / "skills"
            self.run_script("create_skill.py", "--name", "Interview Prep", "--description", "Prepare for structured interviews.",
                            "--scope", "user", "--output-root", out)
            skill = out / "interview-prep" / "SKILL.md"
            self.assertTrue(skill.is_file())
            self.assertIn('name: interview-prep', skill.read_text())
            result = subprocess.run([PYTHON, str(ROOT / "scripts/create_skill.py"), "--name", "Interview Prep",
                                     "--description", "Prepare for structured interviews.", "--scope", "user", "--output-root", out],
                                    text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)


    def test_external_change_detection_and_reconciliation_snapshot(self):
        import shutil
        skill_id = "test-versioned-skill"
        managed = ROOT / "workspace/managed" / skill_id
        if managed.exists(): shutil.rmtree(managed)
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / "source-skill"
            source.mkdir()
            skill_text = "---\nname: test-versioned-skill\ndescription: initial\n---\n# Initial\n"
            (source / "SKILL.md").write_text(skill_text)
            baseline = managed / "versions/baseline"
            baseline.mkdir(parents=True)
            (baseline / "SKILL.md").write_text(skill_text)
            from hashlib import sha256
            import sys as _sys
            _sys.path.insert(0, str(ROOT / "scripts"))
            from common import sha256_tree, write_json
            write_json(managed / "manifest.json", {"schema_version": "1.0", "skill_id": skill_id,
                       "source_path": str(source), "content_hash": sha256_tree(baseline), "current_version_id": "baseline"})
            (source / "SKILL.md").write_text(skill_text.replace("initial", "externally changed"))
            changed = subprocess.run([PYTHON, str(ROOT / "scripts/check_external_changes.py"), "--skill-id", skill_id],
                                     text=True, capture_output=True)
            self.assertEqual(changed.returncode, 3, changed.stdout + changed.stderr)
            self.run_script("version_manager.py", "snapshot", "--skill-id", skill_id, "--version-id", "v2",
                            "--source", source, "--allowed-root", Path(td))
            unchanged = self.run_script("check_external_changes.py", "--skill-id", skill_id)
            self.assertIn('"status": "unchanged"', unchanged.stdout)
            self.run_script("candidate.py", "create", "--skill-id", skill_id,
                            "--proposal-id", "proposal-from-current", "--base-version", "current")
            candidate = managed / "candidates/proposal-from-current/content/SKILL.md"
            self.assertIn("externally changed", candidate.read_text())
        shutil.rmtree(managed, ignore_errors=True)

    def test_candidate_publish_and_guarded_rollback(self):
        skill_id, candidate_id = "test-release-skill", "proposal-test-release"
        managed = ROOT / "workspace/managed" / skill_id
        if managed.exists():
            import shutil; shutil.rmtree(managed)
        with tempfile.TemporaryDirectory() as td:
            allowed = Path(td) / "skills"
            destination = allowed / skill_id
            destination.mkdir(parents=True)
            (destination / "SKILL.md").write_text("---\nname: test-release-skill\ndescription: baseline\n---\n# Baseline\n")
            baseline = managed / "versions/baseline"
            baseline.mkdir(parents=True)
            (baseline / "SKILL.md").write_text((destination / "SKILL.md").read_text())
            from common import sha256_tree, write_json
            write_json(managed / "manifest.json", {"schema_version": "2.0", "skill_id": skill_id,
                       "source_path": str(destination), "content_hash": sha256_tree(baseline),
                       "current_version_id": "baseline", "current_version_hash": sha256_tree(baseline)})
            self.run_script("candidate.py", "create", "--skill-id", skill_id, "--proposal-id", candidate_id)
            candidate_file = managed / "candidates" / candidate_id / "content/SKILL.md"
            candidate_file.write_text(candidate_file.read_text().replace("# Baseline", "# Improved"))
            self.run_script("candidate.py", "refresh", "--skill-id", skill_id, "--proposal-id", candidate_id,
                            "--reason", "Clarified task outcome")
            self.run_script("evaluate_candidate.py", "--skill-id", skill_id, "--candidate-id", candidate_id)
            approval_out = self.run_script("release_manager.py", "approve", "--skill-id", skill_id,
                                           "--candidate-id", candidate_id, "--destination", destination,
                                           "--allowed-root", allowed, "--approved-by", "test-user")
            approval = json.loads(approval_out.stdout)
            # Any post-approval destination change invalidates the approval.
            (destination / "SKILL.md").write_text("---\nname: test-release-skill\ndescription: external\n---\n# External\n")
            self.run_script("release_manager.py", "publish", "--skill-id", skill_id,
                            "--candidate-id", candidate_id, "--approval-id", approval["approval_id"], expected=1)
            (destination / "SKILL.md").write_text((baseline / "SKILL.md").read_text())
            # Re-approve the exact candidate after restoring the reviewed baseline.
            approval_out = self.run_script("release_manager.py", "approve", "--skill-id", skill_id,
                                           "--candidate-id", candidate_id, "--destination", destination,
                                           "--allowed-root", allowed, "--approved-by", "test-user")
            approval = json.loads(approval_out.stdout)
            rel_out = self.run_script("release_manager.py", "publish", "--skill-id", skill_id,
                                      "--candidate-id", candidate_id, "--approval-id", approval["approval_id"])
            release = json.loads(rel_out.stdout)
            published_manifest = json.loads((managed / "manifest.json").read_text())
            self.assertEqual(published_manifest["current_version_id"], release["new_version_id"])
            self.assertTrue((managed / "versions" / release["new_version_id"] / "content/SKILL.md").is_file())
            self.assertIn("# Improved", (destination / "SKILL.md").read_text())
            check = self.run_script("check_external_changes.py", "--skill-id", skill_id)
            self.assertIn('"status": "unchanged"', check.stdout)
            # Rollback must also refuse to overwrite a post-release external edit.
            (destination / "SKILL.md").write_text((destination / "SKILL.md").read_text() + "\nExternal edit\n")
            self.run_script("release_manager.py", "rollback", "--release-id", release["release_id"], expected=1)
            (destination / "SKILL.md").write_text((managed / "candidates" / candidate_id / "content/SKILL.md").read_text())
            self.run_script("release_manager.py", "rollback", "--release-id", release["release_id"])
            self.assertIn("# Baseline", (destination / "SKILL.md").read_text())
            managed_manifest = json.loads((managed / "manifest.json").read_text())
            self.assertEqual(managed_manifest["current_version_id"], "baseline")
            self.assertEqual(managed_manifest["content_hash"], sha256_tree(baseline))
        import shutil
        shutil.rmtree(managed, ignore_errors=True)


    def test_factory_discovery_excludes_workspace_and_secret_runtime_data(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "skills"
            factory = root / "skill-factory"
            factory.mkdir(parents=True)
            (factory / "SKILL.md").write_text(
                "---\nname: skill-factory\ndescription: Factory package.\n---\n# Factory\n",
                encoding="utf-8",
            )
            workspace = factory / "workspace"
            workspace.mkdir()
            (workspace / "feedback.json").write_text("private runtime data", encoding="utf-8")
            (factory / ".env.local").write_text("secret", encoding="utf-8")
            output = Path(td) / "inventory.json"
            self.run_script("discover_skills.py", "--root", root, "--output", output)
            inventory = json.loads(output.read_text(encoding="utf-8"))
            record = inventory["skills"][0]
            self.assertEqual(record["files"], ["SKILL.md"])
            self.assertEqual(record["content_hash"], record["source_hash"])


    def test_import_refuses_credential_like_skill_files(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / "sample"
            source.mkdir()
            (source / "SKILL.md").write_text("---\nname: sample\n---\n# Sample\n", encoding="utf-8")
            (source / ".env.local").write_text("secret\n", encoding="utf-8")
            workspace = root / "workspace" / "managed"
            result = self.run_script(
                "import_skill.py", "--source", source, "--allowed-root", root,
                "--workspace", workspace, expected=1,
            )
            self.assertIn("credential-like Skill paths", result.stderr)
            self.assertFalse((workspace / "sample").exists())

if __name__ == "__main__": unittest.main()
