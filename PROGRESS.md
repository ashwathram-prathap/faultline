# Progress

Planning complete. No implementation or verification claims yet.

Milestones: 1 pending; 2 pending; 3 pending; 4 pending; 5 pending.

## Milestone 1 — passed

Working: immutable scenario validation, wheel-limited differential drive,
conservative swept collision, sampled scans and odometry, real delayed delivery,
dropout holding, bias, freshness braking/resumption, deterministic trace hashes.
Both controllers complete the default nominal route in 12.95 simulated seconds.
Development sensor-delay/dropout cases produce baseline collisions and robust
completion. Fresh range bias remains a limitation for both controllers.

Checks: 16 tests passed; Ruff passed; strict mypy passed (8 modules).
Commands: `work/dev/bin/python -m pytest -q`, `work/dev/bin/ruff check src tests`,
`work/dev/bin/mypy src/faultline`.

Remaining: CLI/cases/reducer/campaign/demo, HTTP/UI, packaging verification,
documentation and held-out measurements. No stub implementations are exposed.

## Milestone 2 — passed

Working: versioned complete cases, seeded world/fault campaigns, replay signatures,
paired controller runs, bounded category-preserving reduction, CLI exits, trusted
local controller registration example, executable founders' demo.

Checks: 25 tests passed, Ruff passed, strict mypy passed (14 modules). Demo passed
in 1.05 s: 2/6 development campaign failures, original collision reduced from
3 events / 5.2 s to 1 event / 2.0 s in 11 evaluations; saved replay matched;
baseline collided and robust completed. Budget-limited results retain verified
cases; nominal environment failures and cancelled runs are not mislabeled.

Commands: `work/dev/bin/python -m pip install --no-build-isolation -e .`,
`work/dev/bin/python -m pytest -q`, `work/dev/bin/ruff check src tests examples demo`,
`work/dev/bin/mypy src/faultline`, `work/dev/bin/faultline demo --out work/demo`.

Remaining: HTTP/UI and browser checks, wheel verification, full documentation,
held-out benchmarks. No HTTP server is exposed until milestone 3.
