#!/usr/bin/env python3
"""Install this Skill Factory folder into the current user's .agents/skills root."""
import argparse, shutil
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--target",default="")
    a=ap.parse_args()
    target=Path(a.target).expanduser() if a.target else Path.home()/".agents"/"skills"/"skill-factory"
    target=target.resolve()
    if target.exists(): raise SystemExit(f"Target already exists; refusing to overwrite: {target}")
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copytree(ROOT,target,ignore=shutil.ignore_patterns("__pycache__","*.pyc",".git"))
    if not (target/"SKILL.md").is_file(): raise SystemExit("Install verification failed: SKILL.md missing")
    print(f"Installed Skill Factory to: {target}")
    print("Refresh/reopen the DSH Skill catalog and confirm 'skill-factory' is visible.")
    print("This is a user-level .agents/skills installation; project-level installs belong under <project>/.agents/skills.")
if __name__=="__main__": main()
