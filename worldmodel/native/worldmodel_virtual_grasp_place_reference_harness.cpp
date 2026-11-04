#include "worldmodel_kinematic_grasp_carry_place_provider.h"
#include "worldmodel_kinematic_self_motion_provider.h"
#include "worldmodel_linear_embodiment_action_adapter.h"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>

namespace {
constexpr uint64_t kRobot=100,kObject=200,kSource=300,kTarget=400;
constexpr uint64_t kSourceSupport=500,kAttachment=600,kTargetSupport=700;
constexpr uint64_t kFrame=19;
enum : uint32_t { kNominal=1,kCarryDisturbed=2,kMissedClose=3,kLimited=4 };
enum : uint32_t { kCanonical=0,kPrismatic=1,kWheelDriven=2 };
enum : uint32_t { kReach=1,kClose=2,kCarry=3,kStop=4,kOpen=5 };
enum : uint32_t { kReached=1,kBudget=2,kFailure=3 };
uint64_t id(const void* v,size_t n){return wm_certificate_content_id(static_cast<const unsigned char*>(v),n);}
wm_unified_interval exact(double v){return {v,v,v};}
struct cycle_trace {
 uint64_t prior_tick,next_tick,action_id,prediction_identity;
 uint32_t phase,operation,relation_before,relation_after;
 uint32_t prediction_not_committed,fresh_observation,attachment_invariant,release_stationary;
 double prior_robot_x,prior_object_x,command,effect_scale;
 double observed_robot_x,observed_object_x,observed_velocity,relative_offset;
 uint64_t adapter_id,embodiment_id,action_space_id;
 uint32_t target_dimension;
 double target_commands[3];
};
struct trial_trace {
 uint32_t struct_size,scenario,budget,actions_used;
 uint32_t success,termination,close_attempts,carry_attempts;
 uint32_t target_support_seen,attachment_seen,source_support_removed;
 uint32_t invariant_preserved,replay_stable;
 double final_robot_x,final_object_x,final_velocity,final_error;
 cycle_trace cycles[10]; uint64_t content_identity;
};
void entity(wm_unified_world_entity&e,uint32_t index,uint32_t kind,uint64_t eid,double x){
 std::memset(&e,0,sizeof(e));e.struct_size=sizeof(e);e.abi_version=226;e.entity_index=index;
 e.entity_kind=kind;e.lifecycle=WM_UNIFIED_ENTITY_ACTIVE;
 e.geometry_kind=kind==WM_UNIFIED_ENTITY_SURFACE?WM_UNIFIED_GEOMETRY_PLANE:WM_UNIFIED_GEOMETRY_BOX;
 e.observed=1;e.entity_id=eid;e.canonical_frame_id=kFrame;e.observation_source_id=70;
 e.provenance_hash=100+eid;e.position_m[0]=exact(x);e.position_m[1]=e.position_m[2]=exact(0);
 for(auto&v:e.orientation_xyzw)v=exact(0);
 e.orientation_xyzw[3]=exact(1);
 for(auto&v:e.linear_velocity_m_s)v=exact(0);
 for(auto&v:e.angular_velocity_rad_s)v=exact(0);
 for(auto&v:e.extent_m)v=exact(.1);
 e.mass_kg=exact(1);e.friction_coefficient=exact(.5);e.restitution_coefficient=exact(0);
}
void relation(wm_unified_world_relation&r,uint32_t index,uint32_t kind,uint64_t rid,uint64_t subject,uint64_t object,uint64_t tick){
 std::memset(&r,0,sizeof(r));r.struct_size=sizeof(r);r.abi_version=226;r.relation_index=index;
 r.relation_kind=kind;r.relation_state=WM_UNIFIED_RELATION_ACTIVE;r.observed=1;
 r.relation_id=rid;r.subject_entity_id=subject;r.object_entity_id=object;
 r.relation_frame_id=kFrame;r.observation_source_id=70;r.last_observed_tick=tick;
 r.provenance_hash=200+rid+tick;r.probability=exact(1);r.signed_gap_m=exact(0);r.normal_force_n=exact(0);
}
void seed(wm_unified_physical_world_state&w,uint64_t embodiment=17,uint64_t action_space=18){
 std::memset(&w,0,sizeof(w));w.struct_size=sizeof(w);w.abi_version=226;w.proposal_only=1;
 w.revision=1;w.entity_count=4;w.relation_count=1;w.canonical_order=1;
 w.evidence_hash=11;w.world_state_id=12;w.provenance_hash=13;w.sealing_identity=14;
 w.live_state_identity=15;w.model_id=16;w.embodiment_id=embodiment;w.action_space_id=action_space;
 w.canonical_frame_id=kFrame;w.clock_domain_id=20;
 auto&s=w.physical_snapshot;s.struct_size=sizeof(s);s.abi_version=127;s.proposal_only=1;
 s.snapshot_revision=1;s.snapshot_evidence_hash=21;s.snapshot_id=22;s.snapshot_provenance_hash=23;
 s.live_state_identity=15;s.embodiment_id=embodiment;s.action_space_id=action_space;s.clock_domain_id=20;
 w.physical_snapshot_identity=id(&s,sizeof(s));
 entity(w.entities[0],0,WM_UNIFIED_ENTITY_ROBOT,kRobot,0);
 entity(w.entities[1],1,WM_UNIFIED_ENTITY_RIGID_OBJECT,kObject,1);
 entity(w.entities[2],2,WM_UNIFIED_ENTITY_SURFACE,kSource,1);
 entity(w.entities[3],3,WM_UNIFIED_ENTITY_SURFACE,kTarget,4);
 relation(w.relations[0],0,WM_UNIFIED_RELATION_SUPPORT,kSourceSupport,kObject,kSource,0);
}
uint32_t relation_state(const wm_unified_physical_world_state&w){
 for(uint32_t i=0;i<w.relation_count;++i){const auto&r=w.relations[i];
  if(r.relation_state!=WM_UNIFIED_RELATION_ACTIVE)continue;
  if(r.relation_id==kSourceSupport)return 1;
  if(r.relation_id==kAttachment)return 2;
  if(r.relation_id==kTargetSupport)return 3;
 }return 0;
}
bool observe(const wm_unified_physical_world_state&prior,uint64_t tick,double rx,double ox,double velocity,uint32_t desired,
             wm_persistent_world_memory_certificate&out){
 wm_observation_source_manifest source{};source.struct_size=sizeof(source);source.abi_version=196;
 source.proposal_only=1;source.revision=1;source.source_kind=1;source.source_id=70;
 source.adapter_id=701;source.schema_id=702;source.canonical_frame_id=kFrame;
 source.clock_domain_id=prior.clock_domain_id;source.calibration_id=703;source.provenance_hash=704;
 source.sealing_identity=705;source.minimum_sequence=1;source.maximum_age_ticks=1;
 wm_required_world_state_channel channels[6]{};wm_structured_observation_sample samples[6]{};
 const uint64_t eids[6]{kRobot,kRobot,kObject,kObject,kSource,kTarget};
 const uint32_t quantities[6]{WM_STATE_QUANTITY_OBJECT_POSITION,WM_STATE_QUANTITY_OBJECT_LINEAR_VELOCITY,
  WM_STATE_QUANTITY_OBJECT_POSITION,WM_STATE_QUANTITY_OBJECT_LINEAR_VELOCITY,
  WM_STATE_QUANTITY_OBJECT_POSITION,WM_STATE_QUANTITY_OBJECT_POSITION};
 const uint32_t units[6]{WM_STATE_UNIT_METER,WM_STATE_UNIT_METER_PER_SECOND,
  WM_STATE_UNIT_METER,WM_STATE_UNIT_METER_PER_SECOND,WM_STATE_UNIT_METER,WM_STATE_UNIT_METER};
 const double values[6]{rx,velocity,ox,velocity,1,4};
 for(uint32_t i=0;i<6;++i){channels[i].struct_size=sizeof(channels[i]);channels[i].abi_version=196;
  channels[i].entity_kind=WM_STATE_ENTITY_OBJECT;channels[i].quantity_kind=quantities[i];
  channels[i].unit=units[i];channels[i].required=1;channels[i].entity_id=eids[i];
  samples[i].struct_size=sizeof(samples[i]);samples[i].abi_version=196;
  samples[i].value_status=WM_OBSERVATION_VALUE_OBSERVED;samples[i].entity_kind=channels[i].entity_kind;
  samples[i].quantity_kind=quantities[i];samples[i].unit=units[i];samples[i].source_id=70;
  samples[i].sequence=tick;samples[i].observation_tick=tick;samples[i].entity_id=eids[i];
  samples[i].nominal_value=samples[i].lower_bound=samples[i].upper_bound=values[i];}
 wm_structured_observation_ingress_request ir{};ir.struct_size=sizeof(ir);ir.abi_version=196;
 ir.proposal_only=1;ir.revision=static_cast<uint32_t>(tick);ir.source_count=1;
 ir.observation_count=6;ir.required_channel_count=6;ir.evidence_hash=800+tick;
 ir.ingress_id=900+tick;ir.provenance_hash=1000+tick;ir.sealing_identity=1100+tick;
 ir.snapshot_id=1200+tick;ir.live_state_identity=prior.live_state_identity;
 ir.embodiment_id=prior.embodiment_id;ir.action_space_id=prior.action_space_id;
 ir.canonical_frame_id=kFrame;ir.clock_domain_id=prior.clock_domain_id;ir.current_tick=tick;
 ir.sources=&source;ir.observations=samples;ir.required_channels=channels;
 wm_structured_observation_ingress_certificate ingress{};wm_structured_observation_ingress_summary is{};
 if(wm_ingest_structured_observations(&ir,&ingress,&is)||!ingress.complete)return false;
 wm_persistent_entity_evidence ee[4]{};const double xs[4]{rx,ox,1,4};
 for(uint32_t i=0;i<4;++i){auto&e=ee[i];e.struct_size=sizeof(e);e.abi_version=227;
  e.evidence_status=WM_MEMORY_EVIDENCE_OBSERVED;e.association_kind=WM_MEMORY_ASSOCIATION_EXPLICIT_ID;
  e.entity_id=e.prior_entity_id=prior.entities[i].entity_id;e.source_id=70;e.observation_tick=tick;
  e.evidence_hash=1300+tick+i;e.provenance_hash=1400+tick+i;e.sealing_identity=1500+tick+i;
  e.entity=prior.entities[i];e.entity.lifecycle=WM_UNIFIED_ENTITY_ACTIVE;e.entity.observed=1;e.entity.persisted=0;
  e.entity.last_observed_tick=tick;e.entity.position_m[0]=exact(xs[i]);
  for(auto&v:e.entity.linear_velocity_m_s)v=exact(0);
  if(i<2)e.entity.linear_velocity_m_s[0]=exact(velocity);}
 wm_persistent_relation_evidence re[4]{};uint32_t rc=0;bool desired_found=false;
 const uint64_t desired_id=desired==1?kSourceSupport:desired==2?kAttachment:desired==3?kTargetSupport:0;
 for(uint32_t i=0;i<prior.relation_count;++i){const auto&pr=prior.relations[i];auto&e=re[rc++];
  e.struct_size=sizeof(e);e.abi_version=227;e.association_kind=WM_MEMORY_ASSOCIATION_EXPLICIT_ID;
  e.relation_id=e.prior_relation_id=pr.relation_id;e.source_id=70;e.observation_tick=tick;
  e.evidence_hash=1600+tick+i;e.provenance_hash=1700+tick+i;e.sealing_identity=1800+tick+i;
  if(pr.relation_id==desired_id){desired_found=true;e.evidence_status=WM_MEMORY_EVIDENCE_OBSERVED;
   e.relation=pr;e.relation.observed=1;e.relation.persisted=0;e.relation.last_observed_tick=tick;
  }else e.evidence_status=WM_MEMORY_EVIDENCE_DELETE;}
 if(desired_id&&!desired_found){auto&e=re[rc++];e.struct_size=sizeof(e);e.abi_version=227;
  e.evidence_status=WM_MEMORY_EVIDENCE_NEW;e.association_kind=WM_MEMORY_ASSOCIATION_EXPLICIT_ID;
  e.relation_id=desired_id;e.source_id=70;e.observation_tick=tick;e.evidence_hash=1900+tick;
  e.provenance_hash=2000+tick;e.sealing_identity=2100+tick;
  if(desired==1)relation(e.relation,0,WM_UNIFIED_RELATION_SUPPORT,desired_id,kObject,kSource,tick);
  else if(desired==2)relation(e.relation,0,WM_UNIFIED_RELATION_ATTACHMENT,desired_id,kObject,kRobot,tick);
  else relation(e.relation,0,WM_UNIFIED_RELATION_SUPPORT,desired_id,kObject,kTarget,tick);}
 wm_persistent_world_memory_request mr{};mr.struct_size=sizeof(mr);mr.abi_version=227;mr.proposal_only=1;
 mr.revision=static_cast<uint32_t>(tick);mr.entity_evidence_count=4;mr.relation_evidence_count=rc;
 mr.evidence_hash=2200+tick;mr.update_id=2300+tick;mr.provenance_hash=2400+tick;mr.sealing_identity=2500+tick;
 mr.model_id=prior.model_id;mr.embodiment_id=prior.embodiment_id;mr.action_space_id=prior.action_space_id;
 mr.canonical_frame_id=kFrame;mr.clock_domain_id=prior.clock_domain_id;mr.current_tick=tick;
 mr.occlusion_horizon_ticks=20;mr.retirement_horizon_ticks=40;mr.prior_world=&prior;mr.ingress=&ingress;
 mr.entity_evidence=ee;mr.relation_evidence=re;mr.expected_prior_world_identity=id(&prior,sizeof(prior));
 mr.expected_ingress_identity=id(&ingress,sizeof(ingress));wm_persistent_world_memory_summary ms{};
 return wm_update_persistent_world_memory(&mr,&out,&ms)==0&&out.complete&&
        out.observed_entity_count==4&&relation_state(out.world)==desired;
}
void timing(const wm_persistent_world_memory_certificate&m,wm_exact_transition_timing&t,uint32_t rev){
 std::memset(&t,0,sizeof(t));t.struct_size=sizeof(t);t.abi_version=128;t.proposal_only=1;
 t.timing_revision=rev;t.timing_evidence_hash=3000+rev;t.timing_id=3100+rev;t.timing_provenance_hash=3200+rev;
 t.clock_domain_id=m.world.clock_domain_id;t.before_tick=m.world.observation_tick;t.after_tick=t.before_tick+10;
 t.seconds_numerator=1;t.ticks_denominator=10;t.elapsed_seconds_numerator=t.elapsed_seconds_denominator=1;
}
void action(const wm_persistent_world_memory_certificate&m,uint32_t phase,double command,uint32_t rev,wm_observed_transition_action&a){
 std::memset(&a,0,sizeof(a));a.struct_size=sizeof(a);a.abi_version=128;a.proposal_only=1;a.action_revision=rev;
 a.source_kind=WM_TRANSITION_ACTION_COMMANDED;a.channel_count=1;a.action_evidence_hash=3300+rev;
 a.action_id=3400+rev;a.action_provenance_hash=3500+rev;a.candidate_id=3600+rev;
 a.embodiment_id=m.world.embodiment_id;a.action_space_id=m.world.action_space_id;a.clock_domain_id=m.world.clock_domain_id;
 a.interval_start_tick=m.world.observation_tick;a.interval_end_tick=a.interval_start_tick+10;
 a.axis_ids[0]=(phase==kClose||phase==kOpen)?99:10;
 a.axis_units[0]=(phase==kClose||phase==kOpen)?WM_STATE_UNIT_DIMENSIONLESS:WM_STATE_UNIT_METER_PER_SECOND;
 a.values[0]=a.lower_bounds[0]=a.upper_bounds[0]=command;
}
void spec(uint32_t phase,uint32_t rev,wm_kinematic_grasp_place_specification&s){
 std::memset(&s,0,sizeof(s));s.struct_size=sizeof(s);s.abi_version=235;s.proposal_only=1;s.revision=rev;
 s.operation=phase==kClose?WM_GRASP_OPERATION_CLOSE:phase==kOpen?WM_GRASP_OPERATION_OPEN_PLACE:WM_GRASP_OPERATION_CARRY;
 s.action_dimension=1;s.component_indices[0]=0;s.evidence_hash=3700+rev;s.specification_id=3800+rev;
 s.provenance_hash=3900+rev;s.robot_entity_id=kRobot;s.object_entity_id=kObject;
 s.source_surface_entity_id=kSource;s.target_surface_entity_id=kTarget;
 s.source_support_relation_id=kSourceSupport;s.attachment_relation_id=kAttachment;
 s.target_support_relation_id=kTargetSupport;s.gripper_axis_id=99;s.grasp_distance_m=.05;
 s.placement_tolerance_m=.05;s.placement_position_m[0]=4;
}
bool predict_grasp(const wm_persistent_world_memory_certificate&m,uint32_t phase,double command,uint32_t rev,
                   wm_kinematic_grasp_carry_place_provider_certificate&c){
 wm_observed_transition_action a{};wm_exact_transition_timing t{};wm_kinematic_grasp_place_specification s{};
 action(m,phase,command,rev,a);timing(m,t,rev);spec(phase,rev,s);
 wm_kinematic_grasp_carry_place_provider_request r{};r.struct_size=sizeof(r);r.abi_version=235;r.proposal_only=1;r.revision=rev;
 r.evidence_hash=4000+rev;r.result_id=4100+rev;r.provenance_hash=4200+rev;r.sealing_identity=4300+rev;r.provider_id=4400;
 r.memory=&m;r.action=&a;r.timing=&t;r.specification=&s;r.expected_memory_identity=id(&m,sizeof(m));
 r.expected_action_identity=id(&a,sizeof(a));r.expected_timing_identity=id(&t,sizeof(t));r.expected_specification_identity=id(&s,sizeof(s));
 wm_kinematic_grasp_carry_place_provider_summary cs{};
 if(wm_build_kinematic_grasp_carry_place_provider(&r,&c,&cs))return false;
 wm_memory_conditioned_transition_request mr{};mr.struct_size=sizeof(mr);mr.abi_version=228;mr.proposal_only=1;
 mr.revision=rev;mr.reference_model_kind=WM_UNIFIED_REFERENCE_EXTERNAL_RESULT;mr.requested_alternative_capacity=1;
 mr.causal_intervention=1;mr.evidence_hash=4500+rev;mr.cycle_id=4600+rev;mr.provenance_hash=4700+rev;
 mr.sealing_identity=4800+rev;mr.intervention_actor_entity_id=kRobot;mr.intervention_target_entity_id=kObject;
 mr.provider_id=c.provider_id;mr.memory_certificate=&m;mr.action=&a;mr.timing=&t;mr.provider_result=&c.provider_result;
 mr.expected_memory_certificate_identity=id(&m,sizeof(m));mr.expected_action_identity=id(&a,sizeof(a));
 mr.expected_timing_identity=id(&t,sizeof(t));mr.expected_provider_result_identity=c.provider_result_identity;
 auto mc=std::make_unique<wm_memory_conditioned_transition_certificate>();wm_memory_conditioned_transition_summary ms{};
 return wm_predict_from_persistent_world_memory(&mr,mc.get(),&ms)==0&&mc->complete&&
        !mc->prediction_committed_to_memory;
}
bool predict_reach(const wm_persistent_world_memory_certificate&m,uint32_t rev,wm_kinematic_self_motion_provider_certificate&c){
 wm_observed_transition_action a{};wm_exact_transition_timing t{};action(m,kReach,1,rev,a);timing(m,t,rev);
 wm_kinematic_self_motion_provider_request r{};r.struct_size=sizeof(r);r.abi_version=232;r.proposal_only=1;r.revision=rev;
 r.component_indices[0]=0;r.evidence_hash=4900+rev;r.result_id=5000+rev;r.provenance_hash=5100+rev;
 r.sealing_identity=5200+rev;r.provider_id=5300;r.actor_entity_id=kRobot;r.memory=&m;r.action=&a;r.timing=&t;
 r.expected_memory_identity=id(&m,sizeof(m));r.expected_action_identity=id(&a,sizeof(a));r.expected_timing_identity=id(&t,sizeof(t));
 wm_kinematic_self_motion_provider_summary s{};return wm_build_kinematic_self_motion_provider(&r,&c,&s)==0;
}
void adapter_spec(uint32_t embodiment,wm_linear_embodiment_action_specification&s){
 std::memset(&s,0,sizeof(s));s.struct_size=sizeof(s);s.abi_version=236;s.proposal_only=1;s.revision=1;
 s.target_class=embodiment==kPrismatic?WM_ADAPTER_TARGET_ROBOT:WM_ADAPTER_TARGET_VIRTUAL;
 s.canonical_dimension=2;s.target_dimension=embodiment==kPrismatic?2:3;s.evidence_hash=6001+embodiment;
 s.specification_id=6010+embodiment;s.provenance_hash=6020+embodiment;s.sealing_identity=6030+embodiment;
 s.adapter_id=6040+embodiment;s.embodiment_id=embodiment==kPrismatic?1701:2701;
 s.action_space_id=embodiment==kPrismatic?1702:2702;s.canonical_action_schema_identity=6050;
 s.target_action_schema_identity=6060+embodiment;s.rank_tolerance=1e-12;
 if(embodiment==kPrismatic){s.matrix[0][0]=1;s.matrix[1][1]=1;
  s.target_channel_ids[0]=1710;s.target_channel_ids[1]=1711;
  s.target_units[0]=WM_STATE_UNIT_METER_PER_SECOND;s.target_units[1]=WM_STATE_UNIT_DIMENSIONLESS;
 }else{s.matrix[0][0]=4;s.matrix[1][0]=4;s.matrix[2][1]=-1;
  s.target_channel_ids[0]=2710;s.target_channel_ids[1]=2711;s.target_channel_ids[2]=2712;
  s.target_units[0]=s.target_units[1]=WM_STATE_UNIT_RADIAN_PER_SECOND;s.target_units[2]=WM_STATE_UNIT_DIMENSIONLESS;}
 for(uint32_t i=0;i<s.target_dimension;++i){s.target_lower_limits[i]=-20;s.target_upper_limits[i]=20;}
}
bool materialize(uint32_t embodiment,uint32_t phase,double command,uint32_t revision,
                 wm_linear_embodiment_action_certificate&c){
 wm_linear_embodiment_action_specification s{};adapter_spec(embodiment,s);
 wm_linear_embodiment_action_request r{};r.struct_size=sizeof(r);r.abi_version=236;r.proposal_only=1;
 r.revision=revision;r.canonical_dimension=2;r.evidence_hash=6100+revision;r.materialization_id=6200+revision;
 r.provenance_hash=6300+revision;r.action_id=3400+revision;r.canonical_action_schema_identity=6050;
 r.expected_specification_identity=id(&s,sizeof(s));r.specification=&s;
 const bool grip=phase==kClose||phase==kOpen;
 r.values[grip?1:0]=r.lower_bounds[grip?1:0]=r.upper_bounds[grip?1:0]=command;
 wm_linear_embodiment_action_summary summary{};
 return wm_apply_linear_embodiment_action_adapter(&r,&c,&summary)==0&&c.complete&&summary.complete;
}
bool adapter_contract_tests(){
 wm_linear_embodiment_action_certificate arm{},mobile{},repeat{};
 if(!materialize(kPrismatic,kCarry,.5,1,arm)||!materialize(kWheelDriven,kCarry,.5,1,mobile)||
    !materialize(kWheelDriven,kCarry,.5,1,repeat)||std::memcmp(&mobile,&repeat,sizeof(mobile))||
    arm.target_dimension!=2||mobile.target_dimension!=3||arm.values[0]!=.5||
    mobile.values[0]!=2||mobile.values[1]!=2||mobile.values[2]!=0)return false;
 wm_linear_embodiment_action_specification spec{};adapter_spec(kWheelDriven,spec);
 wm_linear_embodiment_action_request request{};request.struct_size=sizeof(request);request.abi_version=236;
 request.proposal_only=1;request.revision=1;request.canonical_dimension=2;request.evidence_hash=1;
 request.materialization_id=2;request.provenance_hash=3;request.action_id=4;
 request.canonical_action_schema_identity=6050;request.specification=&spec;
 request.values[0]=request.lower_bounds[0]=request.upper_bounds[0]=6;
 request.expected_specification_identity=id(&spec,sizeof(spec));wm_linear_embodiment_action_summary summary{};
 wm_linear_embodiment_action_certificate bounded{};
 if(wm_apply_linear_embodiment_action_adapter(&request,&bounded,&summary)||!bounded.abstained||
    bounded.abstention_reason!=WM_LINEAR_ADAPTER_ABSTAIN_BOUNDS||bounded.values[0]!=0)return false;
 const auto atomic=[&](wm_linear_embodiment_action_specification bad){
  request.specification=&bad;request.expected_specification_identity=id(&bad,sizeof(bad));
  wm_linear_embodiment_action_certificate out{};wm_linear_embodiment_action_summary sum{};
  std::memset(&out,0xA5,sizeof(out));std::memset(&sum,0x5A,sizeof(sum));const auto before=out;const auto sb=sum;
  return wm_apply_linear_embodiment_action_adapter(&request,&out,&sum)!=0&&
         !std::memcmp(&out,&before,sizeof(out))&&!std::memcmp(&sum,&sb,sizeof(sum));};
 auto rank=spec;rank.matrix[2][1]=0;if(!atomic(rank))return false;
 auto duplicate=spec;duplicate.target_channel_ids[1]=duplicate.target_channel_ids[0];if(!atomic(duplicate))return false;
 auto nonfinite=spec;nonfinite.matrix[0][0]=NAN;if(!atomic(nonfinite))return false;
 return true;
}
bool run(uint32_t scenario,uint32_t budget,trial_trace&trace,uint32_t embodiment=kCanonical){
 std::memset(&trace,0,sizeof(trace));trace.struct_size=sizeof(trace);trace.scenario=scenario;trace.budget=budget;trace.invariant_preserved=1;
 wm_unified_physical_world_state initial{};
 const uint64_t eid=embodiment==kPrismatic?1701:embodiment==kWheelDriven?2701:17;
 const uint64_t aid=embodiment==kPrismatic?1702:embodiment==kWheelDriven?2702:18;
 seed(initial,eid,aid);auto memory=std::make_unique<wm_persistent_world_memory_certificate>();
 if(!observe(initial,1,0,1,0,1,*memory))return false;
 double rx=0,ox=1,v=0;uint32_t missed=0;
 for(uint32_t cycle=0;cycle<budget;++cycle){const uint32_t rel=relation_state(memory->world);uint32_t phase=0;double cmd=0;
  if(rel==1){if(std::abs(rx-ox)>.05){phase=kReach;cmd=ox-rx;}else{phase=kClose;cmd=1;}}
  else if(rel==2){if(std::abs(ox-4)>.05){phase=kCarry;cmd=4-ox;}else if(std::abs(v)>1e-12){phase=kStop;cmd=0;}else{phase=kOpen;cmd=-1;}}
  else if(rel==3){trace.success=1;trace.termination=kReached;break;}else return false;
  uint64_t prediction=0;if(phase==kReach){auto c=std::make_unique<wm_kinematic_self_motion_provider_certificate>();
   if(!predict_reach(*memory,cycle+1,*c))return false;
   prediction=c->provider_result_identity;
  }else{auto c=std::make_unique<wm_kinematic_grasp_carry_place_provider_certificate>();
   if(!predict_grasp(*memory,phase,cmd,cycle+1,*c))return false;
   prediction=c->provider_result_identity;}
  wm_linear_embodiment_action_certificate mapped{};
  if(embodiment!=kCanonical&&!materialize(embodiment,phase,cmd,cycle+1,mapped))return false;
  const double prx=rx,pox=ox;const uint32_t before=rel;double scale=1;uint32_t desired=rel;
  double applied=cmd,grip=cmd;
  if(embodiment==kPrismatic){applied=mapped.values[0];grip=mapped.values[1];}
  else if(embodiment==kWheelDriven){applied=.25*(mapped.values[0]+mapped.values[1])*.5;grip=-mapped.values[2];}
  if(phase==kReach){rx+=applied;v=0;}
  else if(phase==kClose){++trace.close_attempts;if(scenario==kMissedClose&&!missed){missed=1;desired=1;}else desired=2;v=0;}
  else if(phase==kCarry){++trace.carry_attempts;if(scenario==kCarryDisturbed&&trace.carry_attempts==1)scale=.5;
   rx+=applied*scale;ox+=applied*scale;v=applied*scale;desired=2;}
  else if(phase==kStop){v=0;desired=2;}
  else if(phase==kOpen){if(std::abs(v)>1e-12)return false;desired=3;}
  auto next=std::make_unique<wm_persistent_world_memory_certificate>();const uint64_t tick=memory->world.observation_tick+10;
  if(!observe(memory->world,tick,rx,ox,v,desired,*next))return false;
  auto&c=trace.cycles[cycle];c.prior_tick=memory->world.observation_tick;c.next_tick=tick;c.action_id=3400+cycle+1;
  c.prediction_identity=prediction;c.phase=phase;c.operation=phase==kReach?0:phase==kClose?1:phase==kOpen?3:2;
  c.relation_before=before;c.relation_after=relation_state(next->world);c.prediction_not_committed=1;c.fresh_observation=1;
  c.attachment_invariant=desired!=2||std::abs((rx-ox)-(prx-pox))<1e-12;
  c.release_stationary=phase!=kOpen||std::abs(v)<1e-12;c.prior_robot_x=prx;c.prior_object_x=pox;
  c.command=cmd;c.effect_scale=scale;c.observed_robot_x=rx;c.observed_object_x=ox;c.observed_velocity=v;c.relative_offset=rx-ox;
  if(embodiment!=kCanonical){c.adapter_id=mapped.adapter_id;c.embodiment_id=mapped.embodiment_id;
   c.action_space_id=mapped.action_space_id;c.target_dimension=mapped.target_dimension;
   for(uint32_t i=0;i<mapped.target_dimension&&i<3;++i)c.target_commands[i]=mapped.values[i];
   if((phase==kClose||phase==kOpen)&&std::abs(grip-cmd)>1e-12)return false;}
  trace.invariant_preserved=trace.invariant_preserved&&c.attachment_invariant;trace.actions_used=cycle+1;
  trace.attachment_seen|=desired==2;trace.target_support_seen|=desired==3;trace.source_support_removed|=desired!=1;
  *memory=*next;if(desired==3){trace.success=1;trace.termination=kReached;break;}
 }
 if(!trace.termination)trace.termination=kBudget;
 trace.final_robot_x=rx;trace.final_object_x=ox;
 trace.final_velocity=v;trace.final_error=std::abs(4-ox);trace.content_identity=0;trace.content_identity=id(&trace,sizeof(trace));return true;
}
} // namespace
int main(){trial_trace n{},nr{},d{},dr{},m{},mr{},l{},lr{},a{},ar{},w{},wr{};
 if(!adapter_contract_tests())return 10;
 if(!run(kNominal,6,n)||!run(kNominal,6,nr)||!run(kCarryDisturbed,7,d)||!run(kCarryDisturbed,7,dr)||
    !run(kMissedClose,7,m)||!run(kMissedClose,7,mr)||!run(kLimited,3,l)||!run(kLimited,3,lr)||
    !run(kNominal,6,a,kPrismatic)||!run(kNominal,6,ar,kPrismatic)||
    !run(kNominal,6,w,kWheelDriven)||!run(kNominal,6,wr,kWheelDriven))return 1;
 if(!n.success||n.actions_used!=5||!n.target_support_seen||!n.attachment_seen||!n.source_support_removed||
    !n.invariant_preserved||n.final_error>.05||std::abs(n.final_velocity)>1e-12)return 2;
 if(!d.success||d.actions_used!=6||d.carry_attempts!=2||d.cycles[2].effect_scale!=.5||!d.invariant_preserved)return 3;
 if(!m.success||m.actions_used!=6||m.close_attempts!=2||m.cycles[1].relation_after!=1||m.cycles[2].relation_after!=2)return 4;
 if(l.success||l.termination!=kBudget||l.actions_used!=3||!l.attachment_seen||l.target_support_seen)return 5;
 if(std::memcmp(&n,&nr,sizeof(n)))return 6;
 if(std::memcmp(&d,&dr,sizeof(d)))return 7;
 if(std::memcmp(&m,&mr,sizeof(m)))return 8;
 if(std::memcmp(&l,&lr,sizeof(l)))return 9;
 if(std::memcmp(&a,&ar,sizeof(a))||std::memcmp(&w,&wr,sizeof(w)))return 11;
 if(!a.success||!w.success||a.actions_used!=5||w.actions_used!=5||
    a.cycles[0].target_dimension!=2||w.cycles[0].target_dimension!=3||
    a.cycles[0].embodiment_id==w.cycles[0].embodiment_id||
    a.cycles[0].action_space_id==w.cycles[0].action_space_id||
    a.cycles[0].adapter_id==w.cycles[0].adapter_id||
    a.cycles[0].target_commands[0]!=1||w.cycles[0].target_commands[0]!=4||
    w.cycles[0].target_commands[1]!=4||a.cycles[1].target_commands[1]!=1||
    w.cycles[1].target_commands[2]!=-1)return 12;
 wm_linear_embodiment_action_certificate mismatch{};
 if(!materialize(kWheelDriven,kCarry,1,99,mismatch))return 13;
 mismatch.values[1]=0;
 const double mismatched_velocity=.25*(mismatch.values[0]+mismatch.values[1])*.5;
 if(std::abs(mismatched_velocity-1)<1e-12)return 14;
 std::puts("Round576 two-embodiment grasp/place closed loop: valid");return 0;}
