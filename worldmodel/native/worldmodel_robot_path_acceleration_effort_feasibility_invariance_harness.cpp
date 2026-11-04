#define WM_ROBOT_PATH_DYNAMICS_HARNESS_MAIN worldmodel_robot_path_dynamics_embedded_main
#include "worldmodel_robot_path_acceleration_effort_feasibility_harness.cpp"
#undef main

int main(){
  auto nominal=std::make_unique<DynamicFixture>();if(!run_dynamic(*nominal))return 1;
  auto denser=std::make_unique<DynamicFixture>();denser->q.sample_count=33;
  if(!run_dynamic(*denser)||denser->c.selected_duration_s!=nominal->c.selected_duration_s||
     denser->c.candidates[2].maximum_effort_ratio+1e-12<nominal->c.candidates[2].maximum_effort_ratio)return 2;
  auto looser=std::make_unique<DynamicFixture>();looser->q.maximum_joint_acceleration[0]=.8;
  if(!run_dynamic(*looser)||looser->c.candidates[2].maximum_acceleration_ratio>=nominal->c.candidates[2].maximum_acceleration_ratio)return 3;
  auto rotated=std::make_unique<DynamicFixture>();auto&p=rotated->collision.path;
  p.s.translation_delta_world_m[0]=0;p.s.translation_delta_world_m[1]=.2;
  for(uint32_t i=0;i<4;++i){auto&g=p.s.base_force_template.contacts[i];double x=g.point_world_m[0];g.point_world_m[0]=-g.point_world_m[1];g.point_world_m[1]=x;x=g.inward_normal_world[0];g.inward_normal_world[0]=-g.inward_normal_world[1];g.inward_normal_world[1]=x;x=g.tangent_direction_world[0];g.tangent_direction_world[0]=-g.tangent_direction_world[1];g.tangent_direction_world[1]=x;}
  for(uint32_t k=0;k<3;++k)for(uint32_t n=0;n<8;++n){p.vq.models[k][n].spatial_jacobian_world[0]=0;p.vq.models[k][n].spatial_jacobian_world[1]=1;}
  p.q.joints[0].space_screw_model[3]=0;p.q.joints[0].space_screw_model[4]=1;p.resynthesize();rotated->refresh();
  if(!run_dynamic(*rotated)||rotated->c.selected_duration_s!=nominal->c.selected_duration_s||
     std::fabs(rotated->c.candidates[2].maximum_acceleration_ratio-nominal->c.candidates[2].maximum_acceleration_ratio)>1e-12)return 4;
  auto asymmetric=std::make_unique<DynamicFixture>();asymmetric->q.positive_joint_effort_limit[0]=1000;asymmetric->q.negative_joint_effort_limit[0]=.001;
  if(!run_dynamic(*asymmetric)||asymmetric->c.candidates[2].effort_feasible)return 5;
  std::printf("ABI248 invariance: nominal=%.17g dense=%u rotated=%.17g loose_ratio=%.6g asymmetric=%u\n",
    nominal->c.selected_duration_s,denser->q.sample_count,rotated->c.selected_duration_s,
    looser->c.candidates[2].maximum_acceleration_ratio,asymmetric->c.candidates[2].status);return 0;
}
