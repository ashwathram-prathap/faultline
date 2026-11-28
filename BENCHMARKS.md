# Benchmarks — executed 2026-11-28

These are actual CPU simulation measurements, not hardware results. The protocol
was committed before held-out execution; controllers were not tuned on these seeds.

## Provenance and reproduction

- Source commit: `8c865d365b040a71aae0f974a2bd6c47ecbee638` (clean tracked source). The
  results are committed separately after that source commit; no circular hash claim.
- Start: 2026-11-28T05:14:30.863472+00:00; end: 2026-11-28T05:15:02.326191+00:00.
- Machine: **Apple M5, 24 GiB RAM, arm64**, macOS-27.2-arm64-arm-64bit-Mach-O.
- Python: 3.14.6, Clang 21.0.0; package 0.1.0; simulator 1.0. Full version
  strings are in the raw metadata.
- Held-out seeds: **10000–10019**, distinct from demo/development 7 and 21–28,
  and unit-test 101–102. Twenty shared worlds × three fault kinds × two sensor
  targets = **120 cases**. Each has two controllers, independent faulty replay
  and no-fault reference: **240 faulty runs + 240 replays + 240 references**.
  The paired cases share worlds; these are not 120 independent environment samples.
- Raw data: [results.json](bench/results/results.json) (metadata, full cases,
  metrics, digests, reduction histories), [runs.csv](bench/results/runs.csv),
  [generated summary](bench/results/summary.md).

Exact command from the checkout, after the documented dev install:

```sh
PATH="$PWD/work/dev/bin:$PATH" python bench/run.py --out bench/results
```

The script refuses dirty tracked source. Future runs should write to ignored
`work/bench` to preserve this release's retained measurements. The
[frozen protocol](bench/PROTOCOL.md) gives parameter distributions and selection
rules. No runtime dependencies are required for measurement after installation.

## Outcomes

Counts below have denominator 20 per row. Completion, collision and timeout are
reported together. Mean completion time uses **successful runs only**; it is not
an all-case paired speed comparison and must be read with the completion count.

| Sensor / fault | Controller | Complete | Collision | Timeout | Mean completion s |
|---|---|---:|---:|---:|---:|
| range / delay | baseline | 13/20 | 7/20 | 0/20 | 13.89 |
| range / delay | robust | 20/20 | 0/20 | 0/20 | 16.04 |
| range / dropout | baseline | 9/20 | 11/20 | 0/20 | 14.06 |
| range / dropout | robust | 20/20 | 0/20 | 0/20 | 16.04 |
| range / bias | baseline | 4/20 | 16/20 | 0/20 | 14.29 |
| range / bias | robust | 4/20 | 16/20 | 0/20 | 14.29 |
| odometry / delay | baseline | 20/20 | 0/20 | 0/20 | 13.33 |
| odometry / delay | robust | 20/20 | 0/20 | 0/20 | 16.17 |
| odometry / dropout | baseline | 20/20 | 0/20 | 0/20 | 13.56 |
| odometry / dropout | robust | 20/20 | 0/20 | 0/20 | 16.17 |
| odometry / bias | baseline | 20/20 | 0/20 | 0/20 | 13.40 |
| odometry / bias | robust | 20/20 | 0/20 | 0/20 | 13.40 |


No-fault references completed **240/240**. Within this sample, freshness gating
avoided the baseline's range-delay/dropout collisions while retaining completion.
It did **not** improve fresh range bias: both controllers collided in 16/20 cases
and completed in 4/20. Odometry faults in this distribution produced no collisions
for either controller; freshness gating added waiting time for delay/dropout.
No timeouts occurred in this held-out sample. Timeout behavior is exercised in
behavior tests, not omitted from the outcome definition.

## Replay and throughput

All **240/240 faulty replays** matched outcome and canonical trace digest.
The 720 reference/fault/replay simulations took **29.347 s**
of timed simulation work: **24.53 runs/s** and
**314.76 simulated seconds per wall second**.
This includes full trace construction, excludes reduction and artifact writing,
and is throughput on this machine, not a speedup versus another engine.
The measurement loop plus reduction took **31.463 s** before serialization.

## Reduction

Six attributable baseline failures were reduced: first two failures in each
range-fault group (seeds 10000 and 10001). No odometry baseline failure qualified.

| Metric | Executed result |
|---|---:|
| Original → retained events | 6 → 6 (one per case) |
| Sum of original → retained durations | 22.211 → 11.105 s |
| Evaluations, including original/no-fault references | 54 (9 per case) |
| Original category preserved | 6/6 collisions |
| Budget exhausted | 0/6 |
| Budget per case | 40 evaluations / 10 s |

Single-event held-out cases cannot delete their only event while preserving a
fault-induced failure. Their windows were shortened instead. The separate known
demo, executed by `faultline demo`, exercises redundant-event removal: **3 → 1
events, 5.2 → 2.0 s, 11 evaluations**. Those demo numbers are not held-out results.
All accepted candidates were re-simulated; neither search claims global minimality.

## Interpretation limits

One narrow static-warehouse distribution, positive bias only, no combined faults,
20 shared seeds, fixed parameters and one wall-time measurement per run. There
are no confidence intervals or generalization guarantees. Scans are sparse;
geometry and dynamics are simplified; collision checks are conservative.
Avoiding a collision by waiting matters only alongside completion, which is why
both are reported. No result demonstrates real-world reliability, physics fidelity,
or safety certification.
