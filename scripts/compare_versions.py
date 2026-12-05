#!/usr/bin/env python3
import argparse,difflib
from pathlib import Path
def files(root):
    root=Path(root); return {p.relative_to(root).as_posix():p for p in root.rglob("*") if p.is_file() and not p.is_symlink()}
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--a",required=True); ap.add_argument("--b",required=True); a=ap.parse_args()
    fa,fb=files(a.a),files(a.b)
    for name in sorted(set(fa)|set(fb)):
        if name not in fa: print(f"--- /dev/null\n+++ {name}\n[added]"); continue
        if name not in fb: print(f"--- {name}\n+++ /dev/null\n[deleted]"); continue
        try: x=fa[name].read_text(encoding="utf-8").splitlines(True); y=fb[name].read_text(encoding="utf-8").splitlines(True)
        except UnicodeDecodeError: print(f"[binary or non-UTF8 changed] {name}"); continue
        diff=difflib.unified_diff(x,y,fromfile=f"a/{name}",tofile=f"b/{name}")
        print("".join(diff),end="")
if __name__=="__main__": main()
