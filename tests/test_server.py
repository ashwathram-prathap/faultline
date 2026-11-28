import json
import threading
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from faultline.cases import demo_case
from faultline.server import BusyError, Jobs, Server, validate_request


@pytest.fixture
def service():
    with Server(port=0) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        yield f"http://127.0.0.1:{server.server_port}"
        server.shutdown()
        thread.join()


def request(base, path, data=None, **headers):
    encoded = json.dumps(data).encode() if data is not None else None
    if data is not None:
        headers.setdefault("Content-Type", "application/json")
    req = Request(base + path, encoded, headers)
    try:
        with urlopen(req, timeout=10) as response:
            return response.status, response.read(), response.headers
    except HTTPError as exc:
        return exc.code, exc.read(), exc.headers


def wait_job(base, identifier):
    for _ in range(100):
        _, body, _ = request(base, f"/api/jobs/{identifier}")
        result = json.loads(body)
        if result["status"] != "running":
            return result
        time.sleep(0.03)
    pytest.fail("job did not finish")


def test_assets_validation_and_origin(service):
    for path, content in [
        ("/", b"FAULTLINE"),
        ("/app.js", b"function draw"),
        ("/style.css", b"@media"),
        ("/api/health", b"version"),
    ]:
        status, body, headers = request(service, path)
        assert status == 200 and content in body
        assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]
    assert request(service, "/../../pyproject.toml")[0] == 404
    assert request(service, "/%2e%2e/pyproject.toml")[0] == 404
    assert request(service, "/api/health", Host="evil.example")[0] == 403
    assert request(service, "/api/jobs", {"action": "run"}, Origin="https://evil.example")[0] == 403
    for data in [
        {"action": "shell"},
        {"action": "run", "params": {"path": "/tmp"}},
        {"action": "campaign", "params": {"count": 65}},
        {"action": "campaign", "params": {"seed": True}},
        {"action": "reduce", "params": {"max_seconds": float("nan")}},
    ]:
        assert request(service, "/api/jobs", data)[0] == 400
    custom = demo_case().to_dict()
    custom["scenario"]["controller"]["name"] = "cautious"
    assert request(service, "/api/jobs", {"action": "run", "case": custom})[0] == 400
    assert (
        request(service, "/api/jobs", {"action": "run"}, **{"Content-Type": "text/plain"})[0] == 400
    )


def test_http_execution_and_reduce_error(service):
    status, body, _ = request(service, "/api/jobs", {"action": "compare"})
    assert status == 202
    job = wait_job(service, json.loads(body)["id"])
    assert job["status"] == "done"
    assert job["result"]["results"]["baseline"]["outcome"] == "collision"
    assert job["result"]["results"]["robust"]["outcome"] == "completed"
    case = demo_case().to_dict()
    case["scenario"]["faults"] = []
    _, body, _ = request(service, "/api/jobs", {"action": "reduce", "case": case})
    job = wait_job(service, json.loads(body)["id"])
    assert job["status"] == "error" and "requires" in job["error"]
    assert request(service, "/api/jobs/missing")[0] == 404


def test_busy_cancel_and_retention(monkeypatch):
    # Hold the worker at a real cancellation boundary to make busy checks race-free.
    import faultline.server as module
    from faultline.runner import CancelledError

    entered = threading.Event()

    def slow(*args, **kwargs):
        entered.set()
        cancel = args[4]
        while not cancel():
            time.sleep(0.001)
        raise CancelledError

    monkeypatch.setattr(module, "campaign", slow)
    jobs = Jobs()
    identifier = jobs.submit(validate_request({"action": "campaign"}))
    assert entered.wait(1)
    with pytest.raises(BusyError):
        jobs.submit(validate_request({"action": "run"}))
    assert jobs.cancel(identifier)
    for _ in range(100):
        if jobs.get(identifier)["status"] == "cancelled":
            break
        time.sleep(0.005)
    assert jobs.get(identifier)["status"] == "cancelled"
    assert not jobs.cancel("missing")
    for _ in range(9):
        identifier = jobs.submit(validate_request({"action": "campaign"}))
        jobs.cancel(identifier)
        for _ in range(100):
            if jobs.get(identifier)["status"] != "running":
                break
            time.sleep(0.005)
    assert len(jobs.items) == 8


def test_loopback_startup_never_waits_for_reverse_dns(monkeypatch):
    import socket

    def unavailable_dns(*args):
        pytest.fail("loopback startup must not depend on reverse DNS")

    monkeypatch.setattr(socket, "getfqdn", unavailable_dns)
    with Server("localhost", 0) as server:
        assert server.server_name == "127.0.0.1"
        assert server.server_port > 0
