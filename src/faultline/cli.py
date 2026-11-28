"""Local command line; explicit trusted-file controller loading only here."""

from __future__ import annotations

import argparse
import json
import runpy
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

from faultline import __version__
from faultline.campaign import campaign, compare
from faultline.cases import Case, demo_case, load, save
from faultline.demo import execute
from faultline.models import ValidationError
from faultline.reducer import reduce
from faultline.runner import run


def emit(value: Any, output: str | None) -> None:
    text = json.dumps(value, indent=2, allow_nan=False) + "\n"
    if output:
        path = Path(output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    else:
        print(text, end="")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Faultline — local rover regression laboratory")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--controller-file", help="execute a TRUSTED local registration .py file")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("run", "replay", "compare", "reduce"):
        item = sub.add_parser(name)
        item.add_argument("case", nargs="?", help="case JSON; defaults to known demonstration")
        item.add_argument("--out", help="JSON output path")
        if name == "run":
            item.add_argument("--nominal", action="store_true")
            item.add_argument("--controller", default=None)
        if name == "reduce":
            item.add_argument("--evaluations", type=int, default=60)
            item.add_argument("--seconds", type=float, default=15)
            item.add_argument("--save-case", help="write the best verified case here")
    item = sub.add_parser("campaign")
    item.add_argument("--seed", type=int, default=21)
    item.add_argument("--count", type=int, default=8)
    item.add_argument("--kind", choices=("delay", "dropout", "bias"), default="delay")
    item.add_argument("--target", choices=("range", "odometry"), default="range")
    item.add_argument("--out")
    item = sub.add_parser("demo")
    item.add_argument("--out", default="work/demo")
    item = sub.add_parser("serve")
    item.add_argument("--host", default="127.0.0.1", choices=("127.0.0.1", "localhost", "::1"))
    item.add_argument("--port", type=int, default=8741)
    args = parser.parse_args(argv)
    try:
        if args.controller_file:
            runpy.run_path(
                str(Path(args.controller_file).resolve()), run_name="__faultline_extension__"
            )
        if args.command == "serve":
            from faultline.server import serve

            serve(args.host, args.port)
            return 0
        if args.command == "demo":
            report = execute(Path(args.out))
            print(f"Demo passed in {report['wall_time_s']:.2f}s. Artifacts: {args.out}")
            return 0
        if args.command == "campaign":
            emit(campaign(args.seed, args.count, args.kind, args.target), args.out)
            return 0
        case = load(args.case) if args.case else demo_case()
        scenario = case.scenario
        if args.command == "run":
            if args.nominal:
                scenario = replace(scenario, faults=())
            if args.controller:
                scenario = replace(
                    scenario, controller=replace(scenario.controller, name=args.controller)
                )
            result = run(scenario)
            emit(result.to_dict(), args.out)
            return 0 if result.outcome == "completed" else 1
        if args.command == "replay":
            result = run(scenario)
            if case.expected_digest is None:
                raise ValidationError("case has no recorded expectation; run or reduce it first")
            agrees = case.agrees(result)
            emit({"agreement": agrees, "result": result.to_dict()}, args.out)
            return 0 if agrees else 1
        if args.command == "compare":
            emit(compare(scenario), args.out)
            return 0
        reduced = reduce(scenario, args.evaluations, args.seconds)
        if args.save_case:
            save(Case.from_dict(reduced["case"]), args.save_case)
        emit(reduced, args.out)
        return 0
    except (ValidationError, OSError, ValueError) as exc:
        print(f"faultline: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("faultline: cancelled", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
