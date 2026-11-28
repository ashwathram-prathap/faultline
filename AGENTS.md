# Working on Faultline

Use this repository only; runtime is Python 3.11+ stdlib with bundled static assets.
Do not introduce a network requirement, Node build, ROS or heavyweight physics.
No agent delegation is required. Preserve the module ownership map in README.
Never fabricate measurements, attribution, commits or hardware safety claims.

## Commands

```sh
python3 -m venv work/dev
work/dev/bin/python -m pip install -r requirements-dev.txt
work/dev/bin/python -m pip install --no-build-isolation -e .
work/dev/bin/ruff check src tests examples demo scripts bench
work/dev/bin/ruff format --check src tests examples demo scripts bench
work/dev/bin/mypy src/faultline
work/dev/bin/python -m pytest -q
work/dev/bin/faultline demo --out work/demo
work/dev/bin/python -m build --wheel --no-isolation
work/dev/bin/python scripts/verify_wheel.py dist/faultline_rover-0.1.0-py3-none-any.whl
```

Browser: install `requirements-browser.txt` in the venv, run `faultline serve`,
then `python scripts/browser_check.py`; requires an installed Google Chrome.
Screenshots default to docs; use `--screenshot work/browser.png` for temporary runs.

## Invariants

- Controllers must never receive Scenario, World, fault labels, or true state.
- Measurement time differs from delivery time; late packets cannot replace newer
  samples. Dropout holds the last delivered observation without changing its age.
- New simulation semantics require an explicit simulator version decision and
  case migration/rejection, not silent rewrites of old expectations.
- Reducer candidates must execute with the original controller and preserve the
  original failure category. Keep nominal references, budgets and cancellations.
- HTTP may only expose registered built-ins, never imports, shell commands or
  caller-selected server paths. Maintain loopback and same-origin checks.
- Tests and benchmarks must include completion and timeout alongside collisions.
  Held-out seeds 10000–10019 must not be used for tuning. Commit source before
  measuring and commit artifacts separately; retain the measured source hash.
- Keep environments, temporary reports, personal absolute paths and credentials
  out of commits. Use ignored work/ or temporary directories for transient files.
- Update PROGRESS.md only after tests pass. Do not publish without authorization;
  the resumed build session explicitly authorized public Faultline publication.
