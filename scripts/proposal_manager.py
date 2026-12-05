#!/usr/bin/env python3
"""List and update optimization proposal workflow state."""
import argparse
import json
from pathlib import Path
from common import utc_now, write_json, safe_component
ROOT = Path(__file__).resolve().parent.parent
STATUSES = {"draft", "accepted", "declined", "candidate_created", "evaluated", "approved", "released", "closed"}
TRANSITIONS = {
    "draft": {"accepted", "declined", "closed"},
    "accepted": {"candidate_created", "declined", "closed"},
    "candidate_created": {"evaluated", "declined", "closed"},
    "evaluated": {"approved", "declined", "closed"},
    "approved": {"released", "closed"},
    "released": {"closed"},
    "declined": {"closed"},
    "closed": set()
}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    ls = sub.add_parser("list"); ls.add_argument("--status", choices=sorted(STATUSES))
    sh = sub.add_parser("show"); sh.add_argument("--proposal-id", required=True)
    up = sub.add_parser("set-status"); up.add_argument("--proposal-id", required=True); up.add_argument("--status", required=True, choices=sorted(STATUSES)); up.add_argument("--reason", required=True); up.add_argument("--actor", default="user")
    a = ap.parse_args()
    if a.cmd in ("show", "set-status"):
        try: safe_component(a.proposal_id, "proposal-id")
        except ValueError as exc: ap.error(str(exc))
    folder = ROOT / "workspace/analysis/proposals"
    folder.mkdir(parents=True, exist_ok=True)
    if a.cmd == "list":
        data = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("PROP-*.json"))]
        if a.status: data = [x for x in data if x.get("status") == a.status]
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        path = folder / f"{a.proposal_id}.json"
        if not path.is_file(): raise SystemExit(f"Proposal not found: {a.proposal_id}")
        item = json.loads(path.read_text(encoding="utf-8"))
        if a.cmd == "show":
            print(json.dumps(item, ensure_ascii=False, indent=2)); return
        old = item.get("status", "draft")
        if a.status not in TRANSITIONS.get(old, set()):
            raise SystemExit(f"Invalid proposal transition: {old} -> {a.status}")
        item["status"] = a.status
        item.setdefault("history", []).append({"from": old, "to": a.status, "reason": a.reason, "actor": a.actor, "at": utc_now()})
        item["updated_at"] = utc_now()
        write_json(path, item)
        print(f"{a.proposal_id}: {old} -> {a.status}")

if __name__ == "__main__": main()
