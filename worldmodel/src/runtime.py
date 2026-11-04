"""Client adapter for the process-isolated deployment runtime."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Mapping

from .contracts import ContractValidationError

RUNTIME_PROTOCOL = "worldmodel-runtime-jsonl/1.0"
RUNTIME_SAFETY_OWNER = "independent-runtime-safety-controller"


class RuntimeProcessClient:
    def __init__(self, script: Path) -> None:
        self.script = script.resolve(); self.process: subprocess.Popen[str] | None = None
        if not self.script.is_file(): raise ContractValidationError("runtime script does not exist")

    def start(self, package: Path, *, mode: str, latency_budget_ms: float = 20.0) -> dict[str, Any]:
        if self.process is not None: raise ContractValidationError("runtime already started")
        self.process = subprocess.Popen([sys.executable, str(self.script)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
        try:
            return self.request({"op": "init", "protocol": RUNTIME_PROTOCOL, "package_directory": str(package.resolve()), "deployment_target": "virtual", "safety_owner": RUNTIME_SAFETY_OWNER, "mode": mode, "latency_budget_ms": latency_budget_ms})
        except Exception:
            self.close(force=True); raise

    def request(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        if self.process is None or self.process.stdin is None or self.process.stdout is None: raise ContractValidationError("runtime process unavailable")
        self.process.stdin.write(json.dumps(payload)+"\n"); self.process.stdin.flush(); line = self.process.stdout.readline()
        if not line:
            stderr = self.process.stderr.read() if self.process.stderr else ""
            raise ContractValidationError(f"runtime terminated: {stderr}")
        response = json.loads(line)
        if response.get("ok") is not True: raise ContractValidationError(f"runtime error: {response.get('error')}")
        return response

    def close(self, *, force: bool = False) -> None:
        if self.process is None: return
        try:
            if not force: self.request({"op": "shutdown"})
        finally:
            if force and self.process.poll() is None: self.process.terminate()
            self.process.wait(timeout=5); self.process = None


__all__ = ["RUNTIME_PROTOCOL", "RUNTIME_SAFETY_OWNER", "RuntimeProcessClient"]
