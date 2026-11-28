"""Immutable SI-unit configuration. Ownership: Ashwathram."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, fields
from typing import Any

from faultline import SIMULATOR_VERSION


class ValidationError(ValueError):
    """An invalid user-supplied configuration."""


def number(name: str, value: float, low: float, high: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{name} must be a number")
    if not math.isfinite(value) or not low <= value <= high:
        raise ValidationError(f"{name} must be finite and between {low} and {high}")


def point(name: str, value: tuple[float, ...], length: int) -> None:
    if not isinstance(value, tuple) or len(value) != length:
        raise ValidationError(f"{name} must contain {length} numbers")
    for v in value:
        number(name, v, -100, 100)


@dataclass(frozen=True)
class Obstacle:
    x: float
    y: float
    width: float
    height: float

    def __post_init__(self) -> None:
        number("obstacle.x", self.x, 0, 30)
        number("obstacle.y", self.y, 0, 30)
        number("obstacle.width", self.width, 0.05, 20)
        number("obstacle.height", self.height, 0.05, 20)


@dataclass(frozen=True)
class World:
    width: float = 12.0
    height: float = 8.0
    start: tuple[float, float, float] = (1.2, 4.0, 0.0)
    goal: tuple[float, float] = (10.7, 4.0)
    obstacles: tuple[Obstacle, ...] = (
        Obstacle(4.8, 3.25, 1.0, 1.5),
        Obstacle(2.0, 0.8, 3.0, 1.0),
        Obstacle(7.0, 6.1, 3.0, 1.0),
    )

    def __post_init__(self) -> None:
        number("world.width", self.width, 4, 30)
        number("world.height", self.height, 4, 30)
        point("start", self.start, 3)
        point("goal", self.goal, 2)
        if not isinstance(self.obstacles, tuple) or len(self.obstacles) > 32:
            raise ValidationError("obstacles must be a tuple of at most 32 rectangles")
        for o in self.obstacles:
            if not isinstance(o, Obstacle):
                raise ValidationError("each obstacle must be an Obstacle")
            if o.x + o.width > self.width or o.y + o.height > self.height:
                raise ValidationError("obstacle lies outside world")


@dataclass(frozen=True)
class RobotConfig:
    radius: float = 0.24
    wheelbase: float = 0.36
    max_speed: float = 1.0
    acceleration: float = 1.4
    deceleration: float = 2.4
    max_turn_rate: float = 2.0
    dt: float = 0.05
    sensor_period: float = 0.1
    range_max: float = 6.0

    def __post_init__(self) -> None:
        for name, lo, hi in (
            ("radius", 0.1, 0.5),
            ("wheelbase", 0.15, 0.8),
            ("max_speed", 0.1, 1.5),
            ("acceleration", 0.2, 3),
            ("deceleration", 0.5, 5),
            ("max_turn_rate", 0.3, 3),
            ("dt", 0.02, 0.1),
            ("sensor_period", 0.05, 0.5),
            ("range_max", 2, 10),
        ):
            number(name, getattr(self, name), lo, hi)
        ratio = self.sensor_period / self.dt
        if abs(ratio - round(ratio)) > 1e-8 or ratio < 1:
            raise ValidationError("sensor_period must be a positive integer multiple of dt")
        if self.max_speed * self.dt > self.radius / 2:
            raise ValidationError("dt is too large for robot radius and max_speed")


@dataclass(frozen=True)
class ControllerConfig:
    name: str = "baseline"
    cruise_speed: float = 0.85
    freshness_limit: float = 0.25
    clearance: float = 0.18

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.isidentifier() or len(self.name) > 64:
            raise ValidationError("controller name must be an identifier of at most 64 characters")
        number("cruise_speed", self.cruise_speed, 0.1, 1.5)
        number("freshness_limit", self.freshness_limit, 0.1, 1.0)
        number("clearance", self.clearance, 0.08, 0.5)


@dataclass(frozen=True)
class Fault:
    kind: str
    target: str
    onset: float
    duration: float
    magnitude: float = 0.0

    def __post_init__(self) -> None:
        if self.kind not in ("delay", "dropout", "bias"):
            raise ValidationError("fault kind must be delay, dropout or bias")
        if self.target not in ("range", "odometry"):
            raise ValidationError("fault target must be range or odometry")
        number("onset", self.onset, 0, 119)
        number("duration", self.duration, 0.02, 120)
        number("magnitude", self.magnitude, -8, 8)
        if self.kind == "delay" and not 0.05 <= self.magnitude <= 8:
            raise ValidationError("delay magnitude must be 0.05–8 seconds")
        if self.kind == "dropout" and self.magnitude != 0:
            raise ValidationError("dropout magnitude must be zero")

    def active(self, time: float) -> bool:
        return self.onset <= time + 1e-9 < self.onset + self.duration - 1e-9


@dataclass(frozen=True)
class Scenario:
    seed: int = 7
    world: World = World()
    robot: RobotConfig = RobotConfig()
    controller: ControllerConfig = ControllerConfig()
    faults: tuple[Fault, ...] = ()
    max_time: float = 40.0
    simulator_version: str = SIMULATOR_VERSION

    def __post_init__(self) -> None:
        if type(self.seed) is not int or not 0 <= self.seed <= 2**32 - 1:
            raise ValidationError("seed must be an integer from 0 through 2^32-1")
        if self.simulator_version != SIMULATOR_VERSION:
            raise ValidationError(f"simulator version must be {SIMULATOR_VERSION}")
        for name, cls in (
            ("world", World),
            ("robot", RobotConfig),
            ("controller", ControllerConfig),
        ):
            if not isinstance(getattr(self, name), cls):
                raise ValidationError(f"{name} has an invalid configuration type")
        number("max_time", self.max_time, 1, 120)
        if not isinstance(self.faults, tuple) or len(self.faults) > 24:
            raise ValidationError("faults must be a tuple of at most 24 events")
        for fault in self.faults:
            if not isinstance(fault, Fault):
                raise ValidationError("each fault must be a Fault")
            if fault.onset + fault.duration > self.max_time + 1e-8:
                raise ValidationError("fault window must end within max_time")
        from faultline.geometry import collides

        for label, p in (("start", self.world.start), ("goal", self.world.goal)):
            if collides(p[0], p[1], self.robot.radius, self.world):
                raise ValidationError(f"{label} must have robot-radius clearance from obstacles")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Any) -> Scenario:
        try:
            d = checked_keys(data, cls)
            if "world" in d:
                w = checked_keys(d["world"], World)
                for key in ("start", "goal"):
                    if key in w:
                        w[key] = tuple(w[key])
                if "obstacles" in w:
                    w["obstacles"] = tuple(
                        Obstacle(**checked_keys(o, Obstacle)) for o in w["obstacles"]
                    )
                d["world"] = World(**w)
            if "robot" in d:
                d["robot"] = RobotConfig(**checked_keys(d["robot"], RobotConfig))
            if "controller" in d:
                d["controller"] = ControllerConfig(
                    **checked_keys(d["controller"], ControllerConfig)
                )
            if "faults" in d:
                d["faults"] = tuple(Fault(**checked_keys(f, Fault)) for f in d["faults"])
            return cls(**d)
        except (TypeError, KeyError, OverflowError) as exc:
            raise ValidationError(f"invalid scenario structure: {exc}") from exc


def checked_keys(data: Any, cls: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ValidationError(f"{cls.__name__} must be an object")
    unknown = data.keys() - {f.name for f in fields(cls)}
    if unknown:
        raise ValidationError(f"unknown {cls.__name__} fields: {sorted(unknown)}")
    return dict(data)
