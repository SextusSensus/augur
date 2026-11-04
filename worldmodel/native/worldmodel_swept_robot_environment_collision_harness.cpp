#define main worldmodel_position_consistent_grasp_path_embedded_main
#include "worldmodel_position_consistent_grasp_path_harness.cpp"
#undef main
#include "worldmodel_swept_robot_environment_collision.h"

namespace {
struct CollisionFixture {
  Fixture path;
  wm_swept_robot_environment_collision_request q{};
  wm_swept_robot_environment_collision_certificate c{};
  wm_swept_robot_environment_collision_summary s{};
  CollisionFixture() {
    q.struct_size = sizeof(q); q.abi_version = 247; q.analysis_only = 1;
    q.revision = 4; q.candidate_count = 3; q.obstacle_count = 1;
    q.exemption_count = 3; q.maximum_cover_level = 3;
    q.evidence_hash = 5001; q.collision_request_id = 5002;
    q.provenance_hash = 5003; q.sealing_identity = 5004;
    q.robot_id = 913; q.embodiment_id = 2005; q.world_frame_id = 905;
    q.environment_snapshot_id = 5005; q.self_clearance_m = 0;
    auto &o = q.obstacles[0]; o.struct_size = sizeof(o); o.abi_version = 247;
    o.obstacle_type = WM_SWEPT_OBSTACLE_SPHERE; o.obstacle_id = 5101;
    o.entity_id = 5102; o.world_frame_id = 905; o.center_world_m[0] = 5;
    o.sphere_radius_m = .01; o.required_clearance_m = .01;
    const uint64_t pairs[3][2]={{1,2},{1,3},{2,3}};
    for(uint32_t i=0;i<3;++i){auto&e=q.exemptions[i];e.struct_size=sizeof(e);
      e.abi_version=6;e.lower_link_id=pairs[i][0];e.upper_link_id=pairs[i][1];}
    refresh();
  }
  void refresh(){wm_evaluate_position_consistent_grasp_path(&path.q,&path.c,&path.b);
    q.path_request=&path.q;q.path_certificate=&path.c;
    q.expected_path_request_identity=path.c.input_content_identity;
    q.expected_path_certificate_identity=id(&path.c,sizeof(path.c));}
};
bool evaluate(CollisionFixture&f){return wm_evaluate_swept_robot_environment_collision(&f.q,&f.c,&f.s)==0;}
bool reject_collision(CollisionFixture&f){auto c=f.c;auto s=f.s;return wm_evaluate_swept_robot_environment_collision(&f.q,&f.c,&f.s)!=0&&!std::memcmp(&c,&f.c,sizeof(c))&&!std::memcmp(&s,&f.s,sizeof(s));}
double xnode(uint32_t n){return .2*shape(n/8.);}
}

#ifndef WM_SWEPT_COLLISION_HARNESS_MAIN
#define WM_SWEPT_COLLISION_HARNESS_MAIN main
#endif
#define main WM_SWEPT_COLLISION_HARNESS_MAIN

int main(){auto safe=std::make_unique<CollisionFixture>();auto input=safe->q;if(!evaluate(*safe)||!safe->c.recommendation_emitted||safe->c.abstained||safe->c.selected_duration_s!=2||safe->c.candidates[2].status!=WM_SWEPT_CANDIDATE_SAFE||!safe->c.continuous_declared_geometry_collision_free||safe->c.execution_authorized||std::memcmp(&input,&safe->q,sizeof(input)))return 1;auto replay=std::make_unique<CollisionFixture>();if(!evaluate(*replay)||std::memcmp(&replay->c,&safe->c,sizeof(safe->c)))return 2;
 auto interior=std::make_unique<CollisionFixture>();const double a=.5625;interior->q.obstacles[0].center_world_m[0]=(1-a)*xnode(3)+a*xnode(4);interior->q.obstacles[0].sphere_radius_m=.001;interior->q.obstacles[0].required_clearance_m=0;if(!evaluate(*interior)||!interior->c.abstained||interior->c.candidates[2].status!=WM_SWEPT_CANDIDATE_COLLISION||interior->c.candidates[2].first_interval_index!=4)return 3;
 auto unresolved=std::make_unique<CollisionFixture>();unresolved->q.maximum_cover_level=0;unresolved->q.obstacles[0].center_world_m[0]=.08;unresolved->q.obstacles[0].sphere_radius_m=0;unresolved->q.obstacles[0].required_clearance_m=0;if(!evaluate(*unresolved)||!unresolved->c.abstained||unresolved->c.candidates[2].status!=WM_SWEPT_CANDIDATE_UNRESOLVED)return 4;
 auto box=std::make_unique<CollisionFixture>();box->q.obstacles[0].obstacle_type=WM_SWEPT_OBSTACLE_AXIS_ALIGNED_BOX;box->q.obstacles[0].sphere_radius_m=0;box->q.obstacles[0].center_world_m[0]=(1-a)*xnode(3)+a*xnode(4);box->q.obstacles[0].box_half_extents_m[0]=box->q.obstacles[0].box_half_extents_m[1]=box->q.obstacles[0].box_half_extents_m[2]=.001;box->q.obstacles[0].required_clearance_m=0;if(!evaluate(*box)||box->c.candidates[2].status!=WM_SWEPT_CANDIDATE_COLLISION)return 5;
 auto self=std::make_unique<CollisionFixture>();self->path.q.links[0].capsule_radius_m=.01;self->path.q.links[1].capsule_radius_m=.01;self->path.fresh();self->refresh();self->q.exemption_count=2;self->q.exemptions[0]=self->q.exemptions[1];self->q.exemptions[1]=self->q.exemptions[2];std::memset(&self->q.exemptions[2],0,sizeof(self->q.exemptions[2]));if(!evaluate(*self)||self->c.candidates[2].status!=WM_SWEPT_CANDIDATE_COLLISION||!self->c.candidates[2].blocking_other_link_id)return 6;
 auto refined=std::make_unique<CollisionFixture>();std::memset(refined->path.q.joint_positions,0,sizeof(refined->path.q.joint_positions));refined->path.q.node_count=17;for(uint32_t k=0;k<3;++k)for(uint32_t n=0;n<17;++n){const double u=shape(n/16.);refined->path.q.joint_positions[k][n][0]=.2*u;refined->path.q.joint_positions[k][n][1]=.1*u;}refined->refresh();if(!evaluate(*refined)||refined->c.selected_duration_s!=safe->c.selected_duration_s)return 7;
 auto tight=std::make_unique<CollisionFixture>();tight->q.obstacles[0].center_world_m[0]=1;tight->q.obstacles[0].required_clearance_m=2;if(!evaluate(*tight)||tight->c.candidates[2].status==WM_SWEPT_CANDIDATE_SAFE)return 8;
 auto bad=std::make_unique<CollisionFixture>();bad->q.maximum_cover_level=4;if(!reject_collision(*bad))return 9;bad=std::make_unique<CollisionFixture>();bad->q.obstacles[0].sphere_radius_m=-1;if(!reject_collision(*bad))return 10;bad=std::make_unique<CollisionFixture>();bad->q.obstacles[1].obstacle_id=1;if(!reject_collision(*bad))return 11;bad=std::make_unique<CollisionFixture>();bad->q.expected_path_certificate_identity^=1;if(!reject_collision(*bad))return 12;bad=std::make_unique<CollisionFixture>();const auto before=bad->c;if(wm_evaluate_swept_robot_environment_collision(&bad->q,&bad->c,reinterpret_cast<wm_swept_robot_environment_collision_summary*>(&bad->c))!=7||std::memcmp(&before,&bad->c,sizeof(before)))return 13;
 std::printf("ABI247 swept collision: safe=%u interior=%u unresolved=%u self=%u refined=%u\n",safe->c.collision_free_candidate_count,interior->c.collision_candidate_count,unresolved->c.unresolved_candidate_count,self->c.collision_candidate_count,refined->path.q.node_count);return 0;}
