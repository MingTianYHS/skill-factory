#!/usr/bin/env python3
"""Copy a Skill into an immutable managed baseline; never edits the source."""
import argparse,json,shutil
from pathlib import Path
from common import sha256_tree,safe_id,utc_now,write_json,is_within,has_symlink_component,iter_skill_files,sensitive_skill_files

ROOT=Path(__file__).resolve().parent.parent
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--source",required=True); ap.add_argument("--allowed-root",action="append",required=True)
    ap.add_argument("--skill-id",default=""); ap.add_argument("--workspace",default=str(ROOT/"workspace/managed"))
    a=ap.parse_args()
    raw=Path(a.source).expanduser()
    if has_symlink_component(raw): raise SystemExit("Source path contains a symlink component")
    src=raw.resolve()
    allowed=[Path(x).expanduser().resolve() for x in a.allowed_root]
    if not any(is_within(src,r) for r in allowed): raise SystemExit("Source is outside all --allowed-root paths")
    if not src.exists(): raise SystemExit("Source does not exist")
    if src.is_symlink(): raise SystemExit("Source symlink is not allowed")
    if src.is_file():
        if src.name!="SKILL.md": raise SystemExit("Single-file import must be named SKILL.md")
        name=a.skill_id or src.parent.name
        source_files=[src]
    elif src.is_dir() and (src/"SKILL.md").is_file():
        name=a.skill_id or src.name
        sid=safe_id(name)
        sensitive = sensitive_skill_files(src)
        if sensitive:
            raise SystemExit("Refusing to import credential-like Skill paths:\n" + "\n".join(sensitive))
        source_files=list(iter_skill_files(src, exclude_runtime_data=(sid == "skill-factory")))
    else: raise SystemExit("Expected a Skill directory containing SKILL.md or a SKILL.md file")
    total=0
    for p in source_files:
        if p.is_symlink(): raise SystemExit(f"Symlink is not allowed: {p}")
        if p.is_file():
            total+=p.stat().st_size
    if total>50*1024*1024: raise SystemExit("Skill package exceeds 50 MiB total limit")
    sid=safe_id(name); parent=Path(a.workspace)/sid
    user_root = Path.home() / ".agents" / "skills"
    source_scope = "user" if is_within(src, user_root) else ("project" if ".agents" in src.parts and "skills" in src.parts else "custom")
    if parent.exists(): raise SystemExit(f"Managed record already exists: {parent}; reconcile instead of overwriting")
    target=parent/"versions"/"baseline"; target.mkdir(parents=True)
    try:
        if src.is_file(): shutil.copy2(src,target/"SKILL.md")
        else:
            for p in source_files:
                if p.is_file():
                    dest=target/p.relative_to(src); dest.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(p,dest)
        digest=sha256_tree(target, exclude_runtime_data=(sid == "skill-factory"))
        repo_root = None
        repo_type = "unmanaged_skill"
        repo_head = None
        relative_path = None
        try:
            from git_ops import discover_repo, get_status
            repo_info = discover_repo(src)
            repo_root = str(repo_info.root)
            repo_head = get_status(repo_info.root).head
            relative_path = src.resolve().relative_to(repo_info.root).as_posix()
            if src.resolve() == repo_info.root:
                repo_type = "factory_repo" if sid == "skill-factory" else "user_skill_repo" if source_scope == "user" else "nested_skill_repo_violation"
            elif source_scope == "project" and relative_path.startswith(".agents/skills/"):
                repo_type = "project_parent_repo"
            else:
                repo_type = "parent_managed_repo"
        except Exception:
            pass
        import hashlib
        asset_seed = f"{source_scope}{chr(0)}{str(src.resolve()).casefold()}".encode("utf-8")
        asset_id = "asset-" + hashlib.sha256(asset_seed).hexdigest()[:20]
        imported_at = utc_now()
        manifest={"schema_version":"2.1","asset_id":asset_id,"skill_id":sid,"version_id":"baseline","current_version_id":"baseline",
                  "current_version_hash":digest,"source_path":str(src),"source_scope":source_scope,
                  "source":{"path":str(src),"scope":source_scope,"repository_root":repo_root,
                            "repository_type":repo_type,"relative_path":relative_path,"commit":repo_head,
                            "remote_url":None,"imported_at":imported_at},
                  "source_hash":digest,"hash_algorithm":"sha256-tree-v2",
                  "imported_at":imported_at,"content_hash":digest,
                  "files":sorted(p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file())}
        write_json(parent/"manifest.json",manifest)
        # Link the imported baseline to the canonical Registry when it has been initialized.
        registry_path=ROOT/"workspace/registry/skills.json"
        events_path=ROOT/"workspace/registry/events.jsonl"
        if registry_path.is_file():
            registry=json.loads(registry_path.read_text(encoding="utf-8"))
            records=registry.setdefault("skills",[])
            record=next((x for x in records if x.get("skill_id")==sid),None)
            if record is None:
                record={"skill_id":sid,"name":name,"description":"","source_path":str(src),
                        "scope":source_scope,"status":"discovered","observed_sources":[str(src)]}
                records.append(record)
            old_status=record.get("status","discovered")
            if old_status not in ("discovered","external_change"):
                raise SystemExit(f"Registry status is {old_status}; reconcile before importing another baseline")
            record.update({"source_path":str(src),"scope":source_scope,"status":"imported","baseline_version_id":"baseline",
                           "current_version_id":"baseline","current_version_hash":digest,
                           "baseline_hash":digest,"managed_path":str(target.resolve()),"imported_at":utc_now()})
            write_json(registry_path,registry)
            from common import append_jsonl
            append_jsonl(events_path,{"event_id":"EVT-"+utc_now(),"skill_id":sid,"from":old_status,
                         "to":"imported","reason":"Baseline imported and hash verified","actor":"user","created_at":utc_now()})
        print(json.dumps(manifest,ensure_ascii=False,indent=2))
    except Exception:
        shutil.rmtree(parent,ignore_errors=True); raise
if __name__=="__main__": main()
