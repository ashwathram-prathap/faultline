"""Executable founders' workflow; assertions fail on product regressions."""

from __future__ import annotations

import json
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

from faultline.campaign import campaign, compare
from faultline.cases import Case, demo_case, load, save
from faultline.reducer import reduce
from faultline.runner import run


def execute(output: Path) -> dict[str, Any]:
    started = time.monotonic()
    output.mkdir(parents=True, exist_ok=True)
    scenario = demo_case().scenario
    nominal = run(replace(scenario, faults=()))
    assert nominal.outcome == "completed", "nominal route failed"
    search = campaign(21, 6, "delay")  # Development seeds; never used as held-out seeds.
    assert search["failures"] > 0, "development campaign found no failure"
    failure = run(scenario)
    assert failure.outcome == "collision", "known demonstration no longer collides"
    reduced = reduce(scenario)
    assert reduced["outcome"] == failure.outcome
    assert reduced["reduced_events"] < reduced["original_events"]
    assert reduced["reduced_duration_s"] < reduced["original_duration_s"]
    case = Case.from_dict(reduced["case"])
    save(case, output / "regression.case.json")
    replayed = run(load(output / "regression.case.json").scenario)
    assert case.agrees(replayed), "saved-case deterministic replay mismatch"
    comparison = compare(case.scenario)
    assert comparison["results"]["baseline"]["outcome"] == "collision"
    assert comparison["results"]["robust"]["outcome"] == "completed"
    elapsed = time.monotonic() - started
    assert elapsed < 120, "demo exceeded two-minute budget"
    report = {
        "nominal": nominal.to_dict(),
        "campaign": search,
        "failure": failure.to_dict(),
        "reduction": reduced,
        "replay_agreement": True,
        "comparison": comparison,
        "wall_time_s": elapsed,
    }
    (output / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    (output / "report.txt").write_text(
        "Faultline executed demonstration (development seeds 7, 21–26)\n"
        f"Nominal: {nominal.outcome}; faulty: {failure.outcome}\n"
        f"Campaign: {search['failures']}/6 attributable failures\n"
        f"Reduction: {reduced['original_events']} → {reduced['reduced_events']} events; "
        f"{reduced['original_duration_s']:.3f} → {reduced['reduced_duration_s']:.3f} s; "
        f"{reduced['evaluations']} evaluations\n"
        "Replay: matched; baseline: collision; robust: completed\n"
        f"Elapsed: {elapsed:.3f} s. Simplified simulation, not hardware validation.\n"
    )
    return report
