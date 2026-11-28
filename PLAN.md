# Faultline implementation plan

Status: milestones 1–5 passed; published publicly; all five source CI jobs passed. See docs/RELEASE.md. The initial plan was written before code.

Faultline is a fully local regression laboratory for a simplified warehouse rover.
The deliverable is a working Python package, offline UI, repeatable demo, measured
benchmarks and a reviewed commit history. The user subsequently authorized this agent to publish and verify GitHub CI.

## Milestones and validation gates

1. **Simulation and contracts** — immutable validated configurations, geometry,
   differential drive, timestamped sensors/faults, baseline and freshness-aware
   controllers, deterministic runner. Gate: kinematics, collision, sensors,
   validation, isolation and nominal behavior tests; lint and types.
2. **Reproduce and simplify** — versioned cases, campaigns, bounded reducer,
   command line, registered controller example and full demo. Gate: deterministic
   replay, category preservation, budgets, CLI exits and end-to-end demo.
3. **Local application** — bounded asynchronous HTTP jobs, cancellation,
   packaged offline canvas UI, playback, campaign, reduction, comparison and
   export/import. Gate: API validation, busy/cancel, assets, browser flow.
4. **Verification and documentation** — CI, package build, wheel install in a
   fresh ignored venv from outside the checkout, browser/mobile/error checks,
   screenshot, contributor documentation. Gate: all checks and clean demo/API.
5. **Measured release** — frozen held-out seeds, actual benchmark JSON/CSV,
   hardware/version provenance and honest results. Gate: deterministic replay,
   per-fault outcomes and completion, real reduction counts; commit artifacts
   after the source commit they measured; clean final working tree.

Each milestone ends with a passing commit and a PROGRESS.md entry stating what
works, remaining work, issues and exact commands. Status changes only after gates.

## Data models

- Frozen `World`, `RobotConfig`, `ControllerConfig`, `Fault`, `Scenario`: SI units,
  finite bounded values, explicit seed, fixed timestep and simulator version.
- `Observation`: measurement and delivery times plus scan/odometry payload.
  Controller input has only observations, public goal and robot limits; no world
  object, fault schedule, hidden true pose or future state.
- `RunResult`: outcome (completed/collision/timeout), metrics, per-step trace,
  observation freshness and applied-event indicators for analysis only.
- `Case`: schema/simulator versions and complete scenario + fixed controller.
- `Reduction`: original category, no-fault reference, verified best case, event
  and duration changes, evaluation count, elapsed time, budget/cancel status.
- `Job`: pending/running/done/error/cancelled with progress and bounded result.

## Architecture

```mermaid
flowchart LR
    CLI[CLI / demo / benchmarks] --> Runner
    UI[Bundled offline UI] --> HTTP[Loopback HTTP + bounded jobs]
    HTTP --> Runner[Scenario runner]
    Runner --> Sim[Geometry + differential drive]
    Sim --> Sensors[Timestamped scans + odometry]
    Sensors --> Faults[Delay / dropout / bias]
    Faults --> Controller[Observation-only controller]
    Controller --> Sim
    Runner --> Assertions[True-state collision / goal / timeout]
    Runner --> Trace[Trace + metrics + versioned case]
    Reducer[Bounded reducer] --> Runner
    HTTP --> Reducer
    CLI --> Reducer
```

## Ownership and extension map

**Evan Chiu:** `geometry.py`, `simulation.py`, `sensors.py`, `controllers.py`,
`assertions.py` and their behavior tests: kinematics, sensors, fault application,
control decisions and ground-truth failure assertions.

**Ashwathram Prathap:** `models.py`, `runner.py`, `cases.py`, `reducer.py`,
`campaign.py`, `cli.py`, `server.py`, frontend, demo and benchmark infrastructure:
execution, reproducibility, serialization, product interaction and validation.

These are intended maintenance responsibilities, not claims about individual
human authorship or commits. Git uses the already configured author.

## Guardrails

Runtime uses Python 3.11+ standard library only. No cloud, ROS, hardware, training,
Node build or network assets. Known demonstration seeds and development tests
remain separate from held-out benchmark seeds. Benchmarks are run only after
controller behavior is frozen. Improvement is measured in this model only;
there is no claim of hardware fidelity or safety certification. The resumed terminal uses launcher-configured permissions; no global settings changes.
No agent delegation. Publish only the authorized Faultline repository.
