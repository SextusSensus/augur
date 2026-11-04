"""Finite-population calibration statistics for contact-work forecasts."""
from __future__ import annotations
import math
import numpy as np
from .contracts import ContractValidationError

def required_remaining_factor(actual_sweeps,raw_sweeps,pilot_sweeps):
 if actual_sweeps<=pilot_sweeps:return 0.
 if raw_sweeps is None or not np.isfinite(raw_sweeps)or raw_sweeps<=pilot_sweeps:return math.inf
 return float((actual_sweeps-pilot_sweeps)/(raw_sweeps-pilot_sweeps))
def upper_order_factor(ratios,alpha=.05):
 values=np.asarray(ratios,float);n=len(values)
 if n==0 or not 0<alpha<1 or np.any(values<0)or not np.isfinite(values).all():raise ContractValidationError("population work ratios differ")
 rank=math.ceil((n+1)*(1-alpha))
 if rank>n:raise ContractValidationError("population calibration cannot resolve requested tail")
 return float(np.sort(values)[rank-1]),rank
def binomial_lower(successes,trials,alpha=.05):
 if isinstance(successes,bool)or isinstance(trials,bool)or not isinstance(successes,int)or not isinstance(trials,int)or trials<=0 or successes<0 or successes>trials or not 0<alpha<1:raise ContractValidationError("binomial bound policy differs")
 if successes==0:return 0.
 def tail(p):return sum(math.comb(trials,i)*p**i*(1-p)**(trials-i)for i in range(successes,trials+1))
 lo,hi=0.,1.
 for _ in range(80):
  mid=(lo+hi)/2
  if tail(mid)<alpha:lo=mid
  else:hi=mid
 return(lo+hi)/2
def binomial_upper(successes,trials,alpha=.05):
 return 1.-binomial_lower(trials-successes,trials,alpha)
__all__=["required_remaining_factor","upper_order_factor","binomial_lower","binomial_upper"]
