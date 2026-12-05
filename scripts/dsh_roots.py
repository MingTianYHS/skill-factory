#!/usr/bin/env python3
"""Print common DSH Skill roots; custom configured roots must be supplied explicitly."""
import os
from pathlib import Path

def project_root(start=None):
    p=Path(start or Path.cwd()).resolve()
    for candidate in [p,*p.parents]:
        if (candidate/".git").exists(): return candidate
    return p

def roots():
    home=Path(os.environ.get("DSH_HOME",str(Path.home()/".dsh"))).expanduser()
    agents=Path(os.environ.get("DSH_AGENTS_HOME",str(Path.home()/".agents"))).expanduser()
    project=project_root()
    return [
        ("project-agents",project/".agents"/"skills"),
        ("user-agents",agents/"skills"),
        ("project-dsh-compat",project/".dsh"/"skills"),
        ("user-dsh-compat",home/"skills"),
        ("project-claude-compat",project/".claude"/"skills"),
        ("user-claude-compat",Path.home()/".claude"/"skills"),
    ]

if __name__=="__main__":
    print("Project root:",project_root())
    for name,path in roots():
        print(f"{name}\t{path}\t{'EXISTS' if path.is_dir() else 'not present'}")
    print("Note: DSH custom/managed roots must be supplied with --root if configured.")
