# Executed verification

Local verification date: **2026-11-28**. Python 3.14.6 on macOS/Apple Silicon.
This record distinguishes local checks from GitHub CI, which is verified after
publication. The initial release gates passed locally before any public push.

## Behavior and source checks

32 tests pass, including kinematics, wheel acceleration/braking, continuous
collision sweep, sensor measurement/delivery timing, dropout/bias, late-packet
ordering, observation-only controller boundaries, nominal completion, seeded
replay, full case serialization, fixed-controller reduction, outcome-category
preservation, evaluation/wall budgets, cancellation, environment references,
custom controller contract, CLI exit codes, packaged resources, API validation,
origin/path restrictions, DNS-independent loopback startup and actual HTTP comparisons.

```sh
work/dev/bin/ruff check src tests examples demo scripts bench
work/dev/bin/ruff format --check src tests examples demo scripts bench
work/dev/bin/mypy src/faultline
work/dev/bin/python -m pytest -q
node --check src/faultline/assets/app.js
```

Ruff passed; strict mypy passed for all 15 runtime modules. Node was used only
for an optional JavaScript syntax check; it is not required to install/run/build.
At milestone 4, the then-current 31-test suite also passed from the parent directory:

```sh
faultline/work/dev/bin/python -m pytest faultline/tests -q
```

The custom-controller test resolves its example relative to the test file rather
than the caller's cwd. All temporary outputs are in ignored work/ or temp dirs.

## Browser

Executed with Playwright 1.56.0 using installed Google Chrome, headless. Real UI
interaction checks passed nominal completion, selected-case collision, timeline
playback/scrubbing, 3→1 event reduction with 11 evaluations, paired comparison,
eight-world campaign, export/import, invalid JSON feedback and job cancellation.
Desktop (1440 px) and mobile (390 px) screenshots were saved and visually reviewed.
No horizontal mobile overflow, browser console errors or external asset requests.

```sh
work/dev/bin/faultline serve
# Second terminal:
work/dev/bin/python scripts/browser_check.py
```

Retained evidence: [desktop](screenshot.png), [mobile](screenshot-mobile.png).
The browser workflow also passed against the **installed wheel's server** with
both the verifier and browser script running outside the source checkout.

## Clean wheel install, without index access

Exact executed commands:

```sh
work/dev/bin/python -m build --wheel --no-isolation > work/build.log
work/dev/bin/python scripts/verify_wheel.py dist/faultline_rover-0.1.0-py3-none-any.whl --report docs/clean-install.json --browser
```

The verifier creates a **new external temporary venv**, installs the exact wheel
using `--no-index --no-deps`, removes PYTHONPATH, disables user site packages, and
runs all checks with cwd outside the checkout. It verifies that `faultline.__file__`
is in that venv's site-packages. It does not reuse the editable development install.
The temporary environment is removed after the check.

Passed: installed CLI version, nominal run, expected-collision replay, full demo
and report assertions, bundled HTML/JS/CSS/favicon/demo case, HTTP health and
actual baseline/robust comparison, followed by the full real-Chrome workflow.
The clean demo took approximately one second, well under the two-minute limit.
[Machine-readable install evidence and exact wheel SHA256](clean-install.json).

Runtime has no external dependencies or network assets. Wheel installation and
all these runtime checks used no package index. Building from source initially
requires setuptools 80.9.0 and wheel 0.45.1; the dev requirements additionally
provide build 1.3.0 and the pinned validation tools. This check disables package
index access and observes browser network requests; it does not disable the OS
network interface (loopback remains necessary for HTTP/browser testing).

## Review findings fixed before measurement

- The example contract test previously depended on cwd; it now uses its own path.
- Portable cases now require every configuration field, rejecting missing defaults.
- The clean-install verifier resolves macOS temp-directory symlinks correctly.
- Added a packaged favicon and clarified replay readouts for a finished controller.
- Added an explicit wall-budget interruption test; incomplete initial verification
  returns an error instead of claiming a verified reduction.

CI repeats the relevant source/wheel gates on Linux/macOS with Python 3.11/3.14
and the Chrome workflow on Linux. See the final publication record for the actual
GitHub run and exact commit; workflow configuration alone is not proof it passed.

## CI-discovered startup fix

The first public CI run passed all source tests and demos on Linux/macOS and
passed Chrome, but the macOS wheel verifier timed out awaiting server startup.
The stdlib HTTPServer performs a reverse-DNS lookup in server_bind; loopback
startup now uses the numeric address directly. A regression test makes any call
to getfqdn fail, proving the service no longer depends on that lookup. The local
32-test suite, rebuilt wheel, clean demo (0.98 s), HTTP comparison and real browser
workflow all passed again. The IPv6 startup URL was also corrected and its actual
health endpoint checked. These changes do not affect controllers or the measured
simulation; benchmark provenance remains the original frozen source commit.

First run (including the visible failure):
https://github.com/ashwathram-prathap/faultline/actions/runs/46111373313
Follow-up run [46111638625](https://github.com/ashwathram-prathap/faultline/actions/runs/46111638625)
passed all five jobs on df6d1b9. See [RELEASE.md](RELEASE.md) for the release record.
