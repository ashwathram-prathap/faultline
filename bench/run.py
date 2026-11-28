"""Frozen held-out protocol. Do not tune controllers on these seeds.

20 seeds x 3 fault kinds x 2 sensor targets x 2 controllers. Both controllers
also run the no-fault reference. Every faulty run is independently replayed.
Reduction examines at most the first two attributable baseline failures per group.
"""

import argparse
import csv
import json
import platform
import statistics
import subprocess
import sys
import time
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

from faultline import SIMULATOR_VERSION, __version__
from faultline.campaign import variant
from faultline.cases import Case
from faultline.reducer import reduce
from faultline.runner import run

SEEDS = tuple(range(10000, 10020))  # Held out from demo 7/21–28 and tests 101–102.


def command(*args):
    return subprocess.check_output(args, text=True).strip()


def hardware():
    cpu, ram = platform.processor() or platform.machine(), None
    if sys.platform == "darwin":
        cpu = command("sysctl", "-n", "machdep.cpu.brand_string")
        ram = int(command("sysctl", "-n", "hw.memsize"))
    elif sys.platform.startswith("linux"):
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                ram = int(line.split()[1]) * 1024
    return {
        "os": platform.platform(),
        "architecture": platform.machine(),
        "cpu": cpu,
        "ram_bytes": ram,
        "python": sys.version,
        "package": __version__,
        "simulator": SIMULATOR_VERSION,
    }


def summarize(rows):
    result = []
    for target in ("range", "odometry"):
        for kind in ("delay", "dropout", "bias"):
            for controller in ("baseline", "robust"):
                subset = [
                    r
                    for r in rows
                    if (r["target"], r["kind"], r["controller"]) == (target, kind, controller)
                ]
                completions = [r["duration_s"] for r in subset if r["outcome"] == "completed"]
                result.append(
                    {
                        "target": target,
                        "kind": kind,
                        "controller": controller,
                        "n": len(subset),
                        **{
                            name: sum(r["outcome"] == name for r in subset)
                            for name in ("completed", "collision", "timeout")
                        },
                        "nominal_completed": sum(
                            r["nominal_outcome"] == "completed" for r in subset
                        ),
                        "mean_completion_s": statistics.mean(completions) if completions else None,
                        "mean_wall_s": statistics.mean(r["wall_s"] for r in subset),
                        "replay_agreement": sum(r["replay_agrees"] for r in subset),
                    }
                )
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("bench/results"))
    args = parser.parse_args()
    if command("git", "status", "--porcelain", "--untracked-files=no"):
        raise SystemExit("Commit source changes before benchmarking; provenance must be clean.")
    metadata = hardware()
    metadata.update(
        source_commit=command("git", "rev-parse", "HEAD"),
        started_utc=datetime.now(UTC).isoformat(),
        seeds=list(SEEDS),
        command=f"python bench/run.py --out {args.out.as_posix()}",
        sample_size_cases=120,
        sample_size_faulty_runs=240,
        note="Same-version CPU simulation only; no real-world performance inference.",
    )
    started = time.perf_counter()
    rows, cases, reductions = [], [], []
    simulated_runs = 0
    simulation_wall = 0.0
    simulation_seconds = 0.0
    for target in ("range", "odometry"):
        for kind in ("delay", "dropout", "bias"):
            reduced_count = 0
            for seed in SEEDS:
                scenario = variant(seed, kind, target)
                cases.append(Case(scenario).to_dict())
                for controller in ("baseline", "robust"):
                    selected = replace(
                        scenario, controller=replace(scenario.controller, name=controller)
                    )
                    start = time.perf_counter()
                    nominal = run(replace(selected, faults=()))
                    nominal_wall = time.perf_counter() - start
                    start = time.perf_counter()
                    faulty = run(selected)
                    wall = time.perf_counter() - start
                    start = time.perf_counter()
                    replay = run(selected)
                    replay_wall = time.perf_counter() - start
                    simulation_wall += nominal_wall + wall + replay_wall
                    simulation_seconds += (
                        nominal.metrics["duration_s"]
                        + faulty.metrics["duration_s"]
                        + replay.metrics["duration_s"]
                    )
                    simulated_runs += 3
                    rows.append(
                        {
                            "seed": seed,
                            "target": target,
                            "kind": kind,
                            "controller": controller,
                            "nominal_outcome": nominal.outcome,
                            "nominal_duration_s": nominal.metrics["duration_s"],
                            "outcome": faulty.outcome,
                            "duration_s": faulty.metrics["duration_s"],
                            "distance_m": faulty.metrics["distance_m"],
                            "wall_s": wall,
                            "nominal_wall_s": nominal_wall,
                            "replay_wall_s": replay_wall,
                            "digest": faulty.digest,
                            "replay_digest": replay.digest,
                            "replay_agrees": faulty.digest == replay.digest
                            and faulty.outcome == replay.outcome,
                        }
                    )
                    if (
                        controller == "baseline"
                        and faulty.outcome != "completed"
                        and nominal.outcome == "completed"
                        and reduced_count < 2
                    ):
                        reduction = reduce(selected, max_evaluations=40, max_seconds=10)
                        reductions.append(
                            {"seed": seed, "target": target, "kind": kind, **reduction}
                        )
                        reduced_count += 1
            print(
                f"Measured {target}/{kind}: 20 paired cases; {reduced_count} reductions", flush=True
            )
    metadata.update(
        finished_utc=datetime.now(UTC).isoformat(),
        total_wall_s=time.perf_counter() - started,
        timed_simulation_wall_s=simulation_wall,
        timed_simulation_runs=simulated_runs,
        runs_per_s=simulated_runs / simulation_wall,
        simulated_seconds_per_wall_s=simulation_seconds / simulation_wall,
    )
    summary = summarize(rows)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "results.json").write_text(
        json.dumps(
            {
                "metadata": metadata,
                "summary": summary,
                "rows": rows,
                "cases": cases,
                "reductions": reductions,
            },
            indent=2,
            allow_nan=False,
        )
        + "\n"
    )
    with (args.out / "runs.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    lines = [
        "# Measured benchmark summary",
        "",
        f"Source: `{metadata['source_commit']}`",
        "",
        "| Sensor / fault | Controller | Complete | Collision | Timeout | Mean completion s |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for row in summary:
        mean = f"{row['mean_completion_s']:.2f}" if row["mean_completion_s"] is not None else "—"
        lines.append(
            f"| {row['target']} / {row['kind']} | {row['controller']} | "
            f"{row['completed']}/20 | {row['collision']}/20 | {row['timeout']}/20 | {mean} |"
        )
    lines += [
        "",
        f"Replay agreement: {sum(r['replay_agrees'] for r in rows)}/{len(rows)}.",
        f"Throughput: {metadata['runs_per_s']:.2f} runs/s; "
        f"{metadata['simulated_seconds_per_wall_s']:.2f} simulated s/wall s.",
        f"Reduction events: {sum(r['original_events'] for r in reductions)} → "
        f"{sum(r['reduced_events'] for r in reductions)}; "
        f"duration: {sum(r['original_duration_s'] for r in reductions):.3f} → "
        f"{sum(r['reduced_duration_s'] for r in reductions):.3f} s; "
        f"evaluations: {sum(r['evaluations'] for r in reductions)}.",
    ]
    (args.out / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    assert all(row["replay_agrees"] for row in rows), "deterministic replay mismatch"


if __name__ == "__main__":
    main()
