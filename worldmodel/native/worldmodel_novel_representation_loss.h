#ifndef WORLDMODEL_NOVEL_REPRESENTATION_LOSS_H
#define WORLDMODEL_NOVEL_REPRESENTATION_LOSS_H
#include "worldmodel_multistep_uncertainty_growth.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_NOVEL_REPRESENTATION_LOSS_ABI_VERSION UINT32_C(40)
typedef struct wm_novel_representation_loss_request {
  uint32_t struct_size, abi_version, proposal_only, reserved0;
  uint64_t loss_evidence_hash;
  double subtraction_tolerance;
  const wm_multistep_uncertainty_growth_request *growth_request;
} wm_novel_representation_loss_request;
typedef struct wm_novel_representation_loss_inputs {
  uint32_t struct_size, abi_version;
  const wm_multistep_uncertainty_growth_inputs *growth_inputs;
  const wm_multistep_uncertainty_growth_certificate *growth_certificate;
} wm_novel_representation_loss_inputs;
typedef struct wm_novel_loss_prefix {
  uint32_t struct_size, abi_version, prefix_order, usable;
  uint64_t partition_id, set_id, cell_id, sensor_id, contact_id;
  double elapsed_s, total_discarded_q_radius_m_s, total_discarded_j_radius_m_s2;
  double inherited_q_radius_m_s, inherited_j_radius_m_s2;
  double novel_q_radius_m_s, novel_j_radius_m_s2;
  double lineage_q_radius_m_s, lineage_j_radius_m_s2, normalized_novel_loss;
} wm_novel_loss_prefix;
typedef struct wm_novel_representation_loss_certificate {
  uint32_t struct_size, abi_version, accepted, prefix_count;
  uint64_t loss_evidence_hash;
  wm_novel_loss_prefix prefixes[WM_MAX_TAYLOR_TIME_CELLS];
  wm_multistep_uncertainty_growth_certificate growth;
} wm_novel_representation_loss_certificate;
typedef struct wm_novel_representation_loss_summary {
  uint32_t struct_size, abi_version, status, accepted, prefix_count,
      usable_count;
  uint32_t proposal_only, runtime_active, hardware_approved,
      execution_authorized;
  uint64_t loss_evidence_hash, limiting_set_id;
  double maximum_observed_novel_loss;
} wm_novel_representation_loss_summary;
WM_KIN_API uint32_t wm_measure_novel_representation_loss(
    const wm_novel_representation_loss_request *,
    const wm_novel_representation_loss_inputs *,
    wm_novel_representation_loss_certificate *, wm_compliant_contact_input *,
    uint32_t, wm_novel_representation_loss_summary *);
#ifdef __cplusplus
}
#endif
#endif
