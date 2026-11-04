#ifndef WORLDMODEL_LINEAGE_GENERATOR_BUDGET_H
#define WORLDMODEL_LINEAGE_GENERATOR_BUDGET_H
#include "worldmodel_novel_representation_loss.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_LINEAGE_GENERATOR_BUDGET_ABI_VERSION UINT32_C(41)
typedef struct wm_lineage_generator_budget_request {
  uint32_t struct_size, abi_version, proposal_only, reserved0;
  uint64_t lineage_evidence_hash;
  double subtraction_tolerance;
  const wm_generator_order_reduction_request *baseline_request;
} wm_lineage_generator_budget_request;
typedef struct wm_lineage_generator_budget_inputs {
  uint32_t struct_size, abi_version;
  const wm_generator_order_reduction_inputs *baseline_inputs;
  const wm_generator_order_reduction_certificate *baseline_certificate;
} wm_lineage_generator_budget_inputs;
typedef struct wm_lineage_budget_result {
  uint32_t struct_size, abi_version, reduced, input_generator_count;
  uint32_t output_generator_count, preserved_count, lineage_matched_count,
      selected_lineage_count;
  uint64_t source_set_id;
  double discarded_q_radius_m_s, discarded_j_radius_m_s2;
  wm_joint_residual_cell_set output;
} wm_lineage_budget_result;
typedef struct wm_lineage_budget_transition {
  uint32_t struct_size, abi_version, certified, matched_generator_count;
  uint32_t unmatched_generator_count, reserved0, reserved1, reserved2;
  uint64_t from_set_id, to_set_id;
  double residual_q_radius_m_s, residual_j_radius_m_s2;
  double successor_q_budget_m_s, successor_j_budget_m_s2;
} wm_lineage_budget_transition;
typedef struct wm_lineage_budget_loss_prefix {
  uint32_t struct_size, abi_version, prefix_order, usable;
  uint64_t set_id, cell_id;
  double novel_q_radius_m_s, novel_j_radius_m_s2;
  double lineage_q_radius_m_s, lineage_j_radius_m_s2, normalized_novel_loss;
} wm_lineage_budget_loss_prefix;
typedef struct wm_lineage_generator_budget_certificate {
  uint32_t struct_size, abi_version, accepted, set_count;
  uint32_t transition_count, certified_count, prefix_count, usable_count;
  uint64_t lineage_evidence_hash;
  double maximum_novel_loss, baseline_maximum_novel_loss;
  wm_lineage_budget_result sets[WM_MAX_TAYLOR_TIME_CELLS];
  wm_lineage_budget_transition transitions[WM_MAX_TAYLOR_TIME_CELLS];
  wm_lineage_budget_loss_prefix prefixes[WM_MAX_TAYLOR_TIME_CELLS];
  wm_generator_order_reduction_certificate baseline;
} wm_lineage_generator_budget_certificate;
typedef struct wm_lineage_generator_budget_summary {
  uint32_t struct_size, abi_version, status, accepted, set_count,
      transition_count;
  uint32_t certified_count, prefix_count, usable_count, proposal_only;
  uint32_t runtime_active, hardware_approved, execution_authorized, reserved0;
  uint64_t lineage_evidence_hash, limiting_set_id;
  double maximum_novel_loss, baseline_maximum_novel_loss;
} wm_lineage_generator_budget_summary;
WM_KIN_API uint32_t wm_select_lineage_generator_budget(
    const wm_lineage_generator_budget_request *,
    const wm_lineage_generator_budget_inputs *,
    wm_lineage_generator_budget_certificate *, wm_compliant_contact_input *,
    uint32_t, wm_lineage_generator_budget_summary *);
#ifdef __cplusplus
}
#endif
#endif
