# Supplementary Figures S1–S4

Run `python3 -B render.py --input data.json --output rendered` with Matplotlib. The included JSON preserves the frozen plot input. Its SHA-256 is `6499cef881d83f022c1660d7c5b40d58df5f6d7efd248330f858e6b4b8448139`.

| Figure | Panels and plotted populations |
| --- | --- |
| S1 | The three stages distinguish ACK and a completed read, initial timestamp rejection, and later timestamp rejection. The historical stack covers 900 requests. The retest compares three arms over 432 requests. Four matched blocks cross three group sizes in the shared-credential matrix, with 16 requests per cell. |
| S2 | The rows use seconds for OpenNHP and milliseconds for nftables, relative to retirement submission. Each backend has five paired runs. Open circles mark the last success, ticks mark the first confirmed denial, and arrows identify left-censored observations. CDF bounds are step functions from the censoring endpoints. The dashed upper line shows right limits at last-success jumps, where the lower endpoint of the event interval is open. |
| S3 | Timely exact counts use 384 attempts per method and budget from 128 layouts with three repeats. The log-scale timing panel subtracts each nominal budget from the empirical p95 return time across all attempts. The cost bars cover all 384 pairs per budget. The adjacent column counts pairs where both methods returned on time, with equal cost in each such pair. |
| S4 | Exposure steps show the share exceeding each added cost over 1,152 attempts per policy, including 40 common noncompletions. The signed histogram includes all 1,112 jointly completed trajectories on a symmetric log count scale, including 1,003 ties at zero. Search points show mean expanded outcome edges per decision and the bars span the median to nearest-rank p95. The search rows give the number of observed decisions for each policy. |

PDF exports keep the original plate dimensions. SVG exports preserve text and geometry for editing. The PNG exports serve as previews.
