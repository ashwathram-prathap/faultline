import dataclasses
import math

import pytest

from faultline.geometry import raycast, swept_collision
from faultline.models import Fault, Obstacle, RobotConfig, Scenario, ValidationError, World
from faultline.runner import run
from faultline.sensors import Perception, Sensors
from faultline.simulation import Command, State, advance


def test_straight_and_turn_kinematics():
    robot = RobotConfig()
    state = State(1, 1, 0, 0.5, 0.5)
    nxt = advance(state, Command(0.5, 0), robot)
    assert nxt.x == pytest.approx(1.025)
    assert nxt.y == 1
    spin = advance(State(1, 1, 0), Command(0, 1), robot)
    assert spin.x == 1 and spin.y == 1 and spin.heading > 0


def test_acceleration_braking_and_wheel_limits():
    robot = RobotConfig()
    first = advance(State(1, 1, 0), Command(10, 0), robot)
    assert first.speed == pytest.approx(robot.acceleration * robot.dt)
    stopped = advance(State(1, 1, 0, 0.5, 0.5), Command(), robot)
    assert stopped.speed == pytest.approx(0.5 - robot.deceleration * robot.dt)
    assert abs(advance(first, Command(10, 10), robot).left) <= robot.max_speed
    with pytest.raises(ValueError):
        advance(first, Command(float("nan"), 0), robot)


def test_sweep_catches_thin_obstacle_between_endpoints():
    world = World(obstacles=(Obstacle(4, 3, 0.05, 2),))
    assert swept_collision((3, 4), (5, 4), 0.24, world)
    assert not swept_collision((3, 6), (5, 6), 0.24, world)
    assert raycast(3, 4, 0, 6, world) == pytest.approx(1)
    assert raycast(3, 4, math.pi / 2, 6, world) == pytest.approx(4)


def test_sensor_delay_preserves_measurement_time_and_late_delivery():
    sensors = Sensors(Scenario(faults=(Fault("delay", "range", 0, 1, 0.3),)))
    sensors.sample(0, State(1.2, 4, 0))
    assert sensors.deliver(0.2).scan is None
    scan = sensors.deliver(0.3).scan
    assert scan.measured_at == 0 and scan.delivered_at == 0.3
    assert scan.values[18] == pytest.approx(3.6)
    sensors.sample(1, State(2, 4, 0))
    sensors.deliver(1)
    assert sensors.deliver(2).scan.measured_at == 1


def test_dropout_holds_previous_and_bias_changes_only_observation():
    state = State(1.2, 4, 0)
    sensors = Sensors(
        Scenario(faults=(Fault("dropout", "range", 0.1, 1), Fault("bias", "odometry", 0, 1, 0.5)))
    )
    sensors.sample(0, state)
    first = sensors.deliver(0)
    sensors.sample(0.1, State(2, 4, 0))
    second = sensors.deliver(0.1)
    assert second.scan == first.scan
    assert first.odometry.values[0] == 1.7
    assert state.x == 1.2


def test_controller_boundary_has_no_truth_or_faults():
    assert {f.name for f in dataclasses.fields(Perception)} == {"time", "scan", "odometry"}
    from faultline.controllers import Navigator

    controller = Navigator(Scenario().controller, RobotConfig(), (10.7, 4))
    assert not hasattr(controller, "world") and not hasattr(controller, "scenario")


@pytest.mark.parametrize(
    "data",
    [
        {"seed": True},
        {"max_time": float("nan")},
        {"robot": {"dt": 0.07}},
        {"world": {"start": [4.9, 4, 0]}},
        {"surprise": 1},
        {
            "faults": [
                {"kind": "delay", "target": "range", "onset": 0, "duration": 1, "magnitude": -1}
            ]
        },
        {"world": None},
    ],
)
def test_invalid_scenarios(data):
    with pytest.raises(ValidationError):
        Scenario.from_dict(data)


def test_roundtrip_deterministic_nominal():
    scenario = Scenario()
    copy = Scenario.from_dict(scenario.to_dict())
    assert copy == scenario
    baseline = run(copy)
    robust = run(
        dataclasses.replace(copy, controller=dataclasses.replace(copy.controller, name="robust"))
    )
    assert baseline.outcome == "completed"
    assert robust.outcome == "completed"
    assert baseline.digest == run(copy).digest


def test_freshness_brakes_and_recovers_without_fault_labels():
    from faultline.controllers import Navigator
    from faultline.models import ControllerConfig
    from faultline.sensors import ANGLES, Observation

    config = ControllerConfig(name="robust")
    controller = Navigator(config, RobotConfig(), (10, 4))
    scan = Observation("range", 0, 0.6, tuple(6.0 for _ in ANGLES))
    odom = Observation("odometry", 0, 0.6, (1.2, 4, 0, 0.5))
    assert controller.step(Perception(0.6, scan, odom)) == Command()
    fresh_scan = dataclasses.replace(scan, measured_at=0.6)
    fresh_odom = dataclasses.replace(odom, measured_at=0.6)
    assert controller.step(Perception(0.6, fresh_scan, fresh_odom)).speed > 0


def test_range_bias_clamps_and_late_packet_cannot_replace_fresh():
    sensors = Sensors(
        Scenario(faults=(Fault("bias", "range", 0, 0.1, 8), Fault("delay", "range", 0, 0.1, 2)))
    )
    sensors.sample(0, State(1.2, 4, 0))
    assert sensors.pending[1][2].values == tuple(6.0 for _ in range(36))
    sensors.sample(0.1, State(2, 4, 0))
    fresh = sensors.deliver(0.1).scan
    assert sensors.deliver(2).scan == fresh
