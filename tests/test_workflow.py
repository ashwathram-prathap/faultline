import dataclasses
import json
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

from faultline.campaign import campaign, compare, variant
from faultline.cases import Case, demo_case, load, parse, save
from faultline.demo import execute
from faultline.models import ControllerConfig, Fault, Obstacle, Scenario, ValidationError, World
from faultline.reducer import reduce
from faultline.runner import CancelledError, run


def test_recorded_demo_and_serialization(tmp_path):
    case = demo_case()
    assert case.agrees(run(case.scenario))
    path = tmp_path / "case.json"
    save(case, path)
    assert load(path) == case
    assert parse(json.dumps(case.to_dict())) == case
    data = case.to_dict()
    data["schema_version"] = 99
    with pytest.raises(ValidationError, match="schema"):
        Case.from_dict(data)
    with pytest.raises(ValidationError):
        parse("{" + " " * 128000)


def test_seed_reproducibility_and_separate_variants():
    assert variant(101) == variant(101)
    assert variant(101).world != variant(102).world
    a, b = campaign(101, 2), campaign(101, 2)
    assert a == b
    assert all(row["nominal"] == "completed" for row in a["rows"])


def test_reduction_preserves_category_and_controller():
    case = demo_case()
    result = reduce(case.scenario)
    smaller = Case.from_dict(result["case"])
    assert result["reduced_events"] == 1
    assert result["reduced_duration_s"] < result["original_duration_s"]
    assert smaller.scenario.controller == case.scenario.controller
    assert run(smaller.scenario).outcome == result["outcome"] == "collision"
    assert all(item["outcome"] == "collision" for item in result["history"] if item["accepted"])
    assert smaller.agrees(run(smaller.scenario))


def test_reduction_budget_and_cancel():
    case = demo_case()
    result = reduce(case.scenario, max_evaluations=2)
    assert result["evaluations"] == 2
    assert result["budget_exhausted"]
    assert Case.from_dict(result["case"]) == case
    with pytest.raises(CancelledError):
        reduce(case.scenario, cancel=lambda: True)
    with pytest.raises(ValidationError):
        reduce(case.scenario, max_evaluations=1)
    with pytest.raises(CancelledError):
        run(case.scenario, cancel=lambda: True)


def test_reducer_refuses_nominal_or_environment_failures():
    with pytest.raises(ValidationError, match="requires"):
        reduce(Scenario())
    trapped = Scenario(
        world=World(obstacles=(Obstacle(3, 0, 1, 8),)),
        max_time=5,
        faults=(Fault("dropout", "range", 0, 1),),
    )
    with pytest.raises(ValidationError, match="environment"):
        reduce(trapped)


def test_timeout_cannot_be_replaced_by_collision():
    scenario = dataclasses.replace(
        demo_case().scenario,
        max_time=16,
        controller=ControllerConfig(name="robust"),
        faults=(Fault("dropout", "range", 0.1, 12),),
    )
    assert run(scenario).outcome == "timeout"
    result = reduce(scenario, max_evaluations=20)
    assert result["outcome"] == "timeout"
    assert run(Case.from_dict(result["case"]).scenario).outcome == "timeout"
    assert all(item["outcome"] == "timeout" for item in result["history"] if item["accepted"])


def test_custom_controller_contract():
    runpy.run_path(str(Path(__file__).resolve().parents[1] / "examples/cautious_controller.py"))
    result = run(Scenario(controller=ControllerConfig(name="cautious")))
    assert result.outcome == "completed"
    assert max(row["command"]["speed"] for row in result.trace) <= 0.45
    with pytest.raises(ValidationError, match="unknown controller"):
        run(Scenario(controller=ControllerConfig(name="unregistered")))


def test_demo_and_comparison_report(tmp_path):
    report = execute(tmp_path)
    assert report["replay_agreement"]
    assert (tmp_path / "report.json").exists()
    paired = compare(load(tmp_path / "regression.case.json").scenario)
    assert paired["results"]["baseline"]["metrics"]["collision"] == 1
    assert paired["results"]["robust"]["metrics"]["completion"] == 1
    assert paired["results"]["robust"]["metrics"]["collision"] == 0


def test_cli_failure_and_invalid_input_exit_codes(tmp_path):
    from faultline.cli import main

    assert main(["run", "--out", str(tmp_path / "run.json")]) == 1
    assert main(["run", "--nominal", "--out", str(tmp_path / "nominal.json")]) == 0
    assert main(["run", str(tmp_path / "missing.json")]) == 2
    assert main(["replay", "--out", str(tmp_path / "replay.json")]) == 0
    process = subprocess.run(
        [sys.executable, "-m", "faultline", "campaign", "--count", "100"],
        capture_output=True,
        text=True,
    )
    assert process.returncode == 2
    assert "count" in process.stderr


def test_portable_case_cannot_depend_on_server_defaults():
    data = demo_case().to_dict()
    del data["scenario"]["robot"]["deceleration"]
    with pytest.raises(ValidationError, match="every robot field"):
        Case.from_dict(data)
    data = demo_case().to_dict()
    del data["scenario"]["simulator_version"]
    with pytest.raises(ValidationError, match="every scenario"):
        Case.from_dict(data)


def test_reduction_wall_budget_interrupts_without_claiming_verification(monkeypatch):
    import faultline.reducer as reducer

    tick = iter(i * 0.03 for i in range(100))
    monkeypatch.setattr(reducer.time, "monotonic", lambda: next(tick))
    with pytest.raises(ValidationError, match="budget too small"):
        reduce(demo_case().scenario, max_seconds=0.05)
