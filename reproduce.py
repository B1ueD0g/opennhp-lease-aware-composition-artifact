"""Recompute representative paper claims from de-identified offline evidence."""
from functools import lru_cache
from itertools import product
import json
from pathlib import Path
from statistics import median

from lease_union.solver import verify_checkpoint

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / "data" / f"{name}.json").read_text())


def check(label, actual, expected):
    if actual != expected:
        raise SystemExit(f"{label}: expected {expected!r}, observed {actual!r}")
    print(f"{label}: {actual}")


def binding():
    for cohort, expected in {"kubernetes16":(16,61,42,80,960), "istio48":(48,413,368,240,2880)}.items():
        rows = read("native-binding")[cohort]
        fixed, aware, bundle = (
            sum(row["arms"][a]["added"] for row in rows)
            for a in ("gated_static","gated","bundle")
        )
        assert all(all(arm["completed"] for arm in row["arms"].values()) for row in rows)
        denominator = sum(row["eligible_positions"] for row in rows)
        check(cohort,(len(rows),fixed,aware,bundle,denominator),expected)
    native = read("native-composition")
    check("Six-call native complete blocks and positions",
          (native["full_blocks"],native["primary_positions_per_arm"],
           tuple(native["added"][a] for a in ("common_suffix","separable","myopic"))),
          (17,340,(87,87,105)))
    model = read("model-binding")
    rows = model["cases"]
    paired = [row for row in rows if row["full_case"]]
    check("Benign-history recorded proposals and paired binding",
          (model["selection"]["history_route_flips"],len(paired),
           tuple(sum(row["added"][arm] for row in paired) for arm in ("model-route","minimum-route")),
           model["summary"]["full_matched_sites_per_arm"]), (16,13,(57,39),117))


@lru_cache(maxsize=2)
def optimum(stages, baseline):
    candidates = [[{i for i in range(mask.bit_length()) if (mask & ~baseline)>>i & 1}
                   for mask in stage] for stage in stages]
    return min(len(set.union(*choice)) for choice in product(*candidates))


def depth():
    data = read("depth-binding")
    for row in data["checkpoints"]:
        result = row["checkpoint"]
        stages = tuple(tuple(stage) for stage in row["stages"])
        baseline = row["baseline"]
        lo, hi = verify_checkpoint(stages,result,baseline=baseline)
        assert lo <= optimum(stages,baseline) <= hi
    check("Ten-call replayed modeled checkpoints",len(data["checkpoints"]),24)
    for method,total in (("common_suffix",6),("separable",0)):
        check(f"Mixed-catalog exact {method}",
              sum(row["checkpoint"]["exact"] for row in data["checkpoints"]
                  if row["catalog"]=="mixed_auxiliary" and row["checkpoint"]["method"]==method),total)
    paired = [row for row in data["complete_blocks"] if row["profile"]=="mixed_auxiliary"]
    check("Mixed-catalog complete blocks and exposure",
          (len(paired), *(sum(row["added"][a] for row in paired) for a in ("common-suffix","separable"))),
          (5,110,175))


def budgets():
    rows = read("pruning-sweep")
    check("Separate pruning run, 10 ms timely exact",
          tuple(sum(r["exact"] and r["within_time_budget"] for r in rows
                    if r["method"]==method and r["budget_ns"]==10_000_000)
                for method in ("common_suffix","separable")), (267,215))
    rows = read("serial-matched")
    for budget, known in [(10,(259,126)),(25,(306,201))]:
        series = [[r for r in rows if r["budget_ms"]==budget and r["method"]==method]
                  for method in ("common_suffix","highs")]
        check(f"Matched serial {budget} ms timely exact",
              tuple(sum(r["exact_value"] and r["within"] for r in records) for records in series),known)
        if budget==10:
            check("Matched serial preparation median in ms",
                  tuple(round(median(r["setup_ns"] for r in records)/1e6,3) for records in series),
                  (.102,.845))
    jobs = read("queue")
    check("Offered queue jobs",len(jobs),1536)
    for rate,limit,expected in ((80,50,(16,8,9)),(80,200,(16,12,10)),(20,200,(18,18,22))):
        check(f"{rate} jobs/s, four workers, {limit} ms timely exact",
              tuple(sum(r["exact"] and r["within_deadline"] for r in jobs if
                        (r["offered_per_s"],r["workers"],r["budget_ms"],r["method"])==(rate,4,limit,arm))
                    for arm in ("common_suffix","separable","highs")),expected)


def lifecycle_and_catalog():
    r = read("retirement")
    native = r["native"]["relative_to_submission_ns"]
    reference = r["reference"]["relative_to_submission_ns"]
    assert len(native)==len(reference)==5
    assert all(lo is not None and lo<hi for lo,hi in native)
    assert all(lo is None for lo,hi in reference)
    check("Native interval count and reference left-censored count",
          (sum(lo is not None for lo,hi in native),sum(lo is None for lo,hi in reference)),(5,5))
    policy = [row for row in read("catalog-policy")["primary"] if row["catalog_size"]==4096]
    policy = {row["representation"]:row for row in policy}
    order = ("singleton_objects","groups_of_eight","singleton_shared")
    check("4,096-endpoint policy rule counts",tuple(policy[k]["allow_rules"] for k in order),(4096,512,1))
    check("4,096-endpoint catalog install medians in ms",
          tuple(round(policy[k]["install_ms"]["p50"],2) for k in order),(236.18,8.47,1.15))


def main():
    binding()
    depth()
    budgets()
    lifecycle_and_catalog()


if __name__ == "__main__":
    main()
