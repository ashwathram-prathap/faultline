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
