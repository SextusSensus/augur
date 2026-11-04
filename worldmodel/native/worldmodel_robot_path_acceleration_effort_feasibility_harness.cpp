#define WM_SWEPT_COLLISION_HARNESS_MAIN worldmodel_swept_robot_environment_collision_embedded_main
#include "worldmodel_swept_robot_environment_collision_harness.cpp"
#undef WM_SWEPT_COLLISION_HARNESS_MAIN
#undef main
#include "worldmodel_robot_path_acceleration_effort_feasibility.h"

namespace {
void identity4(double *x){for(int i=0;i<16;++i)x[i]=(i%5==0)?1.0:0.0;}
struct DynamicFixture {
  CollisionFixture collision;
  wm_robot_path_acceleration_effort_request q{};
  wm_robot_path_acceleration_effort_certificate c{};
  wm_robot_path_acceleration_effort_summary s{};
  DynamicFixture(){
    q.struct_size=sizeof(q);q.abi_version=248;q.analysis_only=1;q.revision=4;
    q.candidate_count=3;q.joint_count=2;q.body_count=2;q.sample_count=17;
    q.continuous_effort_bounds_provided=1;q.evidence_hash=6001;
    q.dynamic_request_id=6002;q.provenance_hash=6003;q.sealing_identity=6004;
    q.robot_id=913;q.embodiment_id=2005;q.dynamics_model_id=6005;
    auto &d=q.dynamics_config;d.struct_size=sizeof(d);d.abi_version=9;
    d.position_unit=1;d.angle_unit=2;d.time_unit=3;d.force_unit=4;
    d.torque_unit=5;d.world_frame=1;d.proposal_only=1;
    for(uint32_t j=0;j<2;++j){auto&b=q.bodies[j];b.struct_size=sizeof(b);
      b.abi_version=9;b.body_id=100+j;b.parent_body_id=j?100:0;
      b.joint_id=j?20:10;b.joint_type=j?WM_JOINT_REVOLUTE:WM_JOINT_PRISMATIC;
      b.coordinate_unit=j?2:1;b.body_frame=10+j;identity4(b.body_to_parent_home);
      b.joint_axis_body[j?2:3]=1;b.mass_kg=1;
      b.inertia_com_body_kg_m2[0]=b.inertia_com_body_kg_m2[4]=b.inertia_com_body_kg_m2[8]=.1;
      q.maximum_joint_acceleration[j]=.4;q.positive_joint_effort_limit[j]=100;
      q.negative_joint_effort_limit[j]=100;q.continuous_effort_remainder_bound[j]=.01;}
    refresh();
  }
  void refresh(){collision.refresh();evaluate(collision);q.collision_request=&collision.q;
    q.collision_certificate=&collision.c;q.expected_collision_request_identity=collision.c.input_content_identity;
    q.expected_collision_certificate_identity=id(&collision.c,sizeof(collision.c));}
};
bool run_dynamic(DynamicFixture&f){return wm_evaluate_robot_path_acceleration_effort(&f.q,&f.c,&f.s)==0;}
bool reject_dynamic(DynamicFixture&f){auto c=f.c;auto s=f.s;return wm_evaluate_robot_path_acceleration_effort(&f.q,&f.c,&f.s)!=0&&!std::memcmp(&c,&f.c,sizeof(c))&&!std::memcmp(&s,&f.s,sizeof(s));}
bool analytic_inverse_dynamics(){
  wm_dynamics_config c{};c.struct_size=sizeof(c);c.abi_version=9;c.position_unit=1;c.angle_unit=2;c.time_unit=3;c.force_unit=4;c.torque_unit=5;c.world_frame=1;c.proposal_only=1;
  wm_rigid_body b{};b.struct_size=sizeof(b);b.abi_version=9;b.body_id=1;b.joint_id=10;b.joint_type=WM_JOINT_PRISMATIC;b.coordinate_unit=1;b.body_frame=2;identity4(b.body_to_parent_home);b.joint_axis_body[3]=1;b.mass_kg=2;b.inertia_com_body_kg_m2[0]=b.inertia_com_body_kg_m2[4]=b.inertia_com_body_kg_m2[8]=.1;
  wm_joint_dynamics_state x{};x.struct_size=sizeof(x);x.abi_version=9;x.joint_id=10;x.acceleration=3;x.coordinate_unit=1;x.time_unit=3;
  wm_joint_effort_result e{};wm_inverse_dynamics_summary s{};
  if(wm_evaluate_inverse_dynamics(&c,&b,1,&x,1,nullptr,0,&e,1,&s)||std::fabs(e.required_effort-6)>1e-12)return false;
  b.joint_type=WM_JOINT_REVOLUTE;b.coordinate_unit=2;std::memset(b.joint_axis_body,0,sizeof(b.joint_axis_body));b.joint_axis_body[2]=1;x.coordinate_unit=2;x.acceleration=1.5;
  if(wm_evaluate_inverse_dynamics(&c,&b,1,&x,1,nullptr,0,&e,1,&s)||std::fabs(e.required_effort-.15)>1e-12)return false;
  return true;
}
}

#ifndef WM_ROBOT_PATH_DYNAMICS_HARNESS_MAIN
#define WM_ROBOT_PATH_DYNAMICS_HARNESS_MAIN main
#endif
#define main WM_ROBOT_PATH_DYNAMICS_HARNESS_MAIN
int main(){
  if(!analytic_inverse_dynamics())return 20;
  auto nominal=std::make_unique<DynamicFixture>();auto before=nominal->q;
  if(!run_dynamic(*nominal)||!nominal->c.recommendation_emitted||nominal->c.abstained||
     nominal->c.selected_duration_s!=2||nominal->c.selected_candidate_index!=3||
     !nominal->c.continuous_acceleration_feasibility_proven||
     !nominal->c.continuous_effort_feasibility_proven||nominal->c.execution_authorized||
     std::memcmp(&before,&nominal->q,sizeof(before)))return 1;
  auto replay=std::make_unique<DynamicFixture>();if(!run_dynamic(*replay)||std::memcmp(&replay->c,&nominal->c,sizeof(nominal->c)))return 2;
  auto unresolved=std::make_unique<DynamicFixture>();unresolved->q.continuous_effort_bounds_provided=0;
  if(!run_dynamic(*unresolved)||!unresolved->c.abstained||unresolved->c.unresolved_candidate_count==0||unresolved->c.continuous_effort_feasibility_proven)return 3;
  auto effort=std::make_unique<DynamicFixture>();effort->q.positive_joint_effort_limit[0]=.01;effort->q.negative_joint_effort_limit[0]=.01;
  if(!run_dynamic(*effort)||effort->c.candidates[2].status!=WM_ROBOT_PATH_DYNAMIC_INFEASIBLE||effort->c.candidates[2].effort_feasible)return 4;
  auto acceleration=std::make_unique<DynamicFixture>();acceleration->q.maximum_joint_acceleration[0]=.2;
  if(!run_dynamic(*acceleration)||acceleration->c.candidates[2].acceleration_feasible||acceleration->c.candidates[2].maximum_acceleration_ratio<=1)return 5;
  auto refined=std::make_unique<DynamicFixture>();std::memset(refined->collision.path.q.joint_positions,0,sizeof(refined->collision.path.q.joint_positions));refined->collision.path.q.node_count=17;
  for(uint32_t k=0;k<3;++k)for(uint32_t n=0;n<17;++n){const double u=shape(n/16.);refined->collision.path.q.joint_positions[k][n][0]=.2*u;refined->collision.path.q.joint_positions[k][n][1]=.1*u;}refined->refresh();
  if(!run_dynamic(*refined)||refined->c.selected_duration_s!=nominal->c.selected_duration_s||std::fabs(refined->c.candidates[2].maximum_acceleration_ratio-nominal->c.candidates[2].maximum_acceleration_ratio)>1e-12)return 9;
  auto bad=std::make_unique<DynamicFixture>();bad->q.expected_collision_certificate_identity^=1;if(!reject_dynamic(*bad))return 6;
  bad=std::make_unique<DynamicFixture>();bad->q.maximum_joint_acceleration[0]=0;if(!reject_dynamic(*bad))return 7;
  bad=std::make_unique<DynamicFixture>();const auto out_before=bad->c;
  if(wm_evaluate_robot_path_acceleration_effort(&bad->q,&bad->c,reinterpret_cast<wm_robot_path_acceleration_effort_summary*>(&bad->c))!=7||std::memcmp(&out_before,&bad->c,sizeof(out_before)))return 8;
  std::printf("ABI248 path dynamics: selected=%.17g feasible=%u accel_ratio=%.6g effort_ratio=%.6g unresolved=%u\n",
    nominal->c.selected_duration_s,nominal->c.dynamically_feasible_candidate_count,
    nominal->c.candidates[2].maximum_acceleration_ratio,nominal->c.candidates[2].maximum_effort_ratio,
    unresolved->c.unresolved_candidate_count);return 0;
}
