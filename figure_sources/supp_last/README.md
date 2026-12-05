## Supplementary Figures S5–S8

Run from the repository root with the Python plotting dependencies installed.

```sh
python3 -B figure_sources/supp_last/draw_s5_s8.py \
  --plot-data figure_sources/supp_last/s5-s8.json \
  --output rendered/supp_last --preview rendered/supp_last
```

The plotting input is the same frozen, de-identified projection used in the v1.2.0 manuscript bundle. No additional samples are generated. Vector PDF and SVG preserve the plate dimensions and Arial typography. The SVGs retain editable text.

| Plate | Design | Evidence retained |
| --- | --- | --- |
| S5 | Receipt-count ledger, signed paired-dot plot, and the completion ECDF | One dot per nonzero ticket difference and a 1 / 54 / 3 split over 58 planned tickets. All 5,410 matched positions per policy are retained. |
| S6 | Paired deadline blocks with exact and late counts, log-scale setup curves, and gap ECDFs | 384 attempts per solver and budget, measured p95 setup times, and 48 attempts per method for the gap distribution |
| S7 | Deadline-grouped count cells and queue p95 dot panels on a shared axis. Shading marks waits above the nominal deadline. | Counts and bar lengths out of 64, original worker/deadline combinations, and queue p95 at 80 offered jobs/s |
| S8 | Endpoint-labeled window traces and a paired slope plot | Measured probe and intervention times, the prior endpoint, omission-qualified outcomes, and the 3/9 ranking reversal |

The color version and grayscale render were checked at the export dimensions. Marker shape and line style carry method and event identity wherever multiple tones are used.
