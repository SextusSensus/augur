#ifndef WORLDMODEL_LIVE_STATE_REVALIDATION_H
#define WORLDMODEL_LIVE_STATE_REVALIDATION_H
#include "worldmodel_fresh_recommendation.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_LIVE_STATE_REVALIDATION_ABI_VERSION UINT32_C(54)
#define WM_LIVE_STATE_REVALIDATED UINT32_C(1)
#define WM_LIVE_STATE_ABSTAINED UINT32_C(2)
typedef struct wm_live_state_revalidation_request {
  uint32_t struct_size,abi_version,proposal_only,reserved0;
  uint64_t revalidation_evidence_hash,sample_id;
  uint64_t episode_id,state_hash,observation_id,clock_domain_id,sample_time;
  const wm_fresh_recommendation_request* fresh_request;
} wm_live_state_revalidation_request;
typedef struct wm_live_state_revalidation_inputs {
  uint32_t struct_size,abi_version;
  const wm_fresh_recommendation_inputs* fresh_inputs;
  const wm_fresh_recommendation_certificate* fresh_certificate;
} wm_live_state_revalidation_inputs;
typedef struct wm_live_state_revalidation_certificate {
  uint32_t struct_size,abi_version,accepted,status;
  uint32_t revalidated,abstained,episode_match,state_match;
  uint32_t observation_nondecreasing,time_match,reserved0,reserved1;
  uint64_t revalidation_evidence_hash,sample_id;
  uint64_t episode_id,state_hash,observation_id,clock_domain_id,sample_time;
  uint64_t candidate_id,objective_id,action_space_id,provenance_hash;
  wm_fresh_recommendation_certificate fresh;
} wm_live_state_revalidation_certificate;
typedef struct wm_live_state_revalidation_summary {
  uint32_t struct_size,abi_version,status,accepted,revalidated,abstained,proposal_only;
  uint32_t runtime_active,hardware_approved,execution_authorized;
  uint32_t episode_match,state_match,observation_nondecreasing,time_match;
  uint32_t reserved0,reserved1;
  uint64_t revalidation_evidence_hash,sample_id,episode_id,state_hash,observation_id;
  uint64_t clock_domain_id,sample_time,candidate_id,objective_id,action_space_id;
} wm_live_state_revalidation_summary;
WM_KIN_API uint32_t wm_revalidate_live_state(const wm_live_state_revalidation_request*,const wm_live_state_revalidation_inputs*,wm_live_state_revalidation_certificate*,wm_live_state_revalidation_summary*);
#ifdef __cplusplus
}
#endif
#endif
