import json
import tempfile
import unittest
from unittest.mock import patch
import release_manager
from pathlib import Path

from common import file_manifest, sha256_tree, write_json
from git_ops import run_git
from git_release import approve_candidate, publish_candidate, rollback_release


class GitReleaseTests(unittest.TestCase):
    def make_repo(self, root, relative="."):
        root.mkdir(parents=True, exist_ok=True)
        run_git(root, ["init"])
        run_git(root, ["config", "user.name", "Test User"])
        run_git(root, ["config", "user.email", "test@example.invalid"])
        target = root if relative == "." else root / relative
        target.mkdir(parents=True, exist_ok=True)
        (target / "SKILL.md").write_text("base\n", encoding="utf-8")
        (root / ".gitignore").write_text("*.secret\n", encoding="utf-8")
        if relative != ".":
            (root / "project.txt").write_text("keep me\n", encoding="utf-8")
        run_git(root, ["add", "-A"])
        run_git(root, ["commit", "-m", "initial"])
        return target

    def run_release(self, root, destination, workspace):
        candidate = workspace / "managed" / "demo-skill" / "candidates" / "PROP-1" / "content"
        candidate.mkdir(parents=True)
        (candidate / "SKILL.md").write_text("candidate\n", encoding="utf-8")
        (candidate / "extra.txt").write_text("new content\n", encoding="utf-8")
        base_hash = sha256_tree(destination)
        candidate_hash = sha256_tree(candidate)
        manifest = {"asset_id": "asset-test", "base_hash": base_hash}
        evaluation = {"status": "passed", "candidate_hash": candidate_hash}
        approval = approve_candidate(
            repository=root, destination=destination, allowed_roots=[root],
            candidate_hash=candidate_hash, candidate_id="PROP-1", skill_id="demo-skill",
            approved_by="test", evaluation=evaluation, manifest=manifest,
        )
        approval_path = candidate.parent / "approval.json"
        write_json(approval_path, approval)
        managed = workspace / "managed" / "demo-skill"
        managed.mkdir(parents=True, exist_ok=True)
        write_json(managed / "manifest.json", {
            "skill_id": "demo-skill", "current_version_id": "baseline",
            "content_hash": base_hash,
        })
        release = publish_candidate(
            repository=root, candidate_content=candidate, approval_path=approval_path,
            approval=approval, skill_id="demo-skill", candidate_id="PROP-1",
            candidate_hash=candidate_hash, workspace_root=workspace,
        )
        self.assertEqual(release["status"], "released")
        self.assertEqual(sha256_tree(destination), candidate_hash)
        return release, candidate_hash

    def test_standalone_skill_release_and_revert_preserve_later_commit(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "skill-repo"
            destination = self.make_repo(root)
            workspace = Path(td) / "factory-workspace"
            release, _ = self.run_release(root, destination, workspace)
            (root / "later.txt").write_text("later user work\n", encoding="utf-8")
            run_git(root, ["add", "later.txt"])
            run_git(root, ["commit", "-m", "later unrelated work"])
            record_path = workspace / "releases" / f"{release['release_id']}.json"
            rolled = rollback_release(release_path=record_path, workspace_root=workspace)
            self.assertEqual(rolled["status"], "rolled_back")
            self.assertEqual((root / "SKILL.md").read_text(encoding="utf-8"), "base\n")
            self.assertTrue((root / "later.txt").is_file())
            self.assertTrue(rolled.get("revert_commit"))

    def test_project_skill_release_is_path_scoped(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "project"
            destination = self.make_repo(root, ".agents/skills/demo-skill")
            workspace = Path(td) / "factory-workspace"
            release, _ = self.run_release(root, destination, workspace)
            changed = run_git(root, ["show", "--pretty=", "--name-only", release["release_commit"]]).stdout.splitlines()
            self.assertTrue(changed)
            self.assertTrue(all(x.startswith(".agents/skills/demo-skill/") for x in changed))
            self.assertEqual((root / "project.txt").read_text(encoding="utf-8"), "keep me\n")


    def test_branch_change_after_approval_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "skill-repo"
            destination = self.make_repo(root)
            workspace = Path(td) / "factory-workspace"
            candidate = workspace / "candidate"
            candidate.mkdir(parents=True)
            (candidate / "SKILL.md").write_text("new\n", encoding="utf-8")
            candidate_hash = sha256_tree(candidate)
            approval = approve_candidate(
                repository=root, destination=destination, allowed_roots=[root],
                candidate_hash=candidate_hash, candidate_id="PROP-3",
                skill_id="demo-skill", approved_by="test",
                evaluation={"status": "passed", "candidate_hash": candidate_hash}, manifest={"base_hash": sha256_tree(destination)},
            )
            run_git(root, ["switch", "-c", "different-target-branch"])
            with self.assertRaises(Exception):
                publish_candidate(
                    repository=root, candidate_content=candidate,
                    approval_path=workspace / "approval.json", approval=approval,
                    skill_id="demo-skill", candidate_id="PROP-3",
                    candidate_hash=candidate_hash, workspace_root=workspace,
                )

    def test_factory_repository_is_classified_explicitly(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "factory-repo"
            destination = self.make_repo(root)
            candidate = Path(td) / "candidate"
            candidate.mkdir()
            (candidate / "SKILL.md").write_text("factory candidate\n", encoding="utf-8")
            candidate_hash = sha256_tree(candidate)
            approval = approve_candidate(
                repository=root, destination=destination, allowed_roots=[root],
                candidate_hash=candidate_hash, candidate_id="PROP-4",
                skill_id="skill-factory", approved_by="test",
                evaluation={"status": "passed", "candidate_hash": candidate_hash},
                manifest={"base_hash": sha256_tree(destination)},
            )
            self.assertEqual(approval["repository_type"], "factory_repo")

    def test_dirty_repository_is_rejected_at_approval(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "skill-repo"
            destination = self.make_repo(root)
            (root / "unrelated.txt").write_text("dirty\n", encoding="utf-8")
            workspace = Path(td) / "factory-workspace"
            candidate = workspace / "candidate"
            candidate.mkdir(parents=True)
            (candidate / "SKILL.md").write_text("new\n", encoding="utf-8")
            candidate_hash = sha256_tree(candidate)
            with self.assertRaises(Exception):
                approve_candidate(
                    repository=root, destination=destination, allowed_roots=[root],
                    candidate_hash=candidate_hash, candidate_id="PROP-2",
                    skill_id="demo-skill", approved_by="test",
                    evaluation={"status": "passed", "candidate_hash": candidate_hash},
                    manifest={"base_hash": sha256_tree(destination)},
                )

    def test_git_ignored_candidate_file_is_rejected_not_force_added(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "skill-repo"
            destination = self.make_repo(root)
            workspace = Path(td) / "factory-workspace"
            candidate = workspace / "managed" / "demo-skill" / "candidates" / "PROP-IGNORED" / "content"
            candidate.mkdir(parents=True)
            (candidate / "SKILL.md").write_text("candidate\n", encoding="utf-8")
            (candidate / "credentials.secret").write_text("must not enter Git\n", encoding="utf-8")
            candidate_hash = sha256_tree(candidate)
            approval = approve_candidate(
                repository=root, destination=destination, allowed_roots=[root],
                candidate_hash=candidate_hash, candidate_id="PROP-IGNORED",
                skill_id="demo-skill", approved_by="test",
                evaluation={"status": "passed", "candidate_hash": candidate_hash},
                manifest={"base_hash": sha256_tree(destination)},
            )
            approval_path = candidate.parent / "approval.json"
            write_json(approval_path, approval)
            head_before = run_git(root, ["rev-parse", "HEAD"]).stdout.strip()
            with self.assertRaisesRegex(Exception, "Git-ignored file"):
                publish_candidate(
                    repository=root, candidate_content=candidate, approval_path=approval_path,
                    approval=approval, skill_id="demo-skill", candidate_id="PROP-IGNORED",
                    candidate_hash=candidate_hash, workspace_root=workspace,
                )
            self.assertEqual(run_git(root, ["rev-parse", "HEAD"]).stdout.strip(), head_before)
            self.assertNotIn("credentials.secret", run_git(root, ["ls-files"]).stdout.splitlines())

    def test_rollback_requires_original_release_branch(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "skill-repo"
            destination = self.make_repo(root)
            workspace = Path(td) / "factory-workspace"
            release, _ = self.run_release(root, destination, workspace)
            original_branch = run_git(root, ["branch", "--show-current"]).stdout.strip()
            run_git(root, ["switch", "-c", "another-branch"])
            record_path = workspace / "releases" / f"{release['release_id']}.json"
            with self.assertRaisesRegex(Exception, "original release branch"):
                rollback_release(release_path=record_path, workspace_root=workspace)
            run_git(root, ["switch", original_branch])
            rolled = rollback_release(release_path=record_path, workspace_root=workspace)
            self.assertEqual(rolled["status"], "rolled_back")



    def test_project_skill_nested_repository_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "project"
            destination = self.make_repo(root, ".agents/skills/demo-skill")
            run_git(destination, ["init"])
            run_git(destination, ["config", "user.name", "Test User"])
            run_git(destination, ["config", "user.email", "test@example.invalid"])
            run_git(destination, ["add", "-A"])
            run_git(destination, ["commit", "-m", "nested repository"])
            candidate = Path(td) / "candidate"
            candidate.mkdir()
            (candidate / "SKILL.md").write_text("candidate\n", encoding="utf-8")
            candidate_hash = sha256_tree(candidate)
            with self.assertRaisesRegex(Exception, "Project Skills must remain parent-managed"):
                approve_candidate(
                    repository=destination, destination=destination, allowed_roots=[root],
                    candidate_hash=candidate_hash, candidate_id="PROP-NESTED",
                    skill_id="demo-skill", approved_by="test",
                    evaluation={"status": "passed", "candidate_hash": candidate_hash},
                    manifest={"source_scope": "project", "base_hash": sha256_tree(destination)},
                )

    def test_user_skill_inside_parent_repository_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "project"
            destination = self.make_repo(root, ".agents/skills/demo-skill")
            candidate = Path(td) / "candidate"
            candidate.mkdir()
            (candidate / "SKILL.md").write_text("candidate\n", encoding="utf-8")
            candidate_hash = sha256_tree(candidate)
            with self.assertRaisesRegex(Exception, "User Skills inside a parent repository"):
                approve_candidate(
                    repository=root, destination=destination, allowed_roots=[root],
                    candidate_hash=candidate_hash, candidate_id="PROP-USER-PARENT",
                    skill_id="demo-skill", approved_by="test",
                    evaluation={"status": "passed", "candidate_hash": candidate_hash},
                    manifest={"source_scope": "user", "base_hash": sha256_tree(destination)},
                )


    def test_release_manager_carries_project_scope_into_git_approval(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "project"
            destination = self.make_repo(root, ".agents/skills/demo-skill")
            workspace = Path(td) / "workspace"
            managed = workspace / "managed" / "demo-skill"
            candidate_dir = managed / "candidates" / "PROP-CLI"
            content = candidate_dir / "content"
            content.mkdir(parents=True)
            (content / "SKILL.md").write_text("candidate\n", encoding="utf-8")
            base_hash = sha256_tree(destination)
            candidate_hash = sha256_tree(content)
            write_json(managed / "manifest.json", {
                "skill_id": "demo-skill", "source_scope": "project",
                "current_version_id": "baseline", "content_hash": base_hash,
            })
            write_json(candidate_dir / "candidate.json", {
                "skill_id": "demo-skill", "candidate_id": "PROP-CLI",
                "base_version_id": "baseline", "base_hash": base_hash,
                "candidate_hash": candidate_hash,
            })
            write_json(candidate_dir / "evaluation.json", {
                "status": "passed", "candidate_hash": candidate_hash,
            })
            with patch.object(release_manager, "WORKSPACE", workspace), patch("sys.argv", [
                "release_manager.py", "approve", "--skill-id", "demo-skill",
                "--candidate-id", "PROP-CLI", "--destination", str(destination),
                "--allowed-root", str(root), "--approved-by", "test",
            ]):
                release_manager.main()
            approval = json.loads((candidate_dir / "approval.json").read_text(encoding="utf-8"))
            self.assertEqual(approval["source_scope"], "project")
            self.assertEqual(approval["repository_type"], "project_parent_repo")

    def test_release_manager_rejects_nested_project_skill_repository(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "project"
            destination = self.make_repo(root, ".agents/skills/demo-skill")
            run_git(destination, ["init"])
            run_git(destination, ["config", "user.name", "Test User"])
            run_git(destination, ["config", "user.email", "test@example.invalid"])
            run_git(destination, ["add", "-A"])
            run_git(destination, ["commit", "-m", "nested repository"])
            workspace = Path(td) / "workspace"
            managed = workspace / "managed" / "demo-skill"
            candidate_dir = managed / "candidates" / "PROP-NESTED-CLI"
            content = candidate_dir / "content"
            content.mkdir(parents=True)
            (content / "SKILL.md").write_text("candidate\n", encoding="utf-8")
            base_hash = sha256_tree(destination)
            candidate_hash = sha256_tree(content)
            write_json(managed / "manifest.json", {
                "skill_id": "demo-skill", "source_scope": "project",
                "current_version_id": "baseline", "content_hash": base_hash,
            })
            write_json(candidate_dir / "candidate.json", {
                "skill_id": "demo-skill", "candidate_id": "PROP-NESTED-CLI",
                "base_version_id": "baseline", "base_hash": base_hash,
                "candidate_hash": candidate_hash,
            })
            write_json(candidate_dir / "evaluation.json", {
                "status": "passed", "candidate_hash": candidate_hash,
            })
            with patch.object(release_manager, "WORKSPACE", workspace), patch("sys.argv", [
                "release_manager.py", "approve", "--skill-id", "demo-skill",
                "--candidate-id", "PROP-NESTED-CLI", "--destination", str(destination),
                "--allowed-root", str(root), "--approved-by", "test",
            ]):
                with self.assertRaisesRegex(Exception, "Project Skills must remain parent-managed"):
                    release_manager.main()


    def test_release_manifest_preserves_protected_runtime_file(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "skill-repo"
            destination = self.make_repo(root)
            (root / ".gitignore").write_text("workspace/\\n", encoding="utf-8")
            run_git(root, ["add", ".gitignore"])
            run_git(root, ["commit", "-m", "ignore runtime"])
            runtime = root / "workspace"
            runtime.mkdir()
            (runtime / "state.json").write_text('{"local": true}', encoding="utf-8")

            workspace = Path(td) / "factory-workspace"
            candidate = workspace / "candidate"
            candidate.mkdir(parents=True)
            (candidate / "SKILL.md").write_text("new skill text\\n", encoding="utf-8")
            (candidate / ".gitignore").write_text((root / ".gitignore").read_text(encoding="utf-8"), encoding="utf-8")
            digest = sha256_tree(candidate, exclude_runtime_data=True)
            manifest = file_manifest(candidate, exclude_runtime_data=True)
            base_hash = sha256_tree(destination, exclude_runtime_data=True)
            approval = approve_candidate(
                repository=root, destination=destination, allowed_roots=[root],
                candidate_hash=digest, candidate_id="PROP-RUNTIME", skill_id="demo-skill",
                approved_by="test", evaluation={"status": "passed", "candidate_hash": digest},
                manifest={"asset_id": "asset-test", "base_hash": base_hash,
                          "exclude_runtime_data": True, "candidate_manifest": manifest},
                expected_current_hash=base_hash,
            )
            approval_path = workspace / "approval.json"
            write_json(approval_path, approval)
            release = publish_candidate(
                repository=root, candidate_content=candidate, approval_path=approval_path,
                approval=approval, skill_id="demo-skill", candidate_id="PROP-RUNTIME",
                candidate_hash=digest, workspace_root=workspace,
            )
            self.assertEqual(release["status"], "released")
            self.assertEqual((runtime / "state.json").read_text(encoding="utf-8"), '{"local": true}')
            self.assertEqual(release["candidate_manifest"], release["published_manifest"])

    def test_release_rejects_candidate_manifest_drift(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "skill-repo"
            destination = self.make_repo(root)
            workspace = Path(td) / "factory-workspace"
            candidate = workspace / "candidate"
            candidate.mkdir(parents=True)
            (candidate / "SKILL.md").write_text("candidate\\n", encoding="utf-8")
            digest = sha256_tree(candidate)
            manifest = file_manifest(candidate)
            approval = approve_candidate(
                repository=root, destination=destination, allowed_roots=[root],
                candidate_hash=digest, candidate_id="PROP-MANIFEST", skill_id="demo-skill",
                approved_by="test", evaluation={"status": "passed", "candidate_hash": digest},
                manifest={"asset_id": "asset-test", "base_hash": sha256_tree(destination),
                          "candidate_manifest": manifest},
            )
            (candidate / "extra.txt").write_text("changed after approval", encoding="utf-8")
            approval_path = workspace / "approval.json"
            write_json(approval_path, approval)
            with self.assertRaisesRegex(Exception, "changed after approval|manifest"):
                publish_candidate(
                    repository=root, candidate_content=candidate, approval_path=approval_path,
                    approval=approval, skill_id="demo-skill", candidate_id="PROP-MANIFEST",
                    candidate_hash=digest, workspace_root=workspace,
                )

if __name__ == "__main__":
    unittest.main()
