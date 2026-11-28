"""Seeded development campaigns and fair controller comparison. Ashwathram."""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import replace
from typing import Any

from faultline.cases import Case
from faultline.models import Fault, Obstacle, Scenario, ValidationError, World
from faultline.runner import run

Progress = Callable[[dict[str, Any]], None]


def variant(seed: int, kind: str = "delay", target: str = "range") -> Scenario:
    rng = random.Random(seed)
    world = World(
        obstacles=(
            Obstacle(rng.uniform(4.3, 5.3), rng.uniform(3.1, 3.5), 1.0, rng.uniform(1.2, 1.7)),
            Obstacle(2.0, 0.8, 3.0, 1.0),
            Obstacle(7.0, 6.1, 3.0, 1.0),
        )
    )
    onset, duration = rng.uniform(0.8, 3.8), rng.uniform(1.0, 5.0)
    magnitude = {"delay": rng.uniform(0.4, 2.0), "dropout": 0.0, "bias": rng.uniform(0.4, 2.0)}.get(
        kind
    )
    if magnitude is None:
        raise ValidationError("unknown campaign fault kind")
    return Scenario(
        seed=seed, world=world, faults=(Fault(kind, target, onset, duration, magnitude),)
    )


def compare(scenario: Scenario, cancel: Callable[[], bool] | None = None) -> dict[str, Any]:
    results = {}
    for name in ("baseline", "robust"):
        selected = replace(scenario, controller=replace(scenario.controller, name=name))
        results[name] = run(selected, cancel).to_dict()
    return {"scenario": scenario.to_dict(), "results": results}


def campaign(
    seed: int,
    count: int = 8,
    kind: str = "delay",
    target: str = "range",
    cancel: Callable[[], bool] | None = None,
    progress: Progress | None = None,
) -> dict[str, Any]:
    if type(count) is not int or not 1 <= count <= 64:
        raise ValidationError("campaign count must be an integer from 1 to 64")
    if type(seed) is not int or not 0 <= seed <= 2**32 - count:
        raise ValidationError("campaign seed outside supported range")
    rows, cases = [], []
    for index in range(count):
        scenario = variant(seed + index, kind, target)
        nominal = run(replace(scenario, faults=()), cancel)
        faulty = run(scenario, cancel)
        row = {
            "seed": scenario.seed,
            "kind": kind,
            "target": target,
            "nominal": nominal.outcome,
            "outcome": faulty.outcome,
            "metrics": faulty.metrics,
            "digest": faulty.digest,
            "attributable": nominal.outcome == "completed" and faulty.outcome != "completed",
        }
        rows.append(row)
        cases.append(Case.recorded(scenario, faulty).to_dict())
        if progress:
            progress({"completed": index + 1, "total": count, "last": row})
    return {"rows": rows, "cases": cases, "failures": sum(row["attributable"] for row in rows)}
