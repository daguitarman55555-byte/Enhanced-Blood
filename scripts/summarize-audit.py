#!/usr/bin/env python3
"""Convert a lint report to a portable checkpoint retaining warning/error evidence."""
import collections
import json
import pathlib
import sys
source,dest=map(pathlib.Path,sys.argv[1:3])
report=json.loads(source.read_text())
report["compact"]=True
for b in report["batches"]:
    result=b.get("result")
    if not result:continue
    findings=result.get("findings",[])
    if "advice_by_rule" not in result:
        result["advice_by_rule"]=dict(collections.Counter(f.get("rule","unknown") for f in findings if f.get("severity")=="advice"))
    result["findings"]=[f for f in findings if f.get("severity")!="advice"]
dest.parent.mkdir(parents=True,exist_ok=True)
dest.write_text(json.dumps(report,separators=(",",":"))+"\n")
