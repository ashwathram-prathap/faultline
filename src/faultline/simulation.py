"""Fixed-step differential-drive integration, not a rigid-body engine. Evan."""

import math
from dataclasses import dataclass

from faultline.geometry import wrap
from faultline.models import RobotConfig


@dataclass(frozen=True)
class State:
    x: float
    y: float
    heading: float
    left: float = 0.0
    right: float = 0.0

    @property
    def speed(self) -> float:
        return (self.left + self.right) / 2


@dataclass(frozen=True)
class Command:
    speed: float = 0.0  # m/s, forward only
    turn: float = 0.0  # rad/s, positive counterclockwise


def approach(current: float, target: float, config: RobotConfig) -> float:
    # Brake to zero before accelerating in the opposite direction.
    if current * target < 0:
        target = 0.0
    rate = config.acceleration if abs(target) > abs(current) else config.deceleration
    step = rate * config.dt
    return current + max(-step, min(step, target - current))


def advance(state: State, command: Command, config: RobotConfig) -> State:
    if not math.isfinite(command.speed) or not math.isfinite(command.turn):
        raise ValueError("controller returned a nonfinite command")
    v = max(0.0, min(config.max_speed, command.speed))
    w = max(-config.max_turn_rate, min(config.max_turn_rate, command.turn))
    left, right = v - w * config.wheelbase / 2, v + w * config.wheelbase / 2
    scale = max(1.0, abs(left) / config.max_speed, abs(right) / config.max_speed)
    left = approach(state.left, left / scale, config)
    right = approach(state.right, right / scale, config)
    v, w = (left + right) / 2, (right - left) / config.wheelbase
    angle = w * config.dt
    if abs(w) < 1e-10:
        dx, dy = v * config.dt * math.cos(state.heading), v * config.dt * math.sin(state.heading)
    else:
        dx = v / w * (math.sin(state.heading + angle) - math.sin(state.heading))
        dy = v / w * (math.cos(state.heading) - math.cos(state.heading + angle))
    return State(state.x + dx, state.y + dy, wrap(state.heading + angle), left, right)
