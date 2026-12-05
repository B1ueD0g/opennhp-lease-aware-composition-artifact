"""Compare additive and marginal-union choices on the same frozen stages.

Each policy returns one route, without lookahead. Report both routes under the
same union cost. Ties use the original candidate order.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import gzip
import json

parser=ArgumentParser(description=__doc__)
parser.add_argument("layouts",type=Path)
args=parser.parse_args()
layouts=json.loads(gzip.decompress(args.layouts.read_bytes()))
assert len(layouts)==192

def build(stages,score):
    footprint=0
    for stage in stages:
        chosen=min(stage,key=lambda candidate:score(footprint,candidate))
        footprint |= chosen
    return footprint.bit_count()

by_overlap=defaultdict(Counter)
for case in layouts:
    stages,baseline=case["stages"],case["baseline"]
    canonical=json.dumps([stages,baseline],sort_keys=True,separators=(",",":")).encode()
    assert sha256(canonical).hexdigest()==case["layout_sha256"]
    options=[[footprint & ~baseline for footprint in row] for row in stages]
    additive=build(options,lambda _,x:x.bit_count())
    union=build(options,lambda so_far,x:(so_far|x).bit_count())
    data=by_overlap[case["configuration"][2]]
    data["both_feasible"]+=1
    data["union_lower" if union < additive else "tie" if union==additive else "additive_lower"]+=1
    data["sum_additive_cost"]+=additive
    data["sum_union_cost"]+=union
print(json.dumps(by_overlap,indent=2))
