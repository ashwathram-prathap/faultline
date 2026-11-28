"""Ground-truth assertions, isolated from controller observations. Evan."""

import math

from faultline.geometry import swept_collision
from faultline.models import Scenario
from faultline.simulation import State


def outcome(previous: State, current: State, time: float, scenario: Scenario) -> str | None:
    # Arc/chord deviation is bounded by |v*w|*dt^2/8; expand sweep to cover it.
    arc_margin = scenario.robot.max_speed * scenario.robot.max_turn_rate * scenario.robot.dt**2 / 8
    if swept_collision(
        (previous.x, previous.y),
        (current.x, current.y),
        scenario.robot.radius + arc_margin,
        scenario.world,
    ):
        return "collision"
    if math.hypot(current.x - scenario.world.goal[0], current.y - scenario.world.goal[1]) <= 0.25:
        return "completed"
    if time >= scenario.max_time - 1e-9:
        return "timeout"
    return None
