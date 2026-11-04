"""Capability-only reference backend. It never executes training."""
from __future__ import annotations
import json,sys
DESCRIPTION={
 "schema_version":"worldmodel-training-backend-description/1.0","backend_id":"reference-local-structured","backend_version":"1.0.0","protocol":"stdio-json-lines/1.0",
 "recipes":[{"id":"hybrid-analytic-residual","version":"1.0.0"},{"id":"learned-physical-transition","version":"1.0.0"}],
 "compute_profiles":["cpu","single-gpu"],"phases":["fit","selection","calibration"],"checkpoint_format":"safe-json-state/1.0","resume_supported":True,"finite_metrics_required":True,
 "authority":{"trained":False,"evaluated":False,"simulation_eligible":False,"hardware_approved":False,"execution_authorized":False},"execution_available":False}
def main()->int:
 if sys.argv[1:]==["--describe"]:print(json.dumps(DESCRIPTION,separators=(",",":"),sort_keys=True));return 0
 print(json.dumps({"error":"reference backend is capability-only; execution unavailable"}),file=sys.stderr);return 64
if __name__=="__main__":raise SystemExit(main())
