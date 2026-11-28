"""Sample-time faults and delivery-time scheduling. Ownership: Evan."""

import heapq
import math
from dataclasses import dataclass

from faultline.geometry import raycast
from faultline.models import Scenario
from faultline.simulation import State

# A 360-degree scanner; radians relative to measured heading, CCW.
ANGLES = tuple(i * math.pi / 18 for i in range(-18, 18))


@dataclass(frozen=True)
class Observation:
    target: str
    measured_at: float
    delivered_at: float
    values: tuple[float, ...]


@dataclass(frozen=True)
class Perception:
    """The entire controller observation boundary; no ground truth or faults."""

    time: float
    scan: Observation | None
    odometry: Observation | None


class Sensors:
    def __init__(self, scenario: Scenario):
        self.scenario = scenario
        self.pending: list[tuple[float, int, Observation]] = []
        self.sequence = 0
        self.latest: dict[str, Observation] = {}

    def sample(self, time: float, state: State) -> None:
        s = self.scenario
        payloads = {
            "range": tuple(
                raycast(state.x, state.y, state.heading + a, s.robot.range_max, s.world)
                for a in ANGLES
            ),
            "odometry": (state.x, state.y, state.heading, state.speed),
        }
        for target, values in payloads.items():
            active = [f for f in s.faults if f.target == target and f.active(time)]
            # Dropout discards this sample; last delivered value is held unchanged.
            if any(f.kind == "dropout" for f in active):
                continue
            delay = sum(f.magnitude for f in active if f.kind == "delay")
            bias = sum(f.magnitude for f in active if f.kind == "bias")
            if target == "range":
                values = tuple(max(0.0, min(s.robot.range_max, v + bias)) for v in values)
            else:
                # Odometry bias is an x-position offset in metres (not heading).
                values = (values[0] + bias, *values[1:])
            observation = Observation(target, time, time + delay, values)
            heapq.heappush(self.pending, (time + delay, self.sequence, observation))
            self.sequence += 1

    def deliver(self, time: float) -> Perception:
        while self.pending and self.pending[0][0] <= time + 1e-9:
            _, _, observation = heapq.heappop(self.pending)
            previous = self.latest.get(observation.target)
            # Recovered fresh packets must not be overwritten by late old packets.
            if previous is None or observation.measured_at >= previous.measured_at:
                self.latest[observation.target] = Observation(
                    observation.target, observation.measured_at, time, observation.values
                )
        return Perception(time, self.latest.get("range"), self.latest.get("odometry"))
