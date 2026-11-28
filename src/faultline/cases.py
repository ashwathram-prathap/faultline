"""Portable, self-contained regression cases. Ownership: Ashwathram."""

from __future__ import annotations

import json
from dataclasses import dataclass, fields
from importlib.resources import files
from pathlib import Path
from typing import Any

from faultline.models import ControllerConfig, RobotConfig, Scenario, ValidationError, World
from faultline.runner import RunResult

SCHEMA_VERSION = 1
MAX_CASE_BYTES = 128_000


@dataclass(frozen=True)
class Case:
    scenario: Scenario
    expected_outcome: str | None = None
    expected_digest: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "scenario": self.scenario.to_dict(),
            "expected_outcome": self.expected_outcome,
            "expected_digest": self.expected_digest,
        }

    @classmethod
    def recorded(cls, scenario: Scenario, result: RunResult) -> Case:
        return cls(scenario, result.outcome, result.digest)

    @classmethod
    def from_dict(cls, data: Any) -> Case:
        if not isinstance(data, dict) or set(data) != {
            "schema_version",
            "scenario",
            "expected_outcome",
            "expected_digest",
        }:
            raise ValidationError("case requires schema_version, scenario, expected_outcome/digest")
        if type(data["schema_version"]) is not int or data["schema_version"] != SCHEMA_VERSION:
            raise ValidationError(f"unsupported case schema; expected {SCHEMA_VERSION}")
        outcome, digest = data["expected_outcome"], data["expected_digest"]
        if outcome is not None and outcome not in ("completed", "collision", "timeout"):
            raise ValidationError("invalid expected outcome")
        if digest is not None and (
            not isinstance(digest, str)
            or len(digest) != 64
            or any(c not in "0123456789abcdef" for c in digest)
        ):
            raise ValidationError("expected_digest must be a SHA256 hex string")
        if (outcome is None) != (digest is None):
            raise ValidationError("expected outcome and digest must both be set or both be null")
        scenario_data = data["scenario"]
        if not isinstance(scenario_data, dict) or set(scenario_data) != {
            f.name for f in fields(Scenario)
        }:
            raise ValidationError("portable case must include every scenario configuration field")
        for name, config_type in (
            ("world", World),
            ("robot", RobotConfig),
            ("controller", ControllerConfig),
        ):
            config_data = scenario_data[name]
            if not isinstance(config_data, dict) or set(config_data) != {
                f.name for f in fields(config_type)
            }:
                raise ValidationError(f"portable case must include every {name} field")
        return cls(Scenario.from_dict(scenario_data), outcome, digest)

    def agrees(self, result: RunResult) -> bool:
        return self.expected_outcome == result.outcome and self.expected_digest == result.digest


def parse(text: str) -> Case:
    if len(text.encode()) > MAX_CASE_BYTES:
        raise ValidationError("case exceeds 128 kB limit")
    try:
        return Case.from_dict(json.loads(text))
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ValidationError(f"invalid case JSON: {exc}") from exc


def load(path: str | Path) -> Case:
    with Path(path).open(encoding="utf-8") as handle:
        return parse(handle.read(MAX_CASE_BYTES + 1))


def save(case: Case, path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(target.suffix + ".tmp")
    temporary.write_text(json.dumps(case.to_dict(), indent=2, allow_nan=False) + "\n")
    temporary.replace(target)


def demo_case() -> Case:
    return parse(files("faultline").joinpath("data/demo.json").read_text(encoding="utf-8"))
