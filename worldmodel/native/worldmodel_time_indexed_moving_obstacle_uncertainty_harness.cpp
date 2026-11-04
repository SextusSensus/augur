#define WM_ROBOT_PATH_DYNAMICS_HARNESS_MAIN worldmodel_robot_path_dynamics_embedded_main
#include "worldmodel_robot_path_acceleration_effort_feasibility_harness.cpp"
#undef main
#include "worldmodel_time_indexed_moving_obstacle_uncertainty.h"

namespace {
struct MovingFixture{
 DynamicFixture dynamic;wm_time_indexed_moving_obstacle_request q{};wm_time_indexed_moving_obstacle_certificate c{};wm_time_indexed_moving_obstacle_summary s{};
 MovingFixture(){q.struct_size=sizeof(q);q.abi_version=249;q.analysis_only=1;q.revision=4;q.candidate_count=3;q.obstacle_count=1;q.maximum_cover_level=3;q.evidence_hash=7001;q.moving_request_id=7002;q.provenance_hash=7003;q.sealing_identity=7004;q.robot_id=913;q.embodiment_id=2005;q.world_frame_id=905;q.environment_snapshot_id=7005;q.prediction_epoch_id=7006;q.time_origin_s=10;q.observation_time_s=10;q.prediction_horizon_s=2;auto&o=q.obstacles[0];o.struct_size=sizeof(o);o.abi_version=249;o.motion_model=1;o.obstacle_id=7101;o.entity_id=7102;o.world_frame_id=905;o.hypothesis_id=7103;o.observation_identity=7104;o.uncertainty_lineage_id=7105;o.reference_time_s=10;o.center_at_reference_world_m[0]=5;o.velocity_world_m_s[0]=.1;o.sphere_radius_m=.001;o.initial_uncertainty_radius_m=.001;o.uncertainty_growth_m_s=.001;o.required_clearance_m=.001;refresh();}
 void refresh(){dynamic.refresh();run_dynamic(dynamic);q.dynamic_request=&dynamic.q;q.dynamic_certificate=&dynamic.c;q.expected_dynamic_request_identity=dynamic.c.input_content_identity;q.expected_dynamic_certificate_identity=id(&dynamic.c,sizeof(dynamic.c));}
};
bool run_moving(MovingFixture&f){return wm_evaluate_time_indexed_moving_obstacles(&f.q,&f.c,&f.s)==0;}
bool reject_moving(MovingFixture&f){auto c=f.c;auto s=f.s;return wm_evaluate_time_indexed_moving_obstacles(&f.q,&f.c,&f.s)!=0&&!std::memcmp(&c,&f.c,sizeof(c))&&!std::memcmp(&s,&f.s,sizeof(s));}
double path_x(double interval,double alpha){const double a=.2*shape(interval/8.),b=.2*shape((interval+1)/8.);return (1-alpha)*a+alpha*b;}
}

#ifndef WM_MOVING_OBSTACLE_HARNESS_MAIN
#define WM_MOVING_OBSTACLE_HARNESS_MAIN main
#endif
#define main WM_MOVING_OBSTACLE_HARNESS_MAIN
int main(){auto safe=std::make_unique<MovingFixture>();auto before=safe->q;if(!run_moving(*safe)||!safe->c.recommendation_emitted||safe->c.abstained||safe->c.selected_duration_s!=2||!safe->c.moving_obstacle_tube_separation_proven||safe->c.execution_authorized||std::memcmp(&before,&safe->q,sizeof(before)))return 1;auto replay=std::make_unique<MovingFixture>();if(!run_moving(*replay)||std::memcmp(&replay->c,&safe->c,sizeof(safe->c)))return 2;
 auto crossing=std::make_unique<MovingFixture>();const double witness=.890625;crossing->q.obstacles[0].center_at_reference_world_m[0]=path_x(3,.5625);crossing->q.obstacles[0].center_at_reference_world_m[1]=witness;crossing->q.obstacles[0].velocity_world_m_s[0]=0;crossing->q.obstacles[0].velocity_world_m_s[1]=-1;crossing->q.obstacles[0].sphere_radius_m=.001;crossing->q.obstacles[0].initial_uncertainty_radius_m=0;crossing->q.obstacles[0].uncertainty_growth_m_s=0;crossing->q.obstacles[0].required_clearance_m=0;if(!run_moving(*crossing)||!crossing->c.abstained||crossing->c.candidates[2].status!=WM_MOVING_PATH_COLLISION||std::fabs(crossing->c.candidates[2].witness_time_s-(10+witness))>1e-12)return 3;
 auto uncertain=std::make_unique<MovingFixture>();uncertain->q.obstacles[0].center_at_reference_world_m[0]=1;uncertain->q.obstacles[0].velocity_world_m_s[0]=0;uncertain->q.obstacles[0].initial_uncertainty_radius_m=1;if(!run_moving(*uncertain)||uncertain->c.candidates[2].status!=WM_MOVING_PATH_UNRESOLVED||!uncertain->c.abstained)return 4;
 auto tighter=std::make_unique<MovingFixture>();tighter->q.obstacles[0].center_at_reference_world_m[0]=1;tighter->q.obstacles[0].velocity_world_m_s[0]=0;tighter->q.obstacles[0].required_clearance_m=2;if(!run_moving(*tighter)||tighter->c.candidates[2].status==WM_MOVING_PATH_SAFE)return 5;
 auto bad=std::make_unique<MovingFixture>();bad->q.prediction_horizon_s=1;if(!reject_moving(*bad))return 6;bad=std::make_unique<MovingFixture>();bad->q.observation_time_s=9;if(!reject_moving(*bad))return 7;bad=std::make_unique<MovingFixture>();bad->q.expected_dynamic_certificate_identity^=1;if(!reject_moving(*bad))return 8;bad=std::make_unique<MovingFixture>();bad->q.obstacles[1].obstacle_id=1;if(!reject_moving(*bad))return 9;bad=std::make_unique<MovingFixture>();const auto out_before=bad->c;if(wm_evaluate_time_indexed_moving_obstacles(&bad->q,&bad->c,reinterpret_cast<wm_time_indexed_moving_obstacle_summary*>(&bad->c))!=7||std::memcmp(&out_before,&bad->c,sizeof(out_before)))return 10;
 std::printf("ABI249 moving obstacle: safe=%u collision=%u unresolved=%u witness=%.9g\n",safe->c.safe_candidate_count,crossing->c.collision_candidate_count,uncertain->c.unresolved_candidate_count,crossing->c.candidates[2].witness_time_s);return 0;}
