#include "worldmodel_action_conditioned_articulated_contact_dynamics.h"
#include "worldmodel_certificate_arena.h"
#include <cmath>
#include <cstdio>
#include <cstring>
#include <utility>

#define Fixture Abi266Fixture
#define hid abi267_hid
#define WM_SUSTAINED_MULTICONTACT_HARNESS_MAIN wm_run_abi267_predecessor_harness
#include "worldmodel_action_conditioned_sustained_multicontact_state_harness.cpp"
#undef hid
#undef Fixture

namespace {
uint64_t hid(const void*x,size_t n){return wm_certificate_content_id(static_cast<const unsigned char*>(x),n);}
void identity(double*x){for(uint32_t i=0;i<16;++i)x[i]=(i%5U)==0U?1.0:0.0;}
void seal(wm_articulated_joint_state_action&s){const double command=s.commanded_effort;s.state_identity=0;s.action_identity=0;s.commanded_effort=0;s.state_identity=hid(&s,sizeof(s));s.commanded_effort=command;auto a=s;a.state_identity=0;a.action_identity=0;s.action_identity=hid(&a,sizeof(a));}
void seal(wm_articulated_environment_contact&c){c.contact_identity=0;c.contact_identity=hid(&c,sizeof(c));}
struct Fixture{
 wm_action_conditioned_articulated_contact_request q{};wm_action_conditioned_articulated_contact_certificate c{};wm_action_conditioned_articulated_contact_summary s{};
 Fixture(){q.struct_size=sizeof(q);q.abi_version=268;q.analysis_only=1;q.revision=1;q.fixed_base=1;q.joint_count=1;q.link_count=2;q.evidence_hash=99001;q.request_id=99002;q.provenance_hash=99003;q.sealing_identity=99004;q.robot_id=7;q.embodiment_id=8;q.model_identity=9;q.world_frame_id=1;q.reference_time_s=5;q.step_duration_s=.01;q.solver_tolerance=1e-10;q.uncertainty_resolution_threshold=.01;
  auto&k=q.kinematics_config;k.struct_size=sizeof(k);k.abi_version=3;identity(k.model_to_world);k.position_unit=1;k.angle_unit=2;k.world_frame=1;k.model_frame=2;k.proposal_only=1;
  auto&j=q.joints[0];j.struct_size=sizeof(j);j.abi_version=3;j.joint_id=10;j.parent_link_id=1;j.child_link_id=2;j.joint_type=WM_JOINT_REVOLUTE;j.coordinate_unit=2;j.space_screw_model[2]=1;j.lower_limit=-3;j.upper_limit=3;
  for(uint32_t i=0;i<2;++i){auto&l=q.links[i];l.struct_size=sizeof(l);l.abi_version=3;l.link_id=i+1;l.parent_joint_id=i?10:0;identity(l.home_link_to_model);if(i)l.home_link_to_model[3]=1;}
  auto&d=q.dynamics_config;d.struct_size=sizeof(d);d.abi_version=9;d.position_unit=1;d.angle_unit=2;d.time_unit=3;d.force_unit=4;d.torque_unit=5;d.world_frame=1;d.gravity_world[1]=-9.81;d.proposal_only=1;
  auto&b=q.bodies[0];b.struct_size=sizeof(b);b.abi_version=9;b.body_id=2;b.joint_id=10;b.joint_type=WM_JOINT_REVOLUTE;b.coordinate_unit=2;b.body_frame=3;identity(b.body_to_parent_home);b.joint_axis_body[2]=1;b.mass_kg=1;b.center_of_mass_body_m[0]=.5;b.inertia_com_body_kg_m2[0]=b.inertia_com_body_kg_m2[4]=b.inertia_com_body_kg_m2[8]=.1;
  auto&x=q.joint_states[0];x.struct_size=sizeof(x);x.abi_version=268;x.coordinate_unit=2;x.joint_id=10;x.provenance_hash=100;x.position=0;x.velocity=0;x.commanded_effort=1;x.lower_position_limit=-3;x.upper_position_limit=3;x.maximum_velocity=10;x.negative_effort_limit=20;x.positive_effort_limit=20;seal(x);
 }
};
bool run(Fixture&f){return wm_step_action_conditioned_articulated_contact_dynamics(&f.q,&f.c,&f.s)==0;}
void add_second_joint(Fixture&f){f.q.joint_count=2;f.q.link_count=3;
 auto&j=f.q.joints[1];j.struct_size=sizeof(j);j.abi_version=3;j.joint_id=20;j.parent_link_id=2;j.child_link_id=3;j.joint_type=WM_JOINT_REVOLUTE;j.coordinate_unit=2;j.space_screw_model[2]=1;j.space_screw_model[4]=-1;j.lower_limit=-3;j.upper_limit=3;
 auto&l=f.q.links[2];l.struct_size=sizeof(l);l.abi_version=3;l.link_id=3;l.parent_joint_id=20;identity(l.home_link_to_model);l.home_link_to_model[3]=2;
 auto&b=f.q.bodies[1];b.struct_size=sizeof(b);b.abi_version=9;b.body_id=3;b.parent_body_id=2;b.joint_id=20;b.joint_type=WM_JOINT_REVOLUTE;b.coordinate_unit=2;b.body_frame=4;identity(b.body_to_parent_home);b.body_to_parent_home[3]=1;b.joint_axis_body[2]=1;b.mass_kg=1;b.center_of_mass_body_m[0]=.5;b.inertia_com_body_kg_m2[0]=b.inertia_com_body_kg_m2[4]=b.inertia_com_body_kg_m2[8]=.1;
 auto&x=f.q.joint_states[1];x.struct_size=sizeof(x);x.abi_version=268;x.coordinate_unit=2;x.joint_id=20;x.provenance_hash=101;x.position=.2;x.velocity=.1;x.commanded_effort=.5;x.lower_position_limit=-3;x.upper_position_limit=3;x.maximum_velocity=10;x.negative_effort_limit=20;x.positive_effort_limit=20;seal(x);
}
bool rigid_reduction_test(){SustainedFixture lower;if(!run(lower))return false;
 wm_action_conditioned_articulated_contact_request q{};q.struct_size=sizeof(q);q.abi_version=268;q.analysis_only=1;q.revision=1;q.fixed_base=1;q.use_rigid_reduction=1;q.evidence_hash=99101;q.request_id=99102;q.provenance_hash=99103;q.sealing_identity=99104;q.robot_id=7;q.embodiment_id=8;q.model_identity=9;q.world_frame_id=1;q.reference_time_s=lower.request.scene.reference_time_s;q.step_duration_s=0.01;q.solver_tolerance=1e-10;q.uncertainty_resolution_threshold=.01;q.rigid_reduction_request=lower.request;
 wm_action_conditioned_articulated_contact_certificate c{};wm_action_conditioned_articulated_contact_summary s{};
 return wm_step_action_conditioned_articulated_contact_dynamics(&q,&c,&s)==0&&c.rigid_reduction_proven&&std::memcmp(&c.rigid_reduction,&lower.certificate,sizeof(lower.certificate))==0;
}
}
#ifndef WM_ARTICULATED_CONTACT_HARNESS_MAIN
#define WM_ARTICULATED_CONTACT_HARNESS_MAIN main
#endif
#define main WM_ARTICULATED_CONTACT_HARNESS_MAIN
int main(){Fixture f;if(!run(f)){std::printf("ABI268 fixture rejected\n");return 1;}if(!f.c.mass_matrix_recomputed||!f.c.bias_recomputed||!f.c.kinematics_recomputed||f.c.execution_authorized||std::abs(f.c.generalized_mass_matrix[0]-.35)>1e-12||std::abs(f.c.bias_effort[0]-4.905)>1e-12||std::abs(f.c.joints[0].acceleration+11.1571428571429)>1e-10||std::abs(f.c.work_energy_residual_j)>1e-12)return 2;
 Fixture contact;contact.q.joint_states[0].commanded_effort=1;seal(contact.q.joint_states[0]);contact.q.contact_count=1;auto&ct=contact.q.contacts[0];ct.struct_size=sizeof(ct);ct.abi_version=268;ct.active=1;ct.contact_id=30;ct.link_id=2;ct.provenance_hash=31;ct.point_world_m[0]=1;ct.normal_link_to_environment_world[1]=1;seal(ct);if(!run(contact)||!contact.c.coupled_joint_contact_solve||contact.c.contacts[0].normal_impulse_n_s<.039-1e-8||std::abs(contact.c.joints[0].child_velocity)>1e-8||!contact.c.nonpenetration_proven||std::abs(contact.c.work_energy_residual_j)>1e-12)return 3;
 Fixture two;add_second_joint(two);if(!run(two))return 4;const double m00=two.c.generalized_mass_matrix[0],m01=two.c.generalized_mass_matrix[1],m10=two.c.generalized_mass_matrix[4],m11=two.c.generalized_mass_matrix[5];if(std::abs(m01-m10)>1e-10||m00<=0||m11<=0||m00*m11-m01*m10<=0||std::abs(m01)<1e-6)return 5;
 Fixture permuted;add_second_joint(permuted);std::swap(permuted.q.bodies[0],permuted.q.bodies[1]);std::swap(permuted.q.joint_states[0],permuted.q.joint_states[1]);std::swap(permuted.q.joints[0],permuted.q.joints[1]);if(!run(permuted))return 6;for(uint32_t i=0;i<16;++i)if(std::abs(two.c.generalized_mass_matrix[i]-permuted.c.generalized_mass_matrix[i])>1e-10)return 7;
 if(!rigid_reduction_test())return 8;std::printf("ABI268 articulated: mass=%.9g bias=%.9g acceleration=%.9g contact_impulse=%.9g two_link_coupling=%.9g\n",f.c.generalized_mass_matrix[0],f.c.bias_effort[0],f.c.joints[0].acceleration,contact.c.contacts[0].normal_impulse_n_s,m01);return 0;}
#undef main
