"""Bound all-planned-slot descriptive counts using recorded matched-site totals."""
import argparse
import json
from pathlib import Path


def load(root, name):
    return json.loads((root / name).read_text())


def bound(name, planned, matched, first, second):
    unknown = planned - matched
    assert 0 <= unknown <= planned and 0 <= first <= matched and 0 <= second <= matched
    # Positive differences favor the first arm. These are outcome bounds, not CIs.
    return dict(study=name, planned_per_arm=planned, matched_per_arm=matched,
                unresolved_per_arm=unknown, first_total=[first, first + unknown],
                second_total=[second, second + unknown],
                first_fewer=[second - first - unknown, second - first + unknown])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('public_data', type=Path)
    p.add_argument('kind_aggregate', type=Path, help='Sanitized kind-late-slot-aggregate.json')
    a = p.parse_args()
    native = load(a.public_data, 'native-composition.json')
    assert native['arms']['common_suffix']['sample_records'] == native['arms']['myopic']['sample_records']
    planned_n = native['arms']['common_suffix']['sample_records']
    matched_n = native['all_timing_qualified_positions_per_arm']
    counts_n = native['added_all_matched_sites']
    kind = json.loads(a.kind_aggregate.read_text())
    mixed = kind['profiles']['mixed_auxiliary']
    assert mixed['repetitions'] == 6
    counts_k = mixed['matched_added']
    model = load(a.public_data, 'model-binding.json')
    summary = model['summary']
    assert summary['planned_cases'] == len(model['cases'])
    planned_m = summary['planned_cases'] * 9  # 3 endpoints, 3 epochs per case (S13)
    matched_m = sum(row['probes_qualified'] for row in model['cases'])
    assert matched_m == summary['all_matched_sites_per_arm']
    counts_m = summary['all_sites_added']
    assert all(n == sum(row['added'][arm] for row in model['cases']) for arm, n in counts_m.items())
    print(json.dumps([
        bound('Native common-suffix vs myopic', planned_n, matched_n, counts_n['common_suffix'], counts_n['myopic']),
        bound('Native common-suffix vs separable', planned_n, matched_n, counts_n['common_suffix'], counts_n['separable']),
        bound('Mixed kind common-suffix vs separable', mixed['planned_positions_per_arm'],
              mixed['matched_positions_per_arm'], counts_k['common-suffix'], counts_k['separable']),
        bound('Historical rebinding vs reported choice', planned_m, matched_m, counts_m['minimum-route'], counts_m['model-route']),
    ], indent=2))


if __name__ == '__main__':
    main()
