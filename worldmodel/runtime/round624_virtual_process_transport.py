#!/usr/bin/env python3
"""Bounded virtual process transport for Round 624.

The transport never grants authority.  It converts process failures into explicit
fault classifications that the independent gateway must latch.
"""

from __future__ import annotations

import json
import math
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence


@dataclass(frozen=True, slots=True)
class ProcessResult:
    accepted: bool
    fault: str | None
    payload: dict[str, Any] | None
    returncode: int | None
    stdout_bytes: int
    stderr: str


def _finite_tree(value: Any) -> bool:
    if isinstance(value, bool) or value is None or isinstance(value, (str, int)):
        return True
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, list):
        return all(_finite_tree(item) for item in value)
    if isinstance(value, dict):
        return all(isinstance(key, str) and _finite_tree(item) for key, item in value.items())
    return False


def run_bounded_json(
    command: Sequence[str], *, timeout_s: float, maximum_output_bytes: int,
    cwd: Path | None = None,
) -> ProcessResult:
    """Run one virtual worker and classify all untrusted-process failure modes."""
    if timeout_s <= 0 or maximum_output_bytes <= 0 or not command:
        raise ValueError("invalid bounded process configuration")
    try:
        completed = subprocess.run(
            list(command), cwd=cwd, capture_output=True, timeout=timeout_s,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        output = exc.stdout or b""
        return ProcessResult(False, "timeout", None, None, len(output), "")
    except OSError as exc:
        return ProcessResult(False, "crash", None, None, 0, type(exc).__name__)
    stdout = completed.stdout
    stderr = completed.stderr.decode("utf-8", "replace")[:2048]
    if completed.returncode != 0:
        return ProcessResult(False, "crash", None, completed.returncode, len(stdout), stderr)
    if len(stdout) > maximum_output_bytes:
        return ProcessResult(False, "oversized_output", None, completed.returncode, len(stdout), stderr)
    try:
        payload = json.loads(stdout)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return ProcessResult(False, "malformed_output", None, completed.returncode, len(stdout), stderr)
    if not isinstance(payload, dict):
        return ProcessResult(False, "malformed_output", None, completed.returncode, len(stdout), stderr)
    if not _finite_tree(payload):
        return ProcessResult(False, "nonfinite_output", None, completed.returncode, len(stdout), stderr)
    return ProcessResult(True, None, payload, completed.returncode, len(stdout), stderr)


def fault_request(source: str, result: ProcessResult, now_s: float) -> dict[str, Any] | None:
    if result.accepted:
        return None
    fault = "hang" if result.fault == "timeout" else result.fault
    return {"op": "external_fault", "source": source, "fault": fault, "now_s": now_s}


__all__ = ["ProcessResult", "fault_request", "run_bounded_json"]
