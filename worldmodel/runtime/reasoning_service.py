"""JSON-lines consequence-query facade over the verified independent runtime."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

PROTOCOL = "worldmodel-reasoning-jsonl/1.0"
BACKEND_PROTOCOL = "worldmodel-runtime-jsonl/1.0"
SAFETY_OWNER = "independent-runtime-safety-controller"

backend: subprocess.Popen[str] | None = None
trace: list[dict[str, Any]] = []
trace_head = "0" * 64


def respond(payload: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(payload, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def backend_request(payload: dict[str, Any]) -> dict[str, Any]:
    if backend is None or backend.stdin is None or backend.stdout is None:
        raise ValueError("reasoning backend is unavailable")
    backend.stdin.write(json.dumps(payload) + "\n");backend.stdin.flush()
    line = backend.stdout.readline()
    if not line: raise ValueError("reasoning backend terminated")
    result = json.loads(line)
    if result.get("ok") is not True: raise ValueError(result.get("error", "backend request failed"))
    return result


def log_event(kind: str, fields: dict[str, Any]) -> str:
    global trace_head
    event = {"sequence": len(trace), "kind": kind, **fields, "previous_hash": trace_head}
    digest = hashlib.sha256(json.dumps(event, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    event["event_hash"] = digest;trace_head = digest;trace.append(event)
    return digest


def exact_keys(request: dict[str, Any], required: set[str], optional: set[str] | None = None) -> None:
    optional = optional or set();keys = set(request)
    if not required <= keys or keys - required - optional:
        raise ValueError(f"request fields differ from protocol: required={sorted(required)} optional={sorted(optional)}")


for line in sys.stdin:
    try:
        request = json.loads(line)
        if not isinstance(request, dict): raise ValueError("request must be an object")
        operation = request.get("op")
        if operation == "init":
            exact_keys(request, {"op", "protocol", "package_directory"}, {"latency_budget_ms"})
            if request["protocol"] != PROTOCOL: raise ValueError("protocol mismatch")
            if backend is not None: raise ValueError("service already initialized")
            script = Path(__file__).with_name("independent_runtime.py")
            backend = subprocess.Popen([sys.executable, str(script)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
            result = backend_request({"op":"init","protocol":BACKEND_PROTOCOL,"package_directory":request["package_directory"],"deployment_target":"virtual","safety_owner":SAFETY_OWNER,"mode":"shadow","latency_budget_ms":request.get("latency_budget_ms",20.0)})
            digest = log_event("service_initialized", {"run_id": result["run_id"], "protocol": PROTOCOL})
            respond({"ok":True,"protocol":PROTOCOL,"run_id":result["run_id"],"advisory_only":True,"hardware_eligible":False,"trace_hash":digest})
        elif operation == "consequence_query":
            exact_keys(request, {"op","query_id","task_family","state","goal_position_m","embodiment","environment","candidates"})
            if not isinstance(request["query_id"],str) or not request["query_id"]: raise ValueError("query_id must be non-empty")
            result = backend_request({**request,"op":"evaluate_candidates"})
            digest = log_event("consequence_query", {"query_id":request["query_id"],"candidate_count":len(result["records"]),"backend_telemetry_hash":result["telemetry_hash"]})
            respond({"ok":True,"query_id":request["query_id"],"records":result["records"],"latency_ms":result["latency_ms"],"advisory_only":True,"trace_hash":digest})
        elif operation == "trace":
            exact_keys(request,{"op"});respond({"ok":True,"events":trace,"chain_head":trace_head})
        elif operation == "shutdown":
            exact_keys(request,{"op"})
            if backend is not None: backend_request({"op":"shutdown"});backend.wait(timeout=5)
            log_event("service_shutdown",{});respond({"ok":True,"status":"shutdown"});break
        else: raise ValueError(f"unknown operation {operation!r}")
    except Exception as error:
        respond({"ok":False,"error":f"{type(error).__name__}: {error}"})
