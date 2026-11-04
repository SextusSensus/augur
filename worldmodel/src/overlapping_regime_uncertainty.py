"""Overlapping observable regime scores and conservative bound composition."""
from __future__ import annotations
import math
from typing import Mapping
from .contracts import ContractValidationError
from .observable_regime_inference import validate as validate_classifier
from .regime_conditional_covariance import REGIMES
def _sigmoid(x):return 1/(1+math.exp(-max(-60,min(60,x))))
def infer_scores(classifier,features):
 m=validate_classifier(classifier)
 if not isinstance(features,Mapping) or set(features)!={"contact_probability","object_speed_m_s","workspace_margin_m","uncertainty"}:raise ContractValidationError("overlapping regime features invalid")
 try:cp=float(features["contact_probability"]);speed=float(features["object_speed_m_s"]);margin=float(features["workspace_margin_m"]);u=features["uncertainty"];uc=max(float(u["contact_probability"]),.02);us=max(float(u["speed_m_s"]),.02);um=max(float(u["margin_m"]),.01)
 except (KeyError,TypeError,ValueError) as exc:raise ContractValidationError("overlapping regime features invalid") from exc
 if not all(math.isfinite(x) for x in (cp,speed,margin,uc,us,um)) or not 0<=cp<=1 or speed<0 or margin<0:raise ContractValidationError("overlapping regime values invalid")
 t=m["thresholds"];contact=_sigmoid((cp-t["contact_probability"])/uc);low=_sigmoid((t["low_speed_m_s"]-speed)/us);high=_sigmoid((speed-t["high_speed_m_s"])/us);boundary=_sigmoid((t["boundary_margin_m"]-margin)/um);scores={"contact":contact,"low_speed":low,"high_speed":high,"near_boundary":boundary,"non_contact":max(0,min(1,(1-contact)*(1-boundary)*(1-max(low,high))))};return {"scores":scores,"plausible_regimes":sorted(r for r,p in scores.items() if p>=.1),"score_semantics":"analytical-logistic-plausibility-not-calibrated-probability"}
def compose_bound(inference,regime_bounds,minimum_score=.1):
 if not isinstance(inference,Mapping) or set(inference)!={"scores","plausible_regimes","score_semantics"} or not isinstance(regime_bounds,Mapping) or set(regime_bounds)!=set(REGIMES) or any(not isinstance(v,(int,float)) or isinstance(v,bool) or not math.isfinite(v) or v<0 for v in regime_bounds.values()) or minimum_score!=.1:raise ContractValidationError("overlapping bound contract invalid")
 plausible=[r for r,p in inference["scores"].items() if p>=minimum_score]
 if not plausible:return {"disposition":"abstain_no_plausible_regime","bound":None,"governing_regimes":[]}
 b=max(regime_bounds[r] for r in plausible);return {"disposition":"bounded","bound":b,"governing_regimes":sorted(r for r in plausible if regime_bounds[r]==b),"plausible_regimes":sorted(plausible),"composition":"maximum-not-probability-average"}
__all__=["compose_bound","infer_scores"]
