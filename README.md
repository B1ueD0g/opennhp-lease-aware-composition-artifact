# Lease-Aware Service Composition with Verifiable Network Access Retirement

This reviewer artifact accompanies the IEEE Transactions on Services Computing manuscript. It contains an offline planner and checkpoint verifier, de-identified measurements, released vector figures, and the numeric inputs used to render the plots. The public projections retain the original comparison units, denominators, unresolved observations, and time units.

The OpenNHP and reference-backend measurements were collected in the controlled testbeds described in the paper. Re-tabulation uses recorded observations. Checkpoint replay reconstructs the fixed-stage planning result. Figure regeneration redraws those observations. These procedures run offline.

## Reproduce the core numerical checks

Run from the repository root with Python 3.10 or later. These checks use the standard library.

```sh
python3 -B reproduce.py
python3 -B -m unittest -q lease_union.test_solver
shasum -a 256 -c SHA256SUMS
```

## Reproduce the follow-up analyses

The [offline follow-up checks](analysis/README.md) cover weighted set inequalities, 1,920 prefix-budget checkpoints on frozen layouts, worst-case missing-position bounds, and 16 de-identified task-switch blocks. They also include aggregate-only evidence for the Istio leave-group-out and retirement tolerance sensitivity analyses.

## Evidence map

| Manuscript topic | Public files | Comparison unit |
| --- | --- | --- |
| Catalog granularity and singleton projection | `data/catalog-policy.json`, `data/group-split.json` | Catalog install, scheduled grant, or paired condition |
| Native physical binding | `data/native-binding.json` | Aligned ticket block. Each ticket has an ordinal within its cohort |
| Recorded model proposal and live binding | `data/model-binding.json` | Controlled case and arm. The recorded-history variation is benign |
| Five dependent native reads | `data/native-composition.json` | Complete four-arm block and sensitivity over qualifying positions |
| Ten-call composition and pruning | `data/depth-binding.json`, `lease_union/solver.py` | Block, arm, and recorded integer checkpoint |
| Serial solver and scale comparisons | `data/pruning-sweep.json`, `data/serial-matched.json`, `data/four-budget.json` | Layout, method, budget, and repeat. The pruning-only and HiGHS captures are distinct |
| Deadline behavior | `data/queue.json` | Offered job. Times are relative to scheduled release |
| Verified retirement bounds | `data/retirement.json` | Paired window. A null lower endpoint marks a left-censored observation |
| Additional finite checks | `data/certificate-audit.json`, `lease_union/test_solver.py` | Synthetic configuration or stopwatch-free checkpoint replay |

The source digest record contains SHA-256 fingerprints for the frozen inputs used to export the projections. Reviewers can follow the manuscript and supplement to the specific comparison. Endpoint addresses, credentials, raw packet captures, full prompts and tool transcripts, and collection infrastructure are kept out of the public projections.

## Regenerate the figures

Release v1.2.0 includes the six main figures and eight supplementary figures from the revised TSC manuscript. Each is available as a vector PDF and an SVG with editable text and geometry. The quantitative drawing inputs are the same public projections as in v1.0.0. Figure 1 draws its measured slope chart from the matched OpenNHP counts also represented in Figure S8.

Use Python 3.11 or later with Matplotlib and NumPy for the 12 empirical figures. This edition was checked with Python 3.12. Rendering Figures 1 and 2 also needs CairoSVG and Pillow, plus the system commands `qpdf` (version 11 or later) and `fc-match` (Fontconfig). Install Arial or Liberation Sans for the diagrams. The committed figure PDFs embed their fonts.

```sh
python3 -m pip install -r render/requirements.txt
python3 -B render/diagrams/redraw.py --out regenerated/diagrams
python3 -B render/render_mainplots.py --data render/mainplots-data.json --output regenerated/main
python3 -B render/redraw_s1_s4.py --input render/supp-s1-s4-plot-data.json --output regenerated/s1-s4
python3 -B render/draw_s5_s8.py --plot-data render/s5-s8.json --output regenerated/s5-s8
```

The plotting commands read local data and write to the specified output directory. The committed PDFs and SVGs are the reference exports. Font availability, Cairo, and PDF creation metadata can affect byte-for-byte regeneration across environments. See [the figure index](FIGURES.md) to match exports to manuscript numbering.
