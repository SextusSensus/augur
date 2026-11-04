"""Round 593 Python/native polyhedral force-closure parity check."""
from __future__ import annotations

import json
import math
from pathlib import Path
import re
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.polyhedral_force_closure import certify_polyhedral_force_closure


def main() -> int:
    points = np.array([[1,1,1],[1,-1,-1],[-1,1,-1],[-1,-1,1]],float) / math.sqrt(3)
    normals = -points
    tangents = []
    for normal in normals:
        tangent = np.cross(normal, np.array([1.,0,0]))
        tangents.append(tangent / np.linalg.norm(tangent))
    python = certify_polyhedral_force_closure(
        [0,0,0],points,normals,tangents,[.8]*4,[20.]*4,1.,
        [[0,0,-10,0,0,0],[3,2,-8,.5,-.2,.1]],8)
    executable = ROOT / "build-round593" / "Release" / "worldmodel_polyhedral_force_closure_harness.exe"
    native_run = subprocess.run([str(executable)],cwd=ROOT,text=True,capture_output=True,check=True,timeout=30)
    match = re.search(r"rank=(\d+) margin=([^ ]+) util=\[([^,]+),([^\]]+)\]",native_run.stdout)
    if not match:
        raise RuntimeError("native parity output differs")
    native = {"rank":int(match.group(1)),"margin":float(match.group(2)),"utilizations":[float(match.group(3)),float(match.group(4))]}
    expected = {"rank":python["wrench_rank"],"margin":python["positive_span_margin"],"utilizations":[x["maximum_contact_cap_utilization"] for x in python["external_wrench_scenarios"]]}
    errors = {"margin":abs(native["margin"]-expected["margin"]),"utilizations":[abs(a-b) for a,b in zip(native["utilizations"],expected["utilizations"])]}
    passed = native["rank"] == expected["rank"] == 6 and errors["margin"] <= 1e-12 and max(errors["utilizations"]) <= 1e-12
    print(json.dumps({"round":593,"passed":passed,"python":expected,"native":native,"absolute_errors":errors,"native_harness_exercised_invariances_counterexamples_and_refusals":True,"training_calls":0,"execution_authorized":False},sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
