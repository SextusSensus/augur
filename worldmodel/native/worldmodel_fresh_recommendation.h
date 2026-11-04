#ifndef WORLDMODEL_FRESH_RECOMMENDATION_H
#define WORLDMODEL_FRESH_RECOMMENDATION_H
#include "worldmodel_exact_recommendation.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_FRESH_RECOMMENDATION_ABI_VERSION UINT32_C(53)
#define WM_FRESH_RECOMMENDATION_CURRENT UINT32_C(1)
#define WM_FRESH_RECOMMENDATION_ABSTAINED UINT32_C(2)
#define WM_FRESHNESS_TIME_UNIT_TICK UINT32_C(1)
typedef struct wm_fresh_recommendation_request {
  uint32_t struct_size,abi_version,proposal_only,time_unit;
  uint64_t freshness_evidence_hash,episode_id,state_hash,observation_id,clock_domain_id;
  uint64_t observation_time,evaluation_time,validity_horizon;
  const wm_exact_recommendation_request* recommendation_request;
} wm_fresh_recommendation_request;
typedef struct wm_fresh_recommendation_inputs {
  uint32_t struct_size,abi_version;
  const wm_exact_recommendation_inputs* recommendation_inputs;
  const wm_exact_recommendation_certificate* recommendation_certificate;
} wm_fresh_recommendation_inputs;
typedef struct wm_fresh_recommendation_certificate {
  uint32_t struct_size,abi_version,accepted,status;
  uint32_t current,abstained,time_unit,reserved0;
  uint64_t freshness_evidence_hash,episode_id,state_hash,observation_id,clock_domain_id;
  uint64_t observation_time,evaluation_time,validity_horizon,age;
  uint64_t candidate_id,objective_id,action_space_id,provenance_hash;
  wm_exact_recommendation_certificate recommendation;
} wm_fresh_recommendation_certificate;
typedef struct wm_fresh_recommendation_summary {
  uint32_t struct_size,abi_version,status,accepted,current,abstained,proposal_only;
  uint32_t runtime_active,hardware_approved,execution_authorized,time_unit,reserved0;
  uint64_t freshness_evidence_hash,episode_id,state_hash,observation_id,clock_domain_id;
  uint64_t observation_time,evaluation_time,validity_horizon,age;
  uint64_t candidate_id,objective_id,action_space_id;
} wm_fresh_recommendation_summary;
WM_KIN_API uint32_t wm_bind_fresh_recommendation(
  const wm_fresh_recommendation_request*,const wm_fresh_recommendation_inputs*,
  wm_fresh_recommendation_certificate*,wm_fresh_recommendation_summary*);
#ifdef __cplusplus
}
#endif
#endif
