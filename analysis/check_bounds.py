"""Finite independent test of Eq. (3), Eq. (4), and the S7 refinement."""
from itertools import product
from math import prod


def graded_weight(mask, weights):
    return sum(w for k, w in enumerate(weights) if mask >> k & 1)


def count_states(cell_rows):
    # Check each logical configuration even when it shares a truth-value
    # signature with another one. Compress only the checking arithmetic.
    sizes = [len({row[k] for row in cell_rows}) for k in (0, 1, 2)]
    unique = {row: cell_rows.count(row) for row in set(cell_rows)}
    assert all(difference <= upper and upper <= unrefined
               for (difference, upper, unrefined) in unique)
    count = 0
    tight = 0
    strictly_refined = 0
    dominated = 0
    weights = (1, 3, 7)
    for trial in product(unique.items(), repeat=len(weights)):
        (dd, uu, nn) = (sum(w * row[k] for w, (row, _) in zip(weights, trial))
                        for k in range(3))
        assert dd <= uu <= nn
        multiplicity = prod(m for _, m in trial)
        count += multiplicity
        tight += multiplicity * (dd == uu)
        dominated += multiplicity * (uu <= 0)
        strictly_refined += multiplicity * (uu < nn)
    assert count == len(cell_rows) ** len(weights)
    return dict(cells=3, weights=weights, logical_configurations=count,
                tight=tight, certified=dominated, strictly_refined=strictly_refined)


def checks():
    old_rows = []
    drift_rows = []
    refined_rows = []
    flag = (False, True)
    for p, q in product(flag, repeat=2):
        positive = p and not q
        negative = q and not p
        for l, h, bp, bq, gamma in product(flag, repeat=5):
            if not (l <= bp <= h and l <= bq <= h and (bp ^ bq) <= gamma):
                continue
            for x, m in product(flag, repeat=2):
                if x > m:
                    continue
                upper = int(positive and not l) - int(negative and not (h or m))
                observed = int((p or x) and not bp) - int((q or x) and not bq)
                if bp == bq and not gamma:
                    old_rows.append((observed, upper, upper))
                uncertain_drift = gamma and h and not l
                place = (p and q) or (m and not p)
                correction = int(uncertain_drift and place)
                drift_rows.append((observed, upper + correction, upper + correction))
                for k, y in product(flag, repeat=2):
                    if k > x or y > x:
                        continue
                    refined = (int(positive and not (l or k)) - int(negative and not (h or m))
                               + int(uncertain_drift and (place or k)))
                    mapped = int((p or y) and not bp) - int((q or x) and not bq)
                    refined_rows.append((mapped, refined, upper + correction))
    assert tuple(map(len, (old_rows, drift_rows, refined_rows))) == (48, 120, 240)
    for name, rows in (('eq_3_shared_prior', old_rows), ('eq_4_drift_correction', drift_rows),
                       ('s7_mandatory_contained_suffix', refined_rows)):
        print(name, count_states(rows))


if __name__ == '__main__':
    checks()
