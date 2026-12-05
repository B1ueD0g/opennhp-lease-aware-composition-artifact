# Lease-Aware Service Composition with Verifiable Network Access Retirement

This v1.0.0 reviewer artifact accompanies the 5 December 2026 manuscript and supplement prepared for IEEE Transactions on Services Computing. It contains an offline planner and checkpoint verifier, de-identified measurements, the figure sources and vector exports for this manuscript edition, and the numeric inputs used to render the plots. The public projections retain the original comparison units, denominators, unresolved observations, and time units.

The OpenNHP and reference-backend measurements were collected in the controlled testbeds described in the paper. Re-tabulation uses recorded observations. Checkpoint replay reconstructs the fixed-stage planning result. Figure regeneration redraws those observations. These procedures run offline.

The [v1.0.0 release](https://github.com/B1ueD0g/opennhp-lease-aware-composition-artifact/releases/tag/v1.0.0) is the fixed review download. Release notes identify the commit and ZIP checksum for this snapshot.

## Reproduce the core numerical checks

Run from the repository root with Python 3.10 or later. These checks use the standard library.

```sh
python3 -B reproduce.py
python3 -B -m unittest -q lease_union.test_solver
shasum -a 256 -c SHA256SUMS
```

## Reproduce the follow-up analyses

The [offline follow-up checks](analysis/README.md) cover weighted set inequalities, 1,920 prefix-budget checkpoints on frozen layouts, worst-case missing-position bounds, and 16 de-identified task-switch blocks. They also include aggregate-only evidence for the Istio leave-group-out and retirement tolerance sensitivity analyses.

## Reproduce the revision checks

Run from the extracted ZIP root. The comparison JSONs in `review_evidence/` are the expected outputs, and [its README](review_evidence/README.md) describes their coverage.

```sh
python3 -B review_evidence/measure.py .
python3 -B review_evidence/mandatory_suffix_replay.py . analysis/frozen-192-layouts.json.gz
python3 -B review_evidence/additive_binding.py analysis/frozen-192-layouts.json.gz
python3 -B review_evidence/check_original_capture.py
```

The baseline data and solver come from [public v1.2.0](https://github.com/B1ueD0g/opennhp-lease-aware-composition-artifact/releases/tag/v1.2.0), commit `bb08c0472bdaf0ef81cb32f70322b8601c8f204c`. The four-budget comparison and the original paired 50-ms projection use separate captures. The original projection supports recomputing returned costs and cutoff counts.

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

[The figure index](FIGURES.md) maps all 14 PDF/SVG pairs to the numbering in the accompanying main paper and supplement. The PDFs in `figures/` are the same exports embedded in the manuscript. The SVGs in `figure_sources/svg/` preserve editable text and geometry. [Figure-source instructions](figure_sources/README.md) list the drawing commands and dependencies, and `figure_sources/requirements.txt` lists pinned Python package versions for the plotting stack.

The numerical replay requires only Python. Figure regeneration additionally uses the graphics dependencies and fonts documented with the source. PDF metadata and font versions may affect byte-for-byte regeneration across systems.
