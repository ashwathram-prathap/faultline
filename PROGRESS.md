# Progress

Implementation underway. See the dated milestone entries for executed checks.

Milestones: 1 passed; 2 passed; 3 passed; 4 pending; 5 pending.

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

## Milestone 3 — passed (2026-11-28)

Working: loopback-only HTTP API, one bounded worker, 8 retained jobs, progress,
busy/cancel/error states, same-origin protection, built-in-controller allowlist,
static asset allowlist, offline canvas UI, replay/scrub, campaign loading,
reduction, paired comparisons, scenario editing and case import/export.

Checks: 28 tests passed; Ruff and strict mypy passed (15 modules). Real headless
Chrome passed nominal/fault/reduce/compare/campaign, playback/scrub, export/import,
invalid-input feedback, cancellation, mobile width and console/network checks.
Screenshots in docs were visually inspected at desktop and 390 px mobile widths.
A missing favicon and ambiguous ended-run readout were found and fixed.
The custom-controller test now resolves its example independently of cwd.

Commands: `work/dev/bin/python -m pytest -q`, `work/dev/bin/ruff check src tests examples demo scripts`,
`work/dev/bin/mypy src/faultline`, `work/dev/bin/faultline serve`,
`work/dev/bin/python scripts/browser_check.py`, `work/dev/bin/faultline demo --out work/demo`.

Remaining: complete public documentation/CI, non-editable wheel verification,
held-out measurements, publication and green exact-HEAD CI. No product stubs.
Publication is now this agent's responsibility under the user's resumed instructions.
