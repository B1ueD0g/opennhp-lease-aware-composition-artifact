# OpenNHP TSC figure sources

Install the pinned Python plotting dependencies from `requirements.txt`. The diagrams also require qpdf, Fontconfig (`fc-match`), and Arial and Courier New or metrically compatible fonts. The main-figure audit also uses Poppler (`pdfinfo`, `pdftotext`, `pdffonts`, and `pdftoppm`).

Run from the top of this source directory.

```sh
python3 -B diagrams/redraw.py --out rendered/diagrams
python3 -B main/redraw_main.py --output rendered/main
python3 -B supp_first/render.py --input supp_first/data.json --output rendered/supp_first
python3 -B supp_last/draw_s5_s8.py --plot-data supp_last/s5-s8.json --output rendered/supp_last
```

The drawings use the included plot-ready tables. The editable SVG files keep text and geometry as vector objects. Figure 1 distinguishes an illustrative probe ledger from measured route counts in panel (c). The accompanying manuscript PDFs embed the journal-sized vector exports. Use READMEs in the subdirectories for evidence and rendering details.

Blue (`#235A73`) identifies the method or authorized decision flow. Teal (`#17665E`) marks prior or verified access and copper (`#A64B34`) marks added or residual access. Slate gray and plum distinguish comparators and auxiliary flows. All figure panels use muted rule lines, white space and direct labels. Shapes, line styles and outlines retain the empirical distinctions in gray.

The native routing figure also reads `main/native-ticket-pairs.json`. This is a projection of the tagged public v1.2.0 native binding data, in source case order. Each row gives the number of matched slots followed by the added counts for fixed, lease-aware, and direct binding. The direction totals compare lease-aware against fixed binding. Figure 3 also reads `main/catalog-trace-extrema.json`, which records the observed range of per-trace p95 values under load and the exact count meeting the 15-ms reference. The other result panels use the frozen plotting inputs. `figure-audit.json` records the final exported dimensions and hashes. To verify the four quantitative main figures against the included projections, run `python3 -B main/audit_main.py --output rendered/main --preview rendered/audit --replay ..`.
