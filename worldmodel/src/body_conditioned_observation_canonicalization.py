"""Explicit frame, unit, and clock canonicalization for structured observations."""
from __future__ import annotations
import copy, math
from typing import Any, Mapping
import numpy as np
from .body_conditioned_observation_ingress import UNITS,create_structured_observation_envelope
from .contracts import ContractValidationError

RAW_SCHEMA="worldmodel.body-conditioned-provider-observation.v1"
REQUEST_SCHEMA="worldmodel.body-conditioned-observation-canonicalization.v1"
UNIT_FACTORS={"length":{"m":1.0,"cm":0.01,"mm":0.001},"angle":{"rad":1.0,"deg":math.pi/180},"time":{"ns":1.0,"us":1e3,"ms":1e6,"s":1e9},"linear_velocity":{"m/s":1.0,"cm/s":0.01,"mm/s":0.001},"angular_velocity":{"rad/s":1.0,"deg/s":math.pi/180},"mass":{"kg":1.0,"g":0.001},"inertia":{"kg*m^2":1.0,"g*cm^2":1e-7},"force":{"N":1.0,"kN":1000.0},"torque":{"N*m":1.0,"N*cm":0.01}}
def fail(c:bool,m:str)->None:
 if c:raise ContractValidationError(m)
def finite(v:Any,n:int,name:str)->np.ndarray:
 fail(not isinstance(v,list) or len(v)!=n,name+" shape differs");a=np.asarray(v,dtype=np.float64);fail(not np.isfinite(a).all(),name+" is nonfinite");return a
def quat(v:Any,name:str)->np.ndarray:
 q=finite(v,4,name);n=float(np.linalg.norm(q));fail(abs(n-1)>1e-6,name+" is not unit");return q/n
def qmul(a:np.ndarray,b:np.ndarray)->np.ndarray:
 x1,y1,z1,w1=a;x2,y2,z2,w2=b;return np.asarray([w1*x2+x1*w2+y1*z2-z1*y2,w1*y2-x1*z2+y1*w2+z1*x2,w1*z2+x1*y2-y1*x2+z1*w2,w1*w2-x1*x2-y1*y2-z1*z2])
def matrix(q:np.ndarray)->np.ndarray:
 x,y,z,w=q;return np.asarray([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def factor(units:Mapping[str,str],kind:str)->float:
 fail(kind not in units or units[kind] not in UNIT_FACTORS[kind],"unsupported "+kind+" unit");return UNIT_FACTORS[kind][units[kind]]
def canonicalize_provider_observation(request:Mapping[str,Any])->dict[str,Any]:
 fail(not isinstance(request,Mapping) or set(request)!={"schema","raw","transform","clock","target_frame_id"} or request["schema"]!=REQUEST_SCHEMA,"canonicalization request differs");raw=request["raw"];fail(not isinstance(raw,Mapping) or raw.get("schema")!=RAW_SCHEMA,"raw provider observation differs");base={k:copy.deepcopy(v) for k,v in raw.items() if k!="schema"};fail(set(base)!={"identity","units","sources","observations","snapshot","authority"},"raw observation fields differ")
 units=base["units"];fail(not isinstance(units,Mapping) or set(units)!=set(UNIT_FACTORS),"raw unit declarations differ");lf=factor(units,"length");af=factor(units,"angle");tf=factor(units,"time");lvf=factor(units,"linear_velocity");avf=factor(units,"angular_velocity");mf=factor(units,"mass");inf=factor(units,"inertia");ff=factor(units,"force");torquef=factor(units,"torque")
 tr=request["transform"];fail(not isinstance(tr,Mapping) or set(tr)!={"source_frame_id","target_frame_id","translation_m","rotation_xyzw"} or tr["target_frame_id"]!=request["target_frame_id"],"frame transform differs");translation=finite(tr["translation_m"],3,"translation");rotation=quat(tr["rotation_xyzw"],"frame rotation");R=matrix(rotation)
 clock=request["clock"];fail(not isinstance(clock,Mapping) or set(clock)!={"source_time_unit","reference_source_time","offset_ns","drift_ppm","maximum_abs_drift_ppm"},"clock model differs");fail(clock["source_time_unit"]!=units["time"],"clock/unit mismatch");ref=clock["reference_source_time"];offset=clock["offset_ns"];drift=clock["drift_ppm"];bound=clock["maximum_abs_drift_ppm"]
 for v,n in ((ref,"reference time"),(offset,"clock offset"),(drift,"clock drift"),(bound,"clock bound")):fail(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v),n+" invalid")
 fail(bound<0 or abs(drift)>bound,"clock drift exceeds bound")
 def time(raw_time:Any)->int:
  fail(isinstance(raw_time,bool) or not isinstance(raw_time,(int,float)) or not math.isfinite(raw_time),"raw time invalid");value=(raw_time-ref)*tf*(1+drift*1e-6)+ref*tf+offset;rounded=round(value);fail(abs(value-rounded)>1e-6 or rounded<0,"corrected time is not exact nonnegative ns");return int(rounded)
 identity=base["identity"];fail(identity["frame_id"]!=tr["source_frame_id"],"identity source frame differs");identity["frame_id"]=request["target_frame_id"];identity["timestamp_ns"]=time(identity["timestamp_ns"])
 for source in base["sources"]:fail(source["frame_id"]!=tr["source_frame_id"],"source frame differs");source["frame_id"]=request["target_frame_id"];source["timestamp_ns"]=time(source["timestamp_ns"])
 for e in base["observations"]["entities"]:
  if e["pose"] is None:continue
  e["pose"]["position_m"]=(R@(finite(e["pose"]["position_m"],3,"position")*lf)+translation).tolist();e["pose"]["orientation_xyzw"]=(qmul(rotation,quat(e["pose"]["orientation_xyzw"],"orientation"))/np.linalg.norm(qmul(rotation,quat(e["pose"]["orientation_xyzw"],"orientation")))).tolist();e["twist"]["linear_m_s"]=(R@(finite(e["twist"]["linear_m_s"],3,"linear velocity")*lvf)).tolist();e["twist"]["angular_rad_s"]=(R@(finite(e["twist"]["angular_rad_s"],3,"angular velocity")*avf)).tolist();e["physical"]["mass_kg"]*=mf;e["physical"]["inertia_diagonal_kg_m2"]=(finite(e["physical"]["inertia_diagonal_kg_m2"],3,"inertia")*inf).tolist()
  u=e["uncertainty"]
  for key,scale in (("position_variance_m2",lf),("orientation_variance_rad2",af),("linear_velocity_variance_m2_s2",lvf),("angular_velocity_variance_rad2_s2",avf)):u[key]=((R*R)@(finite(u[key],3,key)*(scale*scale))).tolist()
 for j in base["observations"]["joints"]:
  linear=j["joint_type"]=="prismatic";j["position"]*=lf if linear else af;j["velocity"]*=lvf if linear else avf;j["effort"]*=ff if linear else torquef;j["axis"]=(R@finite(j["axis"],3,"joint axis")).tolist()
 for c in base["observations"]["contacts"]:c["point_m"]=(R@(finite(c["point_m"],3,"contact point")*lf)+translation).tolist();c["normal_unit"]=(R@finite(c["normal_unit"],3,"normal")).tolist();c["normal_force_n"]*=ff;c["tangent_force_n"]*=ff
 for g in base["observations"]["goals"]:
  if g["target_units"]==units["length"] and len(g["target"])==3:g["target"]=(R@(finite(g["target"],3,"goal")*lf)+translation).tolist();g["target_units"]="m";g["target_frame_id"]=request["target_frame_id"]
 base["schema"]="worldmodel.body-conditioned-structured-observation.v1";base["units"]=UNITS
 return create_structured_observation_envelope(base)
