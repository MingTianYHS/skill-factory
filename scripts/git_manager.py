#!/usr/bin/env python3
"""Git helper. Default commits only Factory source files, never workspace data."""
import argparse,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
SAFE=["SKILL.md","README.md","CHANGELOG.md","VERSION",".gitignore","scripts","workflows","references","schemas","templates","tests","docs"]
def run(args): return subprocess.run(["git",*args],cwd=ROOT,text=True,capture_output=True)
def main():
    ap=argparse.ArgumentParser(); sub=ap.add_subparsers(dest="cmd",required=True)
    sub.add_parser("init"); sub.add_parser("status")
    c=sub.add_parser("commit"); c.add_argument("--message",required=True)
    c.add_argument("--include-workspace",action="store_true",help="Explicitly stage all workspace data; review for privacy first")
    a=ap.parse_args()
    if a.cmd=="init":
        if not (ROOT/".git").exists():
            r=run(["init"])
            if r.returncode: raise SystemExit(r.stderr)
        # Respect the user's existing Git identity; never rewrite Git config.
        identity = run(["var", "GIT_AUTHOR_IDENT"])
        if identity.returncode:
            raise SystemExit("Git author identity is not configured. Set user.name and user.email in your own Git config, then retry.")
        print("Git initialized:",ROOT)
    elif a.cmd=="status":
        r=run(["status","--short"]); print(r.stdout or "Working tree clean")
    else:
        if not (ROOT/".git").exists(): raise SystemExit("Run git_manager.py init first")
        paths=SAFE+ (["workspace"] if a.include_workspace else [])
        r=run(["add","-A","--",*paths])
        if r.returncode: raise SystemExit(r.stderr)
        staged=run(["diff","--cached","--name-only"]).stdout
        if not staged.strip(): print("No approved source changes staged."); return
        print("Staged files:\n"+staged)
        if a.include_workspace: print("WARNING: workspace data staged by explicit opt-in; inspect before committing.")
        r=run(["commit","-m",a.message])
        if r.returncode: raise SystemExit(r.stderr or r.stdout)
        print(r.stdout)
if __name__=="__main__": main()
