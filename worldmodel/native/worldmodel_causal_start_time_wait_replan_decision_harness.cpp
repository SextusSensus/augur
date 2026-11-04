#define WM_MOVING_OBSTACLE_HARNESS_MAIN worldmodel_moving_obstacle_embedded_main
#include "worldmodel_time_indexed_moving_obstacle_uncertainty_harness.cpp"
#undef main
#include "worldmodel_causal_start_time_wait_replan_decision.h"

namespace{
struct ScheduleFixture{MovingFixture moving;wm_causal_start_time_decision_request q{};wm_causal_start_time_decision_certificate c{};wm_causal_start_time_decision_summary s{};ScheduleFixture(){moving.q.prediction_horizon_s=4;moving.refresh();run_moving(moving);q.struct_size=sizeof(q);q.abi_version=250;q.analysis_only=1;q.revision=4;q.schedule_count=3;q.evidence_hash=8001;q.schedule_request_id=8002;q.provenance_hash=8003;q.sealing_identity=8004;q.robot_id=913;q.embodiment_id=2005;q.prediction_epoch_id=7006;q.wait_weight=1;q.risk_weight=0;q.risk_distance_floor_m=.01;q.cost_tie_tolerance=1e-12;q.start_delays_s[0]=0;q.start_delays_s[1]=1;q.start_delays_s[2]=2;refresh();}void refresh(){moving.refresh();run_moving(moving);q.moving_request=&moving.q;q.moving_certificate=&moving.c;q.expected_moving_request_identity=moving.c.input_content_identity;q.expected_moving_certificate_identity=id(&moving.c,sizeof(moving.c));}};
bool run_schedule(ScheduleFixture&f){return wm_evaluate_causal_start_time_decision(&f.q,&f.c,&f.s)==0;}
bool reject_schedule(ScheduleFixture&f){auto c=f.c;auto s=f.s;return wm_evaluate_causal_start_time_decision(&f.q,&f.c,&f.s)!=0&&!std::memcmp(&c,&f.c,sizeof(c))&&!std::memcmp(&s,&f.s,sizeof(s));}
void crossing(MovingFixture&m){const double witness=.890625;auto&o=m.q.obstacles[0];o.center_at_reference_world_m[0]=path_x(3,.5625);o.center_at_reference_world_m[1]=witness;o.velocity_world_m_s[0]=0;o.velocity_world_m_s[1]=-1;o.sphere_radius_m=.001;o.initial_uncertainty_radius_m=0;o.uncertainty_growth_m_s=0;o.required_clearance_m=0;}
}

#ifndef WM_START_TIME_DECISION_HARNESS_MAIN
#define WM_START_TIME_DECISION_HARNESS_MAIN main
#endif
#define main WM_START_TIME_DECISION_HARNESS_MAIN
int main(){auto immediate=std::make_unique<ScheduleFixture>();auto before=immediate->q;if(!run_schedule(*immediate)||immediate->c.decision!=WM_START_TIME_DECISION_EXECUTE_NOW||immediate->c.selected_start_delay_s!=0||!immediate->c.recommendation_emitted||immediate->c.execution_authorized||std::memcmp(&before,&immediate->q,sizeof(before)))return 1;auto replay=std::make_unique<ScheduleFixture>();if(!run_schedule(*replay)||std::memcmp(&replay->c,&immediate->c,sizeof(immediate->c)))return 2;
 auto wait=std::make_unique<ScheduleFixture>();crossing(wait->moving);wait->refresh();if(!run_schedule(*wait)||wait->c.decision!=WM_START_TIME_DECISION_WAIT_THEN_EXECUTE||wait->c.selected_start_delay_s!=1||wait->c.schedules[0].status!=WM_START_TIME_SCHEDULE_COLLISION||!wait->c.schedules[1].admissible)return 3;
 auto replan=std::make_unique<ScheduleFixture>();replan->moving.q.obstacles[0].center_at_reference_world_m[0]=1;replan->moving.q.obstacles[0].velocity_world_m_s[0]=0;replan->moving.q.obstacles[0].initial_uncertainty_radius_m=10;replan->moving.q.obstacles[0].uncertainty_growth_m_s=0;replan->refresh();if(!run_schedule(*replan)||replan->c.decision!=WM_START_TIME_DECISION_REPLAN||!replan->c.abstained||replan->c.admissible_schedule_count)return 4;
 auto penalized=std::make_unique<ScheduleFixture>();penalized->q.wait_weight=100;if(!run_schedule(*penalized)||penalized->c.selected_start_delay_s!=0)return 5;
 auto bad=std::make_unique<ScheduleFixture>();bad->q.start_delays_s[2]=1;if(!reject_schedule(*bad))return 6;bad=std::make_unique<ScheduleFixture>();bad->q.start_delays_s[2]=3;if(!reject_schedule(*bad))return 7;bad=std::make_unique<ScheduleFixture>();bad->q.wait_weight=-1;if(!reject_schedule(*bad))return 8;bad=std::make_unique<ScheduleFixture>();bad->q.expected_moving_certificate_identity^=1;if(!reject_schedule(*bad))return 9;bad=std::make_unique<ScheduleFixture>();const auto out_before=bad->c;if(wm_evaluate_causal_start_time_decision(&bad->q,&bad->c,reinterpret_cast<wm_causal_start_time_decision_summary*>(&bad->c))!=7||std::memcmp(&out_before,&bad->c,sizeof(out_before)))return 10;
 std::printf("ABI250 causal schedule: immediate=%u wait=%.17g replan=%u admissible=%u\n",immediate->c.decision,wait->c.selected_start_delay_s,replan->c.decision,wait->c.admissible_schedule_count);return 0;}
