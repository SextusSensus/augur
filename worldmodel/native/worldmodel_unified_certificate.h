#ifndef WORLDMODEL_UNIFIED_CERTIFICATE_H
#define WORLDMODEL_UNIFIED_CERTIFICATE_H
#include "worldmodel_trajectory_filter.h"
#include "worldmodel_self_collision.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_UNIFIED_CERTIFICATE_ABI_VERSION UINT32_C(7)
typedef enum wm_blocking_domain {WM_BLOCK_NONE=0,WM_BLOCK_EXTERNAL=1,WM_BLOCK_SELF=2,WM_BLOCK_BOTH=3} wm_blocking_domain;
typedef struct wm_unified_geometric_certificate {
 uint32_t struct_size,abi_version;uint64_t candidate_id;uint32_t safe,blocking_domain,cover_level,cover_sphere_count;
 uint64_t model_identity,trajectory_identity;wm_trajectory_filter_result external_certificate;
 wm_self_collision_result self_certificate;
} wm_unified_geometric_certificate;
typedef struct wm_unified_certificate_summary {
 uint32_t struct_size,abi_version,status,external_evaluated_pairs,self_evaluated_pairs;
 uint32_t proposal_only,hardware_approved,execution_authorized,reserved0,reserved1;
} wm_unified_certificate_summary;
WM_KIN_API uint32_t wm_certify_joint_trajectory_geometry(
 const wm_kinematics_config*kinematics_config,const wm_cover_request*cover_request,
 const wm_filter_config*filter_config,
 const wm_kinematic_joint*joints,uint32_t joint_count,
 const wm_kinematic_link*links,uint32_t link_count,
 const wm_joint_trajectory_endpoint*trajectory,uint32_t trajectory_count,
 const wm_obstacle_belief*obstacles,uint32_t obstacle_count,
 const wm_link_pair_exemption*exemptions,uint32_t exemption_count,
 uint64_t model_identity,uint64_t trajectory_identity,
 wm_unified_geometric_certificate*certificate,wm_unified_certificate_summary*summary);
#ifdef __cplusplus
}
#endif
#endif
