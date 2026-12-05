# Pre-submission replay checks

These controls reanalyze frozen data and include no new timing measurements. Run the following commands from this directory inside the unpacked v1.0.0 Reviewer Replay ZIP. The solver and frozen layouts are from the baseline commit `bb08c0472bdaf0ef81cb32f70322b8601c8f204c`.

```sh
python3 -B measure.py ..
python3 -B mandatory_suffix_replay.py .. ../analysis/frozen-192-layouts.json.gz
python3 -B additive_binding.py ../analysis/frozen-192-layouts.json.gz
python3 -B check_original_capture.py
```

`measure.py` pairs all-return and jointly timely outcomes by budget, layout and repeat in the published four-budget capture. It also re-evaluates the published cost intervals under four exposure caps. The mandatory-suffix replay applies the supplementary rule with the precomputed mandatory cells, matches limits in committed children, and checks both methods' checkpoints. The additive control returns a single route per method without lookahead and prices both by the same union objective.

`original-50ms-pairs.csv` projects the separate original 10/50 ms capture to the returned costs, exact status and outer elapsed times in its 384 paired 50-ms trials. It uses ordinal layout keys. The extraction script can regenerate it from the archived original receipt with the pinned SHA-256. The projection supports count and deadline replay, while the archive retains the original intervals and solver records.
