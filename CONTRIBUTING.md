# Contributing

Faultline is a small local tool. Start with README and docs/ARCHITECTURE.md.
Python 3.11+ is required. Use a repository-local virtual environment:

```sh
python3 -m venv work/dev
work/dev/bin/python -m pip install -r requirements-dev.txt
work/dev/bin/python -m pip install --no-build-isolation -e .
work/dev/bin/ruff check src tests examples demo scripts bench
work/dev/bin/ruff format --check src tests examples demo scripts bench
work/dev/bin/mypy src/faultline
work/dev/bin/python -m pytest -q
work/dev/bin/faultline demo --out work/demo
```

The development requirements pin direct and transitive tools. There are no runtime
dependencies. The optional browser requirements are separately pinned; Chrome is
an external test prerequisite, not an application dependency. For browser work:

```sh
work/dev/bin/python -m pip install -r requirements-browser.txt
work/dev/bin/faultline serve
# In another terminal:
work/dev/bin/python scripts/browser_check.py --screenshot work/browser.png
```

For release/package changes run `python -m build --wheel --no-isolation` and
`python scripts/verify_wheel.py dist/faultline_rover-0.1.0-py3-none-any.whl` in the
active dev environment. The verifier installs that exact wheel into a fresh
external temporary venv, without index access or dependencies, and runs the CLI,
demo and HTTP assets/API from outside this repository. Do not substitute an
editable install for this gate.

A good change describes the triggering case, behavior before/after, and relevant
validation. Add behavioral tests for new timing/control/schema semantics. Keep
custom controllers observation-only. A proposed controller improvement should
use a new development seed subset; never tune on published held-out seeds.
Benchmark changes should publish failures as well as successes. Follow
bench/PROTOCOL.md and record a clean source commit before measurements.

Evan owns simulation/sensing/controller/assertion modules; Ashwathram owns
execution/reduction/product/benchmark modules. This is a maintenance map and does
not imply separate historical human commits. Contributions are under MIT.
