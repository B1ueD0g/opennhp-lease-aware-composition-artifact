"""Recompute matched solver and ticket numbers from the released measurements."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
import json

parser = ArgumentParser(description=__doc__)
parser.add_argument("release",type=Path)
args=parser.parse_args()

def read(path):
    return json.loads((args.release/path).read_text())

budget_rows=defaultdict(dict)
for row in read("data/four-budget.json"):
    key=row["budget_ms"],tuple(row["configuration"]),row["repeat"]
    assert row["method"] not in budget_rows[key]
    budget_rows[key][row["method"]]=row
assert len(budget_rows)==1536 and all(len(row)==3 for row in budget_rows.values())
out=defaultdict(lambda: {"all_returns":Counter(),"jointly_timely":Counter()})
for (ms,_,_),arms in budget_rows.items():
    s,h=(arms[k] for k in ("common_suffix","highs"))
    direction="suffix_lower" if s["upper"] < h["upper"] else "highs_lower" if h["upper"] < s["upper"] else "tie"
    out[ms]["all_returns"][direction]+=1
    if s["within"] and h["within"]:
        out[ms]["jointly_timely"][direction]+=1

case_rows=defaultdict(dict)
for row in read("analysis/exposure-cap-replay.json")["rows"]:
    key=tuple(row["configuration"]),row["prefix_limit"]
    assert row["arm"] not in case_rows[key]
    case_rows[key][row["arm"]]=row
assert len(case_rows)==960
sensitivity={}
for prefix_limit in (128,512):
    for extra_reduction in (0,1,2,4):
        evaluated=Counter()
        for (_,limit),arms in case_rows.items():
            if limit!=prefix_limit:
                continue
            resolved={}
            for method,v in arms.items():
                threshold=v["cap"]-extra_reduction
                resolved[method]=v["upper"]<=threshold or v["lower"]>threshold
                if resolved[method]:
                    evaluated[method]+=1
            case=(resolved["common_suffix"],resolved["separable"])
            evaluated[{(True,True):"both",(True,False):"suffix_only",(False,True):"separable_only",(False,False):"neither"}[case]]+=1
        sensitivity[f"{prefix_limit};greedy-{extra_reduction+1}"]=dict(evaluated)
print(json.dumps({"budget_pairs":out,"cap_sensitivity":sensitivity},indent=2))
