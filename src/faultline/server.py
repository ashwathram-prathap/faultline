"""Loopback-only service with one bounded worker and eight retained jobs. Ashwathram."""

from __future__ import annotations

import json
import socket
import threading
import time
import uuid
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from socketserver import TCPServer
from typing import Any
from urllib.parse import urlsplit

from faultline import __version__
from faultline.campaign import campaign, compare
from faultline.cases import MAX_CASE_BYTES, Case, demo_case
from faultline.models import ValidationError, number
from faultline.reducer import reduce
from faultline.runner import CancelledError, run


class BusyError(Exception):
    pass


def validate_request(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict) or set(data) - {"action", "case", "params"}:
        raise ValidationError("request must contain action, optional case and params")
    action = data.get("action")
    if action not in ("run", "nominal", "compare", "reduce", "campaign"):
        raise ValidationError("unknown action; use run, nominal, compare, reduce or campaign")
    case = Case.from_dict(data["case"]) if "case" in data else demo_case()
    if case.scenario.controller.name not in ("baseline", "robust"):
        raise ValidationError("HTTP supports built-in baseline and robust controllers only")
    params = data.get("params", {})
    allowed = (
        {"seed", "count", "kind", "target"}
        if action == "campaign"
        else ({"max_evaluations", "max_seconds"} if action == "reduce" else set())
    )
    if not isinstance(params, dict) or set(params) - allowed:
        raise ValidationError("unknown parameters for this action")
    if action == "campaign":
        count, seed = params.get("count", 8), params.get("seed", 21)
        if type(count) is not int or not 1 <= count <= 64:
            raise ValidationError("campaign count must be an integer from 1 to 64")
        if type(seed) is not int or not 0 <= seed <= 2**32 - count:
            raise ValidationError("campaign seed outside supported range")
        if params.get("kind", "delay") not in ("delay", "dropout", "bias"):
            raise ValidationError("unknown fault kind")
        if params.get("target", "range") not in ("range", "odometry"):
            raise ValidationError("unknown sensor target")
    if action == "reduce":
        evaluations = params.get("max_evaluations", 60)
        if type(evaluations) is not int or not 2 <= evaluations <= 300:
            raise ValidationError("max_evaluations must be an integer from 2 to 300")
        number("max_seconds", params.get("max_seconds", 15), 0.05, 60)
    return {"action": action, "case": case, "params": params}


class Jobs:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.items: dict[str, dict[str, Any]] = {}
        self.active: str | None = None
        self.stop = threading.Event()

    def submit(self, request: dict[str, Any]) -> str:
        with self.lock:
            if self.active:
                raise BusyError(
                    "Another job is running. Wait or cancel it before starting a new one."
                )
            while len(self.items) >= 8:
                del self.items[next(iter(self.items))]
            identifier = uuid.uuid4().hex
            self.items[identifier] = {
                "id": identifier,
                "status": "running",
                "progress": {},
                "result": None,
                "error": None,
            }
            self.active = identifier
            self.stop = threading.Event()
            threading.Thread(
                target=self._execute, args=(identifier, request, self.stop), daemon=True
            ).start()
            return identifier

    def get(self, identifier: str) -> dict[str, Any] | None:
        with self.lock:
            item = self.items.get(identifier)
            return dict(item) if item else None

    def cancel(self, identifier: str) -> bool:
        with self.lock:
            if identifier not in self.items:
                return False
            if identifier == self.active:
                self.stop.set()
            return True

    def _execute(self, identifier: str, request: dict[str, Any], stop: threading.Event) -> None:
        started = time.monotonic()
        action, case, params = request["action"], request["case"], request["params"]
        deadline = 65 if action == "reduce" else 30

        def cancelled() -> bool:
            return stop.is_set() or time.monotonic() - started > deadline

        def progress(value: dict[str, Any]) -> None:
            with self.lock:
                self.items[identifier]["progress"] = value

        result: Any = None
        error = None
        status = "done"
        try:
            if action == "campaign":
                result = campaign(
                    params.get("seed", 21),
                    params.get("count", 8),
                    params.get("kind", "delay"),
                    params.get("target", "range"),
                    cancelled,
                    progress,
                )
            elif action == "reduce":
                result = reduce(case.scenario, cancel=cancelled, progress=progress, **params)
            elif action == "compare":
                result = compare(case.scenario, cancelled)
            else:
                scenario = (
                    replace(case.scenario, faults=()) if action == "nominal" else case.scenario
                )
                execution = run(scenario, cancelled)
                result = {
                    "case": Case.recorded(scenario, execution).to_dict(),
                    "run": execution.to_dict(),
                }
            if cancelled():
                raise CancelledError
        except CancelledError:
            status = "cancelled" if stop.is_set() else "error"
            error = "Job cancelled." if stop.is_set() else "Job exceeded its wall-time limit."
            result = None
        except (ValueError, ValidationError) as exc:
            status, error = "error", str(exc)
        except Exception:
            # Do not return traceback, file paths or internal state through HTTP.
            status, error = "error", "Unexpected execution error; check the scenario and retry."
        with self.lock:
            self.items[identifier].update(
                status=status, error=error, result=result, elapsed_s=time.monotonic() - started
            )
            self.active = None


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 8

    def __init__(self, host: str = "127.0.0.1", port: int = 8741):
        if host not in ("127.0.0.1", "localhost", "::1"):
            raise ValidationError("serve binds only to loopback")
        if type(port) is not int or not 0 <= port <= 65535:
            raise ValidationError("port must be between 0 and 65535")
        if host == "::1":
            self.address_family = socket.AF_INET6
        self.jobs = Jobs()
        super().__init__(("127.0.0.1" if host == "localhost" else host, port), Handler)

    def server_bind(self) -> None:
        # HTTPServer.server_bind calls getfqdn, which can block on unavailable DNS.
        # This loopback-only service already knows its numeric address.
        TCPServer.server_bind(self)
        self.server_name = str(self.server_address[0])
        self.server_port = int(self.server_address[1])

    def server_close(self) -> None:
        self.jobs.stop.set()
        super().server_close()


class Handler(BaseHTTPRequestHandler):
    server: Server

    def setup(self) -> None:
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, format: str, *args: Any) -> None:
        pass

    def reply(self, status: int, body: Any, mime: str = "application/json") -> None:
        data = json.dumps(body, allow_nan=False).encode() if mime == "application/json" else body
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' blob:; "
            "style-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'",
        )
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def trusted(self) -> bool:
        port = self.server.server_port
        allowed = {f"127.0.0.1:{port}", f"localhost:{port}", f"[::1]:{port}"}
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin")
        if host not in allowed or (origin is not None and origin != f"http://{host}"):
            self.reply(403, {"error": "Only same-origin loopback requests are accepted."})
            return False
        return True

    def do_GET(self) -> None:
        if not self.trusted():
            return
        path = urlsplit(self.path).path
        if path == "/api/health":
            self.reply(200, {"version": __version__, "status": "ok"})
        elif path == "/api/demo":
            self.reply(200, demo_case().to_dict())
        elif path.startswith("/api/jobs/"):
            item = self.server.jobs.get(path.removeprefix("/api/jobs/"))
            self.reply(200 if item else 404, item or {"error": "Unknown or expired job."})
        elif path in ("/", "/app.js", "/style.css", "/favicon.svg"):
            name = {
                "/": "index.html",
                "/app.js": "app.js",
                "/style.css": "style.css",
                "/favicon.svg": "favicon.svg",
            }[path]
            mime = {
                "index.html": "text/html; charset=utf-8",
                "app.js": "text/javascript",
                "style.css": "text/css",
                "favicon.svg": "image/svg+xml",
            }[name]
            self.reply(200, files("faultline").joinpath(f"assets/{name}").read_bytes(), mime)
        else:
            self.reply(404, {"error": "Unknown route."})

    def do_POST(self) -> None:
        if not self.trusted():
            return
        try:
            if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                raise ValidationError("Content-Type must be application/json")
            if "Transfer-Encoding" in self.headers:
                raise ValidationError("chunked requests are not supported")
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= MAX_CASE_BYTES:
                raise ValidationError("request must contain 1–128000 bytes")
            data = json.loads(self.rfile.read(length))
            if self.path == "/api/jobs":
                identifier = self.server.jobs.submit(validate_request(data))
                self.reply(202, {"id": identifier})
            elif self.path.startswith("/api/jobs/") and self.path.endswith("/cancel"):
                identifier = self.path[len("/api/jobs/") : -len("/cancel")]
                exists = self.server.jobs.cancel(identifier)
                self.reply(200 if exists else 404, {"cancel_requested": exists})
            else:
                self.reply(404, {"error": "Unknown route."})
        except BusyError as exc:
            self.reply(409, {"error": str(exc)})
        except (ValueError, UnicodeDecodeError, RecursionError, TimeoutError) as exc:
            self.reply(400, {"error": str(exc)})


def serve(host: str = "127.0.0.1", port: int = 8741) -> None:
    with Server(host, port) as server:
        display_host = f"[{host}]" if ":" in host else host
        print(
            f"Faultline {__version__}: http://{display_host}:{server.server_port} (Ctrl-C to stop)",
            flush=True,
        )
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
