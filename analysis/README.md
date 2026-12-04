# Offline follow-up checks

These analyses support the supplementary follow-up results. Run the commands from the repository root with Python 3.10 or later.

```sh
python3 -B analysis/check_bounds.py
python3 -B analysis/replay_portable.py . /tmp/tsc-exposure-cap-replay.json
cmp /tmp/tsc-exposure-cap-replay.json analysis/exposure-cap-replay.json
python3 -B analysis/missing_endpoint_bounds.py data analysis/kind-late-slot-aggregate.json
python3 -B analysis/recompute_kind_task_switch.py
python3 -B analysis/check_sensitivity_aggregates.py
```

- The weighted set check enumerates three-position configurations with unequal weights under the specified assumptions. The frozen synthetic layouts contain bit masks and their checksums. The prefix replay verifies 1,920 checkpoints with work budgets. The replay measures decisions at the work cutoff.
- The missing-site bounds use planned and matched counts to bound how many added positions could appear under arbitrary completions of the missing outcomes. The task-switch projection retains ordinal blocks and sites, equality and verification flags, receipt counts, and relative timings. Its script re-tabulates the four-window blocks, including 16 paired selective retirements.
- The Istio leave-group-out projection and the retirement tolerance sweep provide cohort counts and interval-agreement summaries per tolerance and backend. The aggregate checker verifies their arithmetic and reported focal margins. The underlying tickets, captures, and per-connection records are outside those public projections.

The scripts read local files and have no live testbed or network dependency. The result files are frozen references for the corresponding checks.
