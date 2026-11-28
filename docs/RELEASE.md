# Release verification — 2026-11-28

Public repository: https://github.com/ashwathram-prathap/faultline

The repository was created as public under the authorized account, with main as
the default branch. Commits were pushed normally; no force push or history rewrite.
No runtime service, model, credentials or hosted backend is required.

## Implementation history

| Commit | Passing milestone |
|---|---|
| `8fbac2d` | Simulation, timestamped sensing, observation-only control |
| `445c82e` | Cases, campaigns, bounded reduction, CLI and executable demo |
| `66e00ae` | Offline UI, bounded local API and real browser validation |
| `8c865d3` | Documentation, CI, clean wheel proof, frozen evaluation protocol |
| `a1d80da` | Actual held-out raw results, measurements and provenance |
| `df6d1b9` | CI-discovered loopback startup correction, 32 tests, reverified wheel/browser |

## Actual remote CI result

[Run 46111638625](https://github.com/ashwathram-prathap/faultline/actions/runs/46111638625)
completed **successfully** for source commit
`df6d1b991770aa9069f5c6d889b7af66b6c06cad`.

- Linux / Python 3.11: passed.
- Linux / Python 3.14: passed.
- macOS / Python 3.11: passed.
- macOS / Python 3.14: passed.
- Real Chrome workflow: passed; screenshots retained as a CI artifact.

Each platform job ran lint, formatting, strict types, 32 behavioral tests, full
demo, wheel build and fresh external wheel installation with HTTP verification.
The first CI attempt's macOS startup failure is retained in GitHub history and
explained in [VERIFICATION.md](VERIFICATION.md); it was fixed, not waived.
This release-record commit changes documentation only. The exact final-HEAD run
is available in the [CI history](https://github.com/ashwathram-prathap/faultline/actions/workflows/ci.yml)
and is checked again before delivery.

## Installed product and measurements

[Clean install evidence](clean-install.json) records the exact locally installed
wheel hash, no-index/no-deps installation, external temporary venv/cwd, actual
HTTP comparison and full browser workflow. The clean demo took 0.98 seconds.

[Held-out measurements](../BENCHMARKS.md) retain their earlier frozen source
commit `8c865d3`; the later service-startup fix changes no simulation or control
behavior. Raw results include 240/240 replay agreement and all failures. Fresh
range bias defeats both controllers in 16/20 cases. No claim extends to hardware.

Known limitations remain explicit: sparse scans, simple local planning and planar
kinematics, conservative collision geometry, no general bias detector, and greedy
bounded reduction that preserves category rather than globally minimizing faults.
There are no incomplete product stubs or outstanding implementation milestones.
