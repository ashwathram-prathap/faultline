"""Deterministic fixed-step scenario execution. Ownership: Ashwathram."""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Callable
from dataclasses import asdict, dataclass
from typing import Any

from faultline.assertions import outcome
from faultline.controllers import create
from faultline.models import Scenario
from faultline.sensors import Sensors
from faultline.simulation import State, advance


class CancelledError(Exception):
    """A bounded job was cancelled by its caller."""


@dataclass(frozen=True)
class RunResult:
    outcome: str
    metrics: dict[str, float]
    trace: tuple[dict[str, Any], ...]
    digest: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def run(scenario: Scenario, cancel: Callable[[], bool] | None = None) -> RunResult:
    controller = create(scenario.controller, scenario.robot, scenario.world.goal)
    sensors = Sensors(scenario)
    state = State(*scenario.world.start)
    trace: list[dict[str, Any]] = []
    length, stopped = 0.0, 0.0
    period = round(scenario.robot.sensor_period / scenario.robot.dt)
    steps = math.ceil(scenario.max_time / scenario.robot.dt)
    result = "timeout"
    for step in range(steps + 1):
        if cancel and cancel():
            raise CancelledError("run cancelled")
        time = round(step * scenario.robot.dt, 10)
        if step % period == 0:
            sensors.sample(time, state)
        perception = sensors.deliver(time)
        command = controller.step(perception)
        trace.append(
            {
                "t": time,
                "x": state.x,
                "y": state.y,
                "heading": state.heading,
                "speed": state.speed,
                "command": asdict(command),
                "scan": asdict(perception.scan) if perception.scan else None,
                "odometry": asdict(perception.odometry) if perception.odometry else None,
                "active_faults": [i for i, f in enumerate(scenario.faults) if f.active(time)],
            }
        )
        if step == steps:
            break
        next_state = advance(state, command, scenario.robot)
        length += math.hypot(next_state.x - state.x, next_state.y - state.y)
        if abs(next_state.speed) < 0.02:
            stopped += scenario.robot.dt
        result_or_none = outcome(state, next_state, time + scenario.robot.dt, scenario)
        state = next_state
        if result_or_none:
            result = result_or_none
            trace.append(
                {
                    **trace[-1],
                    "t": round(time + scenario.robot.dt, 10),
                    "x": state.x,
                    "y": state.y,
                    "heading": state.heading,
                    "speed": state.speed,
                }
            )
            break
    duration = float(trace[-1]["t"])
    metrics = {
        "duration_s": duration,
        "distance_m": length,
        "stopped_s": stopped,
        "goal_distance_m": math.hypot(
            state.x - scenario.world.goal[0], state.y - scenario.world.goal[1]
        ),
        "collision": float(result == "collision"),
        "completion": float(result == "completed"),
        "timeout": float(result == "timeout"),
    }
    # Canonical decimal precision absorbs sub-nanometre platform libm differences.
    canonical = [
        [round(float(row[k]), 8) for k in ("t", "x", "y", "heading", "speed")] for row in trace
    ]
    digest = hashlib.sha256(
        json.dumps([result, canonical], separators=(",", ":")).encode()
    ).hexdigest()
    return RunResult(result, metrics, tuple(trace), digest)
