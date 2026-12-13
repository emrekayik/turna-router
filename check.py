"""Measure exact calls and correct abstentions without executing tools."""
import json
import sys
from pathlib import Path
from dataset import examples
from turna import Router

def evaluate(router, filename):
    cases = [json.loads(line) for line in Path(__file__).with_name(filename).read_text().splitlines()]
    if filename != 'cases.jsonl':
        assert not {q for q,_,_ in cases}.intersection(q for q,_,_ in examples())
    hits = picked = exact = count = 0
    for query, name, args in cases:
        result = router.route(query)
        if name in ("clarify","no_call"):
            ok = result["status"] == name
        else:
            count += 1
            picked += bool(result["candidates"] and result["candidates"][0]["name"] == name)
            ok = result.get("call") == {"name":name, "arguments":args}
            exact += ok
        hits += ok
        if not ok:
            print(query, result,flush=True)
    print(f"{filename} | toplam {hits}/{len(cases)} | ilk araç {picked}/{count} | tam çağrı {exact}/{count} | diğer {hits-exact}/{len(cases)-count}",flush=True)
    return hits == len(cases)


if __name__ == "__main__":
    router = Router()
    files = sys.argv[1:] or ["cases.jsonl","unseen.jsonl","final.jsonl"]
    results = [evaluate(router,f) for f in files]
    sys.exit(not all(results))
