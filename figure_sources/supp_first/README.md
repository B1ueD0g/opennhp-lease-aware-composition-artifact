# Supplementary Figures S1–S4

Run `python3 -B render.py --input data.json --output rendered` with Matplotlib. The included JSON preserves the frozen plot input. Its SHA-256 is `6499cef881d83f022c1660d7c5b40d58df5f6d7efd248330f858e6b4b8448139`.

| Figure | What the panels display |
| --- | --- |
| S1 | The 900 historical outcomes, the 432-request credential retest, and the shared-credential counts over four matched blocks and three group sizes. Each cell shows 16 planned requests. Filled dots count ACK plus a completed read. |
| S2 | Five withdrawal intervals per backend and the corresponding identification bounds of the empirical CDF. Right ticks mark first confirmed denial upper endpoints. Open circles mark last success, and triangles mark left censoring. The two backends use different time units. |
| S3 | On-time exact counts and empirical p95 return time minus the nominal budget, computed from all 384 attempts per arm and budget. The cost comparison includes late returns. Its right column counts jointly timely pairs, whose costs all tie. |
| S4 | The empirical share exceeding each added cost over 1,152 attempts per policy. The signed histogram contains 109 nonzero differences among the 1,112 jointly completed trajectories. The summary shows 78 decreases, 1,003 ties, and 31 increases. The search panel reports means and median-to-p95 ranges. |

PDF exports keep the original plate dimensions. SVG exports preserve text and geometry for editing.
