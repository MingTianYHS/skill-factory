import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import evolution_candidate as candidate
from git_ops import GitError, run_git


class FlywheelCandidateTests(unittest.TestCase):
    def test_proposal_status_transitions_are_gated(self):
        proposal = {"status": "draft", "history": []}
        with self.assertRaisesRegex(ValueError, "Invalid proposal transition"):
            candidate.update_proposal(proposal, Path("unused"), "candidate_created", "x", "x")

    def test_source_scope_rejects_unknown_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            with self.assertRaisesRegex(ValueError, "source_scope"):
                candidate.prepare_candidate(
                    proposal_id="FPR-123456789abc", repository=repo, skill_path=".",
                    source_scope="unknown", accepted_by="user"
                )

    def test_prepare_creates_isolated_worktree_from_exact_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "skill-repo"
            repo.mkdir()
            subprocess.run(["git", "init", str(repo)], check=True, capture_output=True)
            run_git(repo, ["config", "user.email", "test@example.invalid"])
            run_git(repo, ["config", "user.name", "Flywheel Test"])
            (repo / "SKILL.md").write_text("---\\nname: Demo\\n---\\n# Demo\\n", encoding="utf-8")
            run_git(repo, ["add", "SKILL.md"])
            run_git(repo, ["commit", "-m", "baseline"])
            baseline = run_git(repo, ["rev-parse", "HEAD"]).stdout.strip()
            workspace = root / "workspace" / "evolution"
            proposals = workspace / "proposals"
            proposals.mkdir(parents=True)
            proposal_id = "FPR-123456789abc"
            (proposals / (proposal_id + ".json")).write_text(json.dumps({
                "proposal_id": proposal_id, "skill_id": "demo", "baseline_hash": baseline,
                "status": "draft", "history": []
            }), encoding="utf-8")
            old_workspace = candidate.WORKSPACE
            candidate.WORKSPACE = workspace
            try:
                record = candidate.prepare_candidate(
                    proposal_id=proposal_id, repository=repo, skill_path=".",
                    source_scope="user", accepted_by="test-reviewer"
                )
                self.assertTrue(Path(record["candidate_content"], "SKILL.md").is_file())
                _, loaded, _ = candidate.load_candidate(proposal_id)
                self.assertEqual(loaded["editing_mode"], "worktree")
                self.assertEqual(Path(loaded["candidate_content"]).resolve(), Path(record["candidate_worktree"]).resolve())
                inspected = candidate.inspect_candidate(proposal_id)
                self.assertEqual(inspected["editing_mode"], "worktree")
                self.assertEqual(run_git(repo, ["rev-parse", "HEAD"]).stdout.strip(), baseline)
                saved = json.loads((proposals / (proposal_id + ".json")).read_text(encoding="utf-8"))
                self.assertEqual(saved["status"], "candidate_created")
                run_git(repo, ["worktree", "remove", "--force", record["candidate_worktree"]])
                run_git(repo, ["branch", "-D", record["candidate_branch"]])
            finally:
                candidate.WORKSPACE = old_workspace

    def test_release_requires_approved_proposal(self):
        # Release helper must fail closed when no candidate/approval record exists.
        with tempfile.TemporaryDirectory() as tmp:
            old = candidate.WORKSPACE
            candidate.WORKSPACE = Path(tmp)
            try:
                with self.assertRaisesRegex(ValueError, "not found"):
                    candidate.release_candidate("FPR-123456789abc")
            finally:
                candidate.WORKSPACE = old


    def _create_in_place_fixture(self, root, proposal_id="FPR-987654321abc"):
        repo = root / "skill-repo"
        repo.mkdir()
        subprocess.run(["git", "init", str(repo)], check=True, capture_output=True)
        run_git(repo, ["config", "user.email", "test@example.invalid"])
        run_git(repo, ["config", "user.name", "Flywheel Test"])
        (repo / "SKILL.md").write_text("---\nname: Demo\n---\n# Demo\n", encoding="utf-8")
        run_git(repo, ["add", "SKILL.md"])
        run_git(repo, ["commit", "-m", "baseline"])
        baseline = run_git(repo, ["rev-parse", "HEAD"]).stdout.strip()
        base_branch = run_git(repo, ["branch", "--show-current"]).stdout.strip()
        workspace = root / "workspace" / "evolution"
        proposals = workspace / "proposals"
        proposals.mkdir(parents=True)
        proposal_path = proposals / (proposal_id + ".json")
        proposal_path.write_text(json.dumps({
            "proposal_id": proposal_id, "skill_id": "demo", "baseline_hash": baseline,
            "status": "draft", "history": []
        }), encoding="utf-8")
        return repo, workspace, proposal_path, proposal_id, baseline, base_branch

    def test_in_place_requires_ack_and_switches_only_to_new_candidate_branch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo, workspace, proposal_path, proposal_id, baseline, base_branch = self._create_in_place_fixture(root)
            baseline_tree_hash = candidate.sha256_tree(repo)
            old_workspace = candidate.WORKSPACE
            candidate.WORKSPACE = workspace
            try:
                with self.assertRaisesRegex(ValueError, "acknowledge-live-checkout"):
                    candidate.prepare_candidate(
                        proposal_id=proposal_id, repository=repo, skill_path=".",
                        source_scope="user", accepted_by="test-reviewer",
                        editing_mode="in_place"
                    )
                self.assertEqual(run_git(repo, ["rev-parse", "HEAD"]).stdout.strip(), baseline)
                self.assertEqual(run_git(repo, ["branch", "--show-current"]).stdout.strip(), base_branch)

                record = candidate.prepare_candidate(
                    proposal_id=proposal_id, repository=repo, skill_path=".",
                    source_scope="user", accepted_by="test-reviewer",
                    editing_mode="in_place", acknowledge_live_checkout=True
                )
                self.assertEqual(record["editing_mode"], "in_place")
                self.assertIsNone(record["candidate_worktree"])
                self.assertEqual(Path(record["candidate_content"]).resolve(), repo.resolve())
                self.assertEqual(run_git(repo, ["branch", "--show-current"]).stdout.strip(), record["candidate_branch"])
                worktrees = run_git(repo, ["worktree", "list", "--porcelain"]).stdout.splitlines()
                self.assertEqual(sum(line.startswith("worktree ") for line in worktrees), 1)
                registry = json.loads((workspace / "registry" / "skill-sources.json").read_text(encoding="utf-8"))
                self.assertEqual(len(registry["sources"]), 1)
                self.assertEqual(registry["sources"][0]["editing_mode"], "in_place")
                self.assertEqual(registry["sources"][0]["candidate_status"], "prepared")
            finally:
                candidate.WORKSPACE = old_workspace

    def test_in_place_candidate_commit_approval_fast_forward_and_revert(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo, workspace, proposal_path, proposal_id, baseline, base_branch = self._create_in_place_fixture(root)
            baseline_tree_hash = candidate.sha256_tree(repo)
            managed_dir = workspace / "managed" / "demo"
            managed_dir.mkdir(parents=True)
            manifest_path = managed_dir / "manifest.json"
            manifest_path.write_text(json.dumps({
                "skill_id": "demo", "current_version_id": "baseline",
                "content_hash": baseline_tree_hash, "current_version_hash": baseline_tree_hash
            }), encoding="utf-8")
            old_workspace = candidate.WORKSPACE
            candidate.WORKSPACE = workspace
            try:
                record = candidate.prepare_candidate(
                    proposal_id=proposal_id, repository=repo, skill_path=".",
                    source_scope="user", accepted_by="test-reviewer",
                    editing_mode="in_place", acknowledge_live_checkout=True
                )
                skill_file = repo / "SKILL.md"
                skill_file.write_text("---\nname: Demo\n---\n# Demo\n\nImproved workflow.\n", encoding="utf-8")
                run_git(repo, ["add", "--", "SKILL.md"])
                run_git(repo, ["commit", "-m", "Improve demo Skill"])
                candidate_hash = candidate.sha256_tree(repo)

                folder = candidate.candidate_dir(proposal_id)
                (folder / "evaluation.json").write_text(json.dumps({
                    "status": "passed", "candidate_hash": candidate_hash
                }), encoding="utf-8")
                record["candidate_hash"] = candidate_hash
                record["status"] = "evaluated"
                candidate.write_json(folder / "candidate.json", record)
                proposal = json.loads(proposal_path.read_text(encoding="utf-8"))
                proposal["status"] = "evaluated"
                proposal_path.write_text(json.dumps(proposal), encoding="utf-8")

                approval = candidate.approve_candidate(proposal_id, "test-approver", [str(repo)])
                self.assertEqual(approval["approval_mode"], "in_place")
                approved_commit = approval["candidate_commit"]
                self.assertEqual(run_git(repo, ["rev-parse", "HEAD"]).stdout.strip(), approved_commit)
                approval_path = folder / "approval.json"
                saved_approval = json.loads(approval_path.read_text(encoding="utf-8"))
                approval_path.write_text(json.dumps({**saved_approval, "target_relative_path": "tampered"}), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "does not match this candidate"):
                    candidate.release_candidate(proposal_id)
                approval_path.write_text(json.dumps(saved_approval), encoding="utf-8")

                release = candidate.release_candidate(proposal_id)
                self.assertEqual(release["release_commit"], approved_commit)
                self.assertEqual(run_git(repo, ["branch", "--show-current"]).stdout.strip(), base_branch)
                self.assertEqual(run_git(repo, ["rev-parse", "HEAD"]).stdout.strip(), approved_commit)
                self.assertEqual(candidate.sha256_tree(repo), candidate_hash)
                released_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                self.assertNotEqual(released_manifest["current_version_id"], "baseline")
                self.assertEqual(released_manifest["content_hash"], candidate_hash)

                rollback = candidate.rollback_release(release["release_id"])
                self.assertEqual(rollback["status"], "rolled_back")
                self.assertEqual(run_git(repo, ["branch", "--show-current"]).stdout.strip(), base_branch)
                # Git revert creates a new commit; verify the Skill tree, not the HEAD SHA.
                self.assertNotEqual(run_git(repo, ["rev-parse", "HEAD"]).stdout.strip(), baseline)
                self.assertEqual(candidate.sha256_tree(repo), baseline_tree_hash)
                restored_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                self.assertEqual(restored_manifest["current_version_id"], "baseline")
                self.assertEqual(restored_manifest["content_hash"], baseline_tree_hash)
                registry = json.loads((workspace / "registry" / "skill-sources.json").read_text(encoding="utf-8"))
                self.assertEqual(registry["sources"][0]["candidate_status"], "rolled_back")
            finally:
                candidate.WORKSPACE = old_workspace


    def test_in_place_preparation_refuses_uncommitted_source_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo, workspace, proposal_path, proposal_id, baseline, base_branch = self._create_in_place_fixture(root)
            (repo / "SKILL.md").write_text("---\nname: Demo\n---\n# Uncommitted change\n", encoding="utf-8")
            old_workspace = candidate.WORKSPACE
            candidate.WORKSPACE = workspace
            try:
                with self.assertRaisesRegex(GitError, "Working tree has changes"):
                    candidate.prepare_candidate(
                        proposal_id=proposal_id, repository=repo, skill_path=".",
                        source_scope="user", accepted_by="test-reviewer",
                        editing_mode="in_place", acknowledge_live_checkout=True
                    )
                self.assertEqual(run_git(repo, ["rev-parse", "HEAD"]).stdout.strip(), baseline)
                self.assertEqual(run_git(repo, ["branch", "--show-current"]).stdout.strip(), base_branch)
            finally:
                candidate.WORKSPACE = old_workspace


    def test_in_place_approval_rejects_more_than_one_candidate_commit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo, workspace, proposal_path, proposal_id, baseline, base_branch = self._create_in_place_fixture(root)
            old_workspace = candidate.WORKSPACE
            candidate.WORKSPACE = workspace
            try:
                record = candidate.prepare_candidate(
                    proposal_id=proposal_id, repository=repo, skill_path=".",
                    source_scope="user", accepted_by="test-reviewer",
                    editing_mode="in_place", acknowledge_live_checkout=True
                )
                skill_file = repo / "SKILL.md"
                skill_file.write_text("---\nname: Demo\n---\n# First change\n", encoding="utf-8")
                run_git(repo, ["add", "--", "SKILL.md"])
                run_git(repo, ["commit", "-m", "First Skill change"])
                skill_file.write_text("---\nname: Demo\n---\n# Second change\n", encoding="utf-8")
                run_git(repo, ["add", "--", "SKILL.md"])
                run_git(repo, ["commit", "-m", "Second Skill change"])
                digest = candidate.sha256_tree(repo)
                folder = candidate.candidate_dir(proposal_id)
                (folder / "evaluation.json").write_text(json.dumps({
                    "status": "passed", "candidate_hash": digest
                }), encoding="utf-8")
                record["candidate_hash"] = digest
                record["status"] = "evaluated"
                candidate.write_json(folder / "candidate.json", record)
                proposal = json.loads(proposal_path.read_text(encoding="utf-8"))
                proposal["status"] = "evaluated"
                proposal_path.write_text(json.dumps(proposal), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "exactly one commit"):
                    candidate.approve_candidate(proposal_id, "test-approver", [str(repo)])
                self.assertEqual(run_git(repo, ["branch", "--show-current"]).stdout.strip(), record["candidate_branch"])
                self.assertNotEqual(run_git(repo, ["rev-parse", "HEAD"]).stdout.strip(), baseline)
            finally:
                candidate.WORKSPACE = old_workspace



    def test_prepare_refuses_ignored_source_files_instead_of_silently_losing_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo, workspace, proposal_path, proposal_id, baseline, base_branch = self._create_in_place_fixture(root)
            (repo / ".gitignore").write_text("*.local-only\\n", encoding="utf-8")
            run_git(repo, ["add", ".gitignore"])
            run_git(repo, ["commit", "-m", "add ignore rule"])
            baseline = run_git(repo, ["rev-parse", "HEAD"]).stdout.strip()
            proposal = json.loads(proposal_path.read_text(encoding="utf-8"))
            proposal["baseline_hash"] = baseline
            proposal_path.write_text(json.dumps(proposal), encoding="utf-8")
            (repo / "notes.local-only").write_text("local source file", encoding="utf-8")
            old_workspace = candidate.WORKSPACE
            candidate.WORKSPACE = workspace
            try:
                with self.assertRaisesRegex(ValueError, "Git-ignored files"):
                    candidate.prepare_candidate(
                        proposal_id=proposal_id, repository=repo, skill_path=".",
                        source_scope="user", accepted_by="test-reviewer"
                    )
                self.assertEqual(run_git(repo, ["branch", "--show-current"]).stdout.strip(), base_branch)
                self.assertEqual(run_git(repo, ["rev-parse", "HEAD"]).stdout.strip(), baseline)
            finally:
                candidate.WORKSPACE = old_workspace

    def test_protected_runtime_files_are_inventoried_but_excluded_from_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo, workspace, proposal_path, proposal_id, baseline, base_branch = self._create_in_place_fixture(root)
            (repo / ".gitignore").write_text("workspace/\\n", encoding="utf-8")
            run_git(repo, ["add", ".gitignore"])
            run_git(repo, ["commit", "-m", "ignore runtime workspace"])
            baseline = run_git(repo, ["rev-parse", "HEAD"]).stdout.strip()
            proposal = json.loads(proposal_path.read_text(encoding="utf-8"))
            proposal["baseline_hash"] = baseline
            proposal_path.write_text(json.dumps(proposal), encoding="utf-8")
            runtime = repo / "workspace"
            runtime.mkdir()
            (runtime / "session.json").write_text('{"private": true}', encoding="utf-8")
            old_workspace = candidate.WORKSPACE
            candidate.WORKSPACE = workspace
            try:
                record = candidate.prepare_candidate(
                    proposal_id=proposal_id, repository=repo, skill_path=".",
                    source_scope="user", accepted_by="test-reviewer"
                )
                self.assertIn("workspace/session.json", record["protected_paths"])
                self.assertFalse((Path(record["candidate_content"]) / "workspace").exists())
                self.assertTrue((runtime / "session.json").is_file())
                run_git(repo, ["worktree", "remove", "--force", record["candidate_worktree"]])
                run_git(repo, ["branch", "-D", record["candidate_branch"]])
            finally:
                candidate.WORKSPACE = old_workspace

    def test_prepare_does_not_initialize_a_non_git_source_repository(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "non-git-skill"
            root.mkdir()
            (root / "SKILL.md").write_text("---\\nname: demo\\ndescription: test\\n---\\n", encoding="utf-8")
            workspace = Path(tmp) / "workspace" / "evolution"
            proposals = workspace / "proposals"
            proposals.mkdir(parents=True)
            proposal_id = "FPR-111111111111"
            (proposals / (proposal_id + ".json")).write_text(json.dumps({
                "proposal_id": proposal_id, "skill_id": "demo", "baseline_hash": "not-a-git-commit",
                "status": "draft", "history": []
            }), encoding="utf-8")
            old_workspace = candidate.WORKSPACE
            candidate.WORKSPACE = workspace
            try:
                with self.assertRaises(GitError):
                    candidate.prepare_candidate(
                        proposal_id=proposal_id, repository=root, skill_path=".",
                        source_scope="user", accepted_by="test-reviewer"
                    )
                self.assertFalse((root / ".git").exists())
            finally:
                candidate.WORKSPACE = old_workspace

if __name__ == "__main__":
    unittest.main()
