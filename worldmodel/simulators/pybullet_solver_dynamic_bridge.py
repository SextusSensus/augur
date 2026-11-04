"""Diagnostic solver-configurable wrapper around the immutable dynamic bridge.

Only the two preregistered solver factors are overridden. The canonical bridge
and its protocol remain unchanged on disk.
"""
from __future__ import annotations
import json,math,os,runpy,sys
from pathlib import Path
import pybullet


def integer_env(name,low,high):
    raw=os.environ.get(name)
    if raw is None:raise RuntimeError(f"{name} is required")
    try:value=int(raw)
    except ValueError as error:raise RuntimeError(f"{name} must be an integer") from error
    if not low<=value<=high:raise RuntimeError(f"{name} must be within [{low}, {high}]")
    return value


ITERATIONS=integer_env("WORLDMODEL_SOLVER_ITERATIONS",1,10000)
CONE_FRICTION=integer_env("WORLDMODEL_CONE_FRICTION",0,1)
original_stdout=sys.stdout


class SolverOutput:
    def write(self,value):
        try:payload=json.loads(value)
        except (json.JSONDecodeError,TypeError):return original_stdout.write(value)
        if isinstance(payload,dict) and payload.get("ok") is True and "api_version" in payload and "fixed_dt_s" in payload:
            payload["solver_configuration"]={"num_solver_iterations":ITERATIONS,"enable_cone_friction":CONE_FRICTION,"deterministic_overlapping_pairs":1,"fixed_time_step_s":float(payload["fixed_dt_s"])};value=json.dumps(payload,sort_keys=True,separators=(",",":"))+"\n"
        return original_stdout.write(value)
    def flush(self):return original_stdout.flush()


original_set=pybullet.setPhysicsEngineParameter
def configured_set(*args,**kwargs):
    kwargs=dict(kwargs);kwargs["numSolverIterations"]=ITERATIONS;kwargs["enableConeFriction"]=CONE_FRICTION;kwargs["deterministicOverlappingPairs"]=1
    return original_set(*args,**kwargs)


sys.stdout=SolverOutput();pybullet.setPhysicsEngineParameter=configured_set
runpy.run_path(str(Path(__file__).with_name("pybullet_dynamic_state_bridge.py")),run_name="__main__")
