# Faultline

**Find, reproduce and simplify sensor failures in a simulated warehouse rover.**
Save the smallest case found within a budget, then replay the same case against
two controllers. Everything runs locally on a CPU: Python, a browser and no runtime
dependencies. No cloud APIs, ROS, robot hardware, training or frontend build.

Built for Ashwathram Prathap and Evan Chiu, first-year students in Ontario.
This is a simplified regression-testing simulator, **not hardware validation or
safety certification**.

## See it work

![Executed Faultline comparison and campaign](docs/screenshot.png)

The screenshot shows actual executed results. The bundled **known demonstration**
(seed 7) completes without faults; delayed range observations cause a baseline
collision. The reducer removes two irrelevant events and shortens the remaining
window. The saved case reproduces the collision; the freshness-aware controller
brakes, resumes and completes. This deliberately selected demo is separate from
the held-out benchmark. [Mobile screenshot](docs/screenshot-mobile.png).

## Quickstart

Prerequisites: Python **3.11+** with `venv` and pip, and a modern browser. From the
cloned repository, these two shell commands create an isolated install and run it
(macOS/Linux; on Windows use `.venv\Scripts\python`):

```sh
python3 -m venv .venv && .venv/bin/python -m pip install .
.venv/bin/faultline serve
```

Open **http://127.0.0.1:8741**. Choose **Run nominal route → Run fault case →
Simplify failure → Compare controllers**. Scrub the timeline, search nearby worlds,
or save/import a case. The scenario editor accepts validated JSON for world,
robot, controller and fault parameters. Only the two built-in controllers are
available through HTTP. The server binds only to loopback.

Installation may download the exact build tools in `pyproject.toml`; runtime has
**zero third-party dependencies**. A prebuilt wheel installs with
`python -m pip install --no-index --no-deps path/to/faultline_rover-0.1.0-py3-none-any.whl`.
After installation, the application, assets and demo work offline.

## Command-line workflow

```sh
.venv/bin/faultline demo --out work/demo
.venv/bin/faultline replay work/demo/regression.case.json --out work/replay.json
.venv/bin/faultline compare work/demo/regression.case.json --out work/compare.json
.venv/bin/faultline campaign --seed 21 --count 8 --kind dropout --target range --out work/campaign.json
.venv/bin/faultline reduce --evaluations 60 --seconds 15 --save-case work/reduced.case.json --out work/reduction.json
```

The demo executes nominal → campaign → known fault → reduction → save → replay →
comparison and asserts the outcomes, writing JSON and a readable report. It must
finish within two minutes. `python demo/run.py` is an equivalent repository entry
point. `run`, `replay`, `compare` and `reduce` default to the known demo when no
case path is supplied. `run --nominal` clears faults for the reference.

Exit codes: `run` returns 0 for completion and 1 for collision/timeout. `replay`
returns 0 for a matching saved expectation (including an expected collision),
1 for mismatch. Invalid inputs return 2; Ctrl-C returns 130. Comparison and campaign
report outcomes in JSON and return 0 when their execution succeeds.

## Architecture and ownership

```mermaid
flowchart LR
    UI[Offline canvas UI] --> API[Loopback API / one bounded job]
    CLI[CLI / demo / benchmarks] --> Runner[Scenario runner]
    API --> Runner
    API --> Reduce[Bounded reducer]
    Reduce --> Runner
    Runner --> Plant[Differential-drive plant]
    Plant --> Sensors[Sample / fault / deliver]
    Sensors --> Control[Observation-only controller]
    Control --> Plant
    Runner --> Truth[True-state assertions]
    Runner --> Case[Versioned case + trace + metrics]
```

| Owner | Substantive modules | Responsibility |
|---|---|---|
| Evan Chiu | `simulation`, `geometry`, `sensors`, `controllers`, `assertions` | Wheel kinematics, range/odometry, fault application, steering/braking, collision/goal/timeout |
| Ashwathram Prathap | `models`, `runner`, `cases`, `campaign`, `reducer`, `cli`, `server`, assets, demo/bench/scripts | Immutable configurations, deterministic execution, bounded search, schemas, UI/API, measurement and packaging |

Ownership identifies intended maintenance and learning responsibilities, not
individual human commits. The repository uses the configured Git author.

The controller contract receives only frozen observations, public goal and robot
limits: **no map, true pose, obstacle list, fault labels or future state**. Both
controllers choose a local heading from a 360° range scan. The baseline assumes
its latest readings describe the present. The robust variant rejects either
stream when its measurement age exceeds 0.25 s, commands braking, and resumes
when both recover. Fresh biased readings are not detected by this strategy.
See [the model and API specification](docs/ARCHITECTURE.md) for timing, bounds,
collision geometry and reproducibility details.

To extend locally, implement `step(Perception) -> Command` and register a factory.
A working slower freshness-aware example is included:

```sh
.venv/bin/faultline --controller-file examples/cautious_controller.py run --nominal --controller cautious --out work/custom.json
```

`--controller-file` executes **trusted Python code**, just like running that file
with Python. It is an explicit CLI feature; HTTP cannot import code.

## Validation and benchmarks

[Verification record](docs/VERIFICATION.md) covers unit/integration/browser checks
and a fresh non-editable wheel install outside the checkout. CI runs Ruff, strict
mypy, tests, demo and wheel verification on Linux/macOS with Python 3.11/3.14,
plus a real Chrome workflow. [Contributing](CONTRIBUTING.md) has exact commands.

[Benchmark protocol](bench/PROTOCOL.md) freezes separate held-out seeds and records
both completion and collision/timeout rates. [BENCHMARKS.md](BENCHMARKS.md) records
actual results and provenance; unexecuted measurements are explicitly labeled.
No performance claim is extrapolated to real robots.

## Limits and next steps

- Fixed-step planar kinematics with acceleration/braking limits; no friction,
  slip, actuator faults, dynamics, moving obstacles or realistic sensor noise.
- Conservative square-expanded rectangle sweeps can report corner contact early.
  A sparse scan and local heading planner can miss geometry or become trapped;
  arbitrary user worlds are not guaranteed to complete.
- Fresh range bias can defeat both controllers. Freshness gating is not a general
  fault detector. Long outages may time out; stopping late may still collide.
- Reduction preserves the **outcome category**, not the collision location, and
  returns a verified greedy simplification, not a global minimum.
- Same simulator version/configuration is required for reproduction; see the
  documented floating-point comparison tolerance. Cases are not a portable
  hardware specification.
- Single-user loopback tool: one running job, bounded history, no authentication
  or persistent server database. Save cases in the browser or CLI to retain them.

Roadmap: richer parameterized maps, separate stalled-progress assertions,
combined-fault benchmark distributions, uncertainty-aware control, and adapters
for externally recorded traces. These are future work, not implemented features.

[MIT license](LICENSE), copyright 2026 Ashwathram Prathap and Evan Chiu.
