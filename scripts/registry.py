#!/usr/bin/env python3
"""Canonical local registry and append-only lifecycle event log."""
import argparse,json
from pathlib import Path
from common import utc_now,write_json,append_jsonl

ROOT=Path(__file__).resolve().parent.parent
REG=ROOT/"workspace/registry/skills.json"
EVENTS=ROOT/"workspace/registry/events.jsonl"
ALLOWED={
"discovered":{"imported","archived"},
"imported":{"managed","archived","external_change"},
"managed":{"candidate","external_change","archived"},
"candidate":{"evaluated","rejected","external_change"},
"evaluated":{"approved","rejected","external_change"},
"approved":{"released","rejected","external_change"},
"released":{"candidate","external_change","archived"},
"rejected":{"candidate","archived"},
"failed":{"candidate","archived"},
"external_change":{"imported","managed","archived"},
"archived":set()
}
def load():
    if not REG.exists(): return {"schema_version":"2.0","skills":[]}
    data = json.loads(REG.read_text(encoding="utf-8"))
    data["schema_version"] = "2.0"
    for item in data.get("skills", []):
        item.setdefault("scope", "unknown")
        item.setdefault("current_version_id", None)
        item.setdefault("current_version_hash", None)
    return data
def save(data): write_json(REG,data)
def event(skill_id,old,new,reason,actor="user"):
    append_jsonl(EVENTS,{"event_id":f"EVT-{utc_now()}","skill_id":skill_id,"from":old,"to":new,
                         "reason":reason,"actor":actor,"created_at":utc_now()})
def main():
    ap=argparse.ArgumentParser(); sub=ap.add_subparsers(dest="cmd",required=True)
    sub.add_parser("init")
    sub.add_parser("list")
    sh=sub.add_parser("show"); sh.add_argument("--skill-id",required=True)
    sy=sub.add_parser("sync-inventory"); sy.add_argument("--input",required=True)
    tr=sub.add_parser("transition"); tr.add_argument("--skill-id",required=True); tr.add_argument("--to",required=True,choices=sorted(ALLOWED)); tr.add_argument("--reason",required=True); tr.add_argument("--actor",default="user")
    a=ap.parse_args(); data=load(); by={x["skill_id"]:x for x in data["skills"]}
    if a.cmd=="init":
        REG.parent.mkdir(parents=True,exist_ok=True); save(data); EVENTS.touch(exist_ok=True); print(REG)
    elif a.cmd=="list":
        print(json.dumps(data,ensure_ascii=False,indent=2))
    elif a.cmd=="show":
        if a.skill_id not in by: raise SystemExit("Unknown skill_id")
        print(json.dumps(by[a.skill_id],ensure_ascii=False,indent=2))
    elif a.cmd=="sync-inventory":
        inv=json.loads(Path(a.input).read_text(encoding="utf-8"))
        for r in inv.get("skills",[]):
            existing=by.get(r["skill_id"])
            if existing:
                existing["observed_sources"]=sorted(set(existing.get("observed_sources",[])+[r["source_path"]]))
                existing["last_seen_at"]=r["discovered_at"]
            else:
                item={k:r.get(k) for k in ["skill_id","name","description","source_path","content_hash","status","discovered_at","provider","scope"]}
                item["current_version_id"]=None; item["current_version_hash"]=None; item["observed_sources"]=[r["source_path"]]
                data["skills"].append(item); by[item["skill_id"]]=item
        save(data); print(f"Registry contains {len(data['skills'])} Skills")
    elif a.cmd=="transition":
        if a.skill_id not in by: raise SystemExit("Unknown skill_id; sync inventory or import first")
        item=by[a.skill_id]; old=item["status"]
        if a.to not in ALLOWED.get(old,set()): raise SystemExit(f"Invalid transition: {old} -> {a.to}")
        item["status"]=a.to; item["updated_at"]=utc_now(); save(data)
        event(a.skill_id,old,a.to,a.reason,a.actor); print(f"{a.skill_id}: {old} -> {a.to}")
if __name__=="__main__": main()
