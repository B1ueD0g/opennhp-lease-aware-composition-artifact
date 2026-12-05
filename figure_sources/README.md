# OpenNHP TSC figure sources

Use Python with Matplotlib, CairoSVG, and Pillow installed. The diagrams also require qpdf, Fontconfig (`fc-match`), and Arial or a metrically compatible font.
Run from the top of this source directory.

```sh
python3 -B diagrams/redraw.py --out rendered/diagrams
python3 -B main/redraw_main.py --output rendered/main
python3 -B supp_first/render.py --input supp_first/data.json --output rendered/supp_first
python3 -B supp_last/draw_s5_s8.py --plot-data supp_last/s5-s8.json --output rendered/supp_last
```

The drawings use the included plot-ready tables. The editable SVG files keep text and geometry as vector objects. The diagrams are schematic except for the measured slope plot in Figure 1c. The accompanying manuscript PDFs embed the journal-sized vector exports. Use READMEs in the subdirectories for evidence and rendering details.

Across the collection, ocean blue (`#25466A`) highlights the paper’s method, mineral teal (`#28796E`) marks verified or retained state, and warm copper (`#B75D3F`) marks added reachability or residual access. Slate (`#68778B`), orchid (`#766593`), and amber (`#A27A37`) distinguish comparison arms and qualifiers. Shape, outline, and line style retain the major distinctions in monochrome. Layered geometry is reserved for the protocol schematics.

The native routing figure also reads `main/native-ticket-pairs.json`. This is a projection of the tagged public v1.2.0 native binding data, in source case order. Each row gives the number of matched slots followed by the added counts for fixed, lease-aware, and direct binding. The per-ticket strips compare lease-aware against fixed binding. All other result panels read the original plot inputs. `figure-audit.json` records the final exported dimensions and hashes.
