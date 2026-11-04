#ifndef WORLDMODEL_PROBABILITY_AMBIGUITY_ENVELOPE_H
#define WORLDMODEL_PROBABILITY_AMBIGUITY_ENVELOPE_H

#include "worldmodel_exact_scenario_measure.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_PROBABILITY_AMBIGUITY_ENVELOPE_ABI_VERSION UINT32_C(95)
#define WM_PROBABILITY_AMBIGUITY_VALID UINT32_C(1)

typedef struct wm_probability_ambiguity_envelope_request {
  uint32_t struct_size, abi_version, proposal_only, ambiguity_revision;
  uint64_t ambiguity_evidence_hash, ambiguity_id, ambiguity_provenance_hash;
  uint64_t expected_measure_identity;
  const wm_exact_scenario_measure_certificate* measure;
} wm_probability_ambiguity_envelope_request;

typedef struct wm_probability_ambiguity_envelope_inputs {
  uint32_t struct_size, abi_version, leaf_count, reserved0;
  uint64_t leaf_transition_ids[WM_MAX_HYBRID_TREE_EDGES];
  uint64_t lower_numerators[WM_MAX_HYBRID_TREE_EDGES];
  uint64_t lower_denominators[WM_MAX_HYBRID_TREE_EDGES];
  uint64_t upper_numerators[WM_MAX_HYBRID_TREE_EDGES];
  uint64_t upper_denominators[WM_MAX_HYBRID_TREE_EDGES];
} wm_probability_ambiguity_envelope_inputs;

typedef struct wm_probability_ambiguity_envelope_certificate {
  uint32_t struct_size, abi_version, accepted, status, valid, ambiguity_revision;
  uint32_t leaf_count, point_envelope, reserved0, reserved1;
  uint64_t ambiguity_evidence_hash, ambiguity_id, ambiguity_provenance_hash;
  uint64_t measure_id, measure_identity, tree_id, common_denominator;
  uint64_t lower_sum_numerator, upper_sum_numerator;
  uint64_t leaf_transition_ids[WM_MAX_HYBRID_TREE_EDGES];
  uint64_t lower_mass_numerators[WM_MAX_HYBRID_TREE_EDGES];
  uint64_t upper_mass_numerators[WM_MAX_HYBRID_TREE_EDGES];
  uint64_t parent_mass_numerators[WM_MAX_HYBRID_TREE_EDGES];
  uint64_t parent_mass_denominators[WM_MAX_HYBRID_TREE_EDGES];
} wm_probability_ambiguity_envelope_certificate;

typedef struct wm_probability_ambiguity_envelope_summary {
  uint32_t struct_size, abi_version, status, accepted, valid, proposal_only;
  uint32_t leaf_count, point_envelope, runtime_active, hardware_approved;
  uint32_t execution_authorized, ranking_authorized, action_selection_authorized;
  uint32_t policy_authorized, safety_authorized;
  uint64_t ambiguity_id, measure_id, tree_id, common_denominator;
} wm_probability_ambiguity_envelope_summary;

WM_KIN_API uint32_t wm_validate_probability_ambiguity_envelope(
    const wm_probability_ambiguity_envelope_request*,
    const wm_probability_ambiguity_envelope_inputs*,
    wm_probability_ambiguity_envelope_certificate*,
    wm_probability_ambiguity_envelope_summary*);

#ifdef __cplusplus
}
#endif
#endif
