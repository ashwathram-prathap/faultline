# Model, timing and interfaces

## State and units

The default warehouse is 12 × 8 m. A circular rover (radius 0.24 m, wheelbase
0.36 m) starts at (1.2, 4.0, 0 rad) and aims for (10.7, 4.0). Coordinates are
Cartesian, heading is radians counterclockwise, velocities are m/s and rad/s.
Wheel targets are derived from forward/turn commands and scaled to a 1 m/s wheel
speed limit. Each wheel accelerates at 1.4 m/s² and brakes at 2.4 m/s², stopping
before reversing. Constant wheel speeds integrate an exact planar arc per 0.05 s
step; acceleration uses the updated wheel speed for that step (semi-implicit).
There is no rigid-body dynamics, traction, slip or wheel encoder drift model.

Goal completion means the **true** centre is within 0.25 m of goal. Collision is
checked before completion; a default run times out at 40 s. There is no separate
stall category: a stalled controller eventually times out. The collision sweep
expands axis-aligned rectangles by robot radius, using conservative square
corners. Relative to a circular Minkowski sum, a corner can report contact up to
(sqrt(2)−1) × radius early. An additional |v×ω| dt²/8 margin covers arc/chord sag.
The outer world boundary is also a collision surface. Controllers see none of
this ground-truth assertion state.

## Sensing and faults

Every 0.1 s, the simulator samples 36 radial range beams at 10° increments,
max range 6 m, from the true centre and heading. Odometry reports x, y, heading
and forward speed without noise except configured faults. Controllers have the
public goal and robot limits; they have no map or obstacle list. Initial odometry
therefore provides localization. The heading search uses observed range endpoints
and a latched bypass direction; this is a local planner without completeness
or narrow-obstacle detection guarantees.

Fault windows are half-open `[onset, onset + duration)` and apply at **measurement
creation**, not arrival. A sample records `measured_at` and `delivered_at` separately.
At each step: sample if due → deliver due packets → controller step → integrate
wheels → true-state assertions. Delivery happens at the first fixed tick at or
past the scheduled time. Older packets cannot overwrite newer delivered samples.

| Kind | Magnitude | Semantics |
|---|---|---|
| Delay | seconds, positive | Queues the real measured payload for later delivery. Pending pre-recovery packets remain queued. |
| Dropout | zero | Drops new samples. The last delivered observation is held with its original timestamps; before the first delivery it is missing. |
| Range bias | metres, signed | Adds the offset to every beam, clamped to [0, range_max]. |
| Odometry bias | metres, signed | Adds only to x-position; heading, y and speed are unchanged. |

Overlapping delays add, biases add, and dropout wins for that sample. A window
between sampling instants can have no effect. After a delay window ends, newly
sampled readings may overtake queued older packets. The robust controller brakes
when either stream is older than its freshness threshold and resumes with fresh
readings. Baseline and robust otherwise use the same steering and stopping-distance
logic. Neither is programmed to recognize the demo seed or fault labels.

## Configurations and reproduction

Frozen dataclasses validate finite numeric values, geometry clearance, bounded
world/obstacle/event counts, positive limits, and sensor_period as an integer
multiple of dt. Scenario time is at most 120 s; dt is 0.02–0.1 s; max 24 events,
32 rectangular obstacles. Case JSON is capped at 128 kB. Errors identify the field.
Full values and ranges are in `models.py`, not a second divergent schema file.

Case schema 1 includes the entire simulator 1.0 configuration, environment, seed,
controller parameters and fault list, plus optional recorded outcome/digest.
A case must include every config field; it cannot silently depend on server
defaults. Unknown schema or simulator versions are rejected. `variant(seed)`
uses a private seeded Python RNG for world/fault generation. Execution itself
has no stochastic calls or wall-clock-dependent decisions.

Replay promises the same behavior under the same simulator version and complete
configuration. On the same platform, repeated runs should be identical. Trace
signatures hash outcome and t/x/y/heading/speed rounded to 8 decimals, not wall
clock metrics. When comparing raw cross-platform floats, use absolute tolerance
1e-7 in SI units; hash mismatches are still reported rather than hidden. The
CLI replay command strictly compares the stored hash. This is not a guarantee
against all platform/libm differences or future Python changes.

## Reduction

Original and no-fault reference runs count against the evaluation budget. The
reference must complete and the original must collide or time out. Candidates
remove whole events, halve ends and move starts forward, down to approximately
0.1 s windows, revisiting deletion after shortening. Every candidate creates a
validated Scenario and runs the **unchanged original controller**. Only candidates
with the original outcome category are accepted. Collision location/time can
change. The reducer does not claim the same contact point or global minimality.

Wall deadlines are checked inside simulation steps and between candidates. An
incomplete candidate is never accepted. If even initial verification cannot
finish, the operation returns a clear error. Otherwise budget exhaustion returns
the best already-verified case. Explicit cancellation aborts the job. Reports
contain attempts (including the two references), history, sum of event durations,
wall time, budget status and recorded expectation. Overlap is double-counted
in event-duration totals; this is not elapsed outage union time.

## HTTP boundary

`faultline serve` defaults to 127.0.0.1:8741; only loopback host options are allowed.
No caller-selected filesystem paths, shells or imports exist. All assets come
from package resources on an explicit allowlist. Host and Origin checks reject
foreign browser origins and DNS-rebinding hosts. There is no CORS allowlist,
authentication, remote hosting support or persistent server storage.

| Method/path | Request/response |
|---|---|
| GET `/api/health` | Package version and status |
| GET `/api/demo` | Complete known case |
| POST `/api/jobs` | `{action, case?, params?}` → 202 `{id}` |
| GET `/api/jobs/{id}` | status, progress, result, error, elapsed time |
| POST `/api/jobs/{id}/cancel` | JSON `{}` → cancellation requested |

Actions: `run`, `nominal`, `compare`, `reduce`, `campaign`. Only `reduce` accepts
max_evaluations (2–300) and max_seconds (0.05–60). Campaign accepts seed, count
(1–64), kind, target. The HTTP controller allowlist is baseline/robust, even if
trusted CLI code has registered other factories in the process.

There is one expensive worker, a 409 busy response, at most 8 retained jobs,
30 s run/compare/campaign wall deadlines and a 65 s outer reduction deadline.
Input errors return 400, foreign origin 403, unknown/expired routes/jobs 404.
Jobs return done/error/cancelled and cannot silently become a successful case.
Request bodies are capped and socket reads time out. The UI disables conflicting
controls during jobs and checks request generation before applying results.

This is a single-user local service, not a hardened multi-tenant web server.
Trusted CLI extensions execute arbitrary Python by design and can ignore budgets;
HTTP never loads them. Saved custom-controller cases also require the exact trusted
factory implementation to be explicitly registered locally; the JSON records its
identity/configuration, not its Python source. Built-in cases need only the matching
Faultline package. The CLI provides no sandbox for custom Python code.
