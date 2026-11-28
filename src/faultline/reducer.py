"""Greedy, bounded, category-preserving resimulation. Ownership: Ashwathram."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import replace
from typing import Any

from faultline.campaign import Progress
from faultline.cases import Case
from faultline.models import Scenario, ValidationError, number
from faultline.runner import CancelledError, RunResult, run


class BudgetReached(Exception):
    pass


def reduce(
    scenario: Scenario,
    max_evaluations: int = 60,
    max_seconds: float = 15.0,
    cancel: Callable[[], bool] | None = None,
    progress: Progress | None = None,
) -> dict[str, Any]:
    if type(max_evaluations) is not int or not 2 <= max_evaluations <= 300:
        raise ValidationError("max_evaluations must be an integer from 2 to 300")
    number("max_seconds", max_seconds, 0.05, 60)
    started = time.monotonic()
    attempts = 0
    history: list[dict[str, Any]] = []

    def interrupted() -> bool:
        return bool(cancel and cancel()) or time.monotonic() - started >= max_seconds

    def evaluate(candidate: Scenario) -> RunResult:
        nonlocal attempts
        if cancel and cancel():
            raise CancelledError("reduction cancelled")
        if attempts >= max_evaluations or time.monotonic() - started >= max_seconds:
            raise BudgetReached
        attempts += 1
        try:
            return run(candidate, interrupted)
        except CancelledError:
            if cancel and cancel():
                raise
            raise BudgetReached from None

    try:
        original = evaluate(scenario)
        nominal = evaluate(replace(scenario, faults=()))
    except BudgetReached as exc:
        raise ValidationError("budget too small to verify original and no-fault reference") from exc
    if original.outcome not in ("collision", "timeout"):
        raise ValidationError("reduction requires a collision or timeout")
    if nominal.outcome != "completed":
        raise ValidationError(f"no-fault reference is {nominal.outcome}; environment already fails")
    best, best_result = scenario, original
    exhausted = False

    def attempt(candidate: Scenario, action: str) -> bool:
        nonlocal best, best_result
        result = evaluate(candidate)
        accepted = result.outcome == original.outcome
        item = {
            "evaluation": attempts,
            "action": action,
            "outcome": result.outcome,
            "accepted": accepted,
            "events": len(candidate.faults),
            "duration_s": sum(f.duration for f in candidate.faults),
        }
        history.append(item)
        if accepted:
            best, best_result = candidate, result
        if progress:
            progress(
                {
                    "attempts": attempts,
                    "budget": max_evaluations,
                    "events": len(best.faults),
                    "last": item,
                }
            )
        return accepted

    try:
        # Revisit removal after shortening: event interactions can be non-monotonic.
        changed = True
        while changed:
            changed = False
            index = 0
            while index < len(best.faults):
                candidate = replace(best, faults=best.faults[:index] + best.faults[index + 1 :])
                if attempt(candidate, "remove event"):
                    changed = True
                else:
                    index += 1
            for index in range(len(best.faults)):
                for edge in ("end", "start"):
                    while best.faults[index].duration >= 0.2 - 1e-9:
                        fault = best.faults[index]
                        duration = round(fault.duration / 2, 6)
                        onset = fault.onset + (fault.duration - duration if edge == "start" else 0)
                        smaller = replace(fault, onset=round(onset, 6), duration=duration)
                        candidate = replace(
                            best, faults=best.faults[:index] + (smaller,) + best.faults[index + 1 :]
                        )
                        if attempt(candidate, f"shorten {edge}"):
                            changed = True
                        else:
                            break
    except BudgetReached:
        exhausted = True
    return {
        "case": Case.recorded(best, best_result).to_dict(),
        "outcome": original.outcome,
        "nominal_outcome": nominal.outcome,
        "original_events": len(scenario.faults),
        "reduced_events": len(best.faults),
        "original_duration_s": sum(f.duration for f in scenario.faults),
        "reduced_duration_s": sum(f.duration for f in best.faults),
        "evaluations": attempts,
        "elapsed_s": time.monotonic() - started,
        "budget_exhausted": exhausted,
        "history": history,
        "claim": "Best verified greedy simplification within budget; not globally minimal.",
    }
