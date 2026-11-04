#include "worldmodel_live_temporal_action_feasibility.h"

#include <cassert>
#include <cmath>
#include <cstdlib>
#include <cstring>

#undef assert
#define assert(condition) do { if (!(condition)) std::abort(); } while (false)

namespace {
uint64_t id(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
struct Fixture {
  wm_live_embodiment_action_certificate m{};
  wm_live_proposal_state_revalidation_certificate v{};
  wm_live_prior_action_reference r{};
  wm_live_action_slew_policy p{};
  wm_live_temporal_action_feasibility_request q{};
  Fixture(uint32_t target=WM_ADAPTER_TARGET_ROBOT) {
    m.struct_size=sizeof(m);m.abi_version=199;m.accepted=1;m.status=1;m.materialized=1;
    m.revision=1;m.target_class=target;m.action_dimension=2;m.adapter_conformant=1;
    m.mapping_bijective=1;m.finite_values=1;m.bounds_respected=1;m.proposal_only=1;
    m.evidence_hash=1;m.materialization_id=2;m.provenance_hash=3;m.inference_identity=4;
    m.inference_id=5;m.provider_result_identity=6;m.action_schema_identity=7;
    m.adapter_manifest_identity=8;m.registered_action_schema_identity=9;
    m.adapter_conformance_identity=10;m.interface_identity=11;m.interface_id=12;
    m.embodiment_id=13;m.action_space_id=14;m.target_action_schema_identity=15;
    for(uint32_t i=0;i<2;++i){m.source_coordinate_ids[i]=20+i;m.channel_ids[i]=30+i;
      m.action_kinds[i]=40+i;m.target_units[i]=50+i;m.values[i]=1.0+i;
      m.lower_bounds[i]=-10;m.upper_bounds[i]=10;}
    v.struct_size=sizeof(v);v.abi_version=200;v.accepted=1;v.status=1;v.revalidated=1;
    v.current=1;v.revision=1;v.target_class=target;v.critical_channel_count=1;
    v.evaluated_channel_count=1;v.lineage_valid=1;v.clock_valid=1;v.age_valid=1;
    v.state_drift_valid=1;v.direct_observation_valid=1;v.proposal_only=1;
    v.evidence_hash=61;v.revalidation_id=62;v.provenance_hash=63;
    v.inference_identity=64;v.inference_id=65;v.tensor_identity=66;v.tensor_materialization_id=67;
    v.source_ingress_identity=68;v.source_ingress_id=69;v.source_snapshot_identity=70;
    v.source_snapshot_id=71;v.current_ingress_identity=72;v.current_ingress_id=73;
    v.current_snapshot_identity=74;v.current_snapshot_id=75;v.policy_identity=76;v.policy_id=77;
    v.embodiment_id=13;v.action_space_id=14;v.live_state_identity=78;v.clock_domain_id=79;
    v.source_tick=90;v.current_tick=100;v.age_ticks=10;
    r.struct_size=sizeof(r);r.abi_version=201;r.proposal_only=1;r.revision=1;r.available=1;
    r.target_class=target;r.action_dimension=2;r.evidence_hash=81;r.reference_id=82;
    r.provenance_hash=83;r.sealing_identity=84;r.embodiment_id=13;r.action_space_id=14;
    r.target_action_schema_identity=15;r.clock_domain_id=79;r.reference_tick=90;
    p.struct_size=sizeof(p);p.abi_version=201;p.proposal_only=1;p.revision=1;p.channel_count=2;
    p.evidence_hash=91;p.policy_id=92;p.provenance_hash=93;p.sealing_identity=94;
    p.maximum_reference_age_ticks=20;p.seconds_per_tick=.1;
    for(uint32_t i=0;i<2;++i){r.channel_ids[i]=30+i;r.action_kinds[i]=40+i;
      r.target_units[i]=50+i;r.values[i]=.5+i;p.channels[i].struct_size=sizeof(p.channels[i]);
      p.channels[i].abi_version=201;p.channels[i].action_kind=40+i;
      p.channels[i].target_unit=50+i;p.channels[i].channel_id=30+i;
      p.channels[i].maximum_slew_per_second=.5;}
    bind();
  }
  void bind(){v.materialization_identity=id(&m,sizeof(m));v.materialization_id=m.materialization_id;
    q={};q.struct_size=sizeof(q);q.abi_version=201;q.proposal_only=1;q.revision=1;
    q.evidence_hash=101;q.feasibility_id=102;q.provenance_hash=103;
    q.expected_materialization_identity=id(&m,sizeof(m));q.expected_revalidation_identity=id(&v,sizeof(v));
    q.expected_reference_identity=id(&r,sizeof(r));q.expected_policy_identity=id(&p,sizeof(p));
    q.materialization=&m;q.revalidation=&v;q.reference=&r;q.policy=&p;}
};
wm_live_temporal_action_feasibility_certificate run(Fixture &f,uint32_t expected=0){
  f.bind();wm_live_temporal_action_feasibility_certificate c{};wm_live_temporal_action_feasibility_summary s{};
  const auto rc=wm_evaluate_live_temporal_action_feasibility(&f.q,&c,&s);assert(rc==expected);
  if(!expected){assert(c.accepted==1);assert(!c.controller_authorized&&!c.execution_authorized&&
    !c.safety_authorized&&!c.hardware_approved&&!c.limiter_authorized);assert(s.status==c.status);}
  return c;
}
}
int main(){
  Fixture robot;auto c=run(robot);assert(c.feasible&&c.maximum_slew_ratio==1.0);
  Fixture virt(WM_ADAPTER_TARGET_VIRTUAL);assert(run(virt).feasible);
  Fixture boundary;boundary.r.values[0]=0;boundary.p.channels[0].maximum_slew_per_second=1;assert(run(boundary).feasible);
  Fixture perm;auto t=perm.p.channels[0];perm.p.channels[0]=perm.p.channels[1];perm.p.channels[1]=t;assert(run(perm).feasible);
  Fixture zero;zero.r.reference_tick=100;zero.r.values[0]=zero.m.values[0];zero.r.values[1]=zero.m.values[1];assert(run(zero).feasible);
  Fixture zero_change;zero_change.r.reference_tick=100;assert(run(zero_change).abstention_reason==WM_LIVE_TEMPORAL_ACTION_ABSTAIN_SLEW);
  Fixture slew;slew.m.values[0]=1.01;assert(run(slew).abstention_reason==WM_LIVE_TEMPORAL_ACTION_ABSTAIN_SLEW);
  Fixture stale;stale.r.reference_tick=79;assert(run(stale).abstention_reason==WM_LIVE_TEMPORAL_ACTION_ABSTAIN_STALE);
  Fixture lineage;lineage.r.embodiment_id++;assert(run(lineage).abstention_reason==WM_LIVE_TEMPORAL_ACTION_ABSTAIN_LINEAGE);
  Fixture missing;missing.r.channel_ids[0]=999;assert(run(missing).abstention_reason==WM_LIVE_TEMPORAL_ACTION_ABSTAIN_REFERENCE);
  Fixture reversed;reversed.r.reference_tick=101;assert(run(reversed).abstention_reason==WM_LIVE_TEMPORAL_ACTION_ABSTAIN_LINEAGE);
  Fixture duplicate;duplicate.p.channels[1].channel_id=duplicate.p.channels[0].channel_id;run(duplicate,1);
  Fixture unit;unit.p.channels[0].target_unit++;run(unit,1);
  Fixture nan;nan.p.channels[0].maximum_slew_per_second=NAN;run(nan,1);
  Fixture capacity;capacity.p.channel_count=WM_ADAPTER_MAX_CHANNELS+1;run(capacity,1);
  Fixture trailing;trailing.r.values[2]=1;run(trailing,1);
  Fixture substituted;substituted.q.expected_materialization_identity=1;
  wm_live_temporal_action_feasibility_certificate oc{};wm_live_temporal_action_feasibility_summary os{};
  assert(wm_evaluate_live_temporal_action_feasibility(&substituted.q,&oc,&os)==1);
  Fixture deterministic;auto a=run(deterministic),b=run(deterministic);assert(!std::memcmp(&a,&b,sizeof(a)));
  Fixture aliases;aliases.bind();assert(wm_evaluate_live_temporal_action_feasibility(&aliases.q,&oc,
    reinterpret_cast<wm_live_temporal_action_feasibility_summary*>(&oc))==7);
}
