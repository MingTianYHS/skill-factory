#!/usr/bin/env python3
"""Copy a Skill into an immutable managed baseline; never edits the source."""
import argparse,json,shutil
from pathlib import Path
from common import sha256_tree,safe_id,utc_now,write_json,is_within,has_symlink_component

ROOT=Path(__file__).resolve().parent.parent
MAX_FILE_BYTES=5*1024*1024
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
        source_files=list(src.rglob("*"))
    else: raise SystemExit("Expected a Skill directory containing SKILL.md or a SKILL.md file")
    total=0
    for p in source_files:
        if p.is_symlink(): raise SystemExit(f"Symlink is not allowed: {p}")
        if p.is_file():
            total+=p.stat().st_size
            if p.stat().st_size>MAX_FILE_BYTES: raise SystemExit(f"File exceeds 5 MiB: {p}")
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
        digest=sha256_tree(target)
        manifest={"schema_version":"2.0","skill_id":sid,"version_id":"baseline","current_version_id":"baseline",
                  "current_version_hash":digest,"source_path":str(src),"source_scope":source_scope,
                  "imported_at":utc_now(),"content_hash":digest,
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
