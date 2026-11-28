"""Trusted local extension: use CLI --controller-file examples/cautious_controller.py.

Factories receive only controller parameters, robot limits and the public goal.
Each run gets a new instance. Return finite m/s and rad/s; the plant clamps them.
"""

from dataclasses import replace

from faultline.controllers import Controller, Navigator, register
from faultline.models import ControllerConfig, RobotConfig


def cautious(config: ControllerConfig, robot: RobotConfig, goal: tuple[float, float]) -> Controller:
    return Navigator(replace(config, name="robust", cruise_speed=0.45), robot, goal)


register("cautious", cautious)
