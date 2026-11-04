#include "worldmodel_memory_conditioned_transition.h"

#include <cstdint>
#include <cstring>
#include <memory>
#include <new>

namespace {
constexpr uint32_t invalid = 1;
constexpr uint32_t alias = 7;

uint64_t content_id(const void* value, size_t size) {
  return wm_certificate_content_id(
      static_cast<const unsigned char*>(value), size);
}

bool overlaps(const void* left, size_t left_size,
              const void* right, size_t right_size) {
  const auto l = reinterpret_cast<uintptr_t>(left);
  const auto r = reinterpret_cast<uintptr_t>(right);
  return l < r + right_size && r < l + left_size;
}

bool memory_valid(const wm_persistent_world_memory_certificate& memory) {
  return memory.struct_size == sizeof(memory) && memory.abi_version == 227 &&
         memory.accepted == 1 &&
         memory.status == WM_PERSISTENT_WORLD_MEMORY_COMPLETE &&
         memory.complete == 1 && memory.abstained == 0 &&
         memory.abstention_reason == 0 && memory.revision != 0 &&
         memory.prior_lineage_valid == 1 && memory.ingress_lineage_valid == 1 &&
         memory.endpoint_integrity == 1 && memory.permutation_invariant == 1 &&
         memory.atomic_update == 1 && memory.explicit_association_only == 1 &&
         memory.perception_performed == 0 && memory.association_inferred == 0 &&
         memory.environment_complete == 0 && memory.causality_proven == 0 &&
         memory.planning_performed == 0 && memory.policy_authorized == 0 &&
         memory.controller_authorized == 0 && memory.collision_free == 0 &&
         memory.safety_authorized == 0 && memory.hardware_approved == 0 &&
         memory.deployment_authorized == 0 && memory.runtime_active == 0 &&
         memory.execution_authorized == 0 && memory.image_processing_used == 0 &&
         memory.video_processing_used == 0 && memory.world_generation_used == 0 &&
         memory.reserved0 == 0 && memory.evidence_hash != 0 &&
         memory.update_id != 0 && memory.provenance_hash != 0 &&
         memory.prior_world_identity != 0 && memory.ingress_identity != 0 &&
         memory.output_world_identity == content_id(&memory.world,
                                                    sizeof(memory.world));
}

void summarize(const wm_memory_conditioned_transition_certificate& certificate,
               wm_memory_conditioned_transition_summary& summary) {
  std::memset(&summary, 0, sizeof(summary));
  summary.struct_size = sizeof(summary);
  summary.abi_version = 228;
  summary.status = certificate.status;
  summary.accepted = certificate.accepted;
  summary.complete = certificate.complete;
  summary.abstained = certificate.abstained;
  summary.abstention_reason = certificate.abstention_reason;
  summary.proposal_only = 1;
  summary.alternative_count = certificate.alternative_count;
  summary.prediction_hypotheses_only = certificate.prediction_hypotheses_only;
  summary.prediction_committed_to_memory =
      certificate.prediction_committed_to_memory;
  summary.execution_authorized = certificate.execution_authorized;
  summary.cycle_id = certificate.cycle_id;
  summary.memory_world_id = certificate.memory_world_id;
  summary.action_id = certificate.action_id;
  summary.timing_id = certificate.timing_id;
  summary.transition_content_identity = certificate.transition_content_identity;
}
}

extern "C" uint32_t wm_predict_from_persistent_world_memory(
    const wm_memory_conditioned_transition_request* request,
    wm_memory_conditioned_transition_certificate* output,
    wm_memory_conditioned_transition_summary* output_summary) {
  if (!request || !output || !output_summary || !request->memory_certificate ||
      !request->action || !request->timing)
    return invalid;
  if (request->struct_size != sizeof(*request) || request->abi_version != 228 ||
      request->proposal_only != 1 || !request->revision || request->reserved0 ||
      !request->evidence_hash || !request->cycle_id ||
      !request->provenance_hash || !request->sealing_identity ||
      !request->expected_memory_certificate_identity ||
      !request->expected_action_identity || !request->expected_timing_identity ||
      !request->provider_id ||
      request->expected_memory_certificate_identity !=
          content_id(request->memory_certificate,
                     sizeof(*request->memory_certificate)) ||
      request->expected_action_identity !=
          content_id(request->action, sizeof(*request->action)) ||
      request->expected_timing_identity !=
          content_id(request->timing, sizeof(*request->timing)))
    return invalid;
  const bool external = request->reference_model_kind ==
      WM_UNIFIED_REFERENCE_EXTERNAL_RESULT;
  if (external != (request->provider_result != nullptr) ||
      external != (request->expected_provider_result_identity != 0) ||
      (external && request->expected_provider_result_identity !=
          content_id(request->provider_result,
                     sizeof(*request->provider_result))))
    return invalid;
  if (overlaps(output, sizeof(*output), output_summary,
               sizeof(*output_summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(output_summary, sizeof(*output_summary), request,
               sizeof(*request)) ||
      overlaps(output, sizeof(*output), request->memory_certificate,
               sizeof(*request->memory_certificate)) ||
      overlaps(output_summary, sizeof(*output_summary),
               request->memory_certificate,
               sizeof(*request->memory_certificate)) ||
      overlaps(output, sizeof(*output), request->action,
               sizeof(*request->action)) ||
      overlaps(output_summary, sizeof(*output_summary), request->action,
               sizeof(*request->action)) ||
      overlaps(output, sizeof(*output), request->timing,
               sizeof(*request->timing)) ||
      overlaps(output_summary, sizeof(*output_summary), request->timing,
               sizeof(*request->timing)) ||
      (external &&
       (overlaps(output, sizeof(*output), request->provider_result,
                 sizeof(*request->provider_result)) ||
        overlaps(output_summary, sizeof(*output_summary),
                 request->provider_result,
                 sizeof(*request->provider_result)))))
    return alias;
  if (!memory_valid(*request->memory_certificate)) return invalid;

  auto staged = std::unique_ptr<wm_memory_conditioned_transition_certificate>(
      new (std::nothrow) wm_memory_conditioned_transition_certificate{});
  if (!staged) return invalid;
  wm_unified_physical_world_transition_request transition_request{};
  transition_request.struct_size = sizeof(transition_request);
  transition_request.abi_version = 226;
  transition_request.proposal_only = 1;
  transition_request.revision = request->revision;
  transition_request.reference_model_kind = request->reference_model_kind;
  transition_request.requested_alternative_capacity =
      request->requested_alternative_capacity;
  transition_request.causal_intervention = request->causal_intervention;
  transition_request.evidence_hash = request->evidence_hash;
  transition_request.transition_id = request->cycle_id;
  transition_request.provenance_hash = request->provenance_hash;
  transition_request.expected_input_world_identity =
      request->memory_certificate->output_world_identity;
  transition_request.expected_action_identity =
      request->expected_action_identity;
  transition_request.expected_timing_identity =
      request->expected_timing_identity;
  transition_request.expected_provider_result_identity =
      request->expected_provider_result_identity;
  transition_request.intervention_actor_entity_id =
      request->intervention_actor_entity_id;
  transition_request.intervention_target_entity_id =
      request->intervention_target_entity_id;
  transition_request.provider_id = request->provider_id;
  transition_request.input_world = &request->memory_certificate->world;
  transition_request.action = request->action;
  transition_request.timing = request->timing;
  transition_request.provider_result = request->provider_result;
  wm_unified_physical_world_transition_summary transition_summary{};
  if (wm_predict_unified_physical_world_transition(
          &transition_request, &staged->transition, &transition_summary))
    return invalid;

  auto& certificate = *staged;
  certificate.struct_size = sizeof(certificate);
  certificate.abi_version = 228;
  certificate.accepted = certificate.complete = 1;
  certificate.status = WM_MEMORY_CONDITIONED_TRANSITION_COMPLETE;
  certificate.revision = request->revision;
  certificate.memory_lineage_valid = 1;
  certificate.memory_world_identity_valid = 1;
  certificate.memory_is_observation_anchor = 1;
  certificate.prediction_hypotheses_only = 1;
  certificate.observation_required_for_memory_update = 1;
  certificate.alternative_count = certificate.transition.alternative_count;
  certificate.probability_envelope_valid =
      certificate.transition.probability_envelope_valid;
  certificate.canonical_order = certificate.transition.canonical_order;
  certificate.memory_input_immutable = 1;
  certificate.calibrated_probability_proven =
      certificate.transition.calibrated_probability_proven;
  certificate.evidence_hash = request->evidence_hash;
  certificate.cycle_id = request->cycle_id;
  certificate.provenance_hash = request->provenance_hash;
  certificate.memory_certificate_identity =
      request->expected_memory_certificate_identity;
  certificate.memory_world_identity =
      request->memory_certificate->output_world_identity;
  certificate.memory_world_id = request->memory_certificate->world.world_state_id;
  certificate.action_identity = request->expected_action_identity;
  certificate.action_id = request->action->action_id;
  certificate.timing_identity = request->expected_timing_identity;
  certificate.timing_id = request->timing->timing_id;
  certificate.provider_result_identity =
      request->expected_provider_result_identity;
  certificate.transition_content_identity = content_id(
      &certificate.transition, sizeof(certificate.transition));
  struct InputIdentity {
    uint64_t memory, world, action, timing, provider, cycle;
  } input_identity{certificate.memory_certificate_identity,
                   certificate.memory_world_identity,
                   certificate.action_identity,
                   certificate.timing_identity,
                   certificate.provider_result_identity,
                   certificate.cycle_id};
  certificate.input_content_identity =
      content_id(&input_identity, sizeof(input_identity));
  wm_memory_conditioned_transition_summary summary{};
  summarize(certificate, summary);
  std::memcpy(output, &certificate, sizeof(certificate));
  std::memcpy(output_summary, &summary, sizeof(summary));
  return 0;
}
