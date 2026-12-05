import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from common import sha256_tree,is_within,safe_id
from dsh_roots import project_root

class CoreTests(unittest.TestCase):
    def test_safe_id(self): self.assertEqual(safe_id("My Skill!"),"my-skill")
    def test_hash_stable(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a"; p.write_text("x")
            self.assertEqual(sha256_tree(d),sha256_tree(d))
    def test_path_containment(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); child=root/"x"; child.mkdir()
            self.assertTrue(is_within(child,root))
    def test_project_root_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(project_root(d),Path(d).resolve())

if __name__=="__main__": unittest.main()
