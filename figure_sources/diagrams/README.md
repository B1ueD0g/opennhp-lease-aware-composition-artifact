# Figures 1 and 2

Figure 1 combines a task-equivalence sketch, a matched-probe table, and a slope chart. The report and detail routes deliver the same verified total. The paired table retains the same prior lease and intake. Its omission row excludes the tested admission and dependent read. The measured route comparison in panel (c) uses 44 matched positions per route and condition. P06 yields 3 and 9 added positions for report and detail, respectively. P04 yields 9 and 3. The plotted counts come from the frozen data in `figure1-native-counts.json`.

Figure 2 separates receipt-gated routing, native execution, cancellation, and independent audit. Solid arrows show decision, enforcement, or lifecycle steps. Teal dashed arrows show trusted receipt and grant evidence or links in the independent audit. A separate violet dashed path shows the dependent HTTP read. Dashed connectors end in a short solid tangent to keep the arrowhead visually attached. Offset backing layers distinguish receipt, binding, and lease-state objects. The protocol runs from client to server to access controller, with ART and ACK returning in the opposite direction. The audit has no control path into routing or enforcement.

Both figures use the original media boxes of 507.6 × 183 pt and 507.6 × 224 pt and contain editable vector objects. Dependencies are Python, CairoSVG, Pillow, Fontconfig with Arial or a metrically compatible font, and qpdf.

```sh
codex-py -B redraw.py --out rendered
```

The generator checks text bounds and overlaps, emits PDF, SVG, and PNG, and writes `hero-layout-checks.json`. The return symbols and line styles remain distinguishable in a grayscale print render.
