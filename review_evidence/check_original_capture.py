"""Verify the original 50 ms paired result, optionally extracting its safe projection."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path

RAW_SHA256 = "21111a0ddb743a091a0e113a2b4c6f0825279c3a886515b61caa71739782d608"
METHODS = ("common_suffix","highs")
LIMIT_NS = 50_000_000
FIELDS = ["layout","repeat",*(f"{m}_{f}" for m in METHODS for f in ("cost","wall_ns","exact"))]


def export(raw, out):
    content = raw.read_bytes()
    assert sha256(content).hexdigest()==RAW_SHA256
    records=json.loads(content)["records"]
    paired=defaultdict(dict)
    for r in records:
        if r["budget_ms"]!=50 or r["method"] not in METHODS:
            continue
        ident=(tuple(r["configuration"]),r["repeat"])
        assert r["method"] not in paired[ident]
        assert r["within"]==(r["wall_ns"]<=LIMIT_NS)
        paired[ident][r["method"]]=r
    assert len(paired)==384
    layouts=sorted({cfg for cfg,_ in paired})
    ordinal={cfg:f"L{i+1:03d}" for i,cfg in enumerate(layouts)}
    with out.open("w",newline="") as target:
        writer=csv.DictWriter(target,fieldnames=FIELDS,lineterminator="\n")
        writer.writeheader()
        for (case,repeat),arms in sorted(paired.items()):
            assert arms[METHODS[0]]["layout_sha256"]==arms[METHODS[1]]["layout_sha256"]
            row={"layout":ordinal[case],"repeat":repeat}
            for method in METHODS:
                arm=arms[method]
                row.update({f"{method}_cost":arm["upper"],f"{method}_wall_ns":arm["wall_ns"],
                            f"{method}_exact":int(arm["exact_value"])})
            writer.writerow(row)


def summarize(out):
    pairs=Counter()
    timely=Counter()
    seen=set()
    with out.open(newline="") as source:
        for r in csv.DictReader(source):
            key=(r["layout"],r["repeat"])
            assert key not in seen
            seen.add(key)
            suffix,highs=(int(r[f"{method}_cost"]) for method in METHODS)
            key="suffix_lower" if suffix<highs else "highs_lower" if highs<suffix else "tie"
            pairs[key]+=1
            if all(int(r[f"{method}_wall_ns"])<=LIMIT_NS for method in METHODS):
                timely[key]+=1
                assert all(r[f"{method}_exact"]=="1" for method in METHODS)
    assert len(seen)==384 and len({layout for layout,_ in seen})==128
    assert pairs=={"suffix_lower":4,"tie":267,"highs_lower":113}
    assert timely=={"tie":63}
    return {"budget_ms":50,"all_returns":pairs,"jointly_timely":timely}


parser=ArgumentParser(description=__doc__)
parser.add_argument("--projection",type=Path,default=Path(__file__).with_name("original-50ms-pairs.csv"))
parser.add_argument("--raw",type=Path,help="Optional original receipts.json for extraction")
args=parser.parse_args()
if args.raw:
    export(args.raw,args.projection)
print(json.dumps(summarize(args.projection),indent=2))
