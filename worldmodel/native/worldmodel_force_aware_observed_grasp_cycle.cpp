#include "worldmodel_force_aware_observed_grasp_cycle.h"
#include "worldmodel_certificate_arena.h"

#include <cstddef>
#include <cstdint>
#include <cstring>

namespace {
constexpr uint32_t invalid = 1, alias = 7;

uint64_t identity(const void* data, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char*>(data), size);
}

bool overlaps(const void* a, size_t an, const void* b, size_t bn) {
  if (!a || !b || !an || !bn) return false;
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  return x < y ? y - x < an : x - y < bn;
}

struct reconciliation_material {
  uint64_t cycle_id, proposal_id, observation_id, causal_action_id;
  uint32_t status, accepted_relation, attachment_accepted, retry_close;
};

struct cycle_receipt_material {
  uint64_t cycle_id, force_certificate_id, proposal_id, reconciliation_id;
  uint64_t prior_memory_identity, output_memory_identity;
  uint32_t status, memory_committed, prior_revision, result_revision;
};

struct cycle_input_material {
  uint64_t evidence_hash, cycle_id, provenance_hash, sealing_identity;
  uint64_t force_request_identity, prior_memory_identity, observation_identity;
  uint32_t base_revision, proposal_only, reserved0, reserved1;
};
}

extern "C" uint32_t wm_run_force_aware_observed_grasp_cycle(
    const wm_force_aware_observed_grasp_cycle_request* request,
    wm_force_aware_observed_grasp_cycle_certificate* certificate,
    wm_force_aware_observed_grasp_cycle_summary* summary) {
  if (!request || !certificate || !summary) return invalid;
  if (overlaps(request, sizeof(*request), certificate, sizeof(*certificate)) ||
      overlaps(request, sizeof(*request), summary, sizeof(*summary)) ||
      overlaps(certificate, sizeof(*certificate), summary, sizeof(*summary))) return alias;
  if (request->struct_size != sizeof(*request) || request->abi_version != 239 ||
      request->proposal_only != 1 || request->reserved0 || request->reserved1 ||
      request->reserved2 || request->reserved3 || !request->evidence_hash ||
      !request->cycle_id || !request->provenance_hash || !request->sealing_identity ||
      !request->expected_force_request_identity || !request->expected_prior_memory_identity ||
      !request->expected_next_observation_identity || !request->force_request ||
      !request->prior_memory || !request->next_observation) return invalid;
  if (overlaps(certificate, sizeof(*certificate), request->force_request, sizeof(*request->force_request)) ||
      overlaps(certificate, sizeof(*certificate), request->prior_memory, sizeof(*request->prior_memory)) ||
      overlaps(certificate, sizeof(*certificate), request->next_observation, sizeof(*request->next_observation)) ||
      overlaps(summary, sizeof(*summary), request->force_request, sizeof(*request->force_request)) ||
      overlaps(summary, sizeof(*summary), request->prior_memory, sizeof(*request->prior_memory)) ||
      overlaps(summary, sizeof(*summary), request->next_observation, sizeof(*request->next_observation))) return alias;
  const auto& force_request = *request->force_request;
  const auto& prior = *request->prior_memory;
  const auto& observation = *request->next_observation;
  if (request->base_revision != prior.revision || force_request.revision != request->base_revision ||
      request->expected_force_request_identity != identity(&force_request, sizeof(force_request)) ||
      request->expected_prior_memory_identity != identity(&prior, sizeof(prior)) ||
      request->expected_next_observation_identity != identity(&observation, sizeof(observation)) ||
      force_request.robot_id != prior.robot_id || force_request.object_id != prior.object_id ||
      observation.robot_id != prior.robot_id || observation.object_id != prior.object_id ||
      observation.causal_action_id != force_request.action_id ||
      observation.tick <= force_request.tick || observation.tick <= prior.observed_tick)
    return invalid;

  wm_polyhedral_force_closure_certificate force_certificate{};
  wm_polyhedral_force_closure_summary force_summary{};
  if (wm_certify_polyhedral_force_closure(&force_request, &force_certificate,
                                           &force_summary) != 0) return invalid;
  const auto& proposal = force_certificate.proposal;
  wm_attachment_reconciliation_record reconciliation{};
  reconciliation.struct_size = sizeof(reconciliation);
  reconciliation.abi_version = 237;
  reconciliation.proposal_id = proposal.proposal_id;
  reconciliation.next_observation_id = observation.observation_id;
  reconciliation.causal_action_id = proposal.action_id;
  reconciliation.fresh_observation_required = 1;
  if (!proposal.attachment_transition_proposed &&
      observation.relation == WM_ATTACHMENT_RELATION_ATTACHMENT) {
    reconciliation.status = WM_ATTACHMENT_RECONCILIATION_QUARANTINED;
  } else if (proposal.attachment_transition_proposed &&
             observation.relation == WM_ATTACHMENT_RELATION_ATTACHMENT) {
    reconciliation.status = WM_ATTACHMENT_RECONCILIATION_ACCEPTED;
    reconciliation.accepted_relation = WM_ATTACHMENT_RELATION_ATTACHMENT;
    reconciliation.attachment_accepted = 1;
  } else if (proposal.attachment_transition_proposed &&
             observation.relation == WM_ATTACHMENT_RELATION_SOURCE_SUPPORT) {
    reconciliation.status = WM_ATTACHMENT_RECONCILIATION_MISSED_RETRY;
    reconciliation.accepted_relation = WM_ATTACHMENT_RELATION_SOURCE_SUPPORT;
    reconciliation.retry_close = 1;
  } else if (observation.relation == WM_ATTACHMENT_RELATION_SOURCE_SUPPORT) {
    reconciliation.status = WM_ATTACHMENT_RECONCILIATION_REJECTED_SUPPORTED;
    reconciliation.accepted_relation = WM_ATTACHMENT_RELATION_SOURCE_SUPPORT;
  } else {
    return invalid;
  }
  reconciliation_material reconciliation_body{request->cycle_id, proposal.proposal_id,
    observation.observation_id, observation.causal_action_id, reconciliation.status,
    reconciliation.accepted_relation, reconciliation.attachment_accepted,
    reconciliation.retry_close};
  reconciliation.reconciliation_id = identity(&reconciliation_body, sizeof(reconciliation_body));

  wm_observed_attachment_memory_request memory_request{};
  memory_request.struct_size = sizeof(memory_request); memory_request.abi_version = 237;
  memory_request.proposal_only = 1; memory_request.base_revision = request->base_revision;
  memory_request.evidence_hash = request->evidence_hash;
  memory_request.transaction_id = request->cycle_id;
  memory_request.provenance_hash = request->provenance_hash;
  memory_request.sealing_identity = request->sealing_identity;
  memory_request.expected_prior_memory_identity = request->expected_prior_memory_identity;
  memory_request.expected_proposal_identity = identity(&proposal, sizeof(proposal));
  memory_request.expected_observation_identity = request->expected_next_observation_identity;
  memory_request.expected_reconciliation_identity = identity(&reconciliation, sizeof(reconciliation));
  memory_request.prior_memory = &prior; memory_request.proposal = &proposal;
  memory_request.observation = &observation;
  memory_request.reconciliation = &reconciliation;
  wm_observed_attachment_memory_certificate memory_certificate{};
  wm_observed_attachment_memory_summary memory_summary{};
  if (wm_apply_observed_attachment_memory(&memory_request, &memory_certificate,
                                           &memory_summary) != 0) return invalid;

  wm_force_aware_observed_grasp_cycle_certificate out{};
  out.struct_size = sizeof(out); out.abi_version = 239; out.accepted = 1;
  out.status = memory_certificate.quarantined ? WM_OBSERVED_GRASP_CYCLE_QUARANTINED
                                               : WM_OBSERVED_GRASP_CYCLE_COMPLETE;
  out.complete = 1; out.quarantined = memory_certificate.quarantined;
  out.memory_committed = memory_certificate.memory_committed;
  out.retry_close = reconciliation.retry_close; out.force_certificate_valid = 1;
  out.proposal_bound = 1; out.reconciliation_derived = 1;
  out.memory_transaction_valid = 1; out.observation_only_mutation = 1;
  out.evidence_hash = request->evidence_hash; out.cycle_id = request->cycle_id;
  out.provenance_hash = request->provenance_hash;
  cycle_input_material input{request->evidence_hash, request->cycle_id,
    request->provenance_hash, request->sealing_identity,
    request->expected_force_request_identity, request->expected_prior_memory_identity,
    request->expected_next_observation_identity, request->base_revision,
    request->proposal_only, 0, 0};
  out.input_content_identity = identity(&input, sizeof(input));
  out.force_request_identity = request->expected_force_request_identity;
  out.prior_memory_identity = request->expected_prior_memory_identity;
  out.next_observation_identity = request->expected_next_observation_identity;
  out.reconciliation_identity = memory_request.expected_reconciliation_identity;
  out.output_memory_identity = memory_certificate.output_memory_identity;
  out.force_certificate = force_certificate; out.reconciliation = reconciliation;
  out.memory_certificate = memory_certificate;
  cycle_receipt_material receipt{request->cycle_id,
    force_certificate.force_closure_certificate_id, proposal.proposal_id,
    reconciliation.reconciliation_id, out.prior_memory_identity,
    out.output_memory_identity, out.status, out.memory_committed, prior.revision,
    memory_certificate.memory.revision};
  out.cycle_receipt_id = identity(&receipt, sizeof(receipt));

  wm_force_aware_observed_grasp_cycle_summary brief{};
  brief.struct_size = sizeof(brief); brief.abi_version = 239;
  brief.status = out.status; brief.accepted = 1;
  brief.grasp_stable = force_certificate.grasp_stable;
  brief.attachment_transition_proposed = proposal.attachment_transition_proposed;
  brief.attachment_observed = observation.relation == WM_ATTACHMENT_RELATION_ATTACHMENT;
  brief.quarantined = out.quarantined; brief.memory_committed = out.memory_committed;
  brief.retry_close = out.retry_close; brief.prior_revision = prior.revision;
  brief.result_revision = memory_certificate.memory.revision;
  brief.cycle_id = request->cycle_id;
  brief.force_closure_certificate_id = force_certificate.force_closure_certificate_id;
  brief.proposal_id = proposal.proposal_id;
  brief.reconciliation_id = reconciliation.reconciliation_id;
  brief.output_memory_identity = out.output_memory_identity;
  brief.cycle_receipt_id = out.cycle_receipt_id;
  *certificate = out; *summary = brief;
  return 0;
}
