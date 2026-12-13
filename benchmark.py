"""Evaluate live routing, including abstention. No tool execution."""
from collections import Counter
from pathlib import Path
import json
import sys
import time

from turna import Router

ROOT = Path(__file__).parent/"bench"


def evaluate(output, split="test"):
    router = Router(json.loads((ROOT/("tools.json" if split!="holdout" else "holdout-tools.json")).read_text()))
    records = [json.loads(line) for line in (ROOT/(split+".jsonl")).read_text().splitlines()]
    assert len(records)==len({r["query"] for r in records})
    correct,total=Counter(),Counter()
    with Path(output).open("w") as f:
        for index,row in enumerate(records,1):
            started=time.monotonic()
            result=router.route(row["query"])
            ms=round(1000*(time.monotonic()-started))
            ok=result["status"]==row["status"]
            if row["status"]=="call":
                ok=ok and result["call"]==dict(name=row["name"],arguments=row["arguments"])
            if row["status"]=="clarify":
                ok=ok and result.get("tool")==row["name"]
            total[row.get("group",row["status"])]+=1
            correct[row.get("group",row["status"])]+=ok
            print(json.dumps(dict(expected=row,actual=result,ok=ok,ms=ms),ensure_ascii=False),file=f,flush=True)
            if index%10==0:
                print(index,sum(correct.values()),flush=True)
    print(dict(correct),dict(total))


if __name__=="__main__":
    evaluate(sys.argv[1] if len(sys.argv)>1 else "report.jsonl",sys.argv[2] if len(sys.argv)>2 else "test")
