import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from create_skill import create_candidate


class CreateSkillCandidateTests(unittest.TestCase):
    def make_factory(self, root):
        factory = root / "factory"
        template = factory / "templates" / "skill-template"
        template.mkdir(parents=True)
        (template / "SKILL.md").write_text(
            "---\\nname: {{SKILL_NAME}}\\ndescription: \"{{SKILL_DESCRIPTION}}\"\\n---\\n# {{SKILL_NAME}}\\n",
            encoding="utf-8",
        )
        return factory

    def test_default_scaffold_is_isolated_from_user_install_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            factory = self.make_factory(root)
            home = root / "home"
            with patch("create_skill.Path.home", return_value=home):
                result = create_candidate(
                    name="Interview Prep", description="Prepare interviews.",
                    scope="user", factory_root=factory,
                )
            candidate = Path(result["candidate"])
            destination = Path(result["proposed_destination"])
            self.assertTrue((candidate / "SKILL.md").is_file())
            self.assertFalse(destination.exists())
            self.assertEqual(sorted(p.name for p in candidate.iterdir()), ["SKILL.md"])
            self.assertEqual(result["status"], "candidate")

    def test_existing_destination_blocks_candidate_creation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            factory = self.make_factory(root)
            home = root / "home"
            destination = home / ".agents" / "skills" / "existing"
            destination.mkdir(parents=True)
            with patch("create_skill.Path.home", return_value=home):
                with self.assertRaisesRegex(FileExistsError, "existing Skill"):
                    create_candidate(
                        name="existing", description="A test Skill.",
                        scope="user", factory_root=factory,
                    )
            self.assertFalse((factory / "workspace" / "candidates" / "existing").exists())

    def test_existing_candidate_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            factory = self.make_factory(root)
            staging = root / "staging"
            old = staging / "demo"
            old.mkdir(parents=True)
            (old / "SKILL.md").write_text("keep", encoding="utf-8")
            with patch("create_skill.Path.home", return_value=root / "home"):
                with self.assertRaisesRegex(FileExistsError, "Candidate already exists"):
                    create_candidate(
                        name="demo", description="A test Skill.",
                        scope="user", factory_root=factory, output_root=staging,
                    )
            self.assertEqual((old / "SKILL.md").read_text(encoding="utf-8"), "keep")

    def test_project_scope_requires_project_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            factory = self.make_factory(Path(tmp))
            with self.assertRaisesRegex(ValueError, "project_root"):
                create_candidate(
                    name="demo", description="A test Skill.",
                    scope="project", factory_root=factory,
                )



    def test_custom_staging_root_inside_install_tree_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            factory = self.make_factory(root)
            home = root / "home"
            install_root = home / ".agents" / "skills"
            staging = install_root / "staging"
            with patch("create_skill.Path.home", return_value=home):
                with self.assertRaisesRegex(ValueError, "separate from the final"):
                    create_candidate(
                        name="demo", description="A test Skill.",
                        scope="user", factory_root=factory, output_root=staging,
                    )
            self.assertFalse(staging.exists())

if __name__ == "__main__":
    unittest.main()
