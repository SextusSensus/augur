#include <worldmodel_action_filter.h>
#include <worldmodel_supervised_provider_restart_recovery.h>
#include <worldmodel_multi_failure_recovery_epoch.h>
#include <worldmodel_provider_capability_routing.h>
#include <worldmodel_signed_provider_catalog_trust.h>
#include <worldmodel_authenticated_provider_activation_session.h>
#include <worldmodel_structured_observation_world_state_ingress.h>
#include <worldmodel_canonical_provider_state_tensor.h>
#include <worldmodel_authenticated_live_provider_inference.h>
#include <worldmodel_live_embodiment_action_materialization.h>
#include <worldmodel_live_proposal_state_revalidation.h>
#include <worldmodel_live_temporal_action_feasibility.h>
#include <worldmodel_live_action_state_semantic_binding.h>
#include <worldmodel_live_robust_kinematic_reachability.h>
#include <worldmodel_live_action_dimensional_semantics.h>
#include <worldmodel_live_joint_effort_demand_binding.h>
#include <worldmodel_live_robust_actuator_envelope_feasibility.h>
#include <worldmodel_live_affine_acceleration_witness.h>
#include <worldmodel_live_inverse_dynamics_input_assembly.h>
#include <worldmodel_live_inverse_dynamics_effort.h>
#include <worldmodel_live_dynamics_actuator_feasibility.h>
#include <worldmodel_live_interval_inverse_dynamics.h>
#include <worldmodel_live_robust_interval_actuator_feasibility.h>
#include <worldmodel_live_inverse_dynamics_state_intervals.h>
#include <worldmodel_live_state_parameter_interval_inverse_dynamics.h>
#include <worldmodel_live_combined_interval_actuator_feasibility.h>
#include <worldmodel_live_partitioned_state_actuator_feasibility.h>
#include <worldmodel_live_arbitrary_state_cell_interval_dynamics.h>
#include <worldmodel_live_adaptive_state_partition_actuator_feasibility.h>
#include <worldmodel_live_partition_refinement_convergence_audit.h>
#include <worldmodel_live_limiting_witness_guided_partition.h>
#include <worldmodel_live_colimiting_cohort_partition.h>
#include <worldmodel_live_split_bound_reduction_lookahead.h>
#include <worldmodel_live_depth_two_split_lookahead.h>
#include <worldmodel_live_alternating_depth_two_refinement.h>
#include <worldmodel_live_depth_three_plateau_escape.h>
#include <worldmodel_unified_physical_world_transition.h>
#include <worldmodel_persistent_world_memory.h>
#include <worldmodel_memory_conditioned_transition.h>
#include <worldmodel_goal_conditioned_minimax_action.h>
#include <worldmodel_observed_receding_horizon_feedback.h>
#include <worldmodel_goal_directed_velocity_candidates.h>
#include <worldmodel_kinematic_self_motion_provider.h>
#include <worldmodel_memory_candidate_obstacle_admissibility.h>
#include <worldmodel_axis_aligned_obstacle_detour_subgoal.h>
#include <worldmodel_kinematic_grasp_carry_place_provider.h>
#include <worldmodel_linear_embodiment_action_adapter.h>
#include <stdio.h>
#include <string.h>
int main(void){
 printf("{\"live_interval_inverse_dynamics_abi_version\":%u}\n",WM_LIVE_INTERVAL_INVERSE_DYNAMICS_ABI_VERSION);
 printf("{\"live_robust_interval_actuator_feasibility_abi_version\":%u}\n",WM_LIVE_ROBUST_INTERVAL_ACTUATOR_ABI_VERSION);
 printf("{\"live_inverse_dynamics_state_intervals_abi_version\":%u}\n",WM_LIVE_INVERSE_DYNAMICS_STATE_INTERVALS_ABI_VERSION);
 printf("{\"live_state_parameter_interval_inverse_dynamics_abi_version\":%u}\n",WM_LIVE_STATE_PARAMETER_INTERVAL_DYNAMICS_ABI_VERSION);
 printf("{\"live_combined_interval_actuator_feasibility_abi_version\":%u}\n",WM_LIVE_COMBINED_INTERVAL_ACTUATOR_ABI_VERSION);
 printf("{\"live_partitioned_state_actuator_feasibility_abi_version\":%u}\n",WM_LIVE_PARTITIONED_STATE_ACTUATOR_ABI_VERSION);
 printf("{\"live_arbitrary_state_cell_interval_dynamics_abi_version\":%u}\n",WM_LIVE_ARBITRARY_STATE_CELL_DYNAMICS_ABI_VERSION);
 printf("{\"live_adaptive_state_partition_actuator_feasibility_abi_version\":%u}\n",WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_ABI_VERSION);
 printf("{\"live_partition_refinement_convergence_audit_abi_version\":%u}\n",WM_LIVE_PARTITION_REFINEMENT_CONVERGENCE_ABI_VERSION);
 printf("{\"live_limiting_witness_guided_partition_abi_version\":%u}\n",WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_ABI_VERSION);
 printf("{\"live_colimiting_cohort_partition_abi_version\":%u}\n",WM_LIVE_COLIMITING_COHORT_PARTITION_ABI_VERSION);
 printf("{\"live_split_bound_reduction_lookahead_abi_version\":%u}\n",WM_LIVE_SPLIT_BOUND_REDUCTION_LOOKAHEAD_ABI_VERSION);
 printf("{\"live_depth_two_split_lookahead_abi_version\":%u}\n",WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_ABI_VERSION);
 printf("{\"live_alternating_depth_two_refinement_abi_version\":%u}\n",WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_ABI_VERSION);
 printf("{\"live_depth_three_plateau_escape_abi_version\":%u}\n",WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_ABI_VERSION);
 printf("{\"unified_physical_world_transition_abi_version\":%u}\n",WM_UNIFIED_PHYSICAL_WORLD_TRANSITION_ABI_VERSION);
 printf("{\"persistent_world_memory_abi_version\":%u}\n",WM_PERSISTENT_WORLD_MEMORY_ABI_VERSION);
 printf("{\"memory_conditioned_transition_abi_version\":%u}\n",WM_MEMORY_CONDITIONED_TRANSITION_ABI_VERSION);
 printf("{\"goal_conditioned_minimax_action_abi_version\":%u}\n",WM_GOAL_CONDITIONED_MINIMAX_ACTION_ABI_VERSION);
 printf("{\"observed_receding_horizon_feedback_abi_version\":%u}\n",WM_OBSERVED_RECEDING_HORIZON_FEEDBACK_ABI_VERSION);
 printf("{\"goal_directed_velocity_candidates_abi_version\":%u}\n",WM_GOAL_DIRECTED_VELOCITY_CANDIDATES_ABI_VERSION);
 printf("{\"kinematic_self_motion_provider_abi_version\":%u}\n",WM_KINEMATIC_SELF_MOTION_PROVIDER_ABI_VERSION);
 printf("{\"memory_candidate_obstacle_admissibility_abi_version\":%u}\n",WM_MEMORY_CANDIDATE_OBSTACLE_ADMISSIBILITY_ABI_VERSION);
 printf("{\"axis_aligned_obstacle_detour_subgoal_abi_version\":%u}\n",WM_AXIS_ALIGNED_OBSTACLE_DETOUR_SUBGOAL_ABI_VERSION);
 printf("{\"kinematic_grasp_carry_place_provider_abi_version\":%u}\n",WM_KINEMATIC_GRASP_CARRY_PLACE_PROVIDER_ABI_VERSION);
 printf("{\"linear_embodiment_action_adapter_abi_version\":%u}\n",WM_LINEAR_EMBODIMENT_ACTION_ADAPTER_ABI_VERSION);
 printf("{\"live_dynamics_actuator_feasibility_abi_version\":%u}\n",WM_LIVE_DYNAMICS_ACTUATOR_FEASIBILITY_ABI_VERSION);
 printf("{\"live_inverse_dynamics_effort_abi_version\":%u}\n",WM_LIVE_INVERSE_DYNAMICS_EFFORT_ABI_VERSION);
 wm_filter_config c={0};c.struct_size=sizeof(c);c.abi_version=WM_ABI_VERSION;c.dt=.01;c.confidence_sigma=3;c.angular_jerk_bound=11145000.;c.slices=32;c.position_unit=WM_UNIT_METER;c.angle_unit=WM_UNIT_RADIAN;c.time_unit=WM_UNIT_SECOND;c.world_frame=WM_FRAME_WORLD;c.obstacle_local_frame=WM_FRAME_OBSTACLE_LOCAL;c.proposal_only=1;
 wm_action_segment a[2];memset(a,0,sizeof(a));for(int i=0;i<2;++i){a[i].struct_size=sizeof(a[i]);a[i].abi_version=WM_ABI_VERSION;a[i].action_id=(uint64_t)(11+i);}a[0].start_world_m[1]=a[0].end_world_m[1]=-.08;a[1].start_world_m[1]=a[1].end_world_m[1]=-.002;
 wm_obstacle_belief o;memset(&o,0,sizeof(o));o.struct_size=sizeof(o);o.abi_version=WM_ABI_VERSION;o.obstacle_id=101;o.orientation_obstacle_to_world[0]=o.orientation_obstacle_to_world[4]=o.orientation_obstacle_to_world[8]=1;o.semi_axes_obstacle_m[0]=.04;o.semi_axes_obstacle_m[1]=.005;o.semi_axes_obstacle_m[2]=.003;
 wm_action_filter_result r[2];wm_filter_summary s={0};s.struct_size=sizeof(s);s.abi_version=WM_ABI_VERSION;uint32_t status=wm_filter_actions(&c,a,2,&o,1,r,2,&s);
 printf("{\"abi_version\":%u,\"provider_recovery_abi_version\":%u,\"recovery_epoch_abi_version\":%u,\"provider_routing_abi_version\":%u,\"signed_provider_trust_abi_version\":%u,\"activation_abi_version\":%u,\"structured_observation_ingress_abi_version\":%u,\"provider_state_tensor_abi_version\":%u,\"live_inference_abi_version\":%u,\"live_embodiment_action_abi_version\":%u,\"live_state_revalidation_abi_version\":%u,\"live_temporal_feasibility_abi_version\":%u,\"live_action_state_binding_abi_version\":%u,\"live_kinematic_reachability_abi_version\":%u,\"live_action_dimensions_abi_version\":%u,\"live_joint_effort_binding_abi_version\":%u,\"live_robust_actuator_abi_version\":%u,\"live_affine_acceleration_witness_abi_version\":%u,\"live_inverse_dynamics_input_assembly_abi_version\":%u,\"admissible\":%u,\"blockers\":[%llu,%llu],\"execution_authorized\":%u,\"hardware_approved\":%u,\"pairs\":%u,\"proposal_only\":%u,\"safe\":[%u,%u],\"status\":%u}\n",wm_action_filter_abi_version(),WM_PROVIDER_RECOVERY_ABI_VERSION,WM_RECOVERY_EPOCH_ABI_VERSION,WM_PROVIDER_ROUTING_ABI_VERSION,WM_SIGNED_PROVIDER_TRUST_ABI_VERSION,WM_AUTHENTICATED_ACTIVATION_ABI_VERSION,WM_STRUCTURED_OBSERVATION_INGRESS_ABI_VERSION,WM_CANONICAL_PROVIDER_STATE_TENSOR_ABI_VERSION,WM_AUTHENTICATED_LIVE_INFERENCE_ABI_VERSION,WM_LIVE_EMBODIMENT_ACTION_ABI_VERSION,WM_LIVE_PROPOSAL_STATE_REVALIDATION_ABI_VERSION,WM_LIVE_TEMPORAL_ACTION_FEASIBILITY_ABI_VERSION,WM_LIVE_ACTION_STATE_SEMANTIC_BINDING_ABI_VERSION,WM_LIVE_ROBUST_KINEMATIC_REACHABILITY_ABI_VERSION,WM_LIVE_ACTION_DIMENSIONAL_SEMANTICS_ABI_VERSION,WM_LIVE_JOINT_EFFORT_DEMAND_BINDING_ABI_VERSION,WM_LIVE_ROBUST_ACTUATOR_ENVELOPE_ABI_VERSION,WM_LIVE_AFFINE_ACCELERATION_WITNESS_ABI_VERSION,WM_LIVE_INVERSE_DYNAMICS_INPUT_ASSEMBLY_ABI_VERSION,s.admissible_count,(unsigned long long)r[0].blocking_obstacle_id,(unsigned long long)r[1].blocking_obstacle_id,s.execution_authorized,s.hardware_approved,s.evaluated_pairs,s.proposal_only,r[0].safe,r[1].safe,status);
 return status==WM_STATUS_OK&&WM_LINEAR_EMBODIMENT_ACTION_ADAPTER_ABI_VERSION==236&&WM_KINEMATIC_GRASP_CARRY_PLACE_PROVIDER_ABI_VERSION==235&&WM_AXIS_ALIGNED_OBSTACLE_DETOUR_SUBGOAL_ABI_VERSION==234&&WM_MEMORY_CANDIDATE_OBSTACLE_ADMISSIBILITY_ABI_VERSION==233&&WM_KINEMATIC_SELF_MOTION_PROVIDER_ABI_VERSION==232&&WM_PERSISTENT_WORLD_MEMORY_ABI_VERSION==227&&WM_LIVE_INTERVAL_INVERSE_DYNAMICS_ABI_VERSION==211&&WM_LIVE_DYNAMICS_ACTUATOR_FEASIBILITY_ABI_VERSION==210&&WM_PROVIDER_RECOVERY_ABI_VERSION==191&&WM_RECOVERY_EPOCH_ABI_VERSION==192&&WM_PROVIDER_ROUTING_ABI_VERSION==193&&WM_SIGNED_PROVIDER_TRUST_ABI_VERSION==194&&WM_AUTHENTICATED_ACTIVATION_ABI_VERSION==195&&WM_STRUCTURED_OBSERVATION_INGRESS_ABI_VERSION==196&&WM_CANONICAL_PROVIDER_STATE_TENSOR_ABI_VERSION==197&&WM_AUTHENTICATED_LIVE_INFERENCE_ABI_VERSION==198&&WM_LIVE_EMBODIMENT_ACTION_ABI_VERSION==199&&WM_LIVE_PROPOSAL_STATE_REVALIDATION_ABI_VERSION==200&&WM_LIVE_TEMPORAL_ACTION_FEASIBILITY_ABI_VERSION==201&&WM_LIVE_ACTION_STATE_SEMANTIC_BINDING_ABI_VERSION==202&&WM_LIVE_ROBUST_KINEMATIC_REACHABILITY_ABI_VERSION==203&&WM_LIVE_ACTION_DIMENSIONAL_SEMANTICS_ABI_VERSION==204&&WM_LIVE_JOINT_EFFORT_DEMAND_BINDING_ABI_VERSION==205&&WM_LIVE_ROBUST_ACTUATOR_ENVELOPE_ABI_VERSION==206&&WM_LIVE_AFFINE_ACCELERATION_WITNESS_ABI_VERSION==207&&WM_LIVE_INVERSE_DYNAMICS_INPUT_ASSEMBLY_ABI_VERSION==208&&r[0].safe==1&&r[1].safe==0&&r[1].blocking_obstacle_id==101?0:1;
}
