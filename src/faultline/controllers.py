"""Scan-based local navigation. Controllers never receive World or Scenario. Evan."""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Protocol

from faultline.geometry import wrap
from faultline.models import ControllerConfig, RobotConfig, ValidationError
from faultline.sensors import ANGLES, Perception
from faultline.simulation import Command


class Controller(Protocol):
    def step(self, observation: Perception) -> Command: ...


Factory = Callable[[ControllerConfig, RobotConfig, tuple[float, float]], Controller]


class Navigator:
    """Choose a short free heading from the scan, then steer toward it.

    A latched bypass side prevents alternating at symmetric obstacles. No map is
    available. Range endpoints are interpreted in the current odometry frame,
    a common naive assumption under delayed sensing. The robust variant checks
    freshness before using either stream and brakes until both recover.
    """

    def __init__(self, config: ControllerConfig, robot: RobotConfig, goal: tuple[float, float]):
        self.config, self.robot, self.goal = config, robot, goal
        self.side = 1.0
        self.bypassing = False

    def step(self, observation: Perception) -> Command:
        scan, odom = observation.scan, observation.odometry
        if scan is None or odom is None:
            return Command()
        if (
            self.config.name == "robust"
            and max(
                observation.time - scan.measured_at,
                observation.time - odom.measured_at,
            )
            > self.config.freshness_limit + 1e-9
        ):
            return Command()
        x, y, heading, speed = odom.values
        distance = math.hypot(self.goal[0] - x, self.goal[1] - y)
        if distance < 0.18:
            return Command()
        desired = wrap(math.atan2(self.goal[1] - y, self.goal[0] - x) - heading)
        clearance = self.robot.radius + self.config.clearance
        points = [
            (r * math.cos(a), r * math.sin(a))
            for a, r in zip(ANGLES, scan.values, strict=True)
            if r < self.robot.range_max - 0.01
        ]

        def free_path(angle: float) -> float:
            c, s = math.cos(angle), math.sin(angle)
            free = self.robot.range_max
            for px, py in points:
                along, cross = px * c + py * s, -px * s + py * c
                if along > 0 and abs(cross) < clearance:
                    free = min(free, max(0, along - math.sqrt(clearance**2 - cross**2)))
            return free

        goal_free = free_path(desired)
        lookahead = min(1.6, distance)
        if goal_free < lookahead:
            if not self.bypassing:
                self.side = 1.0 if free_path(desired + 0.7) >= free_path(desired - 0.7) else -1.0
            self.bypassing = True
        elif goal_free > lookahead + 0.25 or distance < 1.0:
            self.bypassing = False
        candidates = [desired] + [i * math.pi / 36 for i in range(-36, 37)]
        scored: list[tuple[float, float, float]] = []
        for angle in candidates:
            free = free_path(angle)
            progress = min(free, lookahead)
            score = progress - 0.55 * abs(wrap(angle - desired)) - 0.12 * abs(angle)
            if self.bypassing and wrap(angle - desired) * self.side < -0.05:
                score -= 0.55
            scored.append((score, angle, free))
        _, angle, _ = max(scored, key=lambda v: v[0])
        turn = max(-self.robot.max_turn_rate, min(self.robot.max_turn_rate, 2.8 * angle))
        front_free = free_path(0.0)
        # Speed bound includes discrete sensor interval and physical braking distance.
        reaction = self.robot.sensor_period + self.robot.dt
        a = self.robot.deceleration
        safe_speed = max(
            0.0,
            -a * reaction + math.sqrt((a * reaction) ** 2 + 2 * a * max(0.0, front_free - 0.08)),
        )
        speed = min(self.config.cruise_speed, safe_speed, distance * 1.5)
        speed *= max(0.0, math.cos(angle)) ** 3
        return Command(speed, turn)


_REGISTRY: dict[str, Factory] = {"baseline": Navigator, "robust": Navigator}


def register(name: str, factory: Factory) -> None:
    """Explicit local Python extension. HTTP exposes built-ins only."""
    ControllerConfig(name=name)
    if name in _REGISTRY:
        raise ValidationError(f"controller already registered: {name}")
    _REGISTRY[name] = factory


def create(config: ControllerConfig, robot: RobotConfig, goal: tuple[float, float]) -> Controller:
    try:
        return _REGISTRY[config.name](config, robot, goal)
    except KeyError as exc:
        raise ValidationError(f"unknown controller: {config.name}") from exc
