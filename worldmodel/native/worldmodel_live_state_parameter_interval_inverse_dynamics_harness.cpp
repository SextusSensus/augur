#include "worldmodel_live_state_parameter_interval_inverse_dynamics.h"
#include "worldmodel_live_combined_interval_actuator_feasibility.h"
#include "worldmodel_live_partitioned_state_actuator_feasibility.h"
#include "worldmodel_live_arbitrary_state_cell_interval_dynamics.h"
#include "worldmodel_live_adaptive_state_partition_actuator_feasibility.h"
#include "worldmodel_live_partition_refinement_convergence_audit.h"
#include "worldmodel_live_limiting_witness_guided_partition.h"
#include "worldmodel_live_colimiting_cohort_partition.h"
#include "worldmodel_live_split_bound_reduction_lookahead.h"
#include "worldmodel_live_depth_two_split_lookahead.h"
#include "worldmodel_live_alternating_depth_two_refinement.h"
#include "worldmodel_live_depth_three_plateau_escape.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <random>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#endif
#define CHECK(x) do{if(!(x)){std::fprintf(stderr,"check failed line %d: %s\n",__LINE__,#x);std::abort();}}while(0)
namespace{
uint64_t id(const void*p,size_t n){return wm_certificate_content_id(static_cast<const unsigned char*>(p),n);}
void spatial(const wm_rigid_body&b,double*I){std::memset(I,0,36*sizeof(double));double x=b.center_of_mass_body_m[0],y=b.center_of_mass_body_m[1],z=b.center_of_mass_body_m[2],m=b.mass_kg,C[9]={0,-z,y,z,0,-x,-y,x,0},Ct[9],P[9]{};for(int i=0;i<3;++i)for(int j=0;j<3;++j)Ct[3*i+j]=C[3*j+i];for(int i=0;i<3;++i)for(int j=0;j<3;++j)for(int k=0;k<3;++k)P[3*i+j]+=C[3*i+k]*Ct[3*k+j];for(int i=0;i<3;++i)for(int j=0;j<3;++j){I[6*i+j]=b.inertia_com_body_kg_m2[3*i+j]+m*P[3*i+j];I[6*i+j+3]=m*C[3*i+j];I[6*(i+3)+j]=m*Ct[3*i+j];I[6*(i+3)+j+3]=i==j?m:0;}}
struct F{wm_live_inverse_dynamics_input_certificate a{};wm_live_inverse_dynamics_effort_certificate e{};wm_live_dynamics_uncertainty_manifest u{};wm_live_interval_inverse_dynamics_certificate p{};wm_live_inverse_dynamics_state_intervals_certificate s{};wm_live_state_parameter_interval_dynamics_request q{};
 F(){a.struct_size=sizeof(a);a.abi_version=208;a.accepted=1;a.status=WM_LIVE_INVERSE_DYNAMICS_INPUT_ASSEMBLED;a.assembled=1;a.body_count=1;a.active_joint_count=1;a.external_wrench_count=1;a.lineage_valid=1;a.state_complete=1;a.transforms_valid=1;a.legacy_input_accepted=1;a.proposal_only=1;a.evidence_hash=1;a.assembly_id=2;a.provenance_hash=3;a.witness_identity=4;a.witness_id=5;a.binding_identity=6;a.binding_id=7;a.current_ingress_identity=8;a.current_ingress_id=9;a.model_identity=10;a.model_id=11;a.embodiment_id=12;a.action_space_id=13;a.config.struct_size=sizeof(a.config);a.config.abi_version=9;a.config.position_unit=1;a.config.angle_unit=2;a.config.time_unit=3;a.config.force_unit=4;a.config.torque_unit=5;a.config.world_frame=20;a.config.gravity_world[2]=-9.81;a.config.proposal_only=1;auto&b=a.bodies[0];b.struct_size=sizeof(b);b.abi_version=9;b.body_id=31;b.joint_id=32;b.joint_type=WM_JOINT_PRISMATIC;b.coordinate_unit=1;b.body_frame=33;for(int k=0;k<4;++k)b.body_to_parent_home[5*k]=1;b.joint_axis_body[5]=1;b.mass_kg=2;b.inertia_com_body_kg_m2[0]=b.inertia_com_body_kg_m2[4]=b.inertia_com_body_kg_m2[8]=1;auto&st=a.states[0];st.struct_size=sizeof(st);st.abi_version=9;st.joint_id=32;st.position=.1;st.velocity=.4;st.acceleration=2;st.coordinate_unit=1;st.time_unit=3;auto&w=a.external_wrenches[0];w.struct_size=sizeof(w);w.abi_version=9;w.body_id=31;w.wrench_body[5]=3;w.body_frame=33;w.force_unit=4;w.torque_unit=5;refresh_effort();exact_uncertainty();u.gravity_lower[2]-=.2;u.gravity_upper[2]+=.2;u.bodies[0].spatial_inertia_lower[21]=u.bodies[0].spatial_inertia_lower[28]=u.bodies[0].spatial_inertia_lower[35]=1.5;u.bodies[0].spatial_inertia_upper[21]=u.bodies[0].spatial_inertia_upper[28]=u.bodies[0].spatial_inertia_upper[35]=2.5;u.bodies[0].external_wrench_lower[5]=2.5;u.bodies[0].external_wrench_upper[5]=3.5;refresh_parameter();make_state(0,.05,.15,.2,.6,1.5,2.5);bind();}
 void refresh_effort(){wm_live_inverse_dynamics_effort_request x{};x.struct_size=sizeof(x);x.abi_version=209;x.proposal_only=1;x.revision=1;x.evidence_hash=40;x.effort_id=41;x.provenance_hash=42;x.expected_assembly_identity=id(&a,sizeof(a));x.assembly=&a;wm_live_inverse_dynamics_effort_summary es{};CHECK(wm_evaluate_live_inverse_dynamics_effort(&x,&e,&es)==0);}
 void exact_uncertainty(){std::memset(&u,0,sizeof(u));u.struct_size=sizeof(u);u.abi_version=211;u.proposal_only=1;u.revision=1;u.body_count=a.body_count;u.directed_rounding_required=1;u.evidence_hash=50;u.uncertainty_id=51;u.provenance_hash=52;u.sealing_identity=53;u.model_id=a.model_id;u.embodiment_id=a.embodiment_id;u.action_space_id=a.action_space_id;for(int k=0;k<3;++k)u.gravity_lower[k]=u.gravity_upper[k]=a.config.gravity_world[k];for(int k=0;k<6;++k)u.base_spatial_acceleration_lower[k]=u.base_spatial_acceleration_upper[k]=a.config.base_spatial_acceleration_world[k];for(uint32_t i=0;i<a.body_count;++i){auto&r=u.bodies[i];r.struct_size=sizeof(r);r.abi_version=211;r.body_index=i;r.body_id=a.bodies[i].body_id;double si[36];spatial(a.bodies[i],si);for(int k=0;k<36;++k)r.spatial_inertia_lower[k]=r.spatial_inertia_upper[k]=si[k];double w[6]{};for(uint32_t j=0;j<a.external_wrench_count;++j)if(a.external_wrenches[j].body_id==r.body_id)std::memcpy(w,a.external_wrenches[j].wrench_body,sizeof(w));for(int k=0;k<6;++k)r.external_wrench_lower[k]=r.external_wrench_upper[k]=w[k];}}
 void refresh_parameter(){wm_live_interval_inverse_dynamics_request x{};x.struct_size=sizeof(x);x.abi_version=211;x.proposal_only=1;x.revision=1;x.evidence_hash=60;x.interval_effort_id=61;x.provenance_hash=62;x.expected_assembly_identity=id(&a,sizeof(a));x.expected_effort_identity=id(&e,sizeof(e));x.expected_uncertainty_identity=id(&u,sizeof(u));x.assembly=&a;x.effort=&e;x.uncertainty=&u;wm_live_interval_inverse_dynamics_summary ps{};CHECK(wm_evaluate_live_interval_inverse_dynamics(&x,&p,&ps)==0);}
 void make_state(uint32_t k,double pl,double pu,double vl,double vu,double al,double au){if(!s.struct_size){s.struct_size=sizeof(s);s.abi_version=213;s.accepted=1;s.status=WM_LIVE_INVERSE_DYNAMICS_STATE_INTERVALS_ASSEMBLED;s.assembled=1;s.body_count=a.body_count;s.active_joint_count=a.active_joint_count;s.lineage_valid=1;s.nominal_assembly_reproduced=1;s.affine_images_exact=1;s.nominal_values_contained=1;s.proposal_only=1;s.evidence_hash=70;s.state_intervals_id=71;s.provenance_hash=72;s.witness_identity=73;s.witness_id=74;s.binding_identity=75;s.binding_id=76;s.current_ingress_identity=77;s.current_ingress_id=78;s.current_snapshot_identity=79;s.current_snapshot_id=80;s.model_identity=a.model_identity;s.model_id=a.model_id;s.embodiment_id=a.embodiment_id;s.action_space_id=a.action_space_id;}const auto&st=a.states[k];int bi=-1;for(uint32_t j=0;j<a.body_count;++j)if(a.bodies[j].joint_id==st.joint_id)bi=static_cast<int>(j);auto&r=s.results[k];r.struct_size=sizeof(r);r.abi_version=213;r.result_index=k;r.body_index=static_cast<uint32_t>(bi);r.joint_type=a.bodies[bi].joint_type;r.coordinate_unit=st.coordinate_unit;r.velocity_unit=r.joint_type==WM_JOINT_REVOLUTE?WM_STATE_UNIT_RADIAN_PER_SECOND:WM_STATE_UNIT_METER_PER_SECOND;r.acceleration_unit=st.coordinate_unit;r.affine_image_exact=1;r.nominal_contained=1;r.body_id=a.bodies[bi].body_id;r.joint_id=st.joint_id;r.entity_id=100+k;r.target_channel_id=200+k;r.position_nominal=st.position;r.position_lower=pl;r.position_upper=pu;r.position_width=pu-pl;r.velocity_nominal=st.velocity;r.velocity_lower=vl;r.velocity_upper=vu;r.velocity_width=vu-vl;r.acceleration_nominal=st.acceleration;r.acceleration_lower=al;r.acceleration_upper=au;r.acceleration_width=au-al;reaggregate();}
 void reaggregate(){s.revolute_count=s.prismatic_count=0;s.maximum_position_width=s.maximum_velocity_width=s.maximum_acceleration_width=-1;s.widest_position_joint_id=s.widest_velocity_joint_id=s.widest_acceleration_joint_id=0;for(uint32_t k=0;k<s.active_joint_count;++k){const auto&r=s.results[k];if(r.joint_type==WM_JOINT_REVOLUTE)++s.revolute_count;else ++s.prismatic_count;auto w=[](double x,double&best,uint64_t id,uint64_t&which){if(x>best||(x==best&&(!which||id<which))){best=x;which=id;}};w(r.position_width,s.maximum_position_width,r.joint_id,s.widest_position_joint_id);w(r.velocity_width,s.maximum_velocity_width,r.joint_id,s.widest_velocity_joint_id);w(r.acceleration_width,s.maximum_acceleration_width,r.joint_id,s.widest_acceleration_joint_id);}}
 void bind(){s.assembly_identity=id(&a,sizeof(a));s.assembly_id=a.assembly_id;q={};q.struct_size=sizeof(q);q.abi_version=214;q.proposal_only=1;q.revision=1;q.evidence_hash=90;q.interval_effort_id=91;q.provenance_hash=92;q.expected_state_intervals_identity=id(&s,sizeof(s));q.expected_parameter_interval_identity=id(&p,sizeof(p));q.expected_assembly_identity=id(&a,sizeof(a));q.expected_effort_identity=id(&e,sizeof(e));q.expected_uncertainty_identity=id(&u,sizeof(u));q.state_intervals=&s;q.parameter_interval=&p;q.assembly=&a;q.effort=&e;q.uncertainty=&u;}
};
wm_live_state_parameter_interval_dynamics_certificate run(F&f,uint32_t expected=0){f.bind();wm_live_state_parameter_interval_dynamics_certificate c{};wm_live_state_parameter_interval_dynamics_summary s{};const uint32_t rc=wm_evaluate_live_state_parameter_interval_inverse_dynamics(&f.q,&c,&s);if(rc!=expected)std::fprintf(stderr,"unexpected ABI214 rc=%u expected=%u\n",rc,expected);CHECK(rc==expected);if(!expected){CHECK(c.accepted&&c.proposal_only&&s.status==c.status);CHECK(!c.exact_interval_hull_proven&&!c.physical_state_set_proven&&!c.physical_parameter_set_proven&&!c.real_state_parameter_containment_proven&&!c.statistical_coverage_proven&&!c.calibration_valid&&!c.actuator_feasible&&!c.continuous_feedback_proven&&!c.collision_free&&!c.runtime_active&&!c.controller_authorized&&!c.policy_authorized&&!c.hardware_approved&&!c.safety_authorized&&!c.deployment_authorized&&!c.execution_authorized);}return c;}
double nominal_effort(const F&f,const wm_rigid_body*body,const wm_joint_dynamics_state*state,const wm_body_external_wrench*w){wm_joint_effort_result out[WM_MAX_DYNAMICS_BODIES]{};wm_inverse_dynamics_summary sum{};sum.struct_size=sizeof(sum);sum.abi_version=9;CHECK(wm_evaluate_inverse_dynamics(&f.a.config,body,f.a.body_count,state,f.a.active_joint_count,w,f.a.external_wrench_count,out,WM_MAX_DYNAMICS_BODIES,&sum)==0);return out[0].required_effort;}
}
namespace {
void sample_multibody(F& z, const wm_live_state_parameter_interval_dynamics_certificate& box,
                      int count, std::mt19937_64& generator) {
  for (int k = 0; k < count; ++k) {
    wm_joint_dynamics_state states[WM_MAX_DYNAMICS_BODIES]{};
    for (uint32_t j = 0; j < z.a.active_joint_count; ++j) {
      states[j] = z.a.states[j];
      const auto& interval = z.s.results[j];
      std::uniform_real_distribution<double> q(interval.position_lower, interval.position_upper);
      std::uniform_real_distribution<double> qd(interval.velocity_lower, interval.velocity_upper);
      std::uniform_real_distribution<double> qdd(interval.acceleration_lower, interval.acceleration_upper);
      states[j].position = q(generator);
      states[j].velocity = qd(generator);
      states[j].acceleration = qdd(generator);
    }
    wm_joint_effort_result actual[WM_MAX_DYNAMICS_BODIES]{};
    wm_inverse_dynamics_summary summary{};
    summary.struct_size = sizeof(summary);
    summary.abi_version = 9;
    CHECK(wm_evaluate_inverse_dynamics(&z.a.config, z.a.bodies, z.a.body_count, states,
                                       z.a.active_joint_count, z.a.external_wrenches,
                                       z.a.external_wrench_count, actual,
                                       WM_MAX_DYNAMICS_BODIES, &summary) == 0);
    for (uint32_t j = 0; j < z.a.active_joint_count; ++j) {
      uint32_t match = 0;
      while (match < box.active_joint_count && box.results[match].joint_id != actual[j].joint_id)
        ++match;
      CHECK(match < box.active_joint_count);
      const auto& enclosure = box.results[match];
      CHECK(enclosure.effort_lower <= actual[j].required_effort &&
            actual[j].required_effort <= enclosure.effort_upper);
      for (int component = 0; component < 6; ++component) {
        CHECK(enclosure.transmitted_wrench_lower[component] <=
              actual[j].transmitted_wrench_body[component]);
        CHECK(actual[j].transmitted_wrench_body[component] <=
              enclosure.transmitted_wrench_upper[component]);
      }
    }
  }
}

struct MultibodyOracleRunner {
  MultibodyOracleRunner() {
    std::mt19937_64 generator(551214);
    F revolute;
    auto& root = revolute.a.bodies[0];
    root.joint_type = WM_JOINT_REVOLUTE;
    root.coordinate_unit = WM_UNIT_RADIAN;
    std::memset(root.joint_axis_body, 0, sizeof(root.joint_axis_body));
    root.joint_axis_body[2] = 1;
    root.center_of_mass_body_m[0] = .5;
    root.inertia_com_body_kg_m2[0] = root.inertia_com_body_kg_m2[4] =
        root.inertia_com_body_kg_m2[8] = .2;
    revolute.a.states[0].coordinate_unit = WM_UNIT_RADIAN;
    revolute.a.states[0].position = .2;
    revolute.a.states[0].velocity = .3;
    revolute.a.states[0].acceleration = .4;
    revolute.a.config.gravity_world[0] = 0;
    revolute.a.config.gravity_world[1] = -9.81;
    revolute.a.config.gravity_world[2] = 0;
    revolute.a.external_wrench_count = 0;
    std::memset(&revolute.a.external_wrenches[0], 0,
                sizeof(revolute.a.external_wrenches[0]));

    F serial = revolute;
    serial.a.body_count = 2;
    serial.a.active_joint_count = 2;
    auto& child = serial.a.bodies[1];
    child = serial.a.bodies[0];
    child.body_id = 34;
    child.parent_body_id = 31;
    child.joint_id = 35;
    child.body_frame = 36;
    child.body_to_parent_home[3] = 1;
    child.center_of_mass_body_m[0] = .4;
    auto& child_state = serial.a.states[1];
    child_state = serial.a.states[0];
    child_state.joint_id = 35;
    child_state.position = -.3;
    child_state.velocity = -.7;
    child_state.acceleration = .2;
    serial.refresh_effort();
    serial.exact_uncertainty();
    serial.refresh_parameter();
    std::memset(&serial.s, 0, sizeof(serial.s));
    serial.make_state(0, -1.2, 1.2, -1.5, 1.5, -2, 2);
    serial.make_state(1, -1.2, 1.2, -1.5, 1.5, -2, 2);
    const auto serial_box = run(serial);
    CHECK(serial_box.torque_count == 2);
    sample_multibody(serial, serial_box, 1000, generator);

    F branch;
    branch.a.body_count = 3;
    branch.a.active_joint_count = 3;
    for (uint32_t k = 1; k < 3; ++k) {
      auto& body = branch.a.bodies[k];
      body = branch.a.bodies[0];
      body.body_id = 31 + k;
      body.parent_body_id = 31;
      body.joint_id = 32 + k;
      body.body_frame = 33 + k;
      auto& state = branch.a.states[k];
      state = branch.a.states[0];
      state.joint_id = body.joint_id;
      state.position = .02 * k;
      state.velocity = .1 * k;
      state.acceleration = .3 * k;
    }
    branch.refresh_effort();
    branch.exact_uncertainty();
    branch.refresh_parameter();
    std::memset(&branch.s, 0, sizeof(branch.s));
    for (uint32_t k = 0; k < 3; ++k)
      branch.make_state(k, -.2, .2, -1, 1, -2, 2);
    const auto branch_box = run(branch);
    CHECK(branch_box.force_count == 3);
    sample_multibody(branch, branch_box, 500, generator);

    F mixed = serial;
    mixed.a.bodies[1].joint_type = WM_JOINT_PRISMATIC;
    mixed.a.bodies[1].coordinate_unit = WM_UNIT_METER;
    std::memset(mixed.a.bodies[1].joint_axis_body, 0,
                sizeof(mixed.a.bodies[1].joint_axis_body));
    mixed.a.bodies[1].joint_axis_body[3] = 1;
    mixed.a.states[1].coordinate_unit = WM_UNIT_METER;
    mixed.refresh_effort();
    mixed.exact_uncertainty();
    mixed.refresh_parameter();
    std::memset(&mixed.s, 0, sizeof(mixed.s));
    mixed.make_state(0, -1.2, 1.2, -1.5, 1.5, -2, 2);
    mixed.make_state(1, -.4, .4, -1, 1, -2, 2);
    const auto mixed_box = run(mixed);
    CHECK(mixed_box.torque_count == 1 && mixed_box.force_count == 1);
    sample_multibody(mixed, mixed_box, 500, generator);
  }
} multibody_oracle_runner;

void expect_atomic_failure(F& fixture, uint32_t expected = 1) {
  wm_live_state_parameter_interval_dynamics_certificate certificate{};
  wm_live_state_parameter_interval_dynamics_summary summary{};
  std::memset(&certificate, 0xa5, sizeof(certificate));
  std::memset(&summary, 0x5a, sizeof(summary));
  const auto certificate_before = certificate;
  const auto summary_before = summary;
  CHECK(wm_evaluate_live_state_parameter_interval_inverse_dynamics(
            &fixture.q, &certificate, &summary) == expected);
  CHECK(std::memcmp(&certificate, &certificate_before, sizeof(certificate)) == 0);
  CHECK(std::memcmp(&summary, &summary_before, sizeof(summary)) == 0);
}

struct AdversarialOracleRunner {
  AdversarialOracleRunner() {
    F missing;
    missing.bind();
    missing.q.state_intervals = nullptr;
    expect_atomic_failure(missing);

    F noncontaining;
    noncontaining.s.results[0].position_lower = .11;
    noncontaining.s.results[0].position_upper = .15;
    noncontaining.s.results[0].position_width = .04;
    noncontaining.reaggregate();
    noncontaining.bind();
    expect_atomic_failure(noncontaining);

    F overflow;
    overflow.s.results[0].velocity_lower = 0;
    overflow.s.results[0].velocity_upper = 1e308;
    overflow.s.results[0].velocity_width = 1e308;
    overflow.reaggregate();
    overflow.bind();
    expect_atomic_failure(overflow);

    F substituted;
    F donor;
    donor.u.gravity_lower[2] -= .01;
    donor.u.gravity_upper[2] += .01;
    donor.refresh_parameter();
    substituted.bind();
    substituted.q.parameter_interval = &donor.p;
    substituted.q.expected_parameter_interval_identity = id(&donor.p, sizeof(donor.p));
    expect_atomic_failure(substituted);

    F wrong_version;
    wrong_version.s.abi_version = 212;
    wrong_version.bind();
    expect_atomic_failure(wrong_version);

    F wrong_unit;
    wrong_unit.s.results[0].velocity_unit = WM_STATE_UNIT_RADIAN_PER_SECOND;
    wrong_unit.bind();
    expect_atomic_failure(wrong_unit);

    F malformed_parameter;
    malformed_parameter.u.bodies[0].spatial_inertia_lower[0] =
        malformed_parameter.u.bodies[0].spatial_inertia_upper[0] + 1;
    malformed_parameter.bind();
    expect_atomic_failure(malformed_parameter);

    F two_body;
    two_body.a.body_count = 2;
    two_body.a.active_joint_count = 2;
    auto& child = two_body.a.bodies[1];
    child = two_body.a.bodies[0];
    child.body_id = 34;
    child.parent_body_id = 31;
    child.joint_id = 35;
    child.body_frame = 36;
    auto& child_state = two_body.a.states[1];
    child_state = two_body.a.states[0];
    child_state.joint_id = child.joint_id;
    child_state.position = -.1;
    child_state.velocity = -.2;
    child_state.acceleration = -.3;
    two_body.refresh_effort();
    two_body.exact_uncertainty();
    two_body.refresh_parameter();
    std::memset(&two_body.s, 0, sizeof(two_body.s));
    two_body.make_state(0, -.2, .2, -.5, .5, -2, 2);
    two_body.make_state(1, -.2, .2, -.5, .5, -2, 2);
    const auto canonical = run(two_body);
    CHECK(two_body.s.widest_position_joint_id == 32);
    CHECK(two_body.s.widest_velocity_joint_id == 32);
    CHECK(two_body.s.widest_acceleration_joint_id == 32);

    F permuted = two_body;
    const auto first = permuted.s.results[0];
    permuted.s.results[0] = permuted.s.results[1];
    permuted.s.results[1] = first;
    permuted.s.results[0].result_index = 0;
    permuted.s.results[1].result_index = 1;
    permuted.reaggregate();
    const auto reordered = run(permuted);
    for (uint32_t i = 0; i < canonical.active_joint_count; ++i) {
      uint32_t match = 0;
      while (match < reordered.active_joint_count &&
             reordered.results[match].joint_id != canonical.results[i].joint_id) ++match;
      CHECK(match < reordered.active_joint_count);
      CHECK(reordered.results[match].effort_lower == canonical.results[i].effort_lower);
      CHECK(reordered.results[match].effort_upper == canonical.results[i].effort_upper);
    }

    F duplicate = two_body;
    duplicate.s.results[1].entity_id = duplicate.s.results[0].entity_id;
    duplicate.bind();
    expect_atomic_failure(duplicate);

    F aliased;
    aliased.bind();
    wm_live_state_parameter_interval_dynamics_certificate output{};
    CHECK(wm_evaluate_live_state_parameter_interval_inverse_dynamics(
              &aliased.q, &output,
              reinterpret_cast<wm_live_state_parameter_interval_dynamics_summary*>(&output)) == 7);
  }
} adversarial_oracle_runner;

wm_live_actuator_model_registry make_registry(double ratio = 2) {
  wm_live_actuator_model_registry registry{};
  registry.struct_size = sizeof(registry);
  registry.abi_version = 206;
  registry.proposal_only = 1;
  registry.revision = 1;
  registry.model_count = 1;
  registry.evidence_hash = 501;
  registry.registry_id = 502;
  registry.provenance_hash = 503;
  registry.sealing_identity = 504;
  auto& entry = registry.models[0];
  entry.struct_size = sizeof(entry);
  entry.abi_version = 206;
  entry.dimension_kind = WM_LIVE_ACTION_DIMENSION_FORCE;
  auto& model = entry.model;
  model.struct_size = sizeof(model);
  model.abi_version = 10;
  model.actuator_id = 505;
  model.joint_id = 32;
  model.joint_type = WM_JOINT_PRISMATIC;
  model.effort_unit = 4;
  model.speed_unit = WM_UNIT_METER;
  model.quadrant_mask = 15;
  model.signed_motor_per_joint_ratio = ratio;
  model.efficiency = .8;
  model.continuous_effort_limit = 5;
  model.peak_effort_limit = 8;
  model.maximum_peak_duration_s = 2;
  model.no_load_speed = 10;
  model.max_sample_gap_s = 1;
  model.knot_count = 3;
  model.speed_knots[0] = 0;
  model.speed_knots[1] = 5;
  model.speed_knots[2] = 10;
  model.positive_effort_limits[0] = 8;
  model.positive_effort_limits[1] = 6;
  model.negative_effort_limits[0] = 7;
  model.negative_effort_limits[1] = 5;
  return registry;
}

wm_live_actuator_model_registry registry_for(const F& fixture) {
  auto registry = make_registry();
  registry.model_count = fixture.a.active_joint_count;
  for (uint32_t i = 0; i < registry.model_count; ++i) {
    if (i) registry.models[i] = registry.models[0];
    const auto& body = fixture.a.bodies[i];
    auto& entry = registry.models[i];
    auto& model = entry.model;
    model.actuator_id = 505 + i;
    model.joint_id = body.joint_id;
    model.signed_motor_per_joint_ratio = i & 1 ? -2.0 : 2.0;
    if (body.joint_type == WM_JOINT_REVOLUTE) {
      entry.dimension_kind = WM_LIVE_ACTION_DIMENSION_TORQUE;
      model.joint_type = WM_JOINT_REVOLUTE;
      model.effort_unit = 5;
      model.speed_unit = 2;
    } else {
      entry.dimension_kind = WM_LIVE_ACTION_DIMENSION_FORCE;
      model.joint_type = WM_JOINT_PRISMATIC;
      model.effort_unit = 4;
      model.speed_unit = 1;
    }
  }
  return registry;
}

wm_live_combined_interval_actuator_request bind215(
    F& fixture, wm_live_actuator_model_registry& registry,
    const wm_live_state_parameter_interval_dynamics_certificate& combined) {
  wm_live_combined_interval_actuator_request request{};
  request.struct_size = sizeof(request);
  request.abi_version = 215;
  request.proposal_only = 1;
  request.revision = 1;
  request.time_unit = 3;
  request.evidence_hash = 510;
  request.evaluation_id = 511;
  request.provenance_hash = 512;
  request.expected_combined_dynamics_identity = id(&combined, sizeof(combined));
  request.expected_state_intervals_identity = id(&fixture.s, sizeof(fixture.s));
  request.expected_parameter_interval_identity = id(&fixture.p, sizeof(fixture.p));
  request.expected_assembly_identity = id(&fixture.a, sizeof(fixture.a));
  request.expected_effort_identity = id(&fixture.e, sizeof(fixture.e));
  request.expected_uncertainty_identity = id(&fixture.u, sizeof(fixture.u));
  request.expected_registry_identity = id(&registry, sizeof(registry));
  request.timestamp_s = 1;
  request.combined_dynamics = &combined;
  request.state_intervals = &fixture.s;
  request.parameter_interval = &fixture.p;
  request.assembly = &fixture.a;
  request.effort = &fixture.e;
  request.uncertainty = &fixture.u;
  request.registry = &registry;
  return request;
}

wm_live_combined_interval_actuator_certificate run215(
    F& fixture, wm_live_actuator_model_registry& registry, uint32_t expected = 0) {
  const auto combined = run(fixture);
  auto request = bind215(fixture, registry, combined);
  wm_live_combined_interval_actuator_certificate certificate{};
  wm_live_combined_interval_actuator_summary summary{};
  const uint32_t status = wm_evaluate_live_combined_interval_actuator_feasibility(
      &request, &certificate, &summary);
  if (status != expected)
    std::fprintf(stderr, "unexpected ABI215 status=%u expected=%u\n", status, expected);
  CHECK(status == expected);
  if (!expected) {
    CHECK(certificate.accepted && certificate.proposal_only);
    CHECK(summary.status == certificate.status);
    CHECK(!certificate.effort_velocity_correlation_preserved);
    CHECK(!certificate.real_state_parameter_containment_proven);
    CHECK(!certificate.reachable_set_tightness_proven);
    CHECK(!certificate.statistical_coverage_proven && !certificate.calibration_valid);
    CHECK(!certificate.continuous_feedback_proven && !certificate.collision_free);
    CHECK(!certificate.hardware_approved && !certificate.safety_authorized);
    CHECK(!certificate.deployment_authorized && !certificate.execution_authorized);
  }
  return certificate;
}

wm_live_affine_acceleration_witness_certificate make207(F& fixture,
                                                         double velocity_gain = 1) {
  wm_live_affine_acceleration_witness_certificate witnesses{};
  witnesses.struct_size = sizeof(witnesses);
  witnesses.abi_version = 207;
  witnesses.accepted = 1;
  witnesses.status = WM_LIVE_AFFINE_ACCELERATION_WITNESSES_BOUND;
  witnesses.evaluated = 1;
  witnesses.witness_count = fixture.s.active_joint_count;
  witnesses.lineage_valid = 1;
  witnesses.interval_images_exact = 1;
  witnesses.endpoint_equations_exact = 1;
  witnesses.proposal_only = 1;
  witnesses.evidence_hash = 601;
  witnesses.witness_id = 602;
  witnesses.provenance_hash = 603;
  witnesses.embodiment_id = fixture.s.embodiment_id;
  witnesses.action_space_id = fixture.s.action_space_id;
  for (uint32_t i = 0; i < fixture.s.active_joint_count; ++i) {
    auto& state = fixture.s.results[i];
    auto& witness = witnesses.witnesses[i];
    witness.struct_size = sizeof(witness);
    witness.abi_version = 207;
    witness.target_index = i;
    witness.interval_image_exact = 1;
    witness.endpoint_equation_exact = 1;
    witness.target_channel_id = state.target_channel_id;
    witness.entity_id = state.entity_id;
    witness.position_gain = 0;
    witness.velocity_gain = velocity_gain;
    witness.bias = state.acceleration_nominal -
                   velocity_gain * state.velocity_nominal;
    witness.initial_position_lower = state.position_lower;
    witness.initial_position_upper = state.position_upper;
    witness.initial_velocity_lower = state.velocity_lower;
    witness.initial_velocity_upper = state.velocity_upper;
    const double a0 = velocity_gain * state.velocity_lower + witness.bias;
    const double a1 = velocity_gain * state.velocity_upper + witness.bias;
    state.acceleration_lower = std::min(a0, a1);
    state.acceleration_upper = std::max(a0, a1);
    state.acceleration_width = state.acceleration_upper - state.acceleration_lower;
    witness.acceleration_lower = state.acceleration_lower;
    witness.acceleration_upper = state.acceleration_upper;
    witness.maximum_absolute_acceleration =
        std::max(std::fabs(a0), std::fabs(a1));
  }
  fixture.reaggregate();
  fixture.s.witness_identity = id(&witnesses, sizeof(witnesses));
  fixture.s.witness_id = witnesses.witness_id;
  return witnesses;
}

std::unique_ptr<wm_live_affine_acceleration_witness_certificate> make207_heap(
    F& fixture, double velocity_gain = 1) {
  auto result = std::make_unique<
      wm_live_affine_acceleration_witness_certificate>();
  *result = make207(fixture, velocity_gain);
  return result;
}

std::unique_ptr<wm_live_actuator_model_registry> registry_for_heap(
    const F& fixture) {
  auto result = std::make_unique<wm_live_actuator_model_registry>();
  *result = registry_for(fixture);
  return result;
}

wm_live_partitioned_state_actuator_certificate run216(
    F& fixture, wm_live_actuator_model_registry& registry,
    wm_live_affine_acceleration_witness_certificate& witnesses,
    uint32_t budget, uint32_t expected = 0) {
  fixture.s.witness_identity = id(&witnesses, sizeof(witnesses));
  const auto combined = run(fixture);
  auto baseline_request = bind215(fixture, registry, combined);
  wm_live_combined_interval_actuator_certificate baseline{};
  wm_live_combined_interval_actuator_summary baseline_summary{};
  CHECK(wm_evaluate_live_combined_interval_actuator_feasibility(
            &baseline_request, &baseline, &baseline_summary) == 0);
  wm_live_partitioned_state_actuator_request request{};
  request.struct_size = sizeof(request);
  request.abi_version = 216;
  request.proposal_only = 1;
  request.revision = 1;
  request.requested_cell_budget = budget;
  request.evidence_hash = 610;
  request.evaluation_id = 611;
  request.provenance_hash = 612;
  request.expected_baseline_certificate_identity = id(&baseline, sizeof(baseline));
  request.expected_witness_identity = id(&witnesses, sizeof(witnesses));
  request.baseline_request = &baseline_request;
  request.baseline_certificate = &baseline;
  request.witnesses = &witnesses;
  for (uint32_t i = 0; i < fixture.s.active_joint_count; ++i) {
    request.position_scales[i] = 1;
    request.velocity_scales[i] = 1;
  }
  wm_live_partitioned_state_actuator_certificate certificate{};
  wm_live_partitioned_state_actuator_summary summary{};
  const uint32_t status = wm_evaluate_live_partitioned_state_actuator_feasibility(
      &request, &certificate, &summary);
  if (status != expected)
    std::fprintf(stderr, "unexpected ABI216 status=%u expected=%u\n", status,
                 expected);
  CHECK(status == expected);
  if (!expected) {
    CHECK(certificate.accepted && certificate.evaluated && certificate.proposal_only);
    CHECK(summary.status == certificate.status);
    CHECK(certificate.baseline_reproduced && certificate.affine_laws_revalidated);
    CHECK(certificate.cover_complete && certificate.cells_inside_source);
    CHECK(certificate.nominal_star_partition && certificate.cell_dynamics_replayed);
    CHECK(certificate.same_cell_actuator_evaluated &&
          certificate.exposure_updated_once);
    CHECK(certificate.partition_bound_nonworsening);
    CHECK(!certificate.full_effort_velocity_correlation_preserved);
    CHECK(!certificate.exact_reachable_set_proven);
    CHECK(!certificate.real_state_parameter_containment_proven);
    CHECK(!certificate.calibration_valid && !certificate.continuous_feedback_proven);
    CHECK(!certificate.collision_free && !certificate.hardware_approved);
    CHECK(!certificate.safety_authorized && !certificate.execution_authorized);
  }
  return certificate;
}

struct PartitionedStateActuatorRunner {
  PartitionedStateActuatorRunner() {
    F fixture;
    auto registry = make_registry();
    auto witnesses = make207(fixture);
    const auto one = run216(fixture, registry, witnesses, 1);
    CHECK(one.achieved_cell_count == 1 && one.split_count == 0);
    CHECK(!one.finite_partition_correlation_recovered);
    CHECK(one.maximum_constraint_ratio <=
          std::nextafter(std::nextafter(std::nextafter(std::nextafter(
              std::nextafter(std::nextafter(std::nextafter(std::nextafter(
                  one.baseline_maximum_constraint_ratio, INFINITY), INFINITY),
                  INFINITY), INFINITY), INFINITY), INFINITY), INFINITY), INFINITY));

    const auto four = run216(fixture, registry, witnesses, 4);
    CHECK(four.achieved_cell_count == 4 && four.split_count == 3);
    CHECK(four.finite_partition_correlation_recovered);
    CHECK(four.maximum_constraint_ratio <= one.maximum_constraint_ratio);
    double previous_ratio = one.maximum_constraint_ratio;
    for (uint32_t budget = 2; budget <= 4; ++budget) {
      const auto nested = run216(fixture, registry, witnesses, budget);
      double allowance = previous_ratio;
      for (uint32_t ulp = 0; ulp < 8; ++ulp)
        allowance = std::nextafter(allowance, INFINITY);
      CHECK(nested.maximum_constraint_ratio <= allowance);
      previous_ratio = nested.maximum_constraint_ratio;
    }
    for (uint32_t cell = 0; cell < four.achieved_cell_count; ++cell) {
      CHECK(four.cells[cell].position_lower[0] >= fixture.s.results[0].position_lower);
      CHECK(four.cells[cell].position_upper[0] <= fixture.s.results[0].position_upper);
      CHECK(four.cells[cell].velocity_lower[0] >= fixture.s.results[0].velocity_lower);
      CHECK(four.cells[cell].velocity_upper[0] <= fixture.s.results[0].velocity_upper);
      CHECK(four.cells[cell].position_lower[0] <= fixture.s.results[0].position_nominal);
      CHECK(fixture.s.results[0].position_nominal <=
            four.cells[cell].position_upper[0]);
      CHECK(four.cells[cell].velocity_lower[0] <= fixture.s.results[0].velocity_nominal);
      CHECK(fixture.s.results[0].velocity_nominal <=
            four.cells[cell].velocity_upper[0]);
    }
    const auto saturated = run216(fixture, registry, witnesses, 64);
    CHECK(saturated.achieved_cell_count == 4);
    CHECK(saturated.stop_reason ==
          WM_LIVE_PARTITIONED_STATE_ACTUATOR_STOP_UNSPLITTABLE);

    const auto repeated = run216(fixture, registry, witnesses, 4);
    CHECK(std::memcmp(&four, &repeated, sizeof(four)) == 0);

    F serial;
    serial.a.body_count = 2;
    serial.a.active_joint_count = 2;
    auto& serial_child = serial.a.bodies[1];
    serial_child = serial.a.bodies[0];
    serial_child.body_id = 34;
    serial_child.parent_body_id = 31;
    serial_child.joint_id = 35;
    serial_child.body_frame = 36;
    auto& serial_state = serial.a.states[1];
    serial_state = serial.a.states[0];
    serial_state.joint_id = 35;
    serial_state.position = -.1;
    serial_state.velocity = -.2;
    serial_state.acceleration = -.3;
    serial.refresh_effort();
    serial.exact_uncertainty();
    serial.refresh_parameter();
    std::memset(&serial.s, 0, sizeof(serial.s));
    serial.make_state(0, -.2, .2, -.5, .5, -2, 2);
    serial.make_state(1, -.3, .1, -.6, .2, -2, 2);
    auto serial_witnesses = make207(serial);
    auto serial_registry = registry_for(serial);
    const auto serial_partition = run216(serial, serial_registry,
                                         serial_witnesses, 8);
    CHECK(serial_partition.active_joint_count == 2);
    CHECK(serial_partition.achieved_cell_count == 8);
    CHECK(serial_partition.results[0].joint_id !=
          serial_partition.results[1].joint_id);

    F branch;
    branch.a.body_count = 3;
    branch.a.active_joint_count = 3;
    for (uint32_t i = 1; i < 3; ++i) {
      auto& body = branch.a.bodies[i];
      body = branch.a.bodies[0];
      body.body_id = 31 + i;
      body.parent_body_id = 31;
      body.joint_id = 32 + i;
      body.body_frame = 33 + i;
      auto& state = branch.a.states[i];
      state = branch.a.states[0];
      state.joint_id = body.joint_id;
      state.position = .02 * i;
      state.velocity = .1 * i;
      state.acceleration = .3 * i;
    }
    branch.refresh_effort();
    branch.exact_uncertainty();
    branch.refresh_parameter();
    std::memset(&branch.s, 0, sizeof(branch.s));
    for (uint32_t i = 0; i < 3; ++i)
      branch.make_state(i, -.2, .2, -1, 1, -2, 2);
    auto branch_witnesses = make207(branch);
    auto branch_registry = registry_for(branch);
    const auto branch_partition = run216(branch, branch_registry,
                                         branch_witnesses, 16);
    CHECK(branch_partition.active_joint_count == 3);
    CHECK(branch_partition.achieved_cell_count == 16);

    F mixed;
    auto& mixed_root = mixed.a.bodies[0];
    mixed_root.joint_type = WM_JOINT_REVOLUTE;
    mixed_root.coordinate_unit = WM_UNIT_RADIAN;
    std::memset(mixed_root.joint_axis_body, 0,
                sizeof(mixed_root.joint_axis_body));
    mixed_root.joint_axis_body[2] = 1;
    mixed.a.states[0].coordinate_unit = WM_UNIT_RADIAN;
    mixed.a.states[0].position = .2;
    mixed.a.states[0].velocity = .3;
    mixed.a.states[0].acceleration = .4;
    mixed.a.body_count = 2;
    mixed.a.active_joint_count = 2;
    auto& mixed_child = mixed.a.bodies[1];
    mixed_child = mixed.a.bodies[0];
    mixed_child.body_id = 34;
    mixed_child.parent_body_id = 31;
    mixed_child.joint_id = 35;
    mixed_child.body_frame = 36;
    mixed_child.joint_type = WM_JOINT_PRISMATIC;
    mixed_child.coordinate_unit = WM_UNIT_METER;
    std::memset(mixed_child.joint_axis_body, 0,
                sizeof(mixed_child.joint_axis_body));
    mixed_child.joint_axis_body[3] = 1;
    auto& mixed_state = mixed.a.states[1];
    mixed_state = mixed.a.states[0];
    mixed_state.joint_id = 35;
    mixed_state.coordinate_unit = WM_UNIT_METER;
    mixed_state.position = .1;
    mixed_state.velocity = -.2;
    mixed_state.acceleration = .3;
    mixed.refresh_effort();
    mixed.exact_uncertainty();
    mixed.refresh_parameter();
    std::memset(&mixed.s, 0, sizeof(mixed.s));
    mixed.make_state(0, -1, 1, -2, 2, -1, 1);
    mixed.make_state(1, -.2, .2, -1, 1, -1, 1);
    auto mixed_witnesses = make207(mixed);
    auto mixed_registry = registry_for(mixed);
    const auto mixed_partition = run216(mixed, mixed_registry,
                                        mixed_witnesses, 8);
    CHECK(mixed_partition.active_joint_count == 2);
    CHECK(mixed_partition.results[0].joint_type !=
          mixed_partition.results[1].joint_type);

    auto exposure_registry = registry;
    exposure_registry.prior_exposure_count = 1;
    auto& prior = exposure_registry.prior_exposures[0];
    prior.struct_size = sizeof(prior);
    prior.abi_version = 10;
    prior.initialized = 1;
    prior.actuator_id = exposure_registry.models[0].model.actuator_id;
    prior.last_timestamp_s = .5;
    prior.peak_exposure_s = .2;
    const auto baseline_exposure = run215(fixture, exposure_registry);
    const auto exposure = run216(fixture, exposure_registry, witnesses, 4);
    CHECK(exposure.next_exposures[0].peak_exposure_s ==
          baseline_exposure.next_exposures[0].peak_exposure_s);

    {
      fixture.s.witness_identity = id(&witnesses, sizeof(witnesses));
      const auto combined = run(fixture);
      auto baseline_request = bind215(fixture, registry, combined);
      wm_live_combined_interval_actuator_certificate baseline{};
      wm_live_combined_interval_actuator_summary baseline_summary{};
      CHECK(wm_evaluate_live_combined_interval_actuator_feasibility(
                &baseline_request, &baseline, &baseline_summary) == 0);
      wm_live_partitioned_state_actuator_request request{};
      request.struct_size = sizeof(request);
      request.abi_version = 216;
      request.proposal_only = 1;
      request.revision = 1;
      request.requested_cell_budget = 4;
      request.evidence_hash = 620;
      request.evaluation_id = 621;
      request.provenance_hash = 622;
      request.expected_baseline_certificate_identity = id(&baseline, sizeof(baseline));
      request.expected_witness_identity = id(&witnesses, sizeof(witnesses));
      request.baseline_request = &baseline_request;
      request.baseline_certificate = &baseline;
      request.witnesses = &witnesses;
      request.position_scales[0] = request.velocity_scales[0] = 1;
      wm_live_partitioned_state_actuator_certificate atomic_output{};
      wm_live_partitioned_state_actuator_summary atomic_summary{};
      std::memset(&atomic_output, 0xa5, sizeof(atomic_output));
      std::memset(&atomic_summary, 0x5a, sizeof(atomic_summary));
      const auto before_output = atomic_output;
      const auto before_summary = atomic_summary;
      request.expected_witness_identity ^= 1;
      CHECK(wm_evaluate_live_partitioned_state_actuator_feasibility(
                &request, &atomic_output, &atomic_summary) == 1);
      CHECK(std::memcmp(&atomic_output, &before_output, sizeof(atomic_output)) == 0);
      CHECK(std::memcmp(&atomic_summary, &before_summary, sizeof(atomic_summary)) == 0);
      request.expected_witness_identity ^= 1;
      request.position_scales[0] = 0;
      CHECK(wm_evaluate_live_partitioned_state_actuator_feasibility(
                &request, &atomic_output, &atomic_summary) == 1);
      request.position_scales[0] = 1;
      request.requested_cell_budget = 65;
      CHECK(wm_evaluate_live_partitioned_state_actuator_feasibility(
                &request, &atomic_output, &atomic_summary) == 1);
      request.requested_cell_budget = 4;
      request.velocity_scales[0] = INFINITY;
      CHECK(wm_evaluate_live_partitioned_state_actuator_feasibility(
                &request, &atomic_output, &atomic_summary) == 1);
      request.velocity_scales[0] = 1;
      CHECK(wm_evaluate_live_partitioned_state_actuator_feasibility(
                &request, &atomic_output,
                reinterpret_cast<wm_live_partitioned_state_actuator_summary*>(
                    &atomic_output)) == 7);
    }

    F correlation;
    correlation.a.config.gravity_world[2] = 0;
    correlation.a.states[0].position = 0;
    correlation.a.states[0].velocity = .5;
    correlation.a.states[0].acceleration = 0;
    correlation.a.external_wrenches[0].wrench_body[5] = 0;
    correlation.refresh_effort();
    correlation.exact_uncertainty();
    correlation.refresh_parameter();
    correlation.make_state(0, -.01, .01, 0, 1, -.5, .5);
    auto anti = make207(correlation, -1);
    auto anti_registry = make_registry();
    anti_registry.models[0].model.continuous_effort_limit = 2;
    anti_registry.models[0].model.peak_effort_limit = 10;
    anti_registry.models[0].model.knot_count = 4;
    anti_registry.models[0].model.speed_knots[0] = 0;
    anti_registry.models[0].model.speed_knots[1] = 1;
    anti_registry.models[0].model.speed_knots[2] = 2;
    anti_registry.models[0].model.speed_knots[3] = 10;
    anti_registry.models[0].model.positive_effort_limits[0] = 1;
    anti_registry.models[0].model.positive_effort_limits[1] = .7;
    anti_registry.models[0].model.positive_effort_limits[2] = .5;
    anti_registry.models[0].model.negative_effort_limits[0] = 1;
    anti_registry.models[0].model.negative_effort_limits[1] = .7;
    anti_registry.models[0].model.negative_effort_limits[2] = .5;
    const auto recovered = run216(correlation, anti_registry, anti, 2);
    CHECK(!recovered.baseline_robust_actuator_feasible);
    CHECK(recovered.robust_actuator_feasible);
    CHECK(recovered.maximum_constraint_ratio <
          recovered.baseline_maximum_constraint_ratio);

    std::mt19937_64 generator(553216);
    std::uniform_real_distribution<double> lower_width(.05, 1.5);
    std::uniform_real_distribution<double> upper_width(.05, 1.5);
    std::uniform_real_distribution<double> gain_distribution(-4, 4);
    uint64_t sampled_points = 0;
    for (uint32_t problem = 0; problem < 500; ++problem) {
      F generated;
      if (problem % 5 == 0) {
        auto& body = generated.a.bodies[0];
        body.joint_type = WM_JOINT_REVOLUTE;
        body.coordinate_unit = WM_UNIT_RADIAN;
        std::memset(body.joint_axis_body, 0, sizeof(body.joint_axis_body));
        body.joint_axis_body[2] = 1;
        body.center_of_mass_body_m[0] = .5;
        body.inertia_com_body_kg_m2[0] = body.inertia_com_body_kg_m2[4] =
            body.inertia_com_body_kg_m2[8] = .2;
        generated.a.states[0].coordinate_unit = WM_UNIT_RADIAN;
        generated.a.states[0].position = .2;
        generated.a.states[0].velocity = .4;
        generated.a.states[0].acceleration = .3;
        generated.a.config.gravity_world[0] = 0;
        generated.a.config.gravity_world[1] = -9.81;
        generated.a.config.gravity_world[2] = 0;
        generated.a.external_wrench_count = 0;
        std::memset(generated.a.external_wrenches, 0,
                    sizeof(generated.a.external_wrenches));
        generated.refresh_effort();
        generated.exact_uncertainty();
        generated.refresh_parameter();
        std::memset(&generated.s, 0, sizeof(generated.s));
      }
      const double nominal_velocity = generated.a.states[0].velocity;
      const double lower = nominal_velocity - lower_width(generator);
      const double upper = nominal_velocity + upper_width(generator);
      const double nominal_position = generated.a.states[0].position;
      generated.make_state(0, nominal_position - .05, nominal_position + .05,
                           lower, upper, 0, 0);
      double gain = gain_distribution(generator);
      if (std::fabs(gain) < .1) gain = gain < 0 ? -.1 : .1;
      auto generated_witnesses = make207(generated, gain);
      auto generated_registry = registry_for(generated);
      const auto partitioned = run216(generated, generated_registry,
                                      generated_witnesses, 2);
      CHECK(partitioned.achieved_cell_count == 2);
      const auto& law = generated_witnesses.witnesses[0];
      for (uint32_t cell = 0; cell < partitioned.achieved_cell_count; ++cell) {
        const auto& enclosure = partitioned.cells[cell];
        for (uint32_t sample = 0; sample <= 16; ++sample) {
          const double alpha = static_cast<double>(sample) / 16.0;
          const double velocity = sample == 0 ? enclosure.velocity_lower[0]
              : sample == 16 ? enclosure.velocity_upper[0]
              : enclosure.velocity_lower[0] +
                    alpha * (enclosure.velocity_upper[0] -
                             enclosure.velocity_lower[0]);
          const double acceleration = law.velocity_gain * velocity + law.bias;
          wm_joint_dynamics_state state = generated.a.states[0];
          state.position = generated.s.results[0].position_nominal;
          state.velocity = velocity;
          state.acceleration = acceleration;
          const double effort = nominal_effort(
              generated, generated.a.bodies, &state,
              generated.a.external_wrenches);
          CHECK(enclosure.acceleration_lower[0] <= acceleration &&
                acceleration <= enclosure.acceleration_upper[0]);
          CHECK(enclosure.effort_lower[0] <= effort &&
                effort <= enclosure.effort_upper[0]);
          ++sampled_points;
        }
      }
      for (uint32_t sample = 0; sample <= 32; ++sample) {
        const double alpha = static_cast<double>(sample) / 32.0;
        const double velocity = sample == 0 ? lower
            : sample == 32 ? upper : lower + alpha * (upper - lower);
        bool covered = false;
        for (uint32_t cell = 0; cell < partitioned.achieved_cell_count; ++cell)
          covered = covered ||
              (partitioned.cells[cell].velocity_lower[0] <= velocity &&
               velocity <= partitioned.cells[cell].velocity_upper[0]);
        CHECK(covered);
      }
    }
    CHECK(sampled_points == 17000);
  }
} partitioned_state_actuator_runner;

wm_live_arbitrary_state_cell_dynamics_request bind217(
    F& fixture, wm_live_affine_acceleration_witness_certificate& witnesses,
    const wm_live_state_parameter_interval_dynamics_certificate& source,
    double q_lower, double q_upper, double v_lower, double v_upper) {
  wm_live_arbitrary_state_cell_dynamics_request request{};
  request.struct_size = sizeof(request);
  request.abi_version = 217;
  request.proposal_only = 1;
  request.revision = 1;
  request.cell_count = fixture.s.active_joint_count;
  request.evidence_hash = 701;
  request.provenance_hash = 702;
  request.expected_source_dynamics_identity = id(&source, sizeof(source));
  request.expected_state_intervals_identity = id(&fixture.s, sizeof(fixture.s));
  request.expected_parameter_interval_identity = id(&fixture.p, sizeof(fixture.p));
  request.expected_assembly_identity = id(&fixture.a, sizeof(fixture.a));
  request.expected_effort_identity = id(&fixture.e, sizeof(fixture.e));
  request.expected_uncertainty_identity = id(&fixture.u, sizeof(fixture.u));
  request.expected_witness_identity = id(&witnesses, sizeof(witnesses));
  request.source_dynamics = &source;
  request.state_intervals = &fixture.s;
  request.parameter_interval = &fixture.p;
  request.assembly = &fixture.a;
  request.effort = &fixture.e;
  request.uncertainty = &fixture.u;
  request.witnesses = &witnesses;
  for (uint32_t i = 0; i < fixture.s.active_joint_count; ++i) {
    const auto& state = fixture.s.results[i];
    auto& cell = request.cells[i];
    cell.struct_size = sizeof(cell);
    cell.abi_version = 217;
    cell.cell_index = i;
    cell.body_index = state.body_index;
    cell.joint_type = state.joint_type;
    cell.coordinate_unit = state.coordinate_unit;
    cell.velocity_unit = state.velocity_unit;
    cell.body_id = state.body_id;
    cell.joint_id = state.joint_id;
    cell.entity_id = state.entity_id;
    cell.target_channel_id = state.target_channel_id;
    cell.position_lower = i ? state.position_lower : q_lower;
    cell.position_upper = i ? state.position_upper : q_upper;
    cell.velocity_lower = i ? state.velocity_lower : v_lower;
    cell.velocity_upper = i ? state.velocity_upper : v_upper;
  }
  request.cell_id = id(request.cells, sizeof(request.cells));
  return request;
}

wm_live_arbitrary_state_cell_dynamics_certificate evaluate217(
    wm_live_arbitrary_state_cell_dynamics_request& request,
    uint32_t expected = 0) {
  wm_live_arbitrary_state_cell_dynamics_certificate certificate{};
  wm_live_arbitrary_state_cell_dynamics_summary summary{};
  const uint32_t status = wm_evaluate_live_arbitrary_state_cell_interval_dynamics(
      &request, &certificate, &summary);
  if (status != expected)
    std::fprintf(stderr, "unexpected ABI217 status=%u expected=%u\n", status,
                 expected);
  CHECK(status == expected);
  if (!expected) {
    CHECK(certificate.accepted && certificate.evaluated && certificate.proposal_only);
    CHECK(certificate.lineage_valid && certificate.source_dynamics_reproduced);
    CHECK(certificate.source_acceleration_images_reproduced);
    CHECK(certificate.cell_inside_source && certificate.cell_complete);
    CHECK(certificate.arbitrary_non_nominal_cell_supported);
    CHECK(certificate.interval_inclusion_proven && certificate.source_box_isotonic);
    CHECK(!certificate.nominal_containment_required);
    CHECK(!certificate.nominal_effort_reproduced);
    CHECK(!certificate.exact_interval_hull_proven);
    CHECK(!certificate.exact_reachable_set_proven);
    CHECK(!certificate.full_correlation_preserved);
    CHECK(!certificate.physical_parameter_set_proven);
    CHECK(!certificate.real_state_parameter_containment_proven);
    CHECK(!certificate.statistical_coverage_proven && !certificate.calibration_valid);
    CHECK(!certificate.actuator_feasible && !certificate.continuous_feedback_proven);
    CHECK(!certificate.collision_free && !certificate.runtime_active);
    CHECK(!certificate.controller_authorized && !certificate.policy_authorized);
    CHECK(!certificate.hardware_approved && !certificate.safety_authorized);
    CHECK(!certificate.deployment_authorized && !certificate.execution_authorized);
    CHECK(summary.cell_id == certificate.cell_id);
  }
  return certificate;
}

void configure217_multibody(F& fixture, uint32_t body_count, bool branched,
                            bool mixed) {
  fixture.a.body_count = body_count;
  fixture.a.active_joint_count = body_count;
  for (uint32_t i = 1; i < body_count; ++i) {
    auto& body = fixture.a.bodies[i];
    body = fixture.a.bodies[0];
    body.body_id = 31 + i;
    body.parent_body_id = branched ? 31 : 30 + i;
    body.joint_id = 32 + i;
    body.body_frame = 33 + i;
    auto& state = fixture.a.states[i];
    state = fixture.a.states[0];
    state.joint_id = body.joint_id;
    state.position = .02 * i;
    state.velocity = -.1 * i;
    state.acceleration = .2 * i;
  }
  if (mixed) {
    auto& body = fixture.a.bodies[0];
    body.joint_type = WM_JOINT_REVOLUTE;
    body.coordinate_unit = WM_UNIT_RADIAN;
    std::memset(body.joint_axis_body, 0, sizeof(body.joint_axis_body));
    body.joint_axis_body[2] = 1;
    body.center_of_mass_body_m[0] = .5;
    body.inertia_com_body_kg_m2[0] = body.inertia_com_body_kg_m2[4] =
        body.inertia_com_body_kg_m2[8] = .2;
    fixture.a.states[0].coordinate_unit = WM_UNIT_RADIAN;
  }
  fixture.refresh_effort();
  fixture.exact_uncertainty();
  fixture.refresh_parameter();
  std::memset(&fixture.s, 0, sizeof(fixture.s));
  for (uint32_t i = 0; i < body_count; ++i)
    fixture.make_state(i, fixture.a.states[i].position - .2,
                       fixture.a.states[i].position + .2,
                       fixture.a.states[i].velocity - .5,
                       fixture.a.states[i].velocity + .5, -1, 1);
}

struct ArbitraryStateCellDynamicsRunner {
  ArbitraryStateCellDynamicsRunner() {
    F fixture;
    auto witnesses = make207(fixture, -1.25);
    const auto source = run(fixture);
    const auto& state = fixture.s.results[0];
    auto whole_request = bind217(fixture, witnesses, source,
                                 state.position_lower, state.position_upper,
                                 state.velocity_lower, state.velocity_upper);
    const auto whole = evaluate217(whole_request);
    CHECK(whole.results[0].effort_lower <= source.results[0].effort_lower);
    CHECK(whole.results[0].effort_upper >= source.results[0].effort_upper);

    const double q_mid = (state.position_lower + state.position_upper) * .5;
    const double v_mid = (state.velocity_lower + state.velocity_upper) * .5;
    auto lower_request = bind217(fixture, witnesses, source, state.position_lower,
                                 std::nextafter(q_mid, -INFINITY),
                                 state.velocity_lower,
                                 std::nextafter(v_mid, -INFINITY));
    const auto lower = evaluate217(lower_request);
    CHECK(!lower.results[0].nominal_position_contained);
    CHECK(!lower.results[0].nominal_velocity_contained);
    CHECK(!lower.results[0].nominal_state_contained);
    CHECK(lower.results[0].effort_lower >=
          std::nextafter(std::nextafter(std::nextafter(std::nextafter(
          std::nextafter(std::nextafter(std::nextafter(std::nextafter(
              source.results[0].effort_lower, -INFINITY), -INFINITY), -INFINITY),
              -INFINITY), -INFINITY), -INFINITY), -INFINITY), -INFINITY));

    auto q_only_request = bind217(fixture, witnesses, source,
                                  state.position_lower,
                                  std::nextafter(q_mid, -INFINITY),
                                  state.velocity_lower, state.velocity_upper);
    const auto q_only = evaluate217(q_only_request);
    CHECK(!q_only.results[0].nominal_position_contained);
    CHECK(q_only.results[0].nominal_velocity_contained);
    auto v_only_request = bind217(fixture, witnesses, source,
                                  state.position_lower, state.position_upper,
                                  state.velocity_lower,
                                  std::nextafter(v_mid, -INFINITY));
    const auto v_only = evaluate217(v_only_request);
    CHECK(v_only.results[0].nominal_position_contained);
    CHECK(!v_only.results[0].nominal_velocity_contained);

    const double nested_q_upper =
        (state.position_lower + std::nextafter(q_mid, -INFINITY)) * .5;
    const double nested_v_upper =
        (state.velocity_lower + std::nextafter(v_mid, -INFINITY)) * .5;
    auto nested_request = bind217(fixture, witnesses, source,
                                  state.position_lower, nested_q_upper,
                                  state.velocity_lower, nested_v_upper);
    const auto nested = evaluate217(nested_request);
    double nested_lower_allowance = lower.results[0].effort_lower;
    double nested_upper_allowance = lower.results[0].effort_upper;
    for (uint32_t ulp = 0; ulp < 8; ++ulp) {
      nested_lower_allowance = std::nextafter(nested_lower_allowance, -INFINITY);
      nested_upper_allowance = std::nextafter(nested_upper_allowance, INFINITY);
    }
    CHECK(nested.results[0].effort_lower >= nested_lower_allowance);
    CHECK(nested.results[0].effort_upper <= nested_upper_allowance);

    auto upper_request = bind217(fixture, witnesses, source,
                                 std::nextafter(q_mid, INFINITY),
                                 state.position_upper,
                                 std::nextafter(v_mid, INFINITY),
                                 state.velocity_upper);
    const auto upper = evaluate217(upper_request);
    CHECK(!upper.results[0].nominal_state_contained);
    CHECK(upper.results[0].effort_upper <=
          std::nextafter(std::nextafter(std::nextafter(std::nextafter(
          std::nextafter(std::nextafter(std::nextafter(std::nextafter(
              source.results[0].effort_upper, INFINITY), INFINITY), INFINITY),
              INFINITY), INFINITY), INFINITY), INFINITY), INFINITY));

    auto point_request = bind217(fixture, witnesses, source, state.position_lower,
                                 state.position_lower, state.velocity_upper,
                                 state.velocity_upper);
    const auto point = evaluate217(point_request);
    CHECK(point.results[0].position_lower == point.results[0].position_upper);
    CHECK(point.results[0].velocity_lower == point.results[0].velocity_upper);

    auto adjacent_request = bind217(
        fixture, witnesses, source, state.position_lower,
        std::nextafter(state.position_lower, INFINITY), state.velocity_lower,
        std::nextafter(state.velocity_lower, INFINITY));
    CHECK(evaluate217(adjacent_request).evaluated);

    for (uint32_t topology = 0; topology < 3; ++topology) {
      F multibody;
      configure217_multibody(multibody, topology == 1 ? 3 : 2,
                             topology == 1, topology == 2);
      auto multibody_witnesses = make207(multibody, topology == 1 ? -1.5 : .75);
      const auto multibody_source = run(multibody);
      const auto& root = multibody.s.results[0];
      const double root_q_mid = (root.position_lower + root.position_upper) * .5;
      const double root_v_mid = (root.velocity_lower + root.velocity_upper) * .5;
      auto multibody_request = bind217(
          multibody, multibody_witnesses, multibody_source,
          root.position_lower, std::nextafter(root_q_mid, -INFINITY),
          root.velocity_lower, std::nextafter(root_v_mid, -INFINITY));
      const auto multibody_cell = evaluate217(multibody_request);
      CHECK(multibody_cell.body_count == multibody.a.body_count);
      CHECK(multibody_cell.active_joint_count == multibody.a.active_joint_count);
      CHECK(!multibody_cell.results[0].nominal_state_contained);
      for (uint32_t i = 1; i < multibody.a.active_joint_count; ++i)
        CHECK(multibody_cell.results[i].nominal_state_contained);
      if (topology == 2)
        CHECK(multibody_cell.results[0].joint_type !=
              multibody_cell.results[1].joint_type);
    }

    const auto repeated = evaluate217(lower_request);
    CHECK(std::memcmp(&lower, &repeated, sizeof(lower)) == 0);

    wm_live_arbitrary_state_cell_dynamics_certificate atomic{};
    wm_live_arbitrary_state_cell_dynamics_summary atomic_summary{};
    std::memset(&atomic, 0xa5, sizeof(atomic));
    std::memset(&atomic_summary, 0x5a, sizeof(atomic_summary));
    const auto atomic_before = atomic;
    const auto summary_before = atomic_summary;
    auto invalid_request = lower_request;
    invalid_request.expected_witness_identity ^= 1;
    CHECK(wm_evaluate_live_arbitrary_state_cell_interval_dynamics(
              &invalid_request, &atomic, &atomic_summary) == 1);
    CHECK(std::memcmp(&atomic, &atomic_before, sizeof(atomic)) == 0);
    CHECK(std::memcmp(&atomic_summary, &summary_before, sizeof(atomic_summary)) == 0);
    invalid_request = lower_request;
    invalid_request.cells[0].position_lower =
        std::nextafter(state.position_lower, -INFINITY);
    invalid_request.cell_id = id(invalid_request.cells, sizeof(invalid_request.cells));
    evaluate217(invalid_request, 1);
    invalid_request = lower_request;
    invalid_request.cells[0].velocity_unit ^= 1;
    invalid_request.cell_id = id(invalid_request.cells, sizeof(invalid_request.cells));
    evaluate217(invalid_request, 1);
    invalid_request = lower_request;
    invalid_request.cells[1].body_id = 999;
    invalid_request.cell_id = id(invalid_request.cells, sizeof(invalid_request.cells));
    evaluate217(invalid_request, 1);
    invalid_request = lower_request;
    invalid_request.cells[0].velocity_upper = INFINITY;
    invalid_request.cell_id = id(invalid_request.cells, sizeof(invalid_request.cells));
    evaluate217(invalid_request, 1);
    CHECK(wm_evaluate_live_arbitrary_state_cell_interval_dynamics(
              &lower_request, &atomic,
              reinterpret_cast<wm_live_arbitrary_state_cell_dynamics_summary*>(
                  &atomic)) == 7);

    std::mt19937_64 generator(554217);
    std::uniform_real_distribution<double> gain_distribution(-4, 4);
    uint64_t physical_samples = 0;
    uint32_t revolute_cells = 0, prismatic_cells = 0;
    for (uint32_t problem = 0; problem < 1000; ++problem) {
      F generated;
      if (problem % 5 == 0) {
        auto& body = generated.a.bodies[0];
        body.joint_type = WM_JOINT_REVOLUTE;
        body.coordinate_unit = WM_UNIT_RADIAN;
        std::memset(body.joint_axis_body, 0, sizeof(body.joint_axis_body));
        body.joint_axis_body[2] = 1;
        body.center_of_mass_body_m[0] = .5;
        body.inertia_com_body_kg_m2[0] = body.inertia_com_body_kg_m2[4] =
            body.inertia_com_body_kg_m2[8] = .2;
        generated.a.states[0].coordinate_unit = WM_UNIT_RADIAN;
        generated.a.states[0].position = .2;
        generated.a.states[0].velocity = .4;
        generated.a.states[0].acceleration = .3;
        generated.a.config.gravity_world[0] = 0;
        generated.a.config.gravity_world[1] = -9.81;
        generated.a.config.gravity_world[2] = 0;
        generated.a.external_wrench_count = 0;
        std::memset(generated.a.external_wrenches, 0,
                    sizeof(generated.a.external_wrenches));
        generated.refresh_effort();
        generated.exact_uncertainty();
        generated.refresh_parameter();
        std::memset(&generated.s, 0, sizeof(generated.s));
        ++revolute_cells;
      } else {
        ++prismatic_cells;
      }
      generated.make_state(0, generated.a.states[0].position - .2,
                           generated.a.states[0].position + .2,
                           generated.a.states[0].velocity - 1,
                           generated.a.states[0].velocity + 1, 0, 0);
      double gain = gain_distribution(generator);
      if (std::fabs(gain) < .1) gain = gain < 0 ? -.1 : .1;
      auto generated_witnesses = make207(generated, gain);
      const auto generated_source = run(generated);
      const auto& interval = generated.s.results[0];
      const bool choose_lower = (problem & 1) == 0;
      const double qmid = (interval.position_lower + interval.position_upper) * .5;
      const double vmid = (interval.velocity_lower + interval.velocity_upper) * .5;
      const double ql = choose_lower ? interval.position_lower
                                     : std::nextafter(qmid, INFINITY);
      const double qu = choose_lower ? std::nextafter(qmid, -INFINITY)
                                     : interval.position_upper;
      const double vl = choose_lower ? interval.velocity_lower
                                     : std::nextafter(vmid, INFINITY);
      const double vu = choose_lower ? std::nextafter(vmid, -INFINITY)
                                     : interval.velocity_upper;
      auto generated_request = bind217(generated, generated_witnesses,
                                       generated_source, ql, qu, vl, vu);
      const auto enclosure = evaluate217(generated_request);
      CHECK(!enclosure.results[0].nominal_state_contained);
      const auto& law = generated_witnesses.witnesses[0];
      for (uint32_t sample = 0; sample <= 16; ++sample) {
        const double alpha = static_cast<double>(sample) / 16.0;
        wm_joint_dynamics_state exact_state = generated.a.states[0];
        exact_state.position = ql + alpha * (qu - ql);
        exact_state.velocity = vl + alpha * (vu - vl);
        exact_state.acceleration = law.position_gain * exact_state.position +
                                   law.velocity_gain * exact_state.velocity +
                                   law.bias;
        const double exact_effort = nominal_effort(
            generated, generated.a.bodies, &exact_state,
            generated.a.external_wrenches);
        CHECK(enclosure.results[0].acceleration_lower <= exact_state.acceleration);
        CHECK(exact_state.acceleration <= enclosure.results[0].acceleration_upper);
        CHECK(enclosure.results[0].effort_lower <= exact_effort);
        CHECK(exact_effort <= enclosure.results[0].effort_upper);
        ++physical_samples;
      }
    }
    CHECK(revolute_cells == 200 && prismatic_cells == 800);
    CHECK(physical_samples == 17000);
  }
} arbitrary_state_cell_dynamics_runner;

wm_live_adaptive_state_partition_actuator_certificate run218(
    F& fixture, wm_live_actuator_model_registry& registry,
    wm_live_affine_acceleration_witness_certificate& witnesses,
    uint32_t leaf_budget, uint32_t expected = 0, uint32_t fault = 0,
    double position_scale = 1) {
  fixture.s.witness_identity = id(&witnesses, sizeof(witnesses));
  const auto combined = run(fixture);
  auto combined_request = bind215(fixture, registry, combined);
  wm_live_combined_interval_actuator_certificate combined_certificate{};
  wm_live_combined_interval_actuator_summary combined_summary{};
  CHECK(wm_evaluate_live_combined_interval_actuator_feasibility(
            &combined_request, &combined_certificate, &combined_summary) == 0);
  wm_live_partitioned_state_actuator_request partition_request{};
  partition_request.struct_size = sizeof(partition_request);
  partition_request.abi_version = 216;
  partition_request.proposal_only = 1;
  partition_request.revision = 1;
  partition_request.requested_cell_budget = 4;
  partition_request.evidence_hash = 801;
  partition_request.evaluation_id = 802;
  partition_request.provenance_hash = 803;
  partition_request.expected_baseline_certificate_identity =
      id(&combined_certificate, sizeof(combined_certificate));
  partition_request.expected_witness_identity = id(&witnesses, sizeof(witnesses));
  partition_request.baseline_request = &combined_request;
  partition_request.baseline_certificate = &combined_certificate;
  partition_request.witnesses = &witnesses;
  for (uint32_t i = 0; i < fixture.s.active_joint_count; ++i) {
    partition_request.position_scales[i] = position_scale;
    partition_request.velocity_scales[i] = 1;
  }
  wm_live_partitioned_state_actuator_certificate partition_certificate{};
  wm_live_partitioned_state_actuator_summary partition_summary{};
  CHECK(wm_evaluate_live_partitioned_state_actuator_feasibility(
            &partition_request, &partition_certificate, &partition_summary) == 0);
  wm_live_adaptive_state_partition_actuator_request request{};
  request.struct_size = sizeof(request);
  request.abi_version = 218;
  request.proposal_only = 1;
  request.revision = 1;
  request.requested_leaf_budget = leaf_budget;
  request.evidence_hash = 811;
  request.evaluation_id = 812;
  request.provenance_hash = 813;
  request.expected_baseline_partition_identity =
      id(&partition_certificate, sizeof(partition_certificate));
  request.baseline_partition_request = &partition_request;
  request.baseline_partition_certificate = &partition_certificate;
  wm_live_adaptive_state_partition_actuator_certificate certificate{};
  wm_live_adaptive_state_partition_actuator_summary summary{};
  if (fault == 1) request.expected_baseline_partition_identity ^= 1;
  if (fault == 2) request.requested_leaf_budget = 65;
  if (fault == 3) request.reserved0 = 1;
  if (fault == 4) partition_request.expected_witness_identity ^= 1;
  if (expected) {
    std::memset(&certificate, 0xa5, sizeof(certificate));
    std::memset(&summary, 0x5a, sizeof(summary));
  }
  const auto certificate_before = certificate;
  const auto summary_before = summary;
  const uint32_t status = fault == 5
      ? wm_evaluate_live_adaptive_state_partition_actuator_feasibility(
            &request, &certificate,
            reinterpret_cast<wm_live_adaptive_state_partition_actuator_summary*>(
                &certificate))
      : wm_evaluate_live_adaptive_state_partition_actuator_feasibility(
            &request, &certificate, &summary);
  if (status != expected)
    std::fprintf(stderr, "unexpected ABI218 status=%u expected=%u\n", status,
                 expected);
  CHECK(status == expected);
  if (expected) {
    CHECK(std::memcmp(&certificate, &certificate_before,
                      sizeof(certificate)) == 0);
    CHECK(std::memcmp(&summary, &summary_before, sizeof(summary)) == 0);
  }
  if (!expected) {
    CHECK(certificate.accepted && certificate.evaluated && certificate.proposal_only);
    CHECK(certificate.baseline_partition_reproduced);
    CHECK(certificate.arbitrary_cell_dynamics_replayed);
    CHECK(certificate.shared_actuator_kernel_used);
    CHECK(certificate.cover_complete && certificate.leaves_inside_source);
    CHECK(certificate.repeated_non_nominal_splitting_supported);
    CHECK(certificate.midpoint_partition && certificate.same_leaf_actuator_evaluated);
    CHECK(certificate.outward_rounding_applied && certificate.exposure_updated_once);
    CHECK(certificate.partition_bound_nonworsening);
    CHECK(!certificate.full_effort_velocity_correlation_preserved);
    CHECK(!certificate.exact_reachable_set_proven);
    CHECK(!certificate.physical_parameter_set_proven);
    CHECK(!certificate.real_state_parameter_containment_proven);
    CHECK(!certificate.statistical_coverage_proven && !certificate.calibration_valid);
    CHECK(!certificate.continuous_feedback_proven && !certificate.collision_free);
    CHECK(!certificate.runtime_active && !certificate.controller_authorized);
    CHECK(!certificate.policy_authorized && !certificate.hardware_approved);
    CHECK(!certificate.safety_authorized && !certificate.deployment_authorized);
    CHECK(!certificate.execution_authorized);
    CHECK(summary.achieved_leaf_count == certificate.achieved_leaf_count);
  }
  return certificate;
}

double exact_actuator_ratio(const wm_actuator_model& model, double effort,
                            double velocity) {
  const double motor_speed = model.signed_motor_per_joint_ratio * velocity;
  const bool motoring = effort == 0 || velocity == 0 ||
                        ((effort > 0) == (velocity > 0));
  const double motor_effort = motoring
      ? effort / (model.signed_motor_per_joint_ratio * model.efficiency)
      : model.efficiency * effort / model.signed_motor_per_joint_ratio;
  const double effort_bound = std::fabs(motor_effort);
  const double speed_bound = std::fabs(motor_speed);
  double envelope = 0;
  const bool positive = effort == 0 ||
      ((effort > 0) == (model.signed_motor_per_joint_ratio > 0));
  const double* limits = positive ? model.positive_effort_limits
                                  : model.negative_effort_limits;
  if (speed_bound <= 0) {
    envelope = limits[0];
  } else if (speed_bound <= model.no_load_speed) {
    for (uint32_t i = 1; i < model.knot_count; ++i)
      if (speed_bound <= model.speed_knots[i]) {
        const double alpha = (speed_bound - model.speed_knots[i - 1]) /
            (model.speed_knots[i] - model.speed_knots[i - 1]);
        envelope = limits[i - 1] + alpha * (limits[i] - limits[i - 1]);
        break;
      }
  }
  const uint32_t q = motor_speed == 0 || motor_effort == 0 ? 0u
      : motor_speed > 0 ? (motor_effort > 0 ? 0u : 1u)
                        : (motor_effort > 0 ? 2u : 3u);
  if (!(model.quadrant_mask & (1u << q))) return INFINITY;
  return std::max({effort_bound / model.continuous_effort_limit,
                   effort_bound / model.peak_effort_limit,
                   speed_bound / model.no_load_speed,
                   envelope > 0 ? effort_bound / envelope
                                : (effort_bound == 0 ? 0 : INFINITY)});
}

struct AdaptiveStatePartitionActuatorRunner {
  AdaptiveStatePartitionActuatorRunner() {
    F fixture;
    auto witnesses = make207(fixture, -1.25);
    auto registry = make_registry();
    double previous = INFINITY;
    for (uint32_t budget = 1; budget <= 8; ++budget) {
      const auto partition = run218(fixture, registry, witnesses, budget);
      CHECK(partition.achieved_leaf_count == budget);
      CHECK(partition.split_count == budget - 1);
      CHECK(partition.finite_partition_correlation_recovered ==
            (budget > 1 ? 1u : 0u));
      double allowance = previous;
      for (uint32_t ulp = 0; ulp < 8; ++ulp)
        allowance = std::nextafter(allowance, INFINITY);
      CHECK(partition.maximum_constraint_ratio <= allowance);
      previous = partition.maximum_constraint_ratio;
    }
    const auto eight = run218(fixture, registry, witnesses, 8);
    CHECK(eight.maximum_split_depth >= 3);
    bool found_deep_non_nominal = false;
    for (uint32_t leaf = 0; leaf < eight.achieved_leaf_count; ++leaf) {
      const auto& cell = eight.leaves[leaf];
      CHECK(cell.position_lower[0] >= fixture.s.results[0].position_lower);
      CHECK(cell.position_upper[0] <= fixture.s.results[0].position_upper);
      CHECK(cell.velocity_lower[0] >= fixture.s.results[0].velocity_lower);
      CHECK(cell.velocity_upper[0] <= fixture.s.results[0].velocity_upper);
      found_deep_non_nominal = found_deep_non_nominal ||
          (cell.split_depth >= 3 &&
           (cell.position_upper[0] < fixture.s.results[0].position_nominal ||
            cell.position_lower[0] > fixture.s.results[0].position_nominal ||
            cell.velocity_upper[0] < fixture.s.results[0].velocity_nominal ||
            cell.velocity_lower[0] > fixture.s.results[0].velocity_nominal));
    }
    CHECK(found_deep_non_nominal);
    for (uint32_t qi = 0; qi <= 32; ++qi)
      for (uint32_t vi = 0; vi <= 32; ++vi) {
        const auto& source = fixture.s.results[0];
        const double q = source.position_lower +
            static_cast<double>(qi) / 32 *
                (source.position_upper - source.position_lower);
        const double v = source.velocity_lower +
            static_cast<double>(vi) / 32 *
                (source.velocity_upper - source.velocity_lower);
        bool covered = false;
        for (uint32_t leaf = 0; leaf < eight.achieved_leaf_count; ++leaf)
          covered = covered ||
              (eight.leaves[leaf].position_lower[0] <= q &&
               q <= eight.leaves[leaf].position_upper[0] &&
               eight.leaves[leaf].velocity_lower[0] <= v &&
               v <= eight.leaves[leaf].velocity_upper[0]);
        CHECK(covered);
      }
    const auto repeated = run218(fixture, registry, witnesses, 8);
    CHECK(std::memcmp(&eight, &repeated, sizeof(eight)) == 0);

    for (uint32_t topology = 0; topology < 3; ++topology) {
      F multibody;
      configure217_multibody(multibody, topology == 1 ? 3 : 2,
                             topology == 1, topology == 2);
      auto multibody_witnesses = make207(multibody, topology == 1 ? -1.5 : .75);
      auto multibody_registry = registry_for(multibody);
      const auto multibody_partition = run218(
          multibody, multibody_registry, multibody_witnesses, 8);
      CHECK(multibody_partition.achieved_leaf_count == 8);
      CHECK(multibody_partition.active_joint_count ==
            multibody.a.active_joint_count);
      if (topology == 2)
        CHECK(multibody_partition.results[0].joint_type !=
              multibody_partition.results[1].joint_type);
    }

    std::mt19937_64 generator(555218);
    std::uniform_real_distribution<double> gain_distribution(-4, 4);
    uint64_t generated_leaves = 0, direct_samples = 0;
    uint32_t revolute_problems = 0, prismatic_problems = 0;
    for (uint32_t problem = 0; problem < 250; ++problem) {
      F generated;
      if (problem % 5 == 0) {
        auto& body = generated.a.bodies[0];
        body.joint_type = WM_JOINT_REVOLUTE;
        body.coordinate_unit = WM_UNIT_RADIAN;
        std::memset(body.joint_axis_body, 0, sizeof(body.joint_axis_body));
        body.joint_axis_body[2] = 1;
        body.center_of_mass_body_m[0] = .5;
        body.inertia_com_body_kg_m2[0] = body.inertia_com_body_kg_m2[4] =
            body.inertia_com_body_kg_m2[8] = .2;
        generated.a.states[0].coordinate_unit = WM_UNIT_RADIAN;
        generated.a.states[0].position = .2;
        generated.a.states[0].velocity = .4;
        generated.a.states[0].acceleration = .3;
        generated.a.config.gravity_world[0] = 0;
        generated.a.config.gravity_world[1] = -9.81;
        generated.a.config.gravity_world[2] = 0;
        generated.a.external_wrench_count = 0;
        std::memset(generated.a.external_wrenches, 0,
                    sizeof(generated.a.external_wrenches));
        generated.refresh_effort();
        generated.exact_uncertainty();
        generated.refresh_parameter();
        std::memset(&generated.s, 0, sizeof(generated.s));
        ++revolute_problems;
      } else {
        ++prismatic_problems;
      }
      generated.make_state(0, generated.a.states[0].position - .2,
                           generated.a.states[0].position + .2,
                           generated.a.states[0].velocity - 1,
                           generated.a.states[0].velocity + 1, 0, 0);
      double gain = gain_distribution(generator);
      if (std::fabs(gain) < .1) gain = gain < 0 ? -.1 : .1;
      auto generated_witnesses = make207(generated, gain);
      auto generated_registry = registry_for(generated);
      const auto partition = run218(generated, generated_registry,
                                    generated_witnesses, 4);
      CHECK(partition.achieved_leaf_count == 4);
      const auto& law = generated_witnesses.witnesses[0];
      const auto& model = generated_registry.models[0].model;
      for (uint32_t leaf = 0; leaf < partition.achieved_leaf_count; ++leaf) {
        const auto& enclosure = partition.leaves[leaf];
        for (uint32_t sample = 0; sample <= 4; ++sample) {
          const double alpha = static_cast<double>(sample) / 4.0;
          wm_joint_dynamics_state exact_state = generated.a.states[0];
          exact_state.position = enclosure.position_lower[0] + alpha *
              (enclosure.position_upper[0] - enclosure.position_lower[0]);
          exact_state.velocity = enclosure.velocity_lower[0] + alpha *
              (enclosure.velocity_upper[0] - enclosure.velocity_lower[0]);
          exact_state.acceleration = law.position_gain * exact_state.position +
                                     law.velocity_gain * exact_state.velocity +
                                     law.bias;
          const double effort = nominal_effort(
              generated, generated.a.bodies, &exact_state,
              generated.a.external_wrenches);
          CHECK(enclosure.acceleration_lower[0] <= exact_state.acceleration);
          CHECK(exact_state.acceleration <= enclosure.acceleration_upper[0]);
          CHECK(enclosure.effort_lower[0] <= effort);
          CHECK(effort <= enclosure.effort_upper[0]);
          double allowance = enclosure.maximum_constraint_ratio;
          for (uint32_t ulp = 0; ulp < 8; ++ulp)
            allowance = std::nextafter(allowance, INFINITY);
          CHECK(exact_actuator_ratio(model, effort, exact_state.velocity) <=
                allowance);
          ++direct_samples;
        }
        ++generated_leaves;
      }
    }
    CHECK(revolute_problems == 50 && prismatic_problems == 200);
    CHECK(generated_leaves == 1000 && direct_samples == 5000);

    F correlation;
    correlation.a.config.gravity_world[2] = 0;
    correlation.a.states[0].position = 0;
    correlation.a.states[0].velocity = .5;
    correlation.a.states[0].acceleration = 0;
    correlation.a.external_wrenches[0].wrench_body[5] = 0;
    correlation.refresh_effort();
    correlation.exact_uncertainty();
    correlation.refresh_parameter();
    correlation.make_state(0, -.01, .01, 0, 1, -.5, .5);
    auto anti = make207(correlation, -1);
    auto anti_registry = make_registry();
    anti_registry.models[0].model.continuous_effort_limit = 2;
    anti_registry.models[0].model.peak_effort_limit = 10;
    anti_registry.models[0].model.knot_count = 4;
    anti_registry.models[0].model.speed_knots[0] = 0;
    anti_registry.models[0].model.speed_knots[1] = 1;
    anti_registry.models[0].model.speed_knots[2] = 2;
    anti_registry.models[0].model.speed_knots[3] = 10;
    anti_registry.models[0].model.positive_effort_limits[0] = 1;
    anti_registry.models[0].model.positive_effort_limits[1] = .7;
    anti_registry.models[0].model.positive_effort_limits[2] = .5;
    anti_registry.models[0].model.negative_effort_limits[0] = 1;
    anti_registry.models[0].model.negative_effort_limits[1] = .7;
    anti_registry.models[0].model.negative_effort_limits[2] = .5;
    const auto two_leaf = run218(correlation, anti_registry, anti, 2, 0, 0, .01);
    const auto four_leaf = run218(correlation, anti_registry, anti, 4, 0, 0, .01);
    CHECK(four_leaf.maximum_split_depth >= 2);
    CHECK(four_leaf.maximum_constraint_ratio < two_leaf.maximum_constraint_ratio);

    run218(fixture, registry, witnesses, 4, 1, 1);
    run218(fixture, registry, witnesses, 4, 1, 2);
    run218(fixture, registry, witnesses, 4, 1, 3);
    run218(fixture, registry, witnesses, 4, 1, 4);
    run218(fixture, registry, witnesses, 4, 7, 5);
  }
} adaptive_state_partition_actuator_runner;

struct RefinementStepBundle {
  wm_live_state_parameter_interval_dynamics_certificate combined_dynamics{};
  wm_live_combined_interval_actuator_certificate combined{};
  wm_live_combined_interval_actuator_summary combined_summary{};
  wm_live_combined_interval_actuator_request combined_request{};
  wm_live_partitioned_state_actuator_certificate partition{};
  wm_live_partitioned_state_actuator_summary partition_summary{};
  wm_live_partitioned_state_actuator_request partition_request{};
  wm_live_adaptive_state_partition_actuator_request request{};
};

void build_refinement_step(
    RefinementStepBundle& bundle, F& fixture,
    wm_live_actuator_model_registry& registry,
    wm_live_affine_acceleration_witness_certificate& witnesses,
    uint32_t leaf_budget, double position_scale,
    wm_live_adaptive_state_partition_actuator_certificate& certificate) {
  fixture.s.witness_identity = id(&witnesses, sizeof(witnesses));
  bundle.combined_dynamics = run(fixture);
  bundle.combined_request = bind215(fixture, registry, bundle.combined_dynamics);
  CHECK(wm_evaluate_live_combined_interval_actuator_feasibility(
            &bundle.combined_request, &bundle.combined,
            &bundle.combined_summary) == 0);
  auto& partition = bundle.partition_request;
  partition.struct_size = sizeof(partition);
  partition.abi_version = 216;
  partition.proposal_only = 1;
  partition.revision = 1;
  partition.requested_cell_budget = 4;
  partition.evidence_hash = 901;
  partition.evaluation_id = 902;
  partition.provenance_hash = 903;
  partition.expected_baseline_certificate_identity =
      id(&bundle.combined, sizeof(bundle.combined));
  partition.expected_witness_identity = id(&witnesses, sizeof(witnesses));
  partition.baseline_request = &bundle.combined_request;
  partition.baseline_certificate = &bundle.combined;
  partition.witnesses = &witnesses;
  for (uint32_t i = 0; i < fixture.s.active_joint_count; ++i) {
    partition.position_scales[i] = position_scale;
    partition.velocity_scales[i] = 1;
  }
  CHECK(wm_evaluate_live_partitioned_state_actuator_feasibility(
            &partition, &bundle.partition, &bundle.partition_summary) == 0);
  auto& request = bundle.request;
  request.struct_size = sizeof(request);
  request.abi_version = 218;
  request.proposal_only = 1;
  request.revision = 1;
  request.requested_leaf_budget = leaf_budget;
  request.evidence_hash = 911;
  request.evaluation_id = 912 + leaf_budget;
  request.provenance_hash = 913;
  request.expected_baseline_partition_identity =
      id(&bundle.partition, sizeof(bundle.partition));
  request.baseline_partition_request = &partition;
  request.baseline_partition_certificate = &bundle.partition;
  wm_live_adaptive_state_partition_actuator_summary summary{};
  CHECK(wm_evaluate_live_adaptive_state_partition_actuator_feasibility(
            &request, &certificate, &summary) == 0);
}

wm_live_partition_refinement_convergence_certificate audit219(
    wm_live_adaptive_state_partition_actuator_request* requests,
    wm_live_adaptive_state_partition_actuator_certificate* certificates,
    uint32_t count, double absolute_tolerance = 1e-14,
    double relative_tolerance = 1e-14) {
  wm_live_partition_refinement_convergence_request request{};
  request.struct_size = sizeof(request);
  request.abi_version = 219;
  request.proposal_only = 1;
  request.revision = 1;
  request.step_count = count;
  request.required_consecutive_tolerance_steps = 2;
  request.evidence_hash = 921;
  request.evaluation_id = 922;
  request.provenance_hash = 923;
  request.absolute_tolerance = absolute_tolerance;
  request.relative_tolerance = relative_tolerance;
  request.step_requests = requests;
  request.step_certificates = certificates;
  wm_live_partition_refinement_convergence_certificate certificate{};
  wm_live_partition_refinement_convergence_summary summary{};
  CHECK(wm_audit_live_partition_refinement_convergence(
            &request, &certificate, &summary) == 0);
  return certificate;
}

struct PartitionRefinementConvergenceRunner {
  PartitionRefinementConvergenceRunner() {
    F fixture;
    fixture.a.config.gravity_world[2] = 0;
    fixture.a.states[0].position = 0;
    fixture.a.states[0].velocity = .5;
    fixture.a.states[0].acceleration = 0;
    fixture.a.external_wrenches[0].wrench_body[5] = 0;
    fixture.refresh_effort();
    fixture.exact_uncertainty();
    fixture.refresh_parameter();
    fixture.make_state(0, -.01, .01, 0, 1, -.5, .5);
    auto witnesses = make207(fixture, -1);
    auto registry = make_registry();
    registry.models[0].model.continuous_effort_limit = 2;
    registry.models[0].model.peak_effort_limit = 10;
    registry.models[0].model.knot_count = 4;
    registry.models[0].model.speed_knots[0] = 0;
    registry.models[0].model.speed_knots[1] = 1;
    registry.models[0].model.speed_knots[2] = 2;
    registry.models[0].model.speed_knots[3] = 10;
    registry.models[0].model.positive_effort_limits[0] = 1;
    registry.models[0].model.positive_effort_limits[1] = .7;
    registry.models[0].model.positive_effort_limits[2] = .5;
    registry.models[0].model.negative_effort_limits[0] = 1;
    registry.models[0].model.negative_effort_limits[1] = .7;
    registry.models[0].model.negative_effort_limits[2] = .5;

    constexpr uint32_t count = 15;
    auto bundles = std::make_unique<RefinementStepBundle[]>(count);
    auto requests = std::make_unique<
        wm_live_adaptive_state_partition_actuator_request[]>(count);
    auto certificates = std::make_unique<
        wm_live_adaptive_state_partition_actuator_certificate[]>(count);
    for (uint32_t i = 0; i < count; ++i) {
      const uint32_t budget = i < 2 ? i + 1 : i + 2;
      build_refinement_step(bundles[i], fixture, registry, witnesses, budget,
                            1, certificates[i]);
      requests[i] = bundles[i].request;
    }
    wm_live_partition_refinement_convergence_request request{};
    request.struct_size = sizeof(request);
    request.abi_version = 219;
    request.proposal_only = 1;
    request.revision = 1;
    request.step_count = count;
    request.required_consecutive_tolerance_steps = 2;
    request.evidence_hash = 921;
    request.evaluation_id = 922;
    request.provenance_hash = 923;
    request.absolute_tolerance = 1e-14;
    request.relative_tolerance = 1e-14;
    request.step_requests = requests.get();
    request.step_certificates = certificates.get();
    wm_live_partition_refinement_convergence_certificate certificate{};
    wm_live_partition_refinement_convergence_summary summary{};
    CHECK(wm_audit_live_partition_refinement_convergence(
              &request, &certificate, &summary) == 0);
    CHECK(certificate.accepted && certificate.evaluated);
    CHECK(certificate.all_certificates_replayed &&
          certificate.common_source_lineage);
    CHECK(certificate.nested_deterministic_split_lineage &&
          certificate.worst_ratio_monotone);
    CHECK(certificate.one_step_plateau_rejected);
    CHECK(certificate.steps[1].absolute_improvement == 0);
    CHECK(certificate.steps[1].within_declared_tolerance);
    CHECK(certificate.steps[2].absolute_improvement >
          certificate.steps[2].effective_tolerance);
    CHECK(!certificate.steps[2].within_declared_tolerance);
    CHECK(certificate.stable_feasible && !certificate.stable_infeasible);
    CHECK(certificate.tolerance_is_finite_resolution_only);
    CHECK(!certificate.exact_convergence_proven &&
          !certificate.exact_reachable_set_proven);
    CHECK(!certificate.full_correlation_preserved &&
          !certificate.real_world_containment_proven);
    CHECK(!certificate.statistical_coverage_proven &&
          !certificate.calibration_valid);
    CHECK(!certificate.continuous_feedback_proven &&
          !certificate.collision_free && !certificate.runtime_active);
    CHECK(!certificate.controller_authorized &&
          !certificate.policy_authorized && !certificate.hardware_approved);
    CHECK(!certificate.safety_authorized &&
          !certificate.deployment_authorized &&
          !certificate.execution_authorized);
    CHECK(summary.final_maximum_constraint_ratio ==
          certificate.final_maximum_constraint_ratio);
    for (uint32_t i = 1; i < count; ++i)
      CHECK(certificate.steps[i].monotone_from_previous);
    const auto repeated = certificate;
    wm_live_partition_refinement_convergence_summary repeated_summary{};
    CHECK(wm_audit_live_partition_refinement_convergence(
              &request, &certificate, &repeated_summary) == 0);
    CHECK(std::memcmp(&certificate, &repeated, sizeof(certificate)) == 0);

    auto reject = [&](uint32_t expected) {
      wm_live_partition_refinement_convergence_certificate poisoned{};
      wm_live_partition_refinement_convergence_summary poisoned_summary{};
      std::memset(&poisoned, 0xa5, sizeof(poisoned));
      std::memset(&poisoned_summary, 0x5a, sizeof(poisoned_summary));
      const auto before = poisoned;
      const auto before_summary = poisoned_summary;
      CHECK(wm_audit_live_partition_refinement_convergence(
                &request, &poisoned, &poisoned_summary) == expected);
      CHECK(std::memcmp(&poisoned, &before, sizeof(poisoned)) == 0);
      CHECK(std::memcmp(&poisoned_summary, &before_summary,
                        sizeof(poisoned_summary)) == 0);
    };
    certificates[2].maximum_constraint_ratio += 1;
    reject(1);
    build_refinement_step(bundles[2], fixture, registry, witnesses, 4, .01,
                          certificates[2]);
    requests[2] = bundles[2].request;
    const uint32_t saved_budget = requests[2].requested_leaf_budget;
    requests[2].requested_leaf_budget = requests[1].requested_leaf_budget;
    reject(1);
    requests[2].requested_leaf_budget = saved_budget;
    request.required_consecutive_tolerance_steps = 1;
    reject(1);
    request.required_consecutive_tolerance_steps = 2;
    const auto before_alias = certificate;
    CHECK(wm_audit_live_partition_refinement_convergence(
              &request, &certificate,
              reinterpret_cast<wm_live_partition_refinement_convergence_summary*>(
                  &certificate)) == 7);
    CHECK(std::memcmp(&certificate, &before_alias, sizeof(certificate)) == 0);

    {
      auto feasible_registry = registry;
      feasible_registry.models[0].model.continuous_effort_limit = 1e6;
      feasible_registry.models[0].model.peak_effort_limit = 1e6;
      feasible_registry.models[0].model.no_load_speed = 1e6;
      for (uint32_t k = 0; k < feasible_registry.models[0].model.knot_count; ++k) {
        feasible_registry.models[0].model.speed_knots[k] =
            static_cast<double>(k) * 1e6 /
            (feasible_registry.models[0].model.knot_count - 1);
        feasible_registry.models[0].model.positive_effort_limits[k] = 1e6;
        feasible_registry.models[0].model.negative_effort_limits[k] = 1e6;
      }
      RefinementStepBundle feasible_bundles[3]{};
      wm_live_adaptive_state_partition_actuator_request feasible_requests[3]{};
      wm_live_adaptive_state_partition_actuator_certificate feasible_certificates[3]{};
      for (uint32_t i = 0; i < 3; ++i) {
        build_refinement_step(feasible_bundles[i], fixture, feasible_registry,
                              witnesses, i + 1, .01,
                              feasible_certificates[i]);
        feasible_requests[i] = feasible_bundles[i].request;
      }
      const auto feasible = audit219(feasible_requests, feasible_certificates, 3);
      CHECK(feasible.stable_feasible && !feasible.stable_infeasible);
    }

    {
      auto infeasible_registry = registry;
      infeasible_registry.models[0].model.continuous_effort_limit = 1e-6;
      infeasible_registry.models[0].model.peak_effort_limit = 1e-6;
      for (uint32_t k = 0; k < infeasible_registry.models[0].model.knot_count; ++k) {
        infeasible_registry.models[0].model.positive_effort_limits[k] = 1e-6;
        infeasible_registry.models[0].model.negative_effort_limits[k] = 1e-6;
      }
      RefinementStepBundle infeasible_bundles[3]{};
      wm_live_adaptive_state_partition_actuator_request infeasible_requests[3]{};
      wm_live_adaptive_state_partition_actuator_certificate infeasible_certificates[3]{};
      for (uint32_t i = 0; i < 3; ++i) {
        build_refinement_step(infeasible_bundles[i], fixture,
                              infeasible_registry, witnesses, i + 1, 1,
                              infeasible_certificates[i]);
        infeasible_requests[i] = infeasible_bundles[i].request;
      }
      const auto infeasible =
          audit219(infeasible_requests, infeasible_certificates, 3);
      CHECK(infeasible.stable_infeasible && !infeasible.stable_feasible);
    }

    for (uint32_t topology = 0; topology < 3; ++topology) {
      F multibody;
      configure217_multibody(multibody, topology == 1 ? 3 : 2,
                             topology == 1, topology == 2);
      auto multibody_witnesses = make207(
          multibody, topology == 1 ? -1.5 : .75);
      auto multibody_registry = registry_for(multibody);
      RefinementStepBundle topology_bundles[3]{};
      wm_live_adaptive_state_partition_actuator_request topology_requests[3]{};
      wm_live_adaptive_state_partition_actuator_certificate topology_certificates[3]{};
      for (uint32_t i = 0; i < 3; ++i) {
        build_refinement_step(topology_bundles[i], multibody,
                              multibody_registry, multibody_witnesses,
                              (i + 1) * 2, 1, topology_certificates[i]);
        topology_requests[i] = topology_bundles[i].request;
      }
      const auto trajectory =
          audit219(topology_requests, topology_certificates, 3);
      CHECK(trajectory.nested_deterministic_split_lineage);
      CHECK(trajectory.steps[2].achieved_leaf_count == 6);
      if (topology == 2)
        CHECK(topology_certificates[2].results[0].joint_type !=
              topology_certificates[2].results[1].joint_type);
    }

    uint32_t generated_prismatic = 0, generated_revolute = 0;
    for (uint32_t problem = 0; problem < 20; ++problem) {
      F generated;
      configure217_multibody(generated, 1, false, problem % 2 != 0);
      generated.a.states[0].position += .001 * problem;
      generated.refresh_effort();
      generated.exact_uncertainty();
      generated.refresh_parameter();
      std::memset(&generated.s, 0, sizeof(generated.s));
      generated.make_state(0, generated.a.states[0].position - .2,
                           generated.a.states[0].position + .2,
                           generated.a.states[0].velocity - .5,
                           generated.a.states[0].velocity + .5, -1, 1);
      auto generated_witnesses = make207(generated, -.5 - .05 * problem);
      auto generated_registry = registry_for(generated);
      RefinementStepBundle generated_bundles[3]{};
      wm_live_adaptive_state_partition_actuator_request generated_requests[3]{};
      wm_live_adaptive_state_partition_actuator_certificate generated_certificates[3]{};
      for (uint32_t i = 0; i < 3; ++i) {
        build_refinement_step(generated_bundles[i], generated,
                              generated_registry, generated_witnesses,
                              i + 1, 1, generated_certificates[i]);
        generated_requests[i] = generated_bundles[i].request;
      }
      const auto generated_trajectory =
          audit219(generated_requests, generated_certificates, 3);
      CHECK(generated_trajectory.worst_ratio_monotone);
      if (problem % 2) ++generated_revolute;
      else ++generated_prismatic;
    }
    CHECK(generated_prismatic == 10 && generated_revolute == 10);
  }
} partition_refinement_convergence_runner;

wm_live_limiting_witness_guided_partition_request bind220(
    wm_live_adaptive_state_partition_actuator_request& geometry_request,
    wm_live_adaptive_state_partition_actuator_certificate& geometry_certificate,
    wm_live_partition_refinement_convergence_request& convergence_request,
    wm_live_partition_refinement_convergence_certificate& convergence_certificate) {
  wm_live_limiting_witness_guided_partition_request request{};
  request.struct_size = sizeof(request);
  request.abi_version = 220;
  request.proposal_only = 1;
  request.revision = 1;
  request.requested_leaf_budget = geometry_request.requested_leaf_budget;
  request.evidence_hash = 931;
  request.evaluation_id = 932;
  request.provenance_hash = 933;
  request.expected_geometry_partition_identity =
      id(&geometry_certificate, sizeof(geometry_certificate));
  request.expected_convergence_audit_identity =
      id(&convergence_certificate, sizeof(convergence_certificate));
  request.geometry_request = &geometry_request;
  request.geometry_certificate = &geometry_certificate;
  request.convergence_request = &convergence_request;
  request.convergence_certificate = &convergence_certificate;
  return request;
}

wm_live_limiting_witness_guided_partition_certificate run220(
    wm_live_adaptive_state_partition_actuator_request& geometry_request,
    wm_live_adaptive_state_partition_actuator_certificate& geometry_certificate,
    wm_live_partition_refinement_convergence_request& convergence_request,
    wm_live_partition_refinement_convergence_certificate& convergence_certificate,
    uint32_t expected = 0, uint32_t fault = 0) {
  auto request = bind220(geometry_request, geometry_certificate,
                         convergence_request, convergence_certificate);
  if (fault == 1) request.expected_geometry_partition_identity ^= 1;
  if (fault == 2) request.expected_convergence_audit_identity ^= 1;
  if (fault == 3) request.reserved0 = 1;
  if (fault == 4) request.requested_leaf_budget = 65;
  wm_live_limiting_witness_guided_partition_certificate certificate{};
  wm_live_limiting_witness_guided_partition_summary summary{};
  if (expected) {
    std::memset(&certificate, 0xa5, sizeof(certificate));
    std::memset(&summary, 0x5a, sizeof(summary));
  }
  const auto before = certificate;
  const auto summary_before = summary;
  const uint32_t status = fault == 5
      ? wm_evaluate_live_limiting_witness_guided_partition(
            &request, &certificate,
            reinterpret_cast<wm_live_limiting_witness_guided_partition_summary*>(
                &certificate))
      : wm_evaluate_live_limiting_witness_guided_partition(
            &request, &certificate, &summary);
  CHECK(status == expected);
  if (expected) {
    CHECK(std::memcmp(&certificate, &before, sizeof(certificate)) == 0);
    CHECK(std::memcmp(&summary, &summary_before, sizeof(summary)) == 0);
  } else {
    CHECK(certificate.accepted && certificate.evaluated &&
          certificate.proposal_only);
    CHECK(certificate.geometry_partition_replayed &&
          certificate.convergence_audit_replayed);
    CHECK(certificate.limiting_witness_best_first &&
          certificate.deterministic_tie_order_applied);
    CHECK(certificate.arbitrary_cell_dynamics_replayed &&
          certificate.shared_actuator_kernel_used);
    CHECK(certificate.cover_complete && certificate.leaves_inside_source &&
          certificate.midpoint_partition);
    CHECK(certificate.same_leaf_actuator_evaluated &&
          certificate.outward_rounding_applied &&
          certificate.exposure_updated_once);
    CHECK(!certificate.universal_policy_dominance_proven &&
          !certificate.optimal_partition_proven);
    CHECK(!certificate.exact_convergence_proven &&
          !certificate.exact_reachable_set_proven);
    CHECK(!certificate.full_correlation_preserved &&
          !certificate.real_world_containment_proven);
    CHECK(!certificate.statistical_coverage_proven &&
          !certificate.calibration_valid);
    CHECK(!certificate.continuous_feedback_proven &&
          !certificate.collision_free && !certificate.runtime_active);
    CHECK(!certificate.controller_authorized &&
          !certificate.policy_authorized && !certificate.hardware_approved);
    CHECK(!certificate.safety_authorized &&
          !certificate.deployment_authorized &&
          !certificate.execution_authorized);
    CHECK(summary.equal_budget_comparison ==
          certificate.equal_budget_comparison);
  }
  return certificate;
}

wm_live_limiting_witness_guided_partition_certificate evaluate220_case(
    F& fixture, wm_live_actuator_model_registry& registry,
    wm_live_affine_acceleration_witness_certificate& witnesses,
    double position_scale = 1, uint32_t target_budget = 3) {
  RefinementStepBundle bundles[3]{};
  wm_live_adaptive_state_partition_actuator_request requests[3]{};
  wm_live_adaptive_state_partition_actuator_certificate certificates[3]{};
  const uint32_t budgets[3] = {1, target_budget, target_budget + 1};
  for (uint32_t i = 0; i < 3; ++i) {
    build_refinement_step(bundles[i], fixture, registry, witnesses, budgets[i],
                          position_scale, certificates[i]);
    requests[i] = bundles[i].request;
  }
  wm_live_partition_refinement_convergence_request convergence_request{};
  convergence_request.struct_size = sizeof(convergence_request);
  convergence_request.abi_version = 219;
  convergence_request.proposal_only = 1;
  convergence_request.revision = 1;
  convergence_request.step_count = 3;
  convergence_request.required_consecutive_tolerance_steps = 2;
  convergence_request.evidence_hash = 951;
  convergence_request.evaluation_id = 952;
  convergence_request.provenance_hash = 953;
  convergence_request.absolute_tolerance = 1e-14;
  convergence_request.relative_tolerance = 1e-14;
  convergence_request.step_requests = requests;
  convergence_request.step_certificates = certificates;
  wm_live_partition_refinement_convergence_certificate convergence{};
  wm_live_partition_refinement_convergence_summary convergence_summary{};
  CHECK(wm_audit_live_partition_refinement_convergence(
            &convergence_request, &convergence, &convergence_summary) == 0);
  return run220(requests[1], certificates[1], convergence_request, convergence);
}

wm_live_colimiting_cohort_partition_request bind221(
    wm_live_limiting_witness_guided_partition_request& guided_request,
    wm_live_limiting_witness_guided_partition_certificate& guided_certificate) {
  wm_live_colimiting_cohort_partition_request request{};
  request.struct_size = sizeof(request);
  request.abi_version = 221;
  request.proposal_only = 1;
  request.revision = 1;
  request.requested_leaf_budget = guided_request.requested_leaf_budget;
  request.evidence_hash = 961;
  request.evaluation_id = 962;
  request.provenance_hash = 963;
  request.expected_guided_partition_identity =
      id(&guided_certificate, sizeof(guided_certificate));
  request.guided_request = &guided_request;
  request.guided_certificate = &guided_certificate;
  return request;
}

wm_live_colimiting_cohort_partition_certificate run221(
    wm_live_limiting_witness_guided_partition_request& guided_request,
    wm_live_limiting_witness_guided_partition_certificate& guided_certificate,
    uint32_t expected = 0, uint32_t fault = 0) {
  auto request = bind221(guided_request, guided_certificate);
  if (fault == 1) request.expected_guided_partition_identity ^= 1;
  if (fault == 2) request.reserved0 = 1;
  if (fault == 3) request.requested_leaf_budget = 65;
  wm_live_colimiting_cohort_partition_certificate certificate{};
  wm_live_colimiting_cohort_partition_summary summary{};
  if (expected) {
    std::memset(&certificate, 0xa5, sizeof(certificate));
    std::memset(&summary, 0x5a, sizeof(summary));
  }
  const auto before = certificate;
  const auto summary_before = summary;
  const uint32_t status = fault == 4
      ? wm_evaluate_live_colimiting_cohort_partition(
            &request, &certificate,
            reinterpret_cast<wm_live_colimiting_cohort_partition_summary*>(
                &certificate))
      : wm_evaluate_live_colimiting_cohort_partition(
            &request, &certificate, &summary);
  CHECK(status == expected);
  if (expected) {
    CHECK(std::memcmp(&certificate, &before, sizeof(certificate)) == 0);
    CHECK(std::memcmp(&summary, &summary_before, sizeof(summary)) == 0);
  } else {
    CHECK(certificate.accepted && certificate.evaluated &&
          certificate.proposal_only);
    CHECK(certificate.geometry_partition_replayed &&
          certificate.convergence_audit_replayed &&
          certificate.guided_partition_replayed);
    CHECK(certificate.eight_ulp_cohort_rule_applied &&
          certificate.deterministic_cohort_order_applied);
    CHECK(certificate.arbitrary_cell_dynamics_replayed &&
          certificate.shared_actuator_kernel_used);
    CHECK(certificate.cover_complete && certificate.leaves_inside_source &&
          certificate.midpoint_partition);
    CHECK(certificate.same_leaf_actuator_evaluated &&
          certificate.outward_rounding_applied &&
          certificate.exposure_updated_once);
    CHECK(!certificate.universal_policy_dominance_proven &&
          !certificate.optimal_partition_proven);
    CHECK(!certificate.exact_convergence_proven &&
          !certificate.exact_reachable_set_proven);
    CHECK(!certificate.full_correlation_preserved &&
          !certificate.real_world_containment_proven);
    CHECK(!certificate.statistical_coverage_proven &&
          !certificate.calibration_valid);
    CHECK(!certificate.continuous_feedback_proven &&
          !certificate.collision_free && !certificate.runtime_active);
    CHECK(!certificate.controller_authorized &&
          !certificate.policy_authorized && !certificate.hardware_approved);
    CHECK(!certificate.safety_authorized &&
          !certificate.deployment_authorized &&
          !certificate.execution_authorized);
    CHECK(summary.cohort_round_count == certificate.cohort_round_count);
  }
  return certificate;
}

wm_live_colimiting_cohort_partition_certificate evaluate221_case(
    F& fixture, wm_live_actuator_model_registry& registry,
    wm_live_affine_acceleration_witness_certificate& witnesses,
    double position_scale = 1, uint32_t target_budget = 4) {
  RefinementStepBundle bundles[3]{};
  wm_live_adaptive_state_partition_actuator_request requests[3]{};
  wm_live_adaptive_state_partition_actuator_certificate certificates[3]{};
  const uint32_t budgets[3] = {1, target_budget, target_budget + 1};
  for (uint32_t i = 0; i < 3; ++i) {
    build_refinement_step(bundles[i], fixture, registry, witnesses, budgets[i],
                          position_scale, certificates[i]);
    requests[i] = bundles[i].request;
  }
  wm_live_partition_refinement_convergence_request convergence_request{};
  convergence_request.struct_size = sizeof(convergence_request);
  convergence_request.abi_version = 219;
  convergence_request.proposal_only = 1;
  convergence_request.revision = 1;
  convergence_request.step_count = 3;
  convergence_request.required_consecutive_tolerance_steps = 2;
  convergence_request.evidence_hash = 971;
  convergence_request.evaluation_id = 972;
  convergence_request.provenance_hash = 973;
  convergence_request.absolute_tolerance = 1e-14;
  convergence_request.relative_tolerance = 1e-14;
  convergence_request.step_requests = requests;
  convergence_request.step_certificates = certificates;
  wm_live_partition_refinement_convergence_certificate convergence{};
  wm_live_partition_refinement_convergence_summary convergence_summary{};
  CHECK(wm_audit_live_partition_refinement_convergence(
            &convergence_request, &convergence, &convergence_summary) == 0);
  auto guided_request = bind220(requests[1], certificates[1],
                                convergence_request, convergence);
  auto guided = run220(requests[1], certificates[1],
                       convergence_request, convergence);
  return run221(guided_request, guided);
}

wm_live_split_bound_reduction_lookahead_request bind222(
    wm_live_colimiting_cohort_partition_request& cohort_request,
    wm_live_colimiting_cohort_partition_certificate& cohort_certificate) {
  wm_live_split_bound_reduction_lookahead_request request{};
  request.struct_size = sizeof(request);
  request.abi_version = 222;
  request.proposal_only = 1;
  request.revision = 1;
  request.requested_leaf_budget = cohort_request.requested_leaf_budget;
  request.evidence_hash = 981;
  request.evaluation_id = 982;
  request.provenance_hash = 983;
  request.expected_cohort_partition_identity =
      id(&cohort_certificate, sizeof(cohort_certificate));
  request.cohort_request = &cohort_request;
  request.cohort_certificate = &cohort_certificate;
  return request;
}

wm_live_split_bound_reduction_lookahead_certificate run222(
    wm_live_colimiting_cohort_partition_request& cohort_request,
    wm_live_colimiting_cohort_partition_certificate& cohort_certificate,
    uint32_t expected = 0, uint32_t fault = 0) {
  auto request = bind222(cohort_request, cohort_certificate);
  if (fault == 1) request.expected_cohort_partition_identity ^= 1;
  if (fault == 2) request.reserved0 = 1;
  if (fault == 3) request.requested_leaf_budget = 65;
  wm_live_split_bound_reduction_lookahead_certificate certificate{};
  wm_live_split_bound_reduction_lookahead_summary summary{};
  if (expected) {
    std::memset(&certificate, 0xa5, sizeof(certificate));
    std::memset(&summary, 0x5a, sizeof(summary));
  }
  const auto before = certificate;
  const auto summary_before = summary;
  const uint32_t status = fault == 4
      ? wm_evaluate_live_split_bound_reduction_lookahead(
            &request, &certificate,
            reinterpret_cast<wm_live_split_bound_reduction_lookahead_summary*>(
                &certificate))
      : wm_evaluate_live_split_bound_reduction_lookahead(
            &request, &certificate, &summary);
  CHECK(status == expected);
  if (expected) {
    CHECK(std::memcmp(&certificate, &before, sizeof(certificate)) == 0);
    CHECK(std::memcmp(&summary, &summary_before, sizeof(summary)) == 0);
  } else {
    CHECK(certificate.accepted && certificate.evaluated &&
          certificate.proposal_only);
    CHECK(certificate.geometry_partition_replayed &&
          certificate.convergence_audit_replayed &&
          certificate.guided_partition_replayed &&
          certificate.cohort_partition_replayed);
    CHECK(certificate.every_midpoint_candidate_enumerated &&
          certificate.unchanged_leaves_in_counterfactual_maximum);
    CHECK(certificate.one_step_midpoint_selection_optimal &&
          certificate.predicted_reductions_reproduced);
    CHECK(certificate.arbitrary_cell_dynamics_replayed &&
          certificate.shared_actuator_kernel_used);
    CHECK(certificate.cover_complete && certificate.leaves_inside_source &&
          certificate.midpoint_partition &&
          certificate.same_leaf_actuator_evaluated);
    CHECK(certificate.outward_rounding_applied &&
          certificate.exposure_updated_once);
    CHECK(!certificate.multi_step_optimality_proven &&
          !certificate.universal_policy_dominance_proven);
    CHECK(!certificate.exact_convergence_proven &&
          !certificate.exact_reachable_set_proven);
    CHECK(!certificate.full_correlation_preserved &&
          !certificate.real_world_containment_proven);
    CHECK(!certificate.statistical_coverage_proven &&
          !certificate.calibration_valid &&
          !certificate.continuous_feedback_proven);
    CHECK(!certificate.collision_free && !certificate.runtime_active &&
          !certificate.controller_authorized && !certificate.policy_authorized);
    CHECK(!certificate.hardware_approved && !certificate.safety_authorized &&
          !certificate.deployment_authorized &&
          !certificate.execution_authorized);
    CHECK(summary.total_enumerated_candidates ==
          certificate.total_enumerated_candidates);
  }
  return certificate;
}

wm_live_depth_two_split_lookahead_request bind223(
    wm_live_split_bound_reduction_lookahead_request& one_step_request,
    wm_live_split_bound_reduction_lookahead_certificate& one_step_certificate) {
  wm_live_depth_two_split_lookahead_request request{};
  request.struct_size = sizeof(request);
  request.abi_version = 223;
  request.proposal_only = 1;
  request.revision = 1;
  request.evidence_hash = 1001;
  request.evaluation_id = 1002;
  request.provenance_hash = 1003;
  request.expected_one_step_lookahead_identity =
      id(&one_step_certificate, sizeof(one_step_certificate));
  request.one_step_request = &one_step_request;
  request.one_step_certificate = &one_step_certificate;
  return request;
}

std::unique_ptr<wm_live_depth_two_split_lookahead_certificate> run223(
    wm_live_split_bound_reduction_lookahead_request& one_step_request,
    wm_live_split_bound_reduction_lookahead_certificate& one_step_certificate,
    uint32_t expected = 0, uint32_t fault = 0) {
  auto request = bind223(one_step_request, one_step_certificate);
  if (fault == 1) request.expected_one_step_lookahead_identity ^= 1;
  if (fault == 2) request.reserved0 = 1;
  auto certificate = std::make_unique<
      wm_live_depth_two_split_lookahead_certificate>();
  wm_live_depth_two_split_lookahead_summary summary{};
  if (expected) {
    std::memset(certificate.get(), 0xa5, sizeof(*certificate));
    std::memset(&summary, 0x5a, sizeof(summary));
  }
  auto before = std::make_unique<
      wm_live_depth_two_split_lookahead_certificate>(*certificate);
  const auto summary_before = summary;
  const uint32_t status = fault == 3
      ? wm_evaluate_live_depth_two_split_lookahead(
            &request, certificate.get(),
            reinterpret_cast<wm_live_depth_two_split_lookahead_summary*>(
                certificate.get()))
      : wm_evaluate_live_depth_two_split_lookahead(
            &request, certificate.get(), &summary);
  CHECK(status == expected);
  if (expected) {
    CHECK(std::memcmp(certificate.get(), before.get(), sizeof(*certificate)) == 0);
    CHECK(std::memcmp(&summary, &summary_before, sizeof(summary)) == 0);
  } else {
    CHECK(certificate->accepted && certificate->evaluated &&
          certificate->proposal_only);
    CHECK(!certificate->optimality_beyond_depth_two_proven &&
          !certificate->universal_policy_dominance_proven);
    CHECK(!certificate->exact_convergence_proven &&
          !certificate->exact_reachable_set_proven);
    CHECK(!certificate->real_world_containment_proven &&
          !certificate->calibration_valid &&
          !certificate->continuous_feedback_proven);
    CHECK(!certificate->collision_free && !certificate->runtime_active &&
          !certificate->controller_authorized && !certificate->policy_authorized);
    CHECK(!certificate->hardware_approved && !certificate->safety_authorized &&
          !certificate->deployment_authorized &&
          !certificate->execution_authorized);
    CHECK(summary.valid_ordered_pair_count ==
          certificate->valid_ordered_pair_count);
  }
  return certificate;
}

wm_live_alternating_depth_two_refinement_request bind224(
    wm_live_depth_two_split_lookahead_request& depth_request,
    wm_live_depth_two_split_lookahead_certificate& depth_certificate) {
  wm_live_alternating_depth_two_refinement_request request{};
  request.struct_size = sizeof(request);
  request.abi_version = 224;
  request.proposal_only = 1;
  request.revision = 1;
  request.requested_leaf_budget = depth_certificate.requested_leaf_budget;
  request.evidence_hash = 1021;
  request.evaluation_id = 1022;
  request.provenance_hash = 1023;
  request.expected_depth_two_lookahead_identity =
      id(&depth_certificate, sizeof(depth_certificate));
  request.depth_two_request = &depth_request;
  request.depth_two_certificate = &depth_certificate;
  return request;
}

std::unique_ptr<wm_live_alternating_depth_two_refinement_certificate> run224(
    wm_live_depth_two_split_lookahead_request& depth_request,
    wm_live_depth_two_split_lookahead_certificate& depth_certificate,
    uint32_t expected = 0, uint32_t fault = 0) {
  auto request = bind224(depth_request, depth_certificate);
  if (fault == 1) request.expected_depth_two_lookahead_identity ^= 1;
  if (fault == 2) request.reserved0 = 1;
  auto certificate = std::make_unique<
      wm_live_alternating_depth_two_refinement_certificate>();
  wm_live_alternating_depth_two_refinement_summary summary{};
  if (expected) {
    std::memset(certificate.get(), 0xa5, sizeof(*certificate));
    std::memset(&summary, 0x5a, sizeof(summary));
  }
  auto before = std::make_unique<
      wm_live_alternating_depth_two_refinement_certificate>(*certificate);
  const auto summary_before = summary;
  const uint32_t status = fault == 3
      ? wm_evaluate_live_alternating_depth_two_refinement(
            &request, certificate.get(),
            reinterpret_cast<
                wm_live_alternating_depth_two_refinement_summary*>(
                    certificate.get()))
      : wm_evaluate_live_alternating_depth_two_refinement(
            &request, certificate.get(), &summary);
  CHECK(status == expected);
  if (expected) {
    CHECK(std::memcmp(certificate.get(), before.get(), sizeof(*certificate)) == 0);
    CHECK(std::memcmp(&summary, &summary_before, sizeof(summary)) == 0);
  } else {
    CHECK(certificate->accepted && certificate->evaluated &&
          certificate->proposal_only);
    CHECK(certificate->depth_two_lookahead_replayed &&
          certificate->starts_from_realized_partition);
    CHECK(certificate->fresh_evaluation_after_every_event &&
          !certificate->stale_bounds_reused);
    CHECK(certificate->every_one_step_candidate_enumerated &&
          certificate->every_triggered_ordered_pair_enumerated);
    CHECK(certificate->unchanged_leaves_in_counterfactual_maxima &&
          certificate->predictions_exactly_reproduced);
    CHECK(!certificate->optimality_beyond_registered_horizons_proven &&
          !certificate->universal_policy_dominance_proven);
    CHECK(!certificate->exact_convergence_proven &&
          !certificate->exact_reachable_set_proven);
    CHECK(!certificate->real_world_containment_proven &&
          !certificate->calibration_valid &&
          !certificate->continuous_feedback_proven);
    CHECK(!certificate->collision_free && !certificate->runtime_active &&
          !certificate->controller_authorized && !certificate->policy_authorized);
    CHECK(!certificate->hardware_approved && !certificate->safety_authorized &&
          !certificate->deployment_authorized &&
          !certificate->execution_authorized);
    CHECK(summary.event_count == certificate->event_count);
    uint64_t one_total = 0, one_valid = 0, one_invalid = 0;
    uint64_t outer_total = 0, inner_total = 0;
    uint64_t pair_valid = 0, pair_invalid = 0;
    uint32_t expected_pre_count = certificate->initial_leaf_count;
    double expected_pre_maximum =
        certificate->initial_global_maximum_constraint_ratio;
    for (uint32_t i = 0; i < certificate->event_count; ++i) {
      const auto& event = certificate->events[i];
      CHECK(event.event_index == i && event.complete_search);
      CHECK(event.pre_event_leaf_count == expected_pre_count);
      CHECK(event.pre_event_global_maximum_constraint_ratio ==
            expected_pre_maximum);
      CHECK(event.one_step_valid_count + event.one_step_invalid_count ==
            event.one_step_enumerated_count);
      CHECK(event.depth_two_valid_pair_count +
                event.depth_two_invalid_pair_count ==
            event.depth_two_inner_count);
      if (event.event_kind ==
          WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_EVENT_GREEDY)
        CHECK(event.post_event_leaf_count == event.pre_event_leaf_count + 1);
      else if (event.event_kind ==
               WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_EVENT_DEPTH_TWO)
        CHECK(event.post_event_leaf_count == event.pre_event_leaf_count + 2);
      else {
        CHECK(event.event_kind ==
              WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_EVENT_PLATEAU);
        CHECK(event.post_event_leaf_count == event.pre_event_leaf_count);
      }
      CHECK(event.predicted_post_event_global_maximum_constraint_ratio ==
            event.realized_post_event_global_maximum_constraint_ratio);
      CHECK(event.predicted_net_reduction == event.realized_net_reduction);
      one_total += event.one_step_enumerated_count;
      one_valid += event.one_step_valid_count;
      one_invalid += event.one_step_invalid_count;
      outer_total += event.depth_two_outer_count;
      inner_total += event.depth_two_inner_count;
      pair_valid += event.depth_two_valid_pair_count;
      pair_invalid += event.depth_two_invalid_pair_count;
      expected_pre_count = event.post_event_leaf_count;
      expected_pre_maximum =
          event.realized_post_event_global_maximum_constraint_ratio;
    }
    CHECK(expected_pre_count == certificate->achieved_leaf_count);
    CHECK(expected_pre_maximum == certificate->maximum_constraint_ratio);
    CHECK(one_total == certificate->total_one_step_enumerated);
    CHECK(one_valid == certificate->total_one_step_valid);
    CHECK(one_invalid == certificate->total_one_step_invalid);
    CHECK(outer_total == certificate->total_depth_two_outer);
    CHECK(inner_total == certificate->total_depth_two_inner);
    CHECK(pair_valid == certificate->total_valid_ordered_pairs);
    CHECK(pair_invalid == certificate->total_invalid_ordered_pairs);
  }
  return certificate;
}

std::unique_ptr<wm_live_depth_three_plateau_escape_certificate> run225(
    wm_live_alternating_depth_two_refinement_request& alternating_request,
    wm_live_alternating_depth_two_refinement_certificate& alternating_certificate,
    uint32_t expected = 0, uint32_t fault = 0) {
  wm_live_depth_three_plateau_escape_request request{};
  request.struct_size = sizeof(request);
  request.abi_version = 225;
  request.proposal_only = 1;
  request.revision = 1;
  request.evidence_hash = 1041;
  request.evaluation_id = 1042;
  request.provenance_hash = 1043;
  request.expected_alternating_refinement_identity =
      id(&alternating_certificate, sizeof(alternating_certificate));
  request.alternating_request = &alternating_request;
  request.alternating_certificate = &alternating_certificate;
  if (fault == 1) request.expected_alternating_refinement_identity ^= 1;
  if (fault == 2) request.reserved0 = 1;
  auto certificate =
      std::make_unique<wm_live_depth_three_plateau_escape_certificate>();
  wm_live_depth_three_plateau_escape_summary summary{};
  if (expected) {
    std::memset(certificate.get(), 0xa5, sizeof(*certificate));
    std::memset(&summary, 0x5a, sizeof(summary));
  }
  auto before = std::make_unique<wm_live_depth_three_plateau_escape_certificate>(
      *certificate);
  const auto summary_before = summary;
  if (fault == 4) {
    auto* registry = const_cast<wm_live_actuator_model_registry*>(
        request.alternating_request->depth_two_request->one_step_request
            ->cohort_request->guided_request->geometry_request
            ->baseline_partition_request->baseline_request->registry);
    const auto registry_before = *registry;
    const uint32_t status = wm_evaluate_live_depth_three_plateau_escape(
        &request,
        reinterpret_cast<wm_live_depth_three_plateau_escape_certificate*>(
            registry),
        &summary);
    CHECK(status == expected);
    CHECK(std::memcmp(registry, &registry_before, sizeof(*registry)) == 0);
    CHECK(std::memcmp(&summary, &summary_before, sizeof(summary)) == 0);
    return certificate;
  }
  const uint32_t status = fault == 3
      ? wm_evaluate_live_depth_three_plateau_escape(
            &request, certificate.get(),
            reinterpret_cast<wm_live_depth_three_plateau_escape_summary*>(
                certificate.get()))
      : wm_evaluate_live_depth_three_plateau_escape(
            &request, certificate.get(), &summary);
  CHECK(status == expected);
  if (expected) {
    CHECK(std::memcmp(certificate.get(), before.get(), sizeof(*certificate)) == 0);
    CHECK(std::memcmp(&summary, &summary_before, sizeof(summary)) == 0);
  } else {
    CHECK(certificate->accepted && certificate->evaluated &&
          certificate->proposal_only);
    CHECK(certificate->alternating_refinement_replayed &&
          certificate->joint_plateau_precondition_verified);
    CHECK(certificate->unchanged_leaves_retained &&
          certificate->all_intermediate_bounds_reproduced);
    CHECK(certificate->triple_search_triggered
              ? certificate->complete_search != 0
              : (certificate->stop_reason ==
                     WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_STOP_BUDGET &&
                 !certificate->complete_search));
    CHECK(certificate->first_valid_count + certificate->first_invalid_count ==
          certificate->first_candidate_count);
    CHECK(certificate->second_valid_count + certificate->second_invalid_count ==
          certificate->second_candidate_count);
    CHECK(certificate->valid_ordered_triple_count +
              certificate->invalid_third_candidate_count ==
          certificate->third_candidate_count);
    CHECK(certificate->achieved_leaf_count <=
          certificate->requested_leaf_budget);
    CHECK(certificate->selected_final_global_maximum_constraint_ratio <=
          certificate->original_global_maximum_constraint_ratio);
    CHECK(!certificate->optimality_beyond_depth_three_proven &&
          !certificate->universal_policy_dominance_proven &&
          !certificate->exact_convergence_proven &&
          !certificate->exact_reachable_set_proven &&
          !certificate->real_world_containment_proven);
    CHECK(!certificate->calibration_valid &&
          !certificate->continuous_feedback_proven &&
          !certificate->collision_free && !certificate->runtime_active &&
          !certificate->controller_authorized &&
          !certificate->policy_authorized && !certificate->hardware_approved &&
          !certificate->safety_authorized &&
          !certificate->deployment_authorized &&
          !certificate->execution_authorized);
    CHECK(summary.stop_reason == certificate->stop_reason);
    CHECK(summary.valid_ordered_triple_count ==
          certificate->valid_ordered_triple_count);
  }
  return certificate;
}

wm_live_split_bound_reduction_lookahead_certificate evaluate222_case(
    F& fixture, wm_live_actuator_model_registry& registry,
    wm_live_affine_acceleration_witness_certificate& witnesses,
    double position_scale = 1, uint32_t target_budget = 4) {
  RefinementStepBundle bundles[3]{};
  wm_live_adaptive_state_partition_actuator_request requests[3]{};
  wm_live_adaptive_state_partition_actuator_certificate certificates[3]{};
  const uint32_t budgets[3] = {1, target_budget, target_budget + 1};
  for (uint32_t i = 0; i < 3; ++i) {
    build_refinement_step(bundles[i], fixture, registry, witnesses, budgets[i],
                          position_scale, certificates[i]);
    requests[i] = bundles[i].request;
  }
  wm_live_partition_refinement_convergence_request convergence_request{};
  convergence_request.struct_size = sizeof(convergence_request);
  convergence_request.abi_version = 219;
  convergence_request.proposal_only = 1;
  convergence_request.revision = 1;
  convergence_request.step_count = 3;
  convergence_request.required_consecutive_tolerance_steps = 2;
  convergence_request.evidence_hash = 991;
  convergence_request.evaluation_id = 992;
  convergence_request.provenance_hash = 993;
  convergence_request.absolute_tolerance = 1e-14;
  convergence_request.relative_tolerance = 1e-14;
  convergence_request.step_requests = requests;
  convergence_request.step_certificates = certificates;
  wm_live_partition_refinement_convergence_certificate convergence{};
  wm_live_partition_refinement_convergence_summary convergence_summary{};
  CHECK(wm_audit_live_partition_refinement_convergence(
            &convergence_request, &convergence, &convergence_summary) == 0);
  auto guided_request = bind220(requests[1], certificates[1],
                                convergence_request, convergence);
  auto guided = run220(requests[1], certificates[1],
                       convergence_request, convergence);
  auto cohort_request = bind221(guided_request, guided);
  auto cohort = run221(guided_request, guided);
  return run222(cohort_request, cohort);
}

std::unique_ptr<wm_live_depth_two_split_lookahead_certificate> evaluate223_case(
    F& fixture, wm_live_actuator_model_registry& registry,
    wm_live_affine_acceleration_witness_certificate& witnesses,
    double position_scale = 1, uint32_t target_budget = 5) {
  auto bundles = std::make_unique<RefinementStepBundle[]>(3);
  auto requests = std::make_unique<
      wm_live_adaptive_state_partition_actuator_request[]>(3);
  auto certificates = std::make_unique<
      wm_live_adaptive_state_partition_actuator_certificate[]>(3);
  const uint32_t budgets[3] = {1, target_budget, target_budget + 1};
  for (uint32_t i = 0; i < 3; ++i) {
    build_refinement_step(bundles[i], fixture, registry, witnesses, budgets[i],
                          position_scale, certificates[i]);
    requests[i] = bundles[i].request;
  }
  wm_live_partition_refinement_convergence_request convergence_request{};
  convergence_request.struct_size = sizeof(convergence_request);
  convergence_request.abi_version = 219;
  convergence_request.proposal_only = 1;
  convergence_request.revision = 1;
  convergence_request.step_count = 3;
  convergence_request.required_consecutive_tolerance_steps = 2;
  convergence_request.evidence_hash = 1011;
  convergence_request.evaluation_id = 1012;
  convergence_request.provenance_hash = 1013;
  convergence_request.absolute_tolerance = 1e-14;
  convergence_request.relative_tolerance = 1e-14;
  convergence_request.step_requests = requests.get();
  convergence_request.step_certificates = certificates.get();
  auto convergence = std::make_unique<
      wm_live_partition_refinement_convergence_certificate>();
  wm_live_partition_refinement_convergence_summary convergence_summary{};
  CHECK(wm_audit_live_partition_refinement_convergence(
            &convergence_request, convergence.get(), &convergence_summary) == 0);
  auto guided_request = bind220(requests[1], certificates[1],
                                convergence_request, *convergence);
  auto guided = std::make_unique<
      wm_live_limiting_witness_guided_partition_certificate>();
  *guided = run220(requests[1], certificates[1],
                   convergence_request, *convergence);
  auto cohort_request = bind221(guided_request, *guided);
  auto cohort = std::make_unique<
      wm_live_colimiting_cohort_partition_certificate>();
  *cohort = run221(guided_request, *guided);
  auto one_step_request = bind222(cohort_request, *cohort);
  auto one_step = std::make_unique<
      wm_live_split_bound_reduction_lookahead_certificate>();
  *one_step = run222(cohort_request, *cohort);
  return run223(one_step_request, *one_step);
}

std::unique_ptr<wm_live_alternating_depth_two_refinement_certificate>
evaluate224_case(F& fixture, wm_live_actuator_model_registry& registry,
                 wm_live_affine_acceleration_witness_certificate& witnesses,
                 double position_scale = 1, uint32_t target_budget = 6,
                 bool audit_repeat_and_atomic = false) {
  auto bundles = std::make_unique<RefinementStepBundle[]>(3);
  auto requests = std::make_unique<
      wm_live_adaptive_state_partition_actuator_request[]>(3);
  auto certificates = std::make_unique<
      wm_live_adaptive_state_partition_actuator_certificate[]>(3);
  const uint32_t budgets[3] = {1, target_budget, target_budget + 1};
  for (uint32_t i = 0; i < 3; ++i) {
    build_refinement_step(bundles[i], fixture, registry, witnesses, budgets[i],
                          position_scale, certificates[i]);
    requests[i] = bundles[i].request;
  }
  wm_live_partition_refinement_convergence_request convergence_request{};
  convergence_request.struct_size = sizeof(convergence_request);
  convergence_request.abi_version = 219;
  convergence_request.proposal_only = 1;
  convergence_request.revision = 1;
  convergence_request.step_count = 3;
  convergence_request.required_consecutive_tolerance_steps = 2;
  convergence_request.evidence_hash = 1031;
  convergence_request.evaluation_id = 1032;
  convergence_request.provenance_hash = 1033;
  convergence_request.absolute_tolerance = 1e-14;
  convergence_request.relative_tolerance = 1e-14;
  convergence_request.step_requests = requests.get();
  convergence_request.step_certificates = certificates.get();
  auto convergence = std::make_unique<
      wm_live_partition_refinement_convergence_certificate>();
  wm_live_partition_refinement_convergence_summary convergence_summary{};
  CHECK(wm_audit_live_partition_refinement_convergence(
            &convergence_request, convergence.get(), &convergence_summary) == 0);
  auto guided_request = bind220(requests[1], certificates[1],
                                convergence_request, *convergence);
  auto guided = std::make_unique<
      wm_live_limiting_witness_guided_partition_certificate>();
  *guided = run220(requests[1], certificates[1],
                   convergence_request, *convergence);
  auto cohort_request = bind221(guided_request, *guided);
  auto cohort = std::make_unique<
      wm_live_colimiting_cohort_partition_certificate>();
  *cohort = run221(guided_request, *guided);
  auto one_step_request = bind222(cohort_request, *cohort);
  auto one_step = std::make_unique<
      wm_live_split_bound_reduction_lookahead_certificate>();
  *one_step = run222(cohort_request, *cohort);
  auto depth_request = bind223(one_step_request, *one_step);
  auto depth = run223(one_step_request, *one_step);
  auto result = run224(depth_request, *depth);
  if (audit_repeat_and_atomic) {
    const auto repeat = run224(depth_request, *depth);
    CHECK(std::memcmp(result.get(), repeat.get(), sizeof(*result)) == 0);
    run224(depth_request, *depth, 1, 1);
    run224(depth_request, *depth, 1, 2);
    run224(depth_request, *depth, 7, 3);
  }
  return result;
}

std::unique_ptr<wm_live_depth_three_plateau_escape_certificate>
evaluate225_case(F& fixture, wm_live_actuator_model_registry& registry,
                 wm_live_affine_acceleration_witness_certificate& witnesses,
                 double position_scale = 1, uint32_t target_budget = 8,
                 bool audit_repeat_and_atomic = false,
                 bool expect_precondition_rejection = false) {
  auto bundles = std::make_unique<RefinementStepBundle[]>(3);
  auto requests = std::make_unique<
      wm_live_adaptive_state_partition_actuator_request[]>(3);
  auto certificates = std::make_unique<
      wm_live_adaptive_state_partition_actuator_certificate[]>(3);
  const uint32_t budgets[3] = {1, target_budget, target_budget + 1};
  for (uint32_t i = 0; i < 3; ++i) {
    build_refinement_step(bundles[i], fixture, registry, witnesses, budgets[i],
                          position_scale, certificates[i]);
    requests[i] = bundles[i].request;
  }
  wm_live_partition_refinement_convergence_request convergence_request{};
  convergence_request.struct_size = sizeof(convergence_request);
  convergence_request.abi_version = 219;
  convergence_request.proposal_only = 1;
  convergence_request.revision = 1;
  convergence_request.step_count = 3;
  convergence_request.required_consecutive_tolerance_steps = 2;
  convergence_request.evidence_hash = 1051;
  convergence_request.evaluation_id = 1052;
  convergence_request.provenance_hash = 1053;
  convergence_request.absolute_tolerance = 1e-14;
  convergence_request.relative_tolerance = 1e-14;
  convergence_request.step_requests = requests.get();
  convergence_request.step_certificates = certificates.get();
  auto convergence = std::make_unique<
      wm_live_partition_refinement_convergence_certificate>();
  wm_live_partition_refinement_convergence_summary convergence_summary{};
  CHECK(wm_audit_live_partition_refinement_convergence(
            &convergence_request, convergence.get(), &convergence_summary) == 0);
  auto guided_request = bind220(requests[1], certificates[1],
                                convergence_request, *convergence);
  auto guided = std::make_unique<
      wm_live_limiting_witness_guided_partition_certificate>();
  *guided = run220(requests[1], certificates[1],
                   convergence_request, *convergence);
  auto cohort_request = bind221(guided_request, *guided);
  auto cohort = std::make_unique<
      wm_live_colimiting_cohort_partition_certificate>();
  *cohort = run221(guided_request, *guided);
  auto one_step_request = bind222(cohort_request, *cohort);
  auto one_step = std::make_unique<
      wm_live_split_bound_reduction_lookahead_certificate>();
  *one_step = run222(cohort_request, *cohort);
  auto depth_request = bind223(one_step_request, *one_step);
  auto depth = run223(one_step_request, *one_step);
  auto alternating_request = bind224(depth_request, *depth);
  auto alternating = run224(depth_request, *depth);
  if (expect_precondition_rejection) {
    run225(alternating_request, *alternating, 1);
    return nullptr;
  }
  auto result = run225(alternating_request, *alternating);
  if (audit_repeat_and_atomic) {
    const auto repeat = run225(alternating_request, *alternating);
    CHECK(std::memcmp(result.get(), repeat.get(), sizeof(*result)) == 0);
    run225(alternating_request, *alternating, 1, 1);
    run225(alternating_request, *alternating, 1, 2);
    run225(alternating_request, *alternating, 7, 3);
    run225(alternating_request, *alternating, 7, 4);
  }
  return result;
}

struct LimitingWitnessGuidedPartitionRunner {
  LimitingWitnessGuidedPartitionRunner() {
    F fixture;
    fixture.a.config.gravity_world[2] = 0;
    fixture.a.states[0].position = 0;
    fixture.a.states[0].velocity = .5;
    fixture.a.states[0].acceleration = 0;
    fixture.a.external_wrenches[0].wrench_body[5] = 0;
    fixture.refresh_effort();
    fixture.exact_uncertainty();
    fixture.refresh_parameter();
    fixture.make_state(0, -.01, .01, 0, 1, -.5, .5);
    auto witnesses = make207(fixture, -1);
    auto registry = make_registry();
    registry.models[0].model.continuous_effort_limit = 2;
    registry.models[0].model.peak_effort_limit = 10;
    registry.models[0].model.knot_count = 4;
    registry.models[0].model.speed_knots[0] = 0;
    registry.models[0].model.speed_knots[1] = 1;
    registry.models[0].model.speed_knots[2] = 2;
    registry.models[0].model.speed_knots[3] = 10;
    registry.models[0].model.positive_effort_limits[0] = 1;
    registry.models[0].model.positive_effort_limits[1] = .7;
    registry.models[0].model.positive_effort_limits[2] = .5;
    registry.models[0].model.negative_effort_limits[0] = 1;
    registry.models[0].model.negative_effort_limits[1] = .7;
    registry.models[0].model.negative_effort_limits[2] = .5;

    RefinementStepBundle bundles[3]{};
    wm_live_adaptive_state_partition_actuator_request requests[3]{};
    wm_live_adaptive_state_partition_actuator_certificate certificates[3]{};
    const uint32_t budgets[3] = {1, 3, 4};
    for (uint32_t i = 0; i < 3; ++i) {
      build_refinement_step(bundles[i], fixture, registry, witnesses, budgets[i],
                            1, certificates[i]);
      requests[i] = bundles[i].request;
    }
    wm_live_partition_refinement_convergence_request convergence_request{};
    convergence_request.struct_size = sizeof(convergence_request);
    convergence_request.abi_version = 219;
    convergence_request.proposal_only = 1;
    convergence_request.revision = 1;
    convergence_request.step_count = 3;
    convergence_request.required_consecutive_tolerance_steps = 2;
    convergence_request.evidence_hash = 941;
    convergence_request.evaluation_id = 942;
    convergence_request.provenance_hash = 943;
    convergence_request.absolute_tolerance = 1e-14;
    convergence_request.relative_tolerance = 1e-14;
    convergence_request.step_requests = requests;
    convergence_request.step_certificates = certificates;
    wm_live_partition_refinement_convergence_certificate convergence{};
    wm_live_partition_refinement_convergence_summary convergence_summary{};
    CHECK(wm_audit_live_partition_refinement_convergence(
              &convergence_request, &convergence, &convergence_summary) == 0);

    const auto guided = run220(requests[1], certificates[1],
                               convergence_request, convergence);
    CHECK(guided.maximum_constraint_ratio ==
          certificates[1].maximum_constraint_ratio);
    CHECK(certificates[2].maximum_constraint_ratio <
          guided.maximum_constraint_ratio);
    CHECK(guided.equal_budget_comparison ==
          WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_EQUAL);
    CHECK(guided.achieved_leaf_count == 3 && guided.split_count == 2);
    CHECK(guided.splits[0].selected_parent_leaf_id != 0);
    CHECK(guided.splits[0].left_child_leaf_id != 0 &&
          guided.splits[0].right_child_leaf_id != 0);
    CHECK(guided.splits[0].selected_coordinate_scaled_width > 0);
    CHECK(guided.splits[0].post_split_global_maximum_constraint_ratio ==
          guided.splits[1].pre_split_global_maximum_constraint_ratio);
    for (uint32_t split = 0; split < guided.split_count; ++split)
      CHECK(guided.splits[split].selected_leaf_maximum_constraint_ratio ==
            guided.splits[split].pre_split_global_maximum_constraint_ratio);
    CHECK(guided.equal_budget_comparison >=
          WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_EQUAL &&
          guided.equal_budget_comparison <=
          WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_REGRESSED);
    CHECK(guided.signed_equal_budget_improvement ==
          guided.geometry_maximum_constraint_ratio -
              guided.maximum_constraint_ratio);
    const auto repeated = run220(requests[1], certificates[1],
                                 convergence_request, convergence);
    CHECK(std::memcmp(&guided, &repeated, sizeof(guided)) == 0);

    auto guided_request3 = bind220(requests[1], certificates[1],
                                   convergence_request, convergence);
    auto guided_copy3 = guided;
    const auto cohort3 = run221(guided_request3, guided_copy3);
    CHECK(cohort3.achieved_leaf_count == 3);
    CHECK(cohort3.incomplete_cohort_rounds == 1);
    CHECK(cohort3.rounds[cohort3.cohort_round_count - 1]
              .unresolved_member_count > 0);
    CHECK(cohort3.maximum_constraint_ratio == guided.maximum_constraint_ratio);

    auto guided4 = run220(requests[2], certificates[2],
                          convergence_request, convergence);
    auto guided_request4 = bind220(requests[2], certificates[2],
                                   convergence_request, convergence);
    const auto cohort4 = run221(guided_request4, guided4);
    CHECK(cohort4.achieved_leaf_count == 4);
    CHECK(cohort4.incomplete_cohort_rounds == 0);
    CHECK(cohort4.complete_cohort_rounds == cohort4.cohort_round_count);
    CHECK(cohort4.maximum_constraint_ratio ==
          certificates[2].maximum_constraint_ratio);
    CHECK(cohort4.maximum_constraint_ratio < cohort3.maximum_constraint_ratio);
    for (uint32_t round_index = 0;
         round_index < cohort4.cohort_round_count; ++round_index) {
      const auto& round = cohort4.rounds[round_index];
      for (uint32_t member = 0; member < round.split_count; ++member) {
        const auto& split = cohort4.splits[round.first_split_index + member];
        CHECK(split.selected_leaf_maximum_constraint_ratio >=
              round.cohort_eight_ulp_lower_boundary);
        CHECK(split.selected_leaf_maximum_constraint_ratio <=
              round.pre_round_global_maximum_constraint_ratio);
      }
    }
    for (uint32_t qi = 0; qi <= 32; ++qi)
      for (uint32_t vi = 0; vi <= 32; ++vi) {
        const auto& state = fixture.s.results[0];
        const double q = state.position_lower + static_cast<double>(qi) / 32 *
            (state.position_upper - state.position_lower);
        const double v = state.velocity_lower + static_cast<double>(vi) / 32 *
            (state.velocity_upper - state.velocity_lower);
        bool covered = false;
        for (uint32_t leaf = 0; leaf < cohort4.achieved_leaf_count; ++leaf)
          covered = covered ||
              (cohort4.leaves[leaf].position_lower[0] <= q &&
               q <= cohort4.leaves[leaf].position_upper[0] &&
               cohort4.leaves[leaf].velocity_lower[0] <= v &&
               v <= cohort4.leaves[leaf].velocity_upper[0]);
        CHECK(covered);
      }
    const auto cohort4_repeat = run221(guided_request4, guided4);
    CHECK(std::memcmp(&cohort4, &cohort4_repeat, sizeof(cohort4)) == 0);
    run221(guided_request4, guided4, 1, 1);
    run221(guided_request4, guided4, 1, 2);
    run221(guided_request4, guided4, 1, 3);
    run221(guided_request4, guided4, 7, 4);

    auto cohort_request4 = bind221(guided_request4, guided4);
    auto cohort_copy4 = cohort4;
    const auto lookahead_zero = run222(cohort_request4, cohort_copy4);
    CHECK(lookahead_zero.stop_reason ==
          WM_LIVE_SPLIT_BOUND_REDUCTION_LOOKAHEAD_STOP_ZERO_REDUCTION);
    CHECK(lookahead_zero.achieved_leaf_count == 3);
    CHECK(lookahead_zero.split_count == 2);
    CHECK(lookahead_zero.steps[0].enumerated_candidate_count == 2);
    CHECK(lookahead_zero.steps[0].valid_candidate_count == 2);
    CHECK(lookahead_zero.steps[0].predicted_bound_reduction > 0);
    CHECK(lookahead_zero.steps[1].enumerated_candidate_count == 4);
    CHECK(lookahead_zero.steps[1].predicted_bound_reduction > 0);
    CHECK(lookahead_zero.steps[2].enumerated_candidate_count == 6);
    CHECK(lookahead_zero.steps[2].predicted_bound_reduction == 0);
    CHECK(lookahead_zero.total_enumerated_candidates == 12);
    for (uint32_t step = 0; step <= lookahead_zero.split_count; ++step) {
      CHECK(lookahead_zero.steps[step].enumerated_candidate_count ==
            lookahead_zero.steps[step].pre_split_leaf_count *
                lookahead_zero.active_joint_count * 2);
      CHECK(lookahead_zero.steps[step].valid_candidate_count +
                lookahead_zero.steps[step].invalid_candidate_count ==
            lookahead_zero.steps[step].enumerated_candidate_count);
    }
    CHECK(lookahead_zero.maximum_constraint_ratio <
          certificates[2].maximum_constraint_ratio);
    CHECK(lookahead_zero.equal_budget_geometry_comparison ==
          WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_IMPROVED);
    CHECK(lookahead_zero.equal_budget_guided_comparison ==
          WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_IMPROVED);
    CHECK(lookahead_zero.equal_budget_cohort_comparison ==
          WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_IMPROVED);
    const auto lookahead_zero_repeat = run222(cohort_request4, cohort_copy4);
    CHECK(std::memcmp(&lookahead_zero, &lookahead_zero_repeat,
                      sizeof(lookahead_zero)) == 0);
    run222(cohort_request4, cohort_copy4, 1, 1);
    run222(cohort_request4, cohort_copy4, 1, 2);
    run222(cohort_request4, cohort_copy4, 1, 3);
    run222(cohort_request4, cohort_copy4, 7, 4);

    auto lookahead_request4 = bind222(cohort_request4, cohort_copy4);
    auto lookahead_copy4 = lookahead_zero;
    const auto depth_two_budget = run223(lookahead_request4, lookahead_copy4);
    CHECK(depth_two_budget->one_step_plateau_verified);
    CHECK(!depth_two_budget->depth_two_search_triggered);
    CHECK(depth_two_budget->stop_reason ==
          WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_STOP_BUDGET);

    const auto depth_two_budget_repeat = run223(
        lookahead_request4, lookahead_copy4);
    CHECK(std::memcmp(depth_two_budget.get(), depth_two_budget_repeat.get(),
                      sizeof(*depth_two_budget)) == 0);
    run223(lookahead_request4, lookahead_copy4, 1, 1);
    run223(lookahead_request4, lookahead_copy4, 1, 2);
    run223(lookahead_request4, lookahead_copy4, 7, 3);

    auto symmetric = std::make_unique<F>();
    symmetric->a.config.gravity_world[2] = 0;
    symmetric->a.states[0].position = 0;
    symmetric->a.states[0].velocity = 0;
    symmetric->a.states[0].acceleration = 0;
    symmetric->a.external_wrenches[0].wrench_body[5] = 0;
    symmetric->refresh_effort();
    symmetric->exact_uncertainty();
    symmetric->refresh_parameter();
    symmetric->make_state(0, -.01, .01, -1, 1, -.5, .5);
    auto symmetric_witnesses = make207_heap(*symmetric, -1);
    auto symmetric_registry = std::make_unique<wm_live_actuator_model_registry>(
        registry);
    const auto symmetric_depth_two = evaluate223_case(
        *symmetric, *symmetric_registry, *symmetric_witnesses, 1, 5);
    CHECK(symmetric_depth_two->stop_reason ==
          WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_STOP_ZERO_NET_REDUCTION);
    CHECK(symmetric_depth_two->initial_leaf_count == 2);
    CHECK(symmetric_depth_two->valid_ordered_pair_count == 24);
    CHECK(symmetric_depth_two->selected_net_two_step_reduction == 0);
    CHECK(symmetric_depth_two->selected_intermediate_global_maximum_constraint_ratio ==
          symmetric_depth_two->original_global_maximum_constraint_ratio);
    CHECK(symmetric_depth_two->selected_final_global_maximum_constraint_ratio ==
          symmetric_depth_two->original_global_maximum_constraint_ratio);
    const auto symmetric_alternating = evaluate224_case(
        *symmetric, *symmetric_registry, *symmetric_witnesses, 1, 5, true);
    CHECK(symmetric_alternating->stop_reason ==
          WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_JOINT_PLATEAU);
    CHECK(symmetric_alternating->joint_plateau_verified);
    CHECK(symmetric_alternating->event_count == 0);
    CHECK(symmetric_alternating->initial_leaf_count ==
          symmetric_alternating->achieved_leaf_count);
    CHECK(symmetric_alternating->maximum_constraint_ratio ==
          symmetric_alternating->initial_global_maximum_constraint_ratio);
    const auto symmetric_depth_three = evaluate225_case(
        *symmetric, *symmetric_registry, *symmetric_witnesses, 1, 8, true);
    CHECK(symmetric_depth_three->stop_reason ==
          WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_STOP_ZERO_NET_REDUCTION);
    CHECK(symmetric_depth_three->triple_search_triggered);
    CHECK(!symmetric_depth_three->triple_applied);
    CHECK(symmetric_depth_three->depth_three_midpoint_optimal);
    CHECK(symmetric_depth_three->valid_ordered_triple_count > 0);
    CHECK(symmetric_depth_three->selected_net_three_step_reduction == 0);
    CHECK(symmetric_depth_three->initial_leaf_count ==
          symmetric_depth_three->achieved_leaf_count);
    CHECK(symmetric_depth_three->valid_ordered_triple_count == 192);
    CHECK(symmetric_depth_three->original_global_maximum_constraint_ratio ==
          1.6000000000000056);
    const auto symmetric_depth_three_budget = evaluate225_case(
        *symmetric, *symmetric_registry, *symmetric_witnesses, 1, 4);
    CHECK(symmetric_depth_three_budget->stop_reason ==
          WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_STOP_BUDGET);
    CHECK(!symmetric_depth_three_budget->triple_search_triggered &&
          !symmetric_depth_three_budget->triple_applied);

    auto positive_pair = std::make_unique<F>();
    configure217_multibody(*positive_pair, 1, false, false);
    constexpr double positive_q = -0.40003034559837769;
    constexpr double positive_q_left = 0.12838077028059838;
    constexpr double positive_q_right = 0.048337797835541561;
    constexpr double positive_v = -0.046582701611448396;
    constexpr double positive_v_left = 0.13365725143024948;
    constexpr double positive_v_right = 0.36035144920319839;
    constexpr double positive_a = -0.93145934559124566;
    positive_pair->a.states[0].position = positive_q;
    positive_pair->a.states[0].velocity = positive_v;
    positive_pair->a.states[0].acceleration = positive_a;
    positive_pair->refresh_effort();
    positive_pair->exact_uncertainty();
    positive_pair->refresh_parameter();
    std::memset(&positive_pair->s, 0, sizeof(positive_pair->s));
    positive_pair->make_state(
        0, positive_q - positive_q_left, positive_q + positive_q_right,
        positive_v - positive_v_left, positive_v + positive_v_right,
        positive_a - .5, positive_a + .5);
    auto positive_pair_witnesses = make207_heap(*positive_pair, positive_a);
    auto positive_pair_registry = registry_for_heap(*positive_pair);
    const auto positive_depth_two = evaluate223_case(
        *positive_pair, *positive_pair_registry, *positive_pair_witnesses,
        2.21959332875609, 6);
    CHECK(positive_depth_two->stop_reason ==
          WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_STOP_PAIR_APPLIED);
    CHECK(positive_depth_two->pair_applied &&
          positive_depth_two->depth_two_search_triggered);
    CHECK(positive_depth_two->selected_intermediate_global_maximum_constraint_ratio ==
          positive_depth_two->original_global_maximum_constraint_ratio);
    CHECK(positive_depth_two->selected_net_two_step_reduction ==
          0.028759313813025322);
    CHECK(positive_depth_two->original_global_maximum_constraint_ratio ==
          1.8757592375898804);
    CHECK(positive_depth_two->selected_final_global_maximum_constraint_ratio ==
          1.8469999237768551);
    CHECK(positive_depth_two->predicted_intermediate_and_final_bounds_reproduced);
    CHECK(positive_depth_two->first_split.prediction_exactly_reproduced &&
          positive_depth_two->second_split.prediction_exactly_reproduced);
    const auto positive_alternating = evaluate224_case(
        *positive_pair, *positive_pair_registry, *positive_pair_witnesses,
        2.21959332875609, 6, true);
    CHECK(positive_alternating->initial_leaf_count ==
          positive_depth_two->achieved_leaf_count);
    CHECK(positive_alternating->maximum_constraint_ratio <=
          positive_alternating->initial_global_maximum_constraint_ratio);
    CHECK(positive_alternating->achieved_leaf_count <=
          positive_alternating->requested_leaf_budget);
    CHECK(positive_alternating->initial_leaf_count == 3);
    CHECK(positive_alternating->achieved_leaf_count == 6);
    CHECK(positive_alternating->event_count == 2);
    CHECK(positive_alternating->greedy_event_count == 1);
    CHECK(positive_alternating->depth_two_event_count == 1);
    CHECK(positive_alternating->plateau_event_count == 0);
    CHECK(positive_alternating->events[0].event_kind ==
          WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_EVENT_DEPTH_TWO);
    CHECK(positive_alternating->events[1].event_kind ==
          WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_EVENT_GREEDY);
    CHECK(positive_alternating->stop_reason ==
          WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_BUDGET);
    CHECK(positive_alternating->initial_global_maximum_constraint_ratio ==
          1.8469999237768551);
    CHECK(positive_alternating->maximum_constraint_ratio ==
          1.8362151810969705);
    for (uint32_t event = 0; event < positive_alternating->event_count; ++event)
      CHECK(positive_alternating->events[event].prediction_exactly_reproduced);
    CHECK(!evaluate225_case(
        *positive_pair, *positive_pair_registry, *positive_pair_witnesses,
        2.21959332875609, 6, false, true));
    auto positive_three_fixture = std::make_unique<F>();
    configure217_multibody(*positive_three_fixture, 1, false, false);
    constexpr double depth_three_q = -0.11065072678656562;
    constexpr double depth_three_q_width = 0.16233509532319276;
    constexpr double depth_three_v = -0.19132074939039478;
    constexpr double depth_three_v_width = 0.78711874056772879;
    constexpr double depth_three_a = -0.00079515011888697806;
    constexpr double depth_three_position_scale = 3.3148405367286076;
    positive_three_fixture->a.states[0].position = depth_three_q;
    positive_three_fixture->a.states[0].velocity = depth_three_v;
    positive_three_fixture->a.states[0].acceleration = depth_three_a;
    positive_three_fixture->refresh_effort();
    positive_three_fixture->exact_uncertainty();
    positive_three_fixture->refresh_parameter();
    std::memset(&positive_three_fixture->s, 0,
                sizeof(positive_three_fixture->s));
    positive_three_fixture->make_state(
        0, depth_three_q - depth_three_q_width,
        depth_three_q + depth_three_q_width,
        depth_three_v - depth_three_v_width,
        depth_three_v + depth_three_v_width,
        depth_three_a - .5, depth_three_a + .5);
    auto positive_three_witnesses = make207_heap(
        *positive_three_fixture, depth_three_a);
    auto positive_three_registry = registry_for_heap(*positive_three_fixture);
    const auto positive_three_alternating = evaluate224_case(
        *positive_three_fixture, *positive_three_registry,
        *positive_three_witnesses, depth_three_position_scale, 9);
    CHECK(positive_three_alternating->stop_reason ==
          WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_JOINT_PLATEAU);
    CHECK(positive_three_alternating->joint_plateau_verified);
    const auto positive_three = evaluate225_case(
        *positive_three_fixture, *positive_three_registry,
        *positive_three_witnesses, depth_three_position_scale, 9, true);
    CHECK(positive_three->stop_reason ==
          WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_STOP_TRIPLE_APPLIED);
    CHECK(positive_three->triple_search_triggered &&
          positive_three->triple_applied);
    CHECK(positive_three->initial_leaf_count == 2);
    CHECK(positive_three->achieved_leaf_count == 5);
    CHECK(positive_three->valid_ordered_triple_count == 192);
    CHECK(positive_three->original_global_maximum_constraint_ratio ==
          2.0773012124702852);
    CHECK(positive_three->selected_final_global_maximum_constraint_ratio ==
          2.0772816537965308);
    CHECK(positive_three->selected_net_three_step_reduction ==
          1.9558673754360711e-05);
    CHECK(positive_three->first_split.prediction_exactly_reproduced &&
          positive_three->second_split.prediction_exactly_reproduced &&
          positive_three->third_split.prediction_exactly_reproduced);

    for (uint32_t leaf = 0; leaf < guided.achieved_leaf_count; ++leaf) {
      CHECK(guided.leaves[leaf].position_lower[0] >=
            fixture.s.results[0].position_lower);
      CHECK(guided.leaves[leaf].position_upper[0] <=
            fixture.s.results[0].position_upper);
      CHECK(guided.leaves[leaf].velocity_lower[0] >=
            fixture.s.results[0].velocity_lower);
      CHECK(guided.leaves[leaf].velocity_upper[0] <=
            fixture.s.results[0].velocity_upper);
    }
    for (uint32_t qi = 0; qi <= 32; ++qi)
      for (uint32_t vi = 0; vi <= 32; ++vi) {
        const auto& state = fixture.s.results[0];
        const double q = state.position_lower + static_cast<double>(qi) / 32 *
            (state.position_upper - state.position_lower);
        const double v = state.velocity_lower + static_cast<double>(vi) / 32 *
            (state.velocity_upper - state.velocity_lower);
        bool covered = false;
        for (uint32_t leaf = 0; leaf < guided.achieved_leaf_count; ++leaf)
          covered = covered ||
              (guided.leaves[leaf].position_lower[0] <= q &&
               q <= guided.leaves[leaf].position_upper[0] &&
               guided.leaves[leaf].velocity_lower[0] <= v &&
               v <= guided.leaves[leaf].velocity_upper[0]);
        CHECK(covered);
      }
    run220(requests[1], certificates[1], convergence_request, convergence, 1, 1);
    run220(requests[1], certificates[1], convergence_request, convergence, 1, 2);
    run220(requests[1], certificates[1], convergence_request, convergence, 1, 3);
    run220(requests[1], certificates[1], convergence_request, convergence, 1, 4);
    run220(requests[1], certificates[1], convergence_request, convergence, 7, 5);

    for (uint32_t topology = 0; topology < 3; ++topology) {
      F multibody;
      configure217_multibody(multibody, topology == 1 ? 3 : 2,
                             topology == 1, topology == 2);
      auto multibody_witnesses = make207(
          multibody, topology == 1 ? -1.5 : .75);
      auto multibody_registry = registry_for(multibody);
      const auto trajectory = evaluate220_case(
          multibody, multibody_registry, multibody_witnesses);
      CHECK(trajectory.achieved_leaf_count == 3);
      CHECK(trajectory.cover_complete && trajectory.exposure_updated_once);
      if (topology == 2)
        CHECK(trajectory.results[0].joint_type !=
              trajectory.results[1].joint_type);
      const auto cohort = evaluate221_case(
          multibody, multibody_registry, multibody_witnesses);
      CHECK(cohort.achieved_leaf_count == 4);
      CHECK(cohort.cover_complete && cohort.exposure_updated_once);
      if (topology == 2)
        CHECK(cohort.results[0].joint_type != cohort.results[1].joint_type);
      const auto lookahead = evaluate222_case(
          multibody, multibody_registry, multibody_witnesses);
      CHECK(lookahead.cover_complete && lookahead.exposure_updated_once);
      CHECK(lookahead.achieved_leaf_count <= 4);
      const auto depth_two_topology = evaluate223_case(
          multibody, multibody_registry, multibody_witnesses);
      CHECK(depth_two_topology->stop_reason ==
                WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_STOP_ZERO_NET_REDUCTION ||
            depth_two_topology->stop_reason ==
                WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_STOP_NOT_PLATEAU);
      if (depth_two_topology->depth_two_search_triggered) {
        CHECK(depth_two_topology->every_ordered_pair_enumerated);
        CHECK(depth_two_topology->valid_ordered_pair_count > 0);
        CHECK(depth_two_topology->selected_net_two_step_reduction == 0);
      }
      const auto alternating_topology = evaluate224_case(
          multibody, multibody_registry, multibody_witnesses, 1, 6);
      CHECK(alternating_topology->achieved_leaf_count <= 6);
      CHECK(alternating_topology->maximum_constraint_ratio <=
            alternating_topology->initial_global_maximum_constraint_ratio);
      CHECK(alternating_topology->stop_reason ==
                WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_BUDGET ||
            alternating_topology->stop_reason ==
                WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_UNSPLITTABLE ||
            alternating_topology->stop_reason ==
                WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_JOINT_PLATEAU);
      const auto alternating_topology_depth_three_budget = evaluate224_case(
          multibody, multibody_registry, multibody_witnesses, 1, 9);
      if (alternating_topology_depth_three_budget->stop_reason ==
          WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_JOINT_PLATEAU) {
        const auto depth_three_topology = evaluate225_case(
            multibody, multibody_registry, multibody_witnesses, 1, 9);
        CHECK(depth_three_topology->stop_reason ==
                  WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_STOP_TRIPLE_APPLIED ||
              depth_three_topology->stop_reason ==
                  WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_STOP_ZERO_NET_REDUCTION ||
              depth_three_topology->stop_reason ==
                  WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_STOP_NO_REPRESENTABLE_TRIPLE);
      }
      if (topology == 2)
        CHECK(lookahead.results[0].joint_type !=
              lookahead.results[1].joint_type);
    }

    uint32_t generated_prismatic = 0, generated_revolute = 0;
    uint32_t comparison_counts[4]{};
    uint32_t cohort_geometry_comparisons[4]{}, cohort_guided_comparisons[4]{};
    uint32_t lookahead_geometry_comparisons[4]{};
    uint32_t lookahead_guided_comparisons[4]{}, lookahead_cohort_comparisons[4]{};
    uint32_t depth_two_generated_plateaus = 0;
    uint64_t depth_two_generated_pairs = 0;
    uint32_t alternating_generated_budget = 0;
    uint32_t alternating_generated_plateau = 0;
    uint32_t alternating_generated_unsplittable = 0;
    uint64_t alternating_generated_events = 0;
    uint32_t depth_three_generated_precondition_absent = 0;
    uint32_t depth_three_generated_applied = 0;
    uint32_t depth_three_generated_zero = 0;
    uint32_t depth_three_generated_unsplittable = 0;
    uint64_t depth_three_generated_triples = 0;
    uint64_t generated_candidates = 0;
    for (uint32_t problem = 0; problem < 20; ++problem) {
      F generated;
      configure217_multibody(generated, 1, false, problem % 2 != 0);
      generated.a.states[0].position += .001 * problem;
      generated.refresh_effort();
      generated.exact_uncertainty();
      generated.refresh_parameter();
      std::memset(&generated.s, 0, sizeof(generated.s));
      generated.make_state(0, generated.a.states[0].position - .2,
                           generated.a.states[0].position + .2,
                           generated.a.states[0].velocity - .5,
                           generated.a.states[0].velocity + .5, -1, 1);
      auto generated_witnesses = make207(generated, -.5 - .05 * problem);
      auto generated_registry = registry_for(generated);
      const auto trajectory = evaluate220_case(
          generated, generated_registry, generated_witnesses,
          problem % 3 == 0 ? .25 : 1, 3 + problem % 3);
      CHECK(trajectory.equal_budget_comparison >= 1 &&
            trajectory.equal_budget_comparison <= 3);
      ++comparison_counts[trajectory.equal_budget_comparison];
      CHECK(trajectory.splits[0].selected_leaf_maximum_constraint_ratio >= 0);
      CHECK(trajectory.splits[1].selected_parent_leaf_id != 0);
      for (uint32_t split = 0; split < trajectory.split_count; ++split)
        CHECK(trajectory.splits[split].selected_leaf_maximum_constraint_ratio ==
              trajectory.splits[split].pre_split_global_maximum_constraint_ratio);
      const auto cohort = evaluate221_case(
          generated, generated_registry, generated_witnesses,
          problem % 3 == 0 ? .25 : 1, 4 + problem % 3);
      CHECK(cohort.equal_budget_geometry_comparison >= 1 &&
            cohort.equal_budget_geometry_comparison <= 3);
      CHECK(cohort.equal_budget_guided_comparison >= 1 &&
            cohort.equal_budget_guided_comparison <= 3);
      ++cohort_geometry_comparisons[cohort.equal_budget_geometry_comparison];
      ++cohort_guided_comparisons[cohort.equal_budget_guided_comparison];
      for (uint32_t round = 0; round < cohort.cohort_round_count; ++round)
        CHECK(cohort.rounds[round].completed_member_count +
                  cohort.rounds[round].unresolved_member_count ==
              cohort.rounds[round].cohort_size);
      const auto lookahead = evaluate222_case(
          generated, generated_registry, generated_witnesses,
          problem % 3 == 0 ? .25 : 1, 4 + problem % 3);
      CHECK(lookahead.equal_budget_geometry_comparison >= 1 &&
            lookahead.equal_budget_geometry_comparison <= 3);
      CHECK(lookahead.equal_budget_guided_comparison >= 1 &&
            lookahead.equal_budget_guided_comparison <= 3);
      CHECK(lookahead.equal_budget_cohort_comparison >= 1 &&
            lookahead.equal_budget_cohort_comparison <= 3);
      ++lookahead_geometry_comparisons[lookahead.equal_budget_geometry_comparison];
      ++lookahead_guided_comparisons[lookahead.equal_budget_guided_comparison];
      ++lookahead_cohort_comparisons[lookahead.equal_budget_cohort_comparison];
      generated_candidates += lookahead.total_enumerated_candidates;
      CHECK(lookahead.total_valid_candidates <=
            lookahead.total_enumerated_candidates);
      for (uint32_t step = 0; step < lookahead.split_count; ++step) {
        CHECK(lookahead.steps[step].prediction_exactly_reproduced);
        CHECK(lookahead.steps[step].realized_bound_reduction > 0);
      }
      const uint32_t attempted_steps = lookahead.split_count +
          (lookahead.stop_reason ==
                   WM_LIVE_SPLIT_BOUND_REDUCTION_LOOKAHEAD_STOP_ZERO_REDUCTION
               ? 1u
               : 0u);
      for (uint32_t step = 0; step < attempted_steps; ++step) {
        CHECK(lookahead.steps[step].enumerated_candidate_count ==
              lookahead.steps[step].pre_split_leaf_count *
                  lookahead.active_joint_count * 2);
        CHECK(lookahead.steps[step].valid_candidate_count +
                  lookahead.steps[step].invalid_candidate_count ==
              lookahead.steps[step].enumerated_candidate_count);
      }
      const auto depth_two_generated = evaluate223_case(
          generated, generated_registry, generated_witnesses,
          problem % 3 == 0 ? .25 : 1, 6 + problem % 3);
      CHECK(depth_two_generated->stop_reason ==
            WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_STOP_ZERO_NET_REDUCTION);
      CHECK(depth_two_generated->depth_two_search_triggered &&
            depth_two_generated->every_ordered_pair_enumerated);
      CHECK(depth_two_generated->selected_net_two_step_reduction == 0);
      CHECK(depth_two_generated->selected_final_global_maximum_constraint_ratio ==
            depth_two_generated->original_global_maximum_constraint_ratio);
      ++depth_two_generated_plateaus;
      depth_two_generated_pairs += depth_two_generated->valid_ordered_pair_count;
      const auto alternating_generated = evaluate224_case(
          generated, generated_registry, generated_witnesses,
          problem % 3 == 0 ? .25 : 1, 6 + problem % 3);
      CHECK(alternating_generated->maximum_constraint_ratio <=
            alternating_generated->initial_global_maximum_constraint_ratio);
      CHECK(alternating_generated->achieved_leaf_count <=
            alternating_generated->requested_leaf_budget);
      alternating_generated_events += alternating_generated->event_count;
      if (alternating_generated->stop_reason ==
          WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_BUDGET)
        ++alternating_generated_budget;
      else if (alternating_generated->stop_reason ==
               WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_JOINT_PLATEAU)
        ++alternating_generated_plateau;
      else if (alternating_generated->stop_reason ==
               WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_UNSPLITTABLE)
        ++alternating_generated_unsplittable;
      else
        CHECK(false);
      const auto generated_depth_three_input = evaluate224_case(
          generated, generated_registry, generated_witnesses,
          problem % 3 == 0 ? .25 : 1, 9);
      if (generated_depth_three_input->stop_reason !=
          WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_JOINT_PLATEAU) {
        ++depth_three_generated_precondition_absent;
      } else {
        const auto depth_three_generated = evaluate225_case(
            generated, generated_registry, generated_witnesses,
            problem % 3 == 0 ? .25 : 1, 9);
        depth_three_generated_triples +=
            depth_three_generated->valid_ordered_triple_count;
        if (depth_three_generated->stop_reason ==
            WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_STOP_TRIPLE_APPLIED)
          ++depth_three_generated_applied;
        else if (depth_three_generated->stop_reason ==
                 WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_STOP_ZERO_NET_REDUCTION)
          ++depth_three_generated_zero;
        else if (depth_three_generated->stop_reason ==
                 WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_STOP_NO_REPRESENTABLE_TRIPLE)
          ++depth_three_generated_unsplittable;
        else
          CHECK(false);
      }
      if (problem % 2) ++generated_revolute;
      else ++generated_prismatic;
    }
    CHECK(generated_prismatic == 10 && generated_revolute == 10);
    CHECK(depth_two_generated_plateaus == 20);
    CHECK(depth_two_generated_pairs == 160);
    CHECK(alternating_generated_budget + alternating_generated_plateau +
              alternating_generated_unsplittable == 20);
    CHECK(alternating_generated_events <= 20 *
          WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_MAX_EVENTS);
    CHECK(depth_three_generated_precondition_absent +
              depth_three_generated_applied + depth_three_generated_zero +
              depth_three_generated_unsplittable == 20);
    CHECK(depth_three_generated_triples >=
          static_cast<uint64_t>(depth_three_generated_applied +
                                depth_three_generated_zero));
    CHECK(comparison_counts[1] + comparison_counts[2] + comparison_counts[3] == 20);
    CHECK(cohort_geometry_comparisons[1] + cohort_geometry_comparisons[2] +
              cohort_geometry_comparisons[3] == 20);
    CHECK(cohort_guided_comparisons[1] + cohort_guided_comparisons[2] +
              cohort_guided_comparisons[3] == 20);
    CHECK(lookahead_geometry_comparisons[1] +
              lookahead_geometry_comparisons[2] +
              lookahead_geometry_comparisons[3] == 20);
    CHECK(lookahead_guided_comparisons[1] + lookahead_guided_comparisons[2] +
              lookahead_guided_comparisons[3] == 20);
    CHECK(lookahead_cohort_comparisons[1] + lookahead_cohort_comparisons[2] +
              lookahead_cohort_comparisons[3] == 20);
    CHECK(generated_candidates > 0);
  }
} limiting_witness_guided_partition_runner;

double oracle_envelope(const wm_actuator_model& model, double speed, bool positive) {
  const double* limits = positive ? model.positive_effort_limits : model.negative_effort_limits;
  if (speed <= 0) return limits[0];
  for (uint32_t i = 1; i < model.knot_count; ++i)
    if (speed <= model.speed_knots[i]) {
      const double fraction = (speed - model.speed_knots[i - 1]) /
                              (model.speed_knots[i] - model.speed_knots[i - 1]);
      return limits[i - 1] + fraction * (limits[i] - limits[i - 1]);
    }
  return 0;
}

struct CombinedActuatorOracleRunner {
  CombinedActuatorOracleRunner() {
    F fixture;
    auto registry = make_registry();
    const auto base = run215(fixture, registry);
    CHECK(base.evaluated && base.combined_dynamics_reproduced);
    CHECK(base.state_velocity_intervals_valid && base.finite_candidate_extrema_complete);
    CHECK(base.outward_rounding_applied && base.cartesian_superset_used);
    CHECK(base.results[0].effort_candidate_count == 2);
    CHECK(base.results[0].velocity_candidate_count == 2);
    CHECK(base.results[0].candidate_count == 4);
#ifdef _WIN32
    {
      HMODULE legacy = LoadLibraryA(
          "build-round553/Release/worldmodel_action_filter.dll");
      if (!legacy)
        legacy = LoadLibraryA(
            "../build-round553/Release/worldmodel_action_filter.dll");
      CHECK(legacy != nullptr);
      using LegacyEvaluator = uint32_t (*)(
          const wm_live_combined_interval_actuator_request*,
          wm_live_combined_interval_actuator_certificate*,
          wm_live_combined_interval_actuator_summary*);
      const auto legacy_evaluator = reinterpret_cast<LegacyEvaluator>(
          GetProcAddress(legacy,
              "wm_evaluate_live_combined_interval_actuator_feasibility"));
      CHECK(legacy_evaluator != nullptr);
      const auto combined = run(fixture);
      auto legacy_request = bind215(fixture, registry, combined);
      wm_live_combined_interval_actuator_certificate legacy_certificate{};
      wm_live_combined_interval_actuator_summary legacy_summary{};
      CHECK(legacy_evaluator(&legacy_request, &legacy_certificate,
                             &legacy_summary) == 0);
      wm_live_combined_interval_actuator_certificate current_certificate{};
      wm_live_combined_interval_actuator_summary current_summary{};
      CHECK(wm_evaluate_live_combined_interval_actuator_feasibility(
                &legacy_request, &current_certificate, &current_summary) == 0);
      CHECK(std::memcmp(&legacy_certificate, &current_certificate,
                        sizeof(current_certificate)) == 0);
      CHECK(std::memcmp(&legacy_summary, &current_summary,
                        sizeof(current_summary)) == 0);
      FreeLibrary(legacy);
    }
#endif

    F revolute;
    auto& revolute_body = revolute.a.bodies[0];
    revolute_body.joint_type = WM_JOINT_REVOLUTE;
    revolute_body.coordinate_unit = WM_UNIT_RADIAN;
    std::memset(revolute_body.joint_axis_body, 0,
                sizeof(revolute_body.joint_axis_body));
    revolute_body.joint_axis_body[2] = 1;
    revolute_body.center_of_mass_body_m[0] = .5;
    revolute_body.inertia_com_body_kg_m2[0] =
        revolute_body.inertia_com_body_kg_m2[4] =
        revolute_body.inertia_com_body_kg_m2[8] = .2;
    revolute.a.states[0].coordinate_unit = WM_UNIT_RADIAN;
    revolute.a.states[0].position = .2;
    revolute.a.states[0].velocity = .3;
    revolute.a.states[0].acceleration = .4;
    revolute.a.config.gravity_world[0] = 0;
    revolute.a.config.gravity_world[1] = -9.81;
    revolute.a.config.gravity_world[2] = 0;
    revolute.a.external_wrench_count = 0;
    std::memset(&revolute.a.external_wrenches[0], 0,
                sizeof(revolute.a.external_wrenches[0]));
    revolute.refresh_effort();
    revolute.exact_uncertainty();
    revolute.refresh_parameter();
    std::memset(&revolute.s, 0, sizeof(revolute.s));
    revolute.make_state(0, -1, 1, -2, 2, -1, 1);
    auto torque_registry = make_registry(-2);
    torque_registry.models[0].dimension_kind = WM_LIVE_ACTION_DIMENSION_TORQUE;
    torque_registry.models[0].model.joint_type = WM_JOINT_REVOLUTE;
    torque_registry.models[0].model.effort_unit = 5;
    torque_registry.models[0].model.speed_unit = 2;
    const auto torque = run215(revolute, torque_registry);
    CHECK(torque.torque_count == 1 && torque.force_count == 0);
    CHECK(torque.results[0].velocity_candidate_count == 3);
    CHECK(torque.results[0].candidate_count ==
          torque.results[0].effort_candidate_count * 3);

    F serial;
    serial.a.body_count = 2;
    serial.a.active_joint_count = 2;
    auto& serial_child = serial.a.bodies[1];
    serial_child = serial.a.bodies[0];
    serial_child.body_id = 34;
    serial_child.parent_body_id = 31;
    serial_child.joint_id = 35;
    serial_child.body_frame = 36;
    auto& serial_state = serial.a.states[1];
    serial_state = serial.a.states[0];
    serial_state.joint_id = 35;
    serial_state.position = -.1;
    serial_state.velocity = -.2;
    serial_state.acceleration = -.3;
    serial.refresh_effort();
    serial.exact_uncertainty();
    serial.refresh_parameter();
    std::memset(&serial.s, 0, sizeof(serial.s));
    serial.make_state(0, -.2, .2, -.5, .5, -2, 2);
    serial.make_state(1, -.2, .2, -.5, .5, -2, 2);
    auto serial_registry = registry_for(serial);
    const auto serial_result = run215(serial, serial_registry);
    CHECK(serial_result.evaluated_count == 2 && serial_result.force_count == 2);
    auto permuted_registry = serial_registry;
    std::swap(permuted_registry.models[0], permuted_registry.models[1]);
    const auto permuted_result = run215(serial, permuted_registry);
    CHECK(std::memcmp(serial_result.results, permuted_result.results,
                      sizeof(serial_result.results)) == 0);

    F branch;
    branch.a.body_count = 3;
    branch.a.active_joint_count = 3;
    for (uint32_t i = 1; i < 3; ++i) {
      auto& body = branch.a.bodies[i];
      body = branch.a.bodies[0];
      body.body_id = 31 + i;
      body.parent_body_id = 31;
      body.joint_id = 32 + i;
      body.body_frame = 33 + i;
      auto& state = branch.a.states[i];
      state = branch.a.states[0];
      state.joint_id = body.joint_id;
      state.position = .02 * i;
      state.velocity = .1 * i;
      state.acceleration = .3 * i;
    }
    branch.refresh_effort();
    branch.exact_uncertainty();
    branch.refresh_parameter();
    std::memset(&branch.s, 0, sizeof(branch.s));
    for (uint32_t i = 0; i < 3; ++i)
      branch.make_state(i, -.2, .2, -1, 1, -2, 2);
    auto branch_registry = registry_for(branch);
    const auto branch_result = run215(branch, branch_registry);
    CHECK(branch_result.evaluated_count == 3 && branch_result.force_count == 3);

    F mixed = revolute;
    mixed.a.body_count = 2;
    mixed.a.active_joint_count = 2;
    auto& mixed_child = mixed.a.bodies[1];
    mixed_child = mixed.a.bodies[0];
    mixed_child.body_id = 34;
    mixed_child.parent_body_id = 31;
    mixed_child.joint_id = 35;
    mixed_child.body_frame = 36;
    mixed_child.joint_type = WM_JOINT_PRISMATIC;
    mixed_child.coordinate_unit = WM_UNIT_METER;
    std::memset(mixed_child.joint_axis_body, 0, sizeof(mixed_child.joint_axis_body));
    mixed_child.joint_axis_body[3] = 1;
    auto& mixed_state = mixed.a.states[1];
    mixed_state = mixed.a.states[0];
    mixed_state.joint_id = 35;
    mixed_state.coordinate_unit = WM_UNIT_METER;
    mixed_state.position = .1;
    mixed_state.velocity = -.2;
    mixed_state.acceleration = .3;
    mixed.refresh_effort();
    mixed.exact_uncertainty();
    mixed.refresh_parameter();
    std::memset(&mixed.s, 0, sizeof(mixed.s));
    mixed.make_state(0, -1, 1, -2, 2, -1, 1);
    mixed.make_state(1, -.2, .2, -1, 1, -1, 1);
    auto mixed_registry = registry_for(mixed);
    const auto mixed_result = run215(mixed, mixed_registry);
    CHECK(mixed_result.evaluated_count == 2 && mixed_result.torque_count == 1 &&
          mixed_result.force_count == 1);

    uint64_t random_state = 0x552215ULL;
    uint32_t positive_rectangles = 0, negative_rectangles = 0, crossing_rectangles = 0;
    for (uint32_t trial = 0; trial < 500; ++trial) {
      auto random_unit = [&]() {
        random_state = random_state * UINT64_C(6364136223846793005) + UINT64_C(1442695040888963407);
        return static_cast<double>((random_state >> 16) % 1000001) / 1000000.0;
      };
      F generated;
      generated.a.states[0].acceleration = -20 + 40 * random_unit();
      generated.a.external_wrenches[0].wrench_body[5] = -30 + 60 * random_unit();
      generated.a.config.gravity_world[2] = -15 + 10 * random_unit();
      generated.refresh_effort();
      generated.exact_uncertainty();
      const double load_radius = .1 + 20 * random_unit();
      generated.u.bodies[0].external_wrench_lower[5] =
          generated.a.external_wrenches[0].wrench_body[5] - load_radius;
      generated.u.bodies[0].external_wrench_upper[5] =
          generated.a.external_wrenches[0].wrench_body[5] + load_radius;
      const double gravity_radius = .1 + 3 * random_unit();
      generated.u.gravity_lower[2] = generated.a.config.gravity_world[2] - gravity_radius;
      generated.u.gravity_upper[2] = generated.a.config.gravity_world[2] + gravity_radius;
      generated.refresh_parameter();
      std::memset(&generated.s, 0, sizeof(generated.s));
      const double nominal_velocity = generated.a.states[0].velocity;
      const double velocity_radius = .05 + 3.5 * random_unit();
      const double acceleration_radius = .1 + 3 * random_unit();
      generated.make_state(0, generated.a.states[0].position - .1,
                           generated.a.states[0].position + .1,
                           nominal_velocity - velocity_radius,
                           nominal_velocity + velocity_radius,
                           generated.a.states[0].acceleration - acceleration_radius,
                           generated.a.states[0].acceleration + acceleration_radius);
      auto generated_registry = make_registry((trial & 1 ? -1.0 : 1.0) *
                                              (1.0 + 3.0 * random_unit()));
      generated_registry.models[0].model.quadrant_mask =
          trial % 7 == 0 ? 5u : 15u;
      const auto certificate = run215(generated, generated_registry);
      const auto& result = certificate.results[0];
      if (result.effort_lower >= 0) ++positive_rectangles;
      else if (result.effort_upper <= 0) ++negative_rectangles;
      else ++crossing_rectangles;
      const auto& model = generated_registry.models[0].model;
      double maximum_continuous = 0, maximum_peak = 0, maximum_speed = 0;
      double maximum_envelope = 0, maximum_motor_effort = 0, maximum_motor_speed = 0;
      bool quadrant_feasible = true;
      for (uint32_t effort_sample = 0; effort_sample <= 256; ++effort_sample) {
        const double tau = result.effort_lower +
            (result.effort_upper - result.effort_lower) * effort_sample / 256.0;
        for (uint32_t velocity_sample = 0; velocity_sample <= 256; ++velocity_sample) {
          const double velocity = result.velocity_lower +
              (result.velocity_upper - result.velocity_lower) * velocity_sample / 256.0;
          const double motor_speed = model.signed_motor_per_joint_ratio * velocity;
          const bool motoring = tau == 0 || velocity == 0 || ((tau > 0) == (velocity > 0));
          const double motor_effort = motoring
              ? tau / (model.signed_motor_per_joint_ratio * model.efficiency)
              : model.efficiency * tau / model.signed_motor_per_joint_ratio;
          const double effort_magnitude = std::fabs(motor_effort);
          const double speed_magnitude = std::fabs(motor_speed);
          const double envelope = oracle_envelope(model, speed_magnitude, motor_effort >= 0);
          const double envelope_ratio = envelope > 0 ? effort_magnitude / envelope
              : (effort_magnitude == 0 ? 0 : INFINITY);
          maximum_motor_effort = std::max(maximum_motor_effort, effort_magnitude);
          maximum_motor_speed = std::max(maximum_motor_speed, speed_magnitude);
          maximum_continuous = std::max(maximum_continuous,
                                        effort_magnitude / model.continuous_effort_limit);
          maximum_peak = std::max(maximum_peak, effort_magnitude / model.peak_effort_limit);
          maximum_speed = std::max(maximum_speed, speed_magnitude / model.no_load_speed);
          maximum_envelope = std::max(maximum_envelope, envelope_ratio);
          const uint32_t quadrant = motor_speed == 0 || motor_effort == 0 ? 0
              : (motor_speed > 0 ? (motor_effort > 0 ? 0u : 1u)
                                 : (motor_effort > 0 ? 2u : 3u));
          quadrant_feasible = quadrant_feasible &&
              ((model.quadrant_mask & (1u << quadrant)) != 0);
        }
      }
      CHECK(result.maximum_absolute_motor_effort >= maximum_motor_effort);
      CHECK(result.maximum_absolute_motor_speed >= maximum_motor_speed);
      CHECK(result.maximum_continuous_ratio >= maximum_continuous);
      CHECK(result.maximum_peak_ratio >= maximum_peak);
      CHECK(result.maximum_speed_ratio >= maximum_speed);
      CHECK((std::isinf(result.maximum_envelope_ratio) && std::isinf(maximum_envelope)) ||
            result.maximum_envelope_ratio >= maximum_envelope);
      CHECK(result.quadrant_feasible == static_cast<uint32_t>(quadrant_feasible));
    }
    CHECK(positive_rectangles && negative_rectangles && crossing_rectangles);

    F missing;
    auto no_models = make_registry();
    no_models.models[0].model.joint_id = 999;
    CHECK(run215(missing, no_models).abstention_reason ==
          WM_LIVE_COMBINED_INTERVAL_ACTUATOR_ABSTAIN_MODEL_MISSING);
    F duplicate;
    auto duplicate_registry = make_registry();
    duplicate_registry.model_count = 2;
    duplicate_registry.models[1] = duplicate_registry.models[0];
    duplicate_registry.models[1].model.actuator_id = 506;
    run215(duplicate, duplicate_registry, 1);

    F stale_exposure;
    auto stale_registry = make_registry();
    stale_registry.prior_exposure_count = 1;
    auto& prior = stale_registry.prior_exposures[0];
    prior.struct_size = sizeof(prior);
    prior.abi_version = 10;
    prior.initialized = 1;
    prior.actuator_id = stale_registry.models[0].model.actuator_id;
    prior.last_timestamp_s = 0;
    prior.peak_exposure_s = .2;
    stale_registry.models[0].model.max_sample_gap_s = .5;
    run215(stale_exposure, stale_registry, 1);

    F atomic;
    auto atomic_registry = make_registry();
    const auto atomic_combined = run(atomic);
    auto atomic_request = bind215(atomic, atomic_registry, atomic_combined);
    atomic_request.expected_registry_identity = 1;
    wm_live_combined_interval_actuator_certificate atomic_output{};
    wm_live_combined_interval_actuator_summary atomic_summary{};
    std::memset(&atomic_output, 0xa5, sizeof(atomic_output));
    std::memset(&atomic_summary, 0x5a, sizeof(atomic_summary));
    const auto atomic_output_before = atomic_output;
    const auto atomic_summary_before = atomic_summary;
    CHECK(wm_evaluate_live_combined_interval_actuator_feasibility(
              &atomic_request, &atomic_output, &atomic_summary) == 1);
    CHECK(std::memcmp(&atomic_output, &atomic_output_before,
                      sizeof(atomic_output)) == 0);
    CHECK(std::memcmp(&atomic_summary, &atomic_summary_before,
                      sizeof(atomic_summary)) == 0);

    F alias;
    auto alias_registry = make_registry();
    const auto alias_combined = run(alias);
    auto alias_request = bind215(alias, alias_registry, alias_combined);
    CHECK(wm_evaluate_live_combined_interval_actuator_feasibility(
              &alias_request, &atomic_output,
              reinterpret_cast<wm_live_combined_interval_actuator_summary*>(
                  &atomic_output)) == 7);
    F deterministic;
    auto deterministic_registry = make_registry();
    const auto first = run215(deterministic, deterministic_registry);
    const auto second = run215(deterministic, deterministic_registry);
    CHECK(std::memcmp(&first, &second, sizeof(first)) == 0);
  }
} combined_actuator_oracle_runner;
}
int main(){F f;auto c=run(f);CHECK(c.interval_inclusion_proven&&c.outward_rounding_applied&&c.parameter_interval_reproduced&&c.nominal_effort_reproduced&&c.force_count==1);CHECK(c.results[0].effort_lower<=f.e.results[0].required_effort&&f.e.results[0].required_effort<=c.results[0].effort_upper);std::mt19937_64 g(551);std::uniform_real_distribution<double>mass(1.5,2.5),grav(-10.01,-9.61),ext(2.5,3.5),pos(.05,.15),vel(.2,.6),acc(1.5,2.5);for(int k=0;k<1000;++k){wm_rigid_body b=f.a.bodies[0];b.mass_kg=mass(g);wm_joint_dynamics_state st=f.a.states[0];st.position=pos(g);st.velocity=vel(g);st.acceleration=acc(g);wm_body_external_wrench w=f.a.external_wrenches[0];w.wrench_body[5]=ext(g);F sample=f;sample.a.config.gravity_world[2]=grav(g);const double tau=nominal_effort(sample,&b,&st,&w);CHECK(c.results[0].effort_lower<=tau&&tau<=c.results[0].effort_upper);}
 F revolute;auto&b=revolute.a.bodies[0];b.joint_type=WM_JOINT_REVOLUTE;b.coordinate_unit=2;std::memset(b.joint_axis_body,0,sizeof(b.joint_axis_body));b.joint_axis_body[2]=1;b.center_of_mass_body_m[0]=.5;b.inertia_com_body_kg_m2[0]=b.inertia_com_body_kg_m2[4]=b.inertia_com_body_kg_m2[8]=.2;revolute.a.states[0].coordinate_unit=2;revolute.a.states[0].position=.2;revolute.a.states[0].velocity=.3;revolute.a.states[0].acceleration=.4;revolute.a.config.gravity_world[0]=0;revolute.a.config.gravity_world[1]=-9.81;revolute.a.config.gravity_world[2]=0;revolute.a.external_wrench_count=0;std::memset(&revolute.a.external_wrenches[0],0,sizeof(revolute.a.external_wrenches[0]));revolute.refresh_effort();revolute.exact_uncertainty();revolute.refresh_parameter();std::memset(&revolute.s,0,sizeof(revolute.s));revolute.make_state(0,-3.5,3.5,-1,1,-1,1);auto rc=run(revolute);CHECK(rc.torque_count==1&&rc.trigonometric_saturation_count==0);std::uniform_real_distribution<double>angle(-3.5,3.5),rv(-1,1),ra(-1,1);for(int k=0;k<1000;++k){wm_joint_dynamics_state st=revolute.a.states[0];st.position=angle(g);st.velocity=rv(g);st.acceleration=ra(g);const double tau=nominal_effort(revolute,&revolute.a.bodies[0],&st,revolute.a.external_wrenches);CHECK(rc.results[0].effort_lower<=tau&&tau<=rc.results[0].effort_upper);}
 F saturated=revolute;saturated.s.results[0].position_lower=-5;saturated.s.results[0].position_upper=5;saturated.s.results[0].position_width=10;saturated.reaggregate();CHECK(run(saturated).trigonometric_saturation_count==2);
 F pointcase=revolute;pointcase.s.results[0].position_lower=pointcase.s.results[0].position_upper=pointcase.s.results[0].position_nominal;pointcase.s.results[0].position_width=0;pointcase.s.results[0].velocity_lower=pointcase.s.results[0].velocity_upper=pointcase.s.results[0].velocity_nominal;pointcase.s.results[0].velocity_width=0;pointcase.s.results[0].acceleration_lower=pointcase.s.results[0].acceleration_upper=pointcase.s.results[0].acceleration_nominal;pointcase.s.results[0].acceleration_width=0;pointcase.reaggregate();auto pc=run(pointcase);CHECK(pc.results[0].effort_lower<=pointcase.e.results[0].required_effort&&pointcase.e.results[0].required_effort<=pc.results[0].effort_upper);
 F stale;stale.bind();stale.q.expected_state_intervals_identity=1;wm_live_state_parameter_interval_dynamics_certificate out;wm_live_state_parameter_interval_dynamics_summary sum;std::memset(&out,0xa5,sizeof(out));std::memset(&sum,0x5a,sizeof(sum));auto ob=out;auto sb=sum;CHECK(wm_evaluate_live_state_parameter_interval_inverse_dynamics(&stale.q,&out,&sum)==1&&!std::memcmp(&out,&ob,sizeof(out))&&!std::memcmp(&sum,&sb,sizeof(sum)));F malformed;malformed.s.results[0].position_upper=INFINITY;run(malformed,1);F trailing;trailing.s.results[1].body_id=99;run(trailing,1);F deterministic;auto d1=run(deterministic),d2=run(deterministic);CHECK(!std::memcmp(&d1,&d2,sizeof(d1)));F aliases;aliases.bind();CHECK(wm_evaluate_live_state_parameter_interval_inverse_dynamics(&aliases.q,&out,reinterpret_cast<wm_live_state_parameter_interval_dynamics_summary*>(&out))==7);
}
