#!/usr/bin/env python3
"""Read-only, one-level discovery of DSH-compatible Skill roots."""
import argparse,json,sys,hashlib
from pathlib import Path
from common import utc_now,sha256_tree,sha256_file,safe_id,write_json,parse_frontmatter,iter_skill_files,sensitive_skill_files
from dsh_roots import roots

ROOT=Path(__file__).resolve().parent.parent


def repository_metadata(path, scope, name):
    try:
        from git_ops import discover_repo, get_status
        info = discover_repo(path)
        status = get_status(info.root)
        relative = Path(path).resolve().relative_to(info.root).as_posix()
        if info.root == Path(path).resolve():
            repo_type = "factory_repo" if name.casefold() == "skill-factory" else "user_skill_repo" if scope == "user" else "nested_skill_repo_violation"
        elif scope == "project" and relative.startswith(".agents/skills/"):
            repo_type = "project_parent_repo"
        else:
            repo_type = "parent_managed_repo"
        return str(info.root), repo_type, status.head, relative
    except Exception:
        return None, "unmanaged_skill", None, None

def inspect(path,root,provider):
    if path.is_symlink(): return None
    if path.is_dir() and (path/"SKILL.md").is_file():
        skill_file=path/"SKILL.md"; package=path
        kind="directory"
    elif path.is_file() and path.suffix.lower()==".md":
        skill_file=path; package=path
        kind="markdown_file"
    else: return None
    warnings=[]
    try:
        text=skill_file.read_text(encoding="utf-8")
        meta=parse_frontmatter(text)
    except Exception as e:
        text=""; meta={}; warnings.append(f"Cannot read frontmatter: {e}")
    name=meta.get("name") or (path.name if kind=="directory" else path.stem)
    if not meta.get("name"): warnings.append("Missing frontmatter name")
    if not meta.get("description"): warnings.append("Missing frontmatter description")
    files=[]
    if kind=="directory":
        try:
            exclude_runtime = safe_id(name) == "skill-factory"
            files=[p.relative_to(package).as_posix() for p in iter_skill_files(package, exclude_runtime_data=exclude_runtime)]
            digest=sha256_tree(package, exclude_runtime_data=exclude_runtime)
        except ValueError as exc:
            files=[]
            digest=None
            warnings.append(str(exc))
    else:
        files=[path.name]; digest=sha256_file(skill_file)
    if kind == "directory":
        sensitive = sensitive_skill_files(package)
        if sensitive:
            warnings.append("Credential-like paths require manual review: " + ", ".join(sensitive))
    scope = "user" if provider.startswith("user-") else "project" if provider.startswith("project-") else "custom"
    source_path = path.resolve()
    asset_seed = f"{scope}{chr(0)}{str(source_path).casefold()}".encode("utf-8")
    asset_id = "asset-" + hashlib.sha256(asset_seed).hexdigest()[:20]
    repo_root, repo_type, repo_head, relative_path = repository_metadata(package, scope, name)
    return {"asset_id":asset_id,"skill_id":safe_id(name),"name":name,"description":meta.get("description",""),
            "source_path":str(source_path),"source_root":str(root.resolve()),
            "provider":provider,"scope":scope,"package_type":kind,"status":"discovered",
            "source_hash":digest,"content_hash":digest,"hash_algorithm":"sha256-tree-v2",
            "repository_root":repo_root,"repository_type":repo_type,"repo_head":repo_head,
            "relative_path":relative_path,"files":files,"warnings":warnings,"discovered_at":utc_now()}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",action="append",default=[])
    ap.add_argument("--include-dsh-defaults",action="store_true")
    ap.add_argument("--output",default=str(ROOT/"workspace/inventory/skills.json"))
    a=ap.parse_args()
    root_list=[]
    if a.include_dsh_defaults: root_list += [(n,p) for n,p in roots()]
    root_list += [(f"custom-{i+1}",Path(x).expanduser()) for i,x in enumerate(a.root)]
    seen=set(); records=[]; unavailable=[]
    for provider,root in root_list:
        root=root.resolve()
        if str(root) in seen: continue
        seen.add(str(root))
        if not root.is_dir(): unavailable.append({"provider":provider,"root":str(root)}); continue
        try:
            for child in sorted(root.iterdir()):
                rec=inspect(child,root,provider)
                if rec: records.append(rec)
        except OSError as e: unavailable.append({"provider":provider,"root":str(root),"error":str(e)})
    names={}
    for r in records: names.setdefault(r["name"].casefold(),[]).append(r["source_path"])
    for r in records:
        if len(names[r["name"].casefold()])>1:
            r["warnings"].append("Duplicate name across scanned roots; runtime precedence not resolved by this inventory.")
    payload={"schema_version":"1.0","generated_at":utc_now(),
             "roots_scanned":[{"provider":n,"root":str(p.resolve())} for n,p in root_list if p.is_dir()],
             "unavailable_roots":unavailable,"count":len(records),"skills":records}
    write_json(a.output,payload)
    print(json.dumps({"count":len(records),"unavailable_roots":unavailable,"output":a.output},ensure_ascii=False,indent=2))
if __name__=="__main__": main()
