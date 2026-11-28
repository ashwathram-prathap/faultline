# Progress

Implementation underway. See the dated milestone entries for executed checks.

Milestones: 1 passed; 2 passed; 3 passed; 4 passed; 5 passed; published publicly; source CI passed.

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

## Milestone 4 — passed (2026-11-28)

Working: public docs/ownership/limitations, MIT license, pinned tooling, four-way
Linux/macOS Python 3.11/3.14 CI configuration plus Chrome, full portable-case
validation, wheel resource tests, frozen held-out benchmark protocol and runner.
No held-out results have been sampled yet. Controllers are unchanged since M1.

Checks: 31 tests passed both from repo and parent cwd; Ruff/format/strict mypy and
JS syntax passed. A freshly built wheel installed with --no-index --no-deps into
a new external temporary venv; installed CLI, nominal, recorded replay, full demo,
HTTP assets/API comparison and actual Chrome interaction all passed outside the
checkout. Evidence: docs/clean-install.json and docs/VERIFICATION.md. The demo
ran in approximately one second. No runtime dependencies or network assets.

Commands: `work/dev/bin/python -m build --wheel --no-isolation`,
`work/dev/bin/python scripts/verify_wheel.py dist/faultline_rover-0.1.0-py3-none-any.whl --report docs/clean-install.json --browser`,
`work/dev/bin/python -m pytest -q`, `work/dev/bin/ruff check src tests examples demo scripts bench`,
`work/dev/bin/ruff format --check src tests examples demo scripts bench`,
`work/dev/bin/mypy src/faultline`. Parent cwd: `faultline/work/dev/bin/python -m pytest faultline/tests -q`.

Remaining: execute frozen held-out protocol, document actual results and source
provenance, commit artifacts separately, inspect/publicly publish and verify
exact-HEAD CI. No stubs; no claims yet that remote CI or benchmarks have passed.

## Milestone 5 — measured and passed (2026-11-28)

Executed frozen held-out protocol on clean source 8c865d365b040a71aae0f974a2bd6c47ecbee638:
20 held-out seeds, 120 cases, 240 faulty runs, 240 references, 240 independent
replays. Nominal completion 240/240; replay agreement 240/240. Range delay:
baseline completed 13/20, collided 7/20; robust completed 20/20, collided 0/20.
Range dropout: baseline completed 9/20, collided 11/20; robust completed 20/20,
collided 0/20. Range bias: both completed 4/20 and collided 16/20. Both completed
all 60 odometry cases. No held-out timeouts; all outcomes remain visible.

Machine: Apple M5, 24 GiB RAM, macOS 27.2 arm64, Python 3.14.6. Throughput 24.53
runs/s over 720 timed simulations. Six reductions retained their single event,
shortened total windows 22.211→11.105 s in 54 evaluations, no exhausted budgets.
Six saved reduced cases were independently replayed after artifact generation.
Full machine/time/seed/config/source provenance and raw JSON/CSV retained under
bench/results; BENCHMARKS.md uses only these actual runs. Controllers were not
changed after observing results.

Command: `PATH="$PWD/work/dev/bin:$PATH" python bench/run.py --out bench/results`.
Checks: artifact schema/count/aggregate integrity, all replay agreements, reduced
case replay/category preservation; prior source/wheel/browser gates remain valid.

No stubs. Known limits: range bias failure, simple local planner/geometry, no
hardware validation, bounded non-global reduction. Remaining release work:
create the authorized public repo, push without force, follow and fix actual CI,
verify exact final HEAD is green and leave the working tree clean.

## Publication and CI follow-up (2026-11-28)

Public repository created and main pushed without force:
https://github.com/ashwathram-prathap/faultline

Initial CI run 46111373313 passed Linux 3.11/3.14 and Chrome. Both macOS source
suites (31 tests), lint/types and demos passed, but wheel verification hit its
10 s server-startup deadline. Inspection found stdlib HTTPServer.server_bind's
reverse-DNS call; the loopback-only service now binds with its numeric name and
never calls getfqdn. A regression test deliberately rejects any such lookup.
Also corrected bracketed IPv6 startup URLs; actual IPv6 health check passed.

Local rerun: 32 tests, Ruff, strict mypy; rebuilt exact wheel in fresh external
venv, installed demo (0.98 s), HTTP assets/comparison and real Chrome workflow all
passed. Clean-install JSON now records the new exact wheel hash. Added 10-minute
CI job limits. Controller/simulator behavior and held-out measurements unchanged.
Final green CI still pending; no claim of complete release yet.

## Release source verified — complete (2026-11-28)

Public main source df6d1b991770aa9069f5c6d889b7af66b6c06cad passed all five
GitHub CI jobs in run 46111638625: Linux/macOS × Python 3.11/3.14, plus Chrome.
Each platform passed 32 tests, lint/format/types, demo, wheel build and clean
installed CLI/API. The initial macOS startup issue is fixed and its failure
remains visible in CI history. No executable changes follow that verified source;
this commit records completion. Final documentation HEAD is checked in CI before
delivery. Local task-owned server stopped so the user's launch port is free.

Everything requested is implemented; no stubs. Remaining limitations are product
scope, recorded in README/BENCHMARKS/docs: simplified simulation, fresh bias,
local planner limits and bounded non-global reduction. No publishing work remains
for a supervisor. Repository: https://github.com/ashwathram-prathap/faultline

Run: `python3 -m venv .venv && .venv/bin/python -m pip install .`, then
`.venv/bin/faultline serve` (http://127.0.0.1:8741). Headless demo:
`.venv/bin/faultline demo --out work/demo`. Full exact checks: AGENTS.md and
CONTRIBUTING.md. Held-out command/provenance: BENCHMARKS.md.
