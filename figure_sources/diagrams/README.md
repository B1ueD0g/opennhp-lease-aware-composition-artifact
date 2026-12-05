# Figures 1 and 2

Figure 1 shows two equivalent cohort-B bindings, a matched-probe ledger, and two groups of directly labeled count bars. The report returns 7 and the detail returns 3 + 4. The two routes return the same verified total. The ledger holds the prior lease and intake fixed. Its omission row excludes the tested admission and dependent read. A newly reachable position has a successful fresh connection in execution and an enforcement-corroborated denial in omission. The route comparison uses 44 matched positions per route and condition. P06 yields 3 and 9 added positions for report and detail, respectively. P04 yields 9 and 3. The empirical count bars use execution success against omission timeout. They read the frozen inputs in `figure1-native-counts.json`.

Figure 2 shows the typed capability entering a trusted dispatch boundary. The authorization gate consumes the contract and verified receipt. The deterministic planner selects an approved group and computes its exposure cost bounds using trusted lease state. The native admission lane shows KNK and AOP outbound and ART and ACK returning. A separate dashed plum connector shows the dependent HTTP read. The cancellation record invalidates application dispatch before a separate backend retirement request. The independent audit lane shows matched fresh connections and their evidence outputs. Its arrows stay within the audit lane.

Both figures use the original PDF media boxes of 507.6 × 183 pt and 507.6 × 224 pt. They use editable text, orthogonal connectors and flat fills. Arial and Courier New are used with Liberation Sans and Liberation Mono as compatible alternatives. Dependencies are Python, CairoSVG, Pillow, Fontconfig and qpdf.

```sh
python3 -B redraw.py --out rendered
```

The generator checks text bounds and collisions. It exports SVG and PDF plus PNG previews and a `hero-layout-checks.json` report. Shape, labels and line style carry distinctions in grayscale.
