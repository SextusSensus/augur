from __future__ import annotations

import hashlib,json,math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical

GATE1_IDENTITY="fe992f84423ab503419096ebe56cf3b4c0fef0bd55959309e2be34eb8a970c47"

class ValidatedIntervalKernelError(ValueError):pass

def down(x:float)->float:
 if not math.isfinite(x):raise ValidatedIntervalKernelError("nonfinite bound")
 return math.nextafter(x,-math.inf)
def up(x:float)->float:
 if not math.isfinite(x):raise ValidatedIntervalKernelError("nonfinite bound")
 return math.nextafter(x,math.inf)

@dataclass(frozen=True)
class Interval:
 lower:float
 upper:float
 def __post_init__(self):
  if not math.isfinite(self.lower) or not math.isfinite(self.upper) or self.lower>self.upper:raise ValidatedIntervalKernelError("invalid interval")
 def add(self,o:"Interval")->"Interval":return Interval(down(self.lower+o.lower),up(self.upper+o.upper))
 def sub(self,o:"Interval")->"Interval":return Interval(down(self.lower-o.upper),up(self.upper-o.lower))
 def mul(self,o:"Interval")->"Interval":
  v=(self.lower*o.lower,self.lower*o.upper,self.upper*o.lower,self.upper*o.upper);return Interval(down(min(v)),up(max(v)))
 def square(self)->"Interval":
  lo=0. if self.lower<=0<=self.upper else min(self.lower*self.lower,self.upper*self.upper);hi=max(self.lower*self.lower,self.upper*self.upper);return Interval(down(lo),up(hi))
 def reciprocal(self)->"Interval":
  if self.lower<=0<=self.upper:raise ValidatedIntervalKernelError("division by zero interval")
  return Interval(down(min(1./self.lower,1./self.upper)),up(max(1./self.lower,1./self.upper)))
 def div(self,o:"Interval")->"Interval":return self.mul(o.reciprocal())
 def sqrt(self)->"Interval":
  if self.lower<0:raise ValidatedIntervalKernelError("sqrt negative interval")
  return Interval(down(math.sqrt(self.lower)),up(math.sqrt(self.upper)))
 def hull(self,o:"Interval")->"Interval":return Interval(min(self.lower,o.lower),max(self.upper,o.upper))
 def intersect(self,o:"Interval")->"Interval":
  lo=max(self.lower,o.lower);hi=min(self.upper,o.upper)
  if lo>hi:raise ValidatedIntervalKernelError("empty intersection")
  return Interval(lo,hi)
 def contains(self,x:float)->bool:return math.isfinite(x) and self.lower<=x<=self.upper
 def as_list(self):return [self.lower,self.upper]

@dataclass(frozen=True)
class AffineForm:
 center:float
 coefficients:tuple[tuple[str,float],...]
 remainder:Interval
 def __post_init__(self):
  if not math.isfinite(self.center) or any(not n or not math.isfinite(v) for n,v in self.coefficients) or tuple(sorted(self.coefficients))!=self.coefficients or len({n for n,_ in self.coefficients})!=len(self.coefficients):raise ValidatedIntervalKernelError("invalid affine form")
 @staticmethod
 def symbol(name:str,lower:float,upper:float)->"AffineForm":
  if not name or not math.isfinite(lower) or not math.isfinite(upper) or lower>=upper:raise ValidatedIntervalKernelError("invalid symbol")
  c=(lower+upper)/2.;a=(upper-lower)/2.;return AffineForm(c,((name,a),),Interval(0.,0.))
 @staticmethod
 def constant(value:float)->"AffineForm":return AffineForm(float(value),(),Interval(0.,0.))
 def interval(self)->Interval:
  radius=sum(abs(v) for _,v in self.coefficients);return Interval(down(self.center-radius+self.remainder.lower),up(self.center+radius+self.remainder.upper))
 def _map(self):return dict(self.coefficients)
 def add(self,o:"AffineForm")->"AffineForm":
  a=self._map();
  for n,v in o.coefficients:a[n]=a.get(n,0.)+v
  a={n:v for n,v in a.items() if v!=0.};return AffineForm(self.center+o.center,tuple(sorted(a.items())),self.remainder.add(o.remainder))
 def sub(self,o:"AffineForm")->"AffineForm":return self.add(o.scale(-1.))
 def scale(self,s:float)->"AffineForm":
  if not math.isfinite(s):raise ValidatedIntervalKernelError("nonfinite scale")
  rem=Interval(down(min(s*self.remainder.lower,s*self.remainder.upper)),up(max(s*self.remainder.lower,s*self.remainder.upper)));return AffineForm(self.center*s,tuple((n,v*s) for n,v in self.coefficients),rem)
 def _fit(self,center:float,coefficients:dict[str,float],target:Interval)->"AffineForm":
  radius=sum(abs(v) for v in coefficients.values());linear=Interval(down(center-radius),up(center+radius));rem=Interval(down(target.lower-linear.lower),up(target.upper-linear.upper));return AffineForm(center,tuple(sorted((n,v) for n,v in coefficients.items() if v!=0.)),rem)
 def mul(self,o:"AffineForm")->"AffineForm":
  a=self._map();b=o._map();names=set(a)|set(b);coeff={n:self.center*b.get(n,0.)+o.center*a.get(n,0.) for n in names};return self._fit(self.center*o.center,coeff,self.interval().mul(o.interval()))
 def square(self)->"AffineForm":
  coeff={n:2.*self.center*v for n,v in self.coefficients};return self._fit(self.center*self.center,coeff,self.interval().square())
 def reciprocal(self)->"AffineForm":
  target=self.interval().reciprocal();coeff={n:-v/(self.center*self.center) for n,v in self.coefficients};return self._fit(1./self.center,coeff,target)
 def div(self,o:"AffineForm")->"AffineForm":return self.mul(o.reciprocal())
 def sqrt(self)->"AffineForm":
  target=self.interval().sqrt()
  if self.center<=0: return self._fit(math.sqrt(max(0.,self.center)),{},target)
  coeff={n:v/(2.*math.sqrt(self.center)) for n,v in self.coefficients};return self._fit(math.sqrt(self.center),coeff,target)
 def split_symbol(self,name:str)->tuple["AffineForm","AffineForm"]:
  m=self._map()
  if name not in m:raise ValidatedIntervalKernelError("unknown split symbol")
  a=m[name];half=a/2.;rest={n:v for n,v in m.items() if n!=name};left=dict(rest);right=dict(rest);left[name]=half;right[name]=half
  return (AffineForm(self.center-half,tuple(sorted(left.items())),self.remainder),AffineForm(self.center+half,tuple(sorted(right.items())),self.remainder))
 def evaluate(self,noise:dict[str,float],remainder_value:float=0.)->float:
  if any(n not in noise or not math.isfinite(noise[n]) or abs(noise[n])>1 for n,_ in self.coefficients) or not self.remainder.contains(remainder_value):raise ValidatedIntervalKernelError("evaluation outside domain")
  return self.center+sum(v*noise[n] for n,v in self.coefficients)+remainder_value

def _load(path:Path)->dict[str,Any]:
 v=json.loads(path.read_text());
 if not isinstance(v,dict):raise ValidatedIntervalKernelError("JSON root differs")
 return v
def _verified_gate1(path:Path)->dict[str,Any]:
 v=_load(path);u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round653.continuous-hybrid-reachability-contract-evidence.v1" or v.get("gate")!=1 or v.get("status")!="pass" or v.get("checks_passed")!=16 or stored!=GATE1_IDENTITY or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("physical_execution_authorized") is not False:raise ValidatedIntervalKernelError("Gate 1 evidence differs")
 return v
def compile_validated_interval_dependency_kernel(gate1_path:Path,policy_path:Path)->dict[str,Any]:
 _verified_gate1(gate1_path);q=_load(policy_path);expected={"schema":"worldmodel.validated-interval-dependency-kernel-policy.v1","policy_id":"round653-outward-rounded-named-affine-kernel","gate_1_evidence_identity":GATE1_IDENTITY,"rounding":"binary64_nextafter_outward_each_bound","representation":"named_affine_linear_part_plus_interval_remainder","required_operations":["add","subtract","multiply","square","reciprocal","divide","sqrt","hull","intersect","split_symbol"],"domain_policy":{"nonfinite_input":"refuse","division_by_zero_interval":"refuse","sqrt_negative_interval":"refuse"},"dependency_policy":{"same_symbol_cancellation_preserved":True,"symbols_sorted_canonically":True,"split_reuses_symbol_identity":True},"modalities":{"image_input":False,"image_output":False,"video_input":False,"video_output":False},"authority":AUTHORITY}
 if q!=expected:raise ValidatedIntervalKernelError("kernel policy differs")
 x=AffineForm.symbol("x",-2.,3.);y=AffineForm.symbol("y",4.,5.);cancel=x.sub(x);product=x.mul(y);square=x.square();quotient=y.div(AffineForm.symbol("positive",2.,4.));root=y.sqrt();left,right=x.split_symbol("x")
 diagnostics={"x_interval":x.interval().as_list(),"same_symbol_cancellation_interval":cancel.interval().as_list(),"product_interval":product.interval().as_list(),"square_interval":square.interval().as_list(),"quotient_interval":quotient.interval().as_list(),"sqrt_interval":root.interval().as_list(),"split_parent_interval":x.interval().as_list(),"split_left_interval":left.interval().as_list(),"split_right_interval":right.interval().as_list(),"preserved_symbols":sorted({n for form in (product,quotient,root,left,right) for n,_ in form.coefficients})}
 result={"schema":"worldmodel.validated-interval-dependency-kernel-certificate.v1","status":"kernel_materialized","gate_1_evidence_identity":GATE1_IDENTITY,"policy_id":q["policy_id"],"operation_count":len(q["required_operations"]),"diagnostics":diagnostics,"outward_rounding_executed":True,"named_dependency_tracking_executed":True,"continuous_reachability_executed":False,"continuous_containment_claimed":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};result["validated_interval_dependency_kernel_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
