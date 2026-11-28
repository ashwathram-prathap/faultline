"""Install an exact wheel without network/deps; run outside the checkout.

A fresh venv and outputs live in a TemporaryDirectory, never the user's home.
Run after `python -m build --wheel --no-isolation`:
    python scripts/verify_wheel.py dist/faultline_rover-0.1.0-py3-none-any.whl
"""

import argparse
import hashlib
import json
import os
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
import venv
from pathlib import Path
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("wheel", type=Path)
    parser.add_argument("--report", type=Path, default=Path("work/clean-install.json"))
    parser.add_argument("--browser", action="store_true", help="also run real Chrome workflow")
    args = parser.parse_args()
    wheel, report_path = args.wheel.resolve(), args.report.resolve()
    environment = dict(os.environ)
    environment.pop("PYTHONPATH", None)
    environment["PIP_NO_INDEX"] = "1"
    environment["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    environment["PYTHONNOUSERSITE"] = "1"
    with tempfile.TemporaryDirectory(prefix="faultline-wheel-") as directory:
        root = Path(directory).resolve()
        venv.EnvBuilder(with_pip=True).create(root / "venv")
        python = root / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")

        def execute(*command):
            return subprocess.run(
                [str(python), *command],
                cwd=root,
                env=environment,
                text=True,
                capture_output=True,
                check=True,
                timeout=120,
            ).stdout

        execute("-m", "pip", "install", "--no-index", "--no-deps", str(wheel))
        version = execute("-m", "faultline", "--version").strip()
        installed_path = execute("-c", "import faultline; print(faultline.__file__)").strip()
        assert installed_path.startswith(str(root / "venv")), installed_path
        execute("-m", "faultline", "run", "--nominal", "--out", "nominal.json")
        execute("-m", "faultline", "replay", "--out", "replay.json")
        execute("-m", "faultline", "demo", "--out", "demo")
        demo = json.loads((root / "demo/report.json").read_text())
        process = subprocess.Popen(
            [str(python), "-m", "faultline", "serve", "--port", "0"],
            cwd=root,
            env=environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            lines = queue.Queue()
            threading.Thread(
                target=lambda: lines.put(process.stdout.readline()), daemon=True
            ).start()
            line = lines.get(timeout=10)
            base = re.search(r"http://127.0.0.1:\d+", line).group()
            for path in ("/", "/app.js", "/style.css", "/favicon.svg", "/api/demo", "/api/health"):
                with urlopen(base + path, timeout=10) as response:
                    assert response.status == 200 and len(response.read()) > 0
            body = json.dumps({"action": "compare"}).encode()
            with urlopen(
                Request(base + "/api/jobs", body, {"Content-Type": "application/json"}), timeout=10
            ) as response:
                identifier = json.load(response)["id"]
            for _ in range(200):
                with urlopen(base + "/api/jobs/" + identifier, timeout=10) as response:
                    job = json.load(response)
                if job["status"] != "running":
                    break
                time.sleep(0.05)
            assert job["status"] == "done", job
            assert job["result"]["results"]["baseline"]["outcome"] == "collision"
            assert job["result"]["results"]["robust"]["outcome"] == "completed"
            if args.browser:
                browser_script = Path(__file__).resolve().with_name("browser_check.py")
                subprocess.run(
                    [
                        sys.executable,
                        str(browser_script),
                        "--url",
                        base,
                        "--screenshot",
                        str(root / "browser.png"),
                    ],
                    cwd=root,
                    env=environment,
                    check=True,
                    timeout=120,
                )
        finally:
            process.terminate()
            process.communicate(timeout=10)
        result = {
            "package_version": version,
            "wheel": wheel.name,
            "wheel_sha256": hashlib.sha256(wheel.read_bytes()).hexdigest(),
            "fresh_venv": True,
            "outside_checkout": True,
            "installed_site_packages": True,
            "install_flags": "--no-index --no-deps",
            "pythonpath_removed": True,
            "runtime_dependencies": [],
            "nominal": "completed",
            "replay_agreement": True,
            "demo_wall_time_s": demo["wall_time_s"],
            "demo_passed": True,
            "http_assets_and_comparison": "passed",
            "browser_workflow": "passed" if args.browser else "not requested",
        }
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
