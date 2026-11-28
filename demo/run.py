"""Run after installing Faultline. Equivalent to `faultline demo --out work/demo`."""

from faultline.cli import main

raise SystemExit(main(["demo", "--out", "work/demo"]))
