#include "worldmodel_live_robust_interval_actuator_feasibility.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>

#define CHECK(x) do { if (!(x)) { std::fprintf(stderr, "CHECK failed line %d: %s\n", __LINE__, #x); std::abort(); } } while (false)

namespace {
uint64_t id(const void *p, size_t n) { return wm_certificate_content_id(
    static_cast<const unsigned char *>(p), n); }

struct Fixture {
  wm_live_inverse_dynamics_effort_certificate effort{};
  wm_live_interval_inverse_dynamics_certificate interval{};
  wm_live_actuator_model_registry registry{};
  wm_live_robust_interval_actuator_request request{};

  Fixture() {
    effort.struct_size=sizeof(effort); effort.abi_version=209; effort.accepted=1;
    effort.status=WM_LIVE_INVERSE_DYNAMICS_EFFORT_COMPUTED; effort.evaluated=1;
    effort.body_count=3; effort.active_joint_count=2; effort.torque_count=1;
    effort.force_count=1; effort.lineage_valid=1; effort.assembly_valid=1;
    effort.finite_outputs=1; effort.declared_inverse_dynamics_evaluated=1;
    effort.required_effort_computed=1; effort.proposal_only=1;
    effort.evidence_hash=1; effort.effort_id=2; effort.provenance_hash=3;
    effort.assembly_identity=4; effort.assembly_id=5; effort.model_identity=6;
    effort.model_id=7; effort.witness_identity=8; effort.witness_id=9;
    effort.embodiment_id=10; effort.action_space_id=11;
    effort.limiting_body_id=100; effort.limiting_joint_id=200;
    effort.maximum_absolute_effort=4;
    make_effort(0,WM_JOINT_REVOLUTE,100,200,1,1);
    make_effort(1,WM_JOINT_PRISMATIC,101,201,-1,2);
    make_effort(2,WM_JOINT_FIXED,102,202,0,0);

    interval.struct_size=sizeof(interval); interval.abi_version=211;
    interval.accepted=1; interval.status=WM_LIVE_INTERVAL_INVERSE_DYNAMICS_COMPUTED;
    interval.evaluated=1; interval.body_count=3; interval.active_joint_count=2;
    interval.torque_count=1; interval.force_count=1; interval.lineage_valid=1;
    interval.uncertainty_valid=1; interval.nominal_inputs_contained=1;
    interval.nominal_outputs_contained=1; interval.outward_rounding_applied=1;
    interval.interval_inclusion_proven=1; interval.proposal_only=1;
    interval.evidence_hash=20; interval.interval_effort_id=21;
    interval.provenance_hash=22; interval.assembly_identity=4;
    interval.assembly_id=5; interval.effort_id=2; interval.uncertainty_identity=23;
    interval.uncertainty_id=24; interval.model_id=7; interval.embodiment_id=10;
    interval.action_space_id=11; interval.widest_body_id=100;
    interval.widest_joint_id=200; interval.maximum_absolute_body_id=100;
    interval.maximum_absolute_joint_id=200;
    make_interval(0,-2,3); make_interval(1,-2,1); make_interval(2,0,0);

    registry.struct_size=sizeof(registry); registry.abi_version=206;
    registry.proposal_only=1; registry.revision=1; registry.model_count=2;
    registry.prior_exposure_count=2; registry.evidence_hash=30;
    registry.registry_id=31; registry.provenance_hash=32; registry.sealing_identity=33;
    make_model(0,WM_LIVE_ACTION_DIMENSION_FORCE,301,201,-2);
    make_model(1,WM_LIVE_ACTION_DIMENSION_TORQUE,300,200,2);
    make_exposure(0,300,.9,.2); make_exposure(1,301,.9,.3);
    refresh();
  }

  void make_effort(uint32_t i,uint32_t type,uint64_t body,uint64_t joint,
                   double required,double velocity) {
    auto&r=effort.results[i]; r.struct_size=sizeof(r); r.abi_version=209;
    r.body_index=i; r.joint_type=type; r.body_id=body; r.joint_id=joint;
    r.required_effort=required; r.joint_velocity=velocity;
    if(type==WM_JOINT_REVOLUTE){r.active_joint=1;r.dimension_kind=WM_LIVE_ACTION_DIMENSION_TORQUE;r.effort_unit=WM_LIVE_ACTION_SI_UNIT_NEWTON_METER;}
    if(type==WM_JOINT_PRISMATIC){r.active_joint=1;r.dimension_kind=WM_LIVE_ACTION_DIMENSION_FORCE;r.effort_unit=WM_LIVE_ACTION_SI_UNIT_NEWTON;}
  }
  void make_interval(uint32_t i,double lo,double hi) {
    const auto&n=effort.results[i]; auto&r=interval.results[i];
    r.struct_size=sizeof(r); r.abi_version=211; r.body_index=i;
    r.joint_type=n.joint_type; r.dimension_kind=n.dimension_kind;
    r.effort_unit=n.effort_unit; r.active_joint=n.active_joint;
    r.body_id=n.body_id; r.joint_id=n.joint_id; r.nominal_effort=n.required_effort;
    r.effort_lower=lo; r.effort_upper=hi; r.effort_width=hi-lo;
    for(int k=0;k<6;++k){r.transmitted_wrench_lower[k]=n.transmitted_wrench_body[k];r.transmitted_wrench_upper[k]=n.transmitted_wrench_body[k];}
    interval.maximum_effort_width=std::fmax(interval.maximum_effort_width,r.effort_width);
    interval.maximum_absolute_effort_bound=std::fmax(interval.maximum_absolute_effort_bound,std::fmax(std::fabs(lo),std::fabs(hi)));
  }
  void set_interval(uint32_t i,double lo,double hi,double nominal) {
    effort.results[i].required_effort=nominal; interval.results[i].nominal_effort=nominal;
    interval.results[i].effort_lower=lo; interval.results[i].effort_upper=hi;
    interval.results[i].effort_width=hi-lo;
    effort.maximum_absolute_effort=std::fmax(std::fabs(effort.results[0].required_effort),std::fabs(effort.results[1].required_effort));
    interval.maximum_effort_width=-1;interval.maximum_absolute_effort_bound=-1;
    interval.widest_body_id=interval.widest_joint_id=0;
    interval.maximum_absolute_body_id=interval.maximum_absolute_joint_id=0;
    for(uint32_t k=0;k<interval.body_count;++k){const auto&r=interval.results[k];if(!r.active_joint)continue;
      const double magnitude=std::fmax(std::fabs(r.effort_lower),std::fabs(r.effort_upper));
      if(r.effort_width>interval.maximum_effort_width||(r.effort_width==interval.maximum_effort_width&&(!interval.widest_joint_id||r.joint_id<interval.widest_joint_id))){interval.maximum_effort_width=r.effort_width;interval.widest_body_id=r.body_id;interval.widest_joint_id=r.joint_id;}
      if(magnitude>interval.maximum_absolute_effort_bound||(magnitude==interval.maximum_absolute_effort_bound&&(!interval.maximum_absolute_joint_id||r.joint_id<interval.maximum_absolute_joint_id))){interval.maximum_absolute_effort_bound=magnitude;interval.maximum_absolute_body_id=r.body_id;interval.maximum_absolute_joint_id=r.joint_id;}}
  }
  void make_model(uint32_t i,uint32_t dimension,uint64_t actuator,uint64_t joint,double ratio) {
    auto&e=registry.models[i];e.struct_size=sizeof(e);e.abi_version=206;e.dimension_kind=dimension;
    auto&m=e.model;m.struct_size=sizeof(m);m.abi_version=10;m.actuator_id=actuator;m.joint_id=joint;
    const bool torque=dimension==WM_LIVE_ACTION_DIMENSION_TORQUE;
    m.joint_type=torque?1u:2u;m.effort_unit=torque?5u:4u;m.speed_unit=torque?2u:1u;
    m.quadrant_mask=15;m.signed_motor_per_joint_ratio=ratio;m.efficiency=.8;
    m.continuous_effort_limit=5;m.peak_effort_limit=8;m.maximum_peak_duration_s=2;
    m.no_load_speed=10;m.max_sample_gap_s=1;m.knot_count=3;
    m.speed_knots[0]=0;m.speed_knots[1]=5;m.speed_knots[2]=10;
    m.positive_effort_limits[0]=8;m.positive_effort_limits[1]=6;
    m.negative_effort_limits[0]=7;m.negative_effort_limits[1]=5;
  }
  void make_exposure(uint32_t i,uint64_t actuator,double timestamp,double exposure) {
    auto&p=registry.prior_exposures[i];p.struct_size=sizeof(p);p.abi_version=10;
    p.initialized=1;p.actuator_id=actuator;p.last_timestamp_s=timestamp;p.peak_exposure_s=exposure;
  }
  void refresh() {
    interval.effort_identity=id(&effort,sizeof(effort));
    request={};request.struct_size=sizeof(request);request.abi_version=212;
    request.proposal_only=1;request.revision=1;request.time_unit=WM_LIVE_ROBUST_INTERVAL_ACTUATOR_TIME_UNIT_SECOND;
    request.evidence_hash=40;request.evaluation_id=41;request.provenance_hash=42;
    request.expected_interval_effort_identity=id(&interval,sizeof(interval));
    request.expected_nominal_effort_identity=id(&effort,sizeof(effort));
    request.expected_registry_identity=id(&registry,sizeof(registry));request.timestamp_s=1;
    request.interval_effort=&interval;request.nominal_effort=&effort;request.registry=&registry;
  }
};

wm_live_robust_interval_actuator_certificate run(Fixture&f,uint32_t expected=0) {
  static uint32_t invocation=0;++invocation;
  f.refresh();wm_live_robust_interval_actuator_certificate c{};wm_live_robust_interval_actuator_summary s{};
  const uint32_t rc=wm_evaluate_live_robust_interval_actuator_feasibility(&f.request,&c,&s);
  if(rc!=expected)std::fprintf(stderr,"unexpected ABI212 invocation=%u rc=%u expected=%u interval=%llu nominal=%llu registry=%llu\n",invocation,rc,expected,(unsigned long long)f.request.expected_interval_effort_identity,(unsigned long long)f.request.expected_nominal_effort_identity,(unsigned long long)f.request.expected_registry_identity);
  CHECK(rc==expected);
  if(!expected){CHECK(c.accepted&&c.proposal_only&&s.status==c.status);CHECK(!c.real_parameter_containment_proven&&!c.physical_parameter_set_proven&&!c.statistical_coverage_proven);CHECK(!c.calibration_correctness_proven&&!c.continuous_feedback_proven&&!c.collision_free&&!c.runtime_active);CHECK(!c.controller_authorized&&!c.policy_authorized&&!c.hardware_approved&&!c.safety_authorized&&!c.deployment_authorized&&!c.execution_authorized);}
  return c;
}

double env(const wm_actuator_model&m,double speed,bool positive){const double*v=positive?m.positive_effort_limits:m.negative_effort_limits;if(speed<=0)return v[0];for(uint32_t k=1;k<m.knot_count;++k)if(speed<=m.speed_knots[k]){const double t=(speed-m.speed_knots[k-1])/(m.speed_knots[k]-m.speed_knots[k-1]);return v[k-1]+t*(v[k]-v[k-1]);}return 0;}
uint32_t quad(double speed,double effort){if(speed==0||effort==0)return 0;return speed>0?(effort>0?0u:1u):(effort>0?2u:3u);}
}

int main(){
  Fixture f;auto c=run(f);CHECK(c.evaluated&&c.exact_endpoint_zero_extrema&&c.interval_effort_coverage_used&&c.inverse_dynamics_proven);CHECK(c.evaluated_count==2&&c.results[0].candidate_count==3);CHECK(c.results[0].effort_lower==-2&&c.results[0].effort_upper==3);
  Fixture positive;positive.set_interval(0,1,4,2);CHECK(run(positive).results[0].candidate_count==2);
  Fixture negative;negative.set_interval(0,-4,-1,-2);CHECK(run(negative).results[0].candidate_count==2);
  Fixture touching;touching.set_interval(0,0,4,2);CHECK(run(touching).results[0].candidate_count==2);
  Fixture point;point.set_interval(0,2,2,2);CHECK(run(point).results[0].candidate_count==1);
  Fixture reverse;reverse.effort.results[0].joint_velocity=-1;CHECK(run(reverse).results[0].motor_speed==-2);
  Fixture ratio;ratio.registry.models[1].model.signed_motor_per_joint_ratio=-2;CHECK(run(ratio).results[0].motor_speed==-2);
  Fixture asym;asym.registry.models[1].model.negative_effort_limits[0]=.1;asym.registry.models[1].model.negative_effort_limits[1]=.1;CHECK(!run(asym).results[0].envelope_feasible);
  Fixture quadrant;quadrant.registry.models[1].model.quadrant_mask=1;CHECK(!run(quadrant).results[0].quadrant_feasible);
  Fixture peak;peak.registry.models[1].model.continuous_effort_limit=.1;peak.registry.prior_exposures[0].peak_exposure_s=1.95;CHECK(!run(peak).results[0].peak_duration_feasible);
  Fixture missing;missing.registry.model_count=1;missing.registry.prior_exposure_count=1;std::memset(&missing.registry.models[1],0,sizeof(missing.registry.models[1]));std::memset(&missing.registry.prior_exposures[1],0,sizeof(missing.registry.prior_exposures[1]));CHECK(run(missing).abstention_reason==WM_LIVE_ROBUST_INTERVAL_ACTUATOR_ABSTAIN_MODEL_MISSING);
  Fixture duplicate;duplicate.registry.models[1].model.joint_id=201;run(duplicate,1);
  Fixture mismatch;mismatch.registry.models[1].dimension_kind=WM_LIVE_ACTION_DIMENSION_FORCE;run(mismatch,1);
  Fixture stale;stale.registry.prior_exposures[0].last_timestamp_s=0;stale.registry.models[1].model.max_sample_gap_s=.5;run(stale,1);
  Fixture trailing;trailing.interval.results[3].body_id=99;run(trailing,1);
  Fixture outside;outside.interval.results[0].effort_lower=2;run(outside,1);
  Fixture overflow;overflow.interval.results[0].effort_upper=std::numeric_limits<double>::infinity();run(overflow,1);
  Fixture perm;std::swap(perm.registry.models[0],perm.registry.models[1]);auto pm=run(perm);CHECK(pm.results[0].actuator_id==300);
  Fixture tie;tie.set_interval(0,-2,2,1);tie.set_interval(1,-2,2,-1);tie.effort.results[1].joint_velocity=1;tie.registry.models[0].model.signed_motor_per_joint_ratio=2;tie.registry.prior_exposures[1].peak_exposure_s=.2;auto ti=run(tie);CHECK(ti.limiting_actuator_id==300);
  Fixture det;auto d1=run(det),d2=run(det);CHECK(!std::memcmp(&d1,&d2,sizeof(d1)));
  Fixture atomic;atomic.refresh();atomic.request.expected_nominal_effort_identity=1;wm_live_robust_interval_actuator_certificate out;wm_live_robust_interval_actuator_summary sum;std::memset(&out,0xa5,sizeof(out));std::memset(&sum,0x5a,sizeof(sum));auto ob=out;auto sb=sum;CHECK(wm_evaluate_live_robust_interval_actuator_feasibility(&atomic.request,&out,&sum)==1);CHECK(!std::memcmp(&out,&ob,sizeof(out))&&!std::memcmp(&sum,&sb,sizeof(sum)));
  Fixture alias;alias.refresh();CHECK(wm_evaluate_live_robust_interval_actuator_feasibility(&alias.request,&out,reinterpret_cast<wm_live_robust_interval_actuator_summary*>(&out))==7);

  uint32_t state=0x549abcdu;
  for(uint32_t trial=0;trial<500;++trial){state=state*1664525u+1013904223u;double a=(static_cast<int32_t>(state%2001u)-1000)/250.;state=state*1664525u+1013904223u;double b=(static_cast<int32_t>(state%2001u)-1000)/250.;double lo=std::fmin(a,b),hi=std::fmax(a,b);state=state*1664525u+1013904223u;double v=(static_cast<int32_t>(state%1601u)-800)/200.;double nominal=lo+(hi-lo)*.37;Fixture g;g.set_interval(0,lo,hi,nominal);g.effort.results[0].joint_velocity=v;auto&m=g.registry.models[1].model;m.signed_motor_per_joint_ratio=(trial&1?-1.:1.)*(1.+(trial%7)*.25);auto z=run(g).results[0];double max_cont=0,max_peak=0,max_env=0,max_abs=0;bool qok=true;for(uint32_t k=0;k<=10000;++k){double tau=lo+(hi-lo)*(static_cast<double>(k)/10000.);double speed=m.signed_motor_per_joint_ratio*v;double motor=tau*v>=0?tau/(m.signed_motor_per_joint_ratio*m.efficiency):m.efficiency*tau/m.signed_motor_per_joint_ratio;double ae=std::fabs(motor),limit=env(m,std::fabs(speed),motor>=0);max_abs=std::fmax(max_abs,ae);max_cont=std::fmax(max_cont,ae/m.continuous_effort_limit);max_peak=std::fmax(max_peak,ae/m.peak_effort_limit);max_env=std::fmax(max_env,limit>0?ae/limit:(ae==0?0:INFINITY));qok=qok&&((m.quadrant_mask&(1u<<quad(speed,motor)))!=0);}CHECK(std::fabs(z.maximum_absolute_motor_effort-max_abs)<1e-10);CHECK(std::fabs(z.maximum_continuous_ratio-max_cont)<1e-10);CHECK(std::fabs(z.maximum_peak_ratio-max_peak)<1e-10);CHECK((std::isinf(z.maximum_envelope_ratio)&&std::isinf(max_env))||std::fabs(z.maximum_envelope_ratio-max_env)<1e-10);CHECK(z.quadrant_feasible==static_cast<uint32_t>(qok));}
}
