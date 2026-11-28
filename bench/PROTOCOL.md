# Frozen benchmark protocol

Created before held-out execution. Controller behavior was developed only on seed
7, range/odometry fault probes at onsets 1–3 s, and campaign seeds 21–28. Unit
reproducibility tests use 101–102. Held-out seeds are **10000–10019**; do not tune
controllers or world distributions to these results.

Twenty worlds × three fault kinds × two targets = 120 cases. Every case runs
baseline and robust, each with its own no-fault reference and an independent
faulty replay: 240 faulty evaluations, 240 reference evaluations, 240 replays.
All raw outcomes remain in JSON/CSV; references that fail are not hidden.
The script records completion, collision, timeout, successful completion time,
wall time, trace digest, replay agreement and exact source commit.

Worlds vary the pallet x-position (4.3–5.3 m), y-position (3.1–3.5 m) and height
(1.2–1.7 m). Fault onset is 0.8–3.8 s; duration 1–5 s; delay 0.4–2 s; positive
range or odometry x bias 0.4–2 m. Dropout discards samples and holds the last
observation. These deliberately narrow distributions are not a general robustness
or safety evaluation. Negative bias, combined faults and dynamic obstacles are
outside this held-out protocol. All fault parameters are retained in raw cases.

Reduce at most the first two attributable baseline failures per target/kind,
with 40 evaluations and 10 s per case. Report event count, sum of event durations
(overlap is counted more than once), evaluations and budget exhaustion. This
protocol uses a single fault per case: event deletion usually cannot succeed;
the independent founders' demo tests removal of redundant events. Reduction
candidates are executed and must preserve the original outcome category.

Throughput includes nominal/fault/replay simulation with trace construction,
excludes reduction and JSON/CSV serialization, and has no speedup baseline.
Completion-time means are conditional on successful runs and must be read with
completion rates. Wall times are single measurements, not confidence intervals.
The source commit is recorded before artifacts are created and committed.
