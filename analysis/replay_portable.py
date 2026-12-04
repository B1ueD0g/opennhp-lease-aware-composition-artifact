"""Recompute the prefix-cutoff cap checks from frozen synthetic layouts.

Requires the `lease_union` solver and explicit-set checker from the root of this
reviewer artifact. No solver timing is taken as performance evidence.
"""
import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

ARCHIVE_SHA = '96d45d1b50dffca5df6226b600e03d25fc31027d116aeab07a5901a2e0bf614c'
PREFIX_LIMITS = (0, 16, 64, 128, 512)


def layout_sha256(stages, baseline):
    value = json.dumps([stages, baseline], sort_keys=True, separators=(',', ':'))
    return sha256(value.encode()).hexdigest()


def classify(lower, upper, threshold):
    if upper <= threshold:
        return 'witness_meets'
    if lower > threshold:
        return 'infeasible'
    return 'unresolved'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('release', type=Path, help='Reviewer artifact with lease_union and data')
    p.add_argument('output', type=Path)
    p.add_argument('--layouts', type=Path, default=Path(__file__).with_name('frozen-192-layouts.json.gz'))
    args = p.parse_args()
    sys.path.insert(0, str(args.release.resolve()))
    from lease_union.solver import METHODS, solve, verify_checkpoint

    design_rows = json.loads((args.release / 'data/pruning-sweep.json').read_text())
    design_configs = {tuple(row['condition']) for row in design_rows}
    layouts = json.loads(gzip.decompress(args.layouts.read_bytes()))
    assert len(layouts) == len(design_configs) == 192
    assert {tuple(row['configuration']) for row in layouts} == design_configs
    totals = defaultdict(Counter)
    rows = []
    for layout in layouts:
        config = layout['configuration']
        stages = layout['stages']
        baseline = layout['baseline']
        layout_sha = layout_sha256(stages, baseline)
        assert layout_sha == layout['layout_sha256']
        initial = solve(stages, METHODS[0], None, baseline=baseline, max_prefixes=0)['initial_upper']
        threshold = initial - 1
        for limit in PREFIX_LIMITS:
            for arm in METHODS:
                result = solve(stages, arm, None, baseline=baseline, max_prefixes=limit)
                low, high = verify_checkpoint(stages, result, baseline=baseline)
                assert result['initial_upper'] == initial and result['processed_prefixes'] <= limit
                decision = classify(low, high, threshold)
                ctr = totals[f'{arm}/{limit}']
                ctr[decision] += 1
                ctr['exact'] += result['exact']
                if not result['exact'] and decision != 'unresolved':
                    ctr['decisive_open'] += 1
                    ctr[f'open_{decision}'] += 1
                rows.append(dict(configuration=config, layout_sha256=layout_sha, arm=arm,
                                 prefix_limit=limit, processed=result['processed_prefixes'],
                                 cap=threshold, lower=low, upper=high, decision=decision))
    assert len(rows) == 1920
    data = dict(semantics='same fixed footprints and incumbent; max committed prefixes only; no timing inference',
                cap_rule='shared union-greedy cost minus one cell', frozen_archive_sha256=ARCHIVE_SHA,
                budgets=PREFIX_LIMITS, cases=len(layouts), summary=totals, rows=rows)
    args.output.write_text(json.dumps(data, indent=2) + '\n')


if __name__ == '__main__':
    main()
