"""Check the supplementary mandatory-suffix rule on the published frozen layouts."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from statistics import median
from types import ModuleType
import gzip
import json

parser=ArgumentParser(description=__doc__)
parser.add_argument("release",type=Path)
parser.add_argument("layouts",type=Path)
args=parser.parse_args()
source=args.release/"lease_union/solver.py"
pinned=source.read_bytes()
assert sha256(pinned).hexdigest()=="26b42c8825b41e1f7c0cd611cab8274fe85dd82c0a174af4d166fac2e5a16adb"
spec=spec_from_file_location("original",source)
original=module_from_spec(spec)
spec.loader.exec_module(original)

# Retain search, queue, budgets, and both checkpoint verification layers.
# Apply the supplemental K=V_d refinement at the two comparisons only.
tighter=ModuleType("mandatory_suffix")
program=pinned.decode()
for before,after in (
    ("residual = prior_live & ~live","residual = prior_live & ~live & ~mandatory[after]"),
    ("residual = (other & support) - footprint","residual = ((other & support) - footprint) - compulsory[after]"),
):
    assert program.count(before)==1
    program=program.replace(before,after)
exec(compile(program,str(source), "exec"),tighter.__dict__)

layouts=json.loads(gzip.decompress(args.layouts.read_bytes()))
assert len(layouts)==192
aggregate={}
for limit in (128,512):
    records=defaultdict(list)
    delta=Counter()
    for layout in layouts:
        stages,base=layout["stages"],layout["baseline"]
        expected=sha256(json.dumps([stages,base],sort_keys=True,separators=(",",":")).encode()).hexdigest()
        assert expected==layout["layout_sha256"]
        for name,engine in (("original",original),("mandatory",tighter)):
            result=engine.solve(stages,"common_suffix",None,baseline=base,max_prefixes=limit)
            assert engine.verify_checkpoint(stages,result,baseline=base)==(result["lower"],result["upper"])
            assert result["processed_prefixes"]<=limit
            records[name].append(result)
        gap=records["mandatory"][-1]["gap"]-records["original"][-1]["gap"]
        delta["narrower" if gap<0 else "wider" if gap>0 else "equal"]+=1
    aggregate[limit]={"attempts_per_arm":len(layouts),"gap_delta":dict(delta),"arms":{}}
    for name,rows in records.items():
        aggregate[limit]["arms"][name]={
            "exact":sum(r["exact"] for r in rows),
            "median_gap":median(r["gap"] for r in rows),
            "dominance_prunes":sum(r["pruned_dominance"] for r in rows),
        }
print(json.dumps(aggregate,indent=2))
