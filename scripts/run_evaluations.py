#!/usr/bin/env python3
"""Run deterministic string assertions against a supplied output fixture; not live Agent execution."""
import argparse,json
from pathlib import Path
from common import utc_now,write_json
ROOT=Path(__file__).resolve().parent.parent
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--spec",required=True); ap.add_argument("--output",required=True); ap.add_argument("--result",default=str(ROOT/"workspace/evaluations/latest.json"))
    a=ap.parse_args(); spec=json.loads(Path(a.spec).read_text(encoding="utf-8")); output=Path(a.output).read_text(encoding="utf-8")
    results=[]
    for c in spec.get("checks",[]):
        typ=c.get("type"); expected=c.get("expected","")
        if typ=="contains": passed=expected in output
        elif typ=="not_contains": passed=expected not in output
        else: passed=False
        results.append({"id":c.get("id"),"type":typ,"passed":passed})
    status="passed" if results and all(x["passed"] for x in results) else "failed"
    result={"schema_version":"1.0","evaluation_id":spec.get("evaluation_id"),"skill_id":spec.get("skill_id"),
            "version_id":spec.get("version_id"),"content_hash":spec.get("content_hash"),
            "status":status,"checks":results,"created_at":utc_now(),
            "limitation":"Fixture assertions only; this did not invoke a DSH Agent."}
    write_json(a.result,result); print(json.dumps(result,ensure_ascii=False,indent=2))
    if status!="passed": raise SystemExit(2)
if __name__=="__main__": main()
