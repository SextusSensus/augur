#include "worldmodel_observed_attachment_memory.h"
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

bool memory_valid(const wm_observed_attachment_memory_state& value) {
  return value.struct_size == sizeof(value) && value.abi_version == 237 &&
      value.relation == WM_ATTACHMENT_RELATION_SOURCE_SUPPORT &&
      value.retry_close <= 1 && value.proposal_only == 1 && !value.reserved0 &&
      value.robot_id && value.object_id && value.robot_id != value.object_id &&
      value.observation_id && value.provenance_hash && value.sealing_identity &&
      value.event_count == value.revision &&
      ((value.revision == 0 && !value.last_reconciliation_id && !value.chain_head) ||
       (value.revision > 0 && value.last_reconciliation_id && value.chain_head));
}

bool proposal_valid(const wm_force_aware_attachment_proposal& value) {
  if (value.struct_size != sizeof(value) || value.abi_version != 237 ||
      value.proposal_only != 1 || value.prior_relation != WM_ATTACHMENT_RELATION_SOURCE_SUPPORT ||
      value.attachment_transition_proposed > 1 || value.memory_committed ||
      value.reserved0 || value.reserved1 || !value.proposal_id ||
      !value.observation_id || !value.action_id || !value.contact_evidence_id ||
      !value.robot_id || !value.object_id || value.robot_id == value.object_id ||
      !value.force_closure_certificate_id || value.within_grasp_distance > 1 ||
      value.force_closure > 1 || value.all_external_wrenches_resisted > 1)
    return false;
  const bool admissible = value.within_grasp_distance && value.force_closure &&
      value.all_external_wrenches_resisted;
  return value.attachment_transition_proposed == static_cast<uint32_t>(admissible);
}

bool observation_valid(const wm_observed_attachment_relation& value) {
  return value.struct_size == sizeof(value) && value.abi_version == 237 &&
      (value.relation == WM_ATTACHMENT_RELATION_SOURCE_SUPPORT ||
       value.relation == WM_ATTACHMENT_RELATION_ATTACHMENT) && !value.reserved0 &&
      value.observation_id && value.robot_id && value.object_id &&
      value.robot_id != value.object_id && value.causal_action_id;
}

wm_attachment_reconciliation_record derive(
    const wm_force_aware_attachment_proposal& proposal,
    const wm_observed_attachment_relation& observation,
    uint64_t reconciliation_id) {
  wm_attachment_reconciliation_record out{};
  out.struct_size = sizeof(out);
  out.abi_version = 237;
  out.reconciliation_id = reconciliation_id;
  out.proposal_id = proposal.proposal_id;
  out.next_observation_id = observation.observation_id;
  out.causal_action_id = proposal.action_id;
  out.fresh_observation_required = 1;
  if (!proposal.attachment_transition_proposed &&
      observation.relation == WM_ATTACHMENT_RELATION_ATTACHMENT) {
    out.status = WM_ATTACHMENT_RECONCILIATION_QUARANTINED;
  } else if (proposal.attachment_transition_proposed &&
             observation.relation == WM_ATTACHMENT_RELATION_ATTACHMENT) {
    out.status = WM_ATTACHMENT_RECONCILIATION_ACCEPTED;
    out.accepted_relation = WM_ATTACHMENT_RELATION_ATTACHMENT;
    out.attachment_accepted = 1;
  } else if (proposal.attachment_transition_proposed) {
    out.status = WM_ATTACHMENT_RECONCILIATION_MISSED_RETRY;
    out.accepted_relation = WM_ATTACHMENT_RELATION_SOURCE_SUPPORT;
    out.retry_close = 1;
  } else {
    out.status = WM_ATTACHMENT_RECONCILIATION_REJECTED_SUPPORTED;
    out.accepted_relation = WM_ATTACHMENT_RELATION_SOURCE_SUPPORT;
  }
  return out;
}

struct event_material {
  uint64_t previous_hash, reconciliation_id, proposal_id, observation_id;
  uint64_t robot_id, object_id, observed_tick;
  uint32_t base_revision, result_revision, relation, retry_close;
  uint32_t prediction_committed, reserved0, reserved1, reserved2;
};

struct receipt_material {
  uint64_t transaction_id, reconciliation_id, prior_identity, output_identity;
  uint64_t event_hash;
  uint32_t status, prior_revision, result_revision, memory_committed;
};
}

extern "C" uint32_t wm_apply_observed_attachment_memory(
    const wm_observed_attachment_memory_request* request,
    wm_observed_attachment_memory_certificate* certificate,
    wm_observed_attachment_memory_summary* summary) {
  if (!request || !certificate || !summary) return invalid;
  if (overlaps(certificate, sizeof(*certificate), summary, sizeof(*summary)) ||
      overlaps(request, sizeof(*request), certificate, sizeof(*certificate)) ||
      overlaps(request, sizeof(*request), summary, sizeof(*summary))) return alias;
  if (request->struct_size != sizeof(*request) || request->abi_version != 237 ||
      request->proposal_only != 1 || request->reserved0 || request->reserved1 ||
      request->reserved2 || request->reserved3 || !request->evidence_hash ||
      !request->transaction_id || !request->provenance_hash ||
      !request->sealing_identity || !request->prior_memory || !request->proposal ||
      !request->observation || !request->reconciliation ||
      !request->expected_prior_memory_identity || !request->expected_proposal_identity ||
      !request->expected_observation_identity || !request->expected_reconciliation_identity)
    return invalid;
  if (overlaps(certificate, sizeof(*certificate), request->prior_memory, sizeof(*request->prior_memory)) ||
      overlaps(certificate, sizeof(*certificate), request->proposal, sizeof(*request->proposal)) ||
      overlaps(certificate, sizeof(*certificate), request->observation, sizeof(*request->observation)) ||
      overlaps(certificate, sizeof(*certificate), request->reconciliation, sizeof(*request->reconciliation)) ||
      overlaps(summary, sizeof(*summary), request->prior_memory, sizeof(*request->prior_memory)) ||
      overlaps(summary, sizeof(*summary), request->proposal, sizeof(*request->proposal)) ||
      overlaps(summary, sizeof(*summary), request->observation, sizeof(*request->observation)) ||
      overlaps(summary, sizeof(*summary), request->reconciliation, sizeof(*request->reconciliation)))
    return alias;
  const auto& prior = *request->prior_memory;
  const auto& proposal = *request->proposal;
  const auto& observation = *request->observation;
  const auto& supplied = *request->reconciliation;
  if (!memory_valid(prior) || !proposal_valid(proposal) || !observation_valid(observation) ||
      supplied.struct_size != sizeof(supplied) || supplied.abi_version != 237 ||
      request->base_revision != prior.revision ||
      request->expected_prior_memory_identity != identity(&prior, sizeof(prior)) ||
      request->expected_proposal_identity != identity(&proposal, sizeof(proposal)) ||
      request->expected_observation_identity != identity(&observation, sizeof(observation)) ||
      request->expected_reconciliation_identity != identity(&supplied, sizeof(supplied)) ||
      proposal.robot_id != prior.robot_id || proposal.object_id != prior.object_id ||
      proposal.prior_relation != prior.relation || observation.robot_id != prior.robot_id ||
      observation.object_id != prior.object_id || observation.tick <= proposal.tick ||
      observation.tick <= prior.observed_tick || observation.causal_action_id != proposal.action_id ||
      !supplied.reconciliation_id || supplied.reconciliation_id == prior.last_reconciliation_id)
    return invalid;
  const auto expected = derive(proposal, observation, supplied.reconciliation_id);
  if (std::memcmp(&expected, &supplied, sizeof(expected)) != 0) return invalid;

  wm_observed_attachment_memory_certificate out{};
  wm_observed_attachment_memory_summary brief{};
  out.struct_size = sizeof(out); out.abi_version = 237; out.accepted = 1;
  out.status = expected.status == WM_ATTACHMENT_RECONCILIATION_QUARANTINED
      ? WM_ATTACHMENT_MEMORY_QUARANTINED : WM_ATTACHMENT_MEMORY_COMPLETE;
  out.complete = 1; out.quarantined = out.status == WM_ATTACHMENT_MEMORY_QUARANTINED;
  out.memory_committed = out.quarantined ? 0u : 1u; out.atomic_update = 1;
  out.revision_checked = 1; out.reconciliation_rederived = 1;
  out.lineage_valid = 1; out.exact_once = 1;
  out.evidence_hash = request->evidence_hash; out.transaction_id = request->transaction_id;
  out.provenance_hash = request->provenance_hash;
  out.prior_memory_identity = request->expected_prior_memory_identity;
  out.proposal_identity = request->expected_proposal_identity;
  out.observation_identity = request->expected_observation_identity;
  out.reconciliation_identity = request->expected_reconciliation_identity;
  out.memory = prior;
  if (!out.quarantined) {
    out.memory.revision = prior.revision + 1;
    out.memory.relation = expected.accepted_relation;
    out.memory.retry_close = expected.retry_close;
    out.memory.event_count = prior.event_count + 1;
    out.memory.observed_tick = observation.tick;
    out.memory.observation_id = observation.observation_id;
    out.memory.last_reconciliation_id = supplied.reconciliation_id;
    event_material event{prior.chain_head, supplied.reconciliation_id,
      proposal.proposal_id, observation.observation_id, prior.robot_id,
      prior.object_id, observation.tick, prior.revision, prior.revision + 1,
      expected.accepted_relation, expected.retry_close, 0, 0, 0, 0};
    out.event_hash = identity(&event, sizeof(event));
    out.memory.chain_head = out.event_hash;
  }
  out.output_memory_identity = identity(&out.memory, sizeof(out.memory));
  receipt_material receipt{request->transaction_id, supplied.reconciliation_id,
    out.prior_memory_identity, out.output_memory_identity, out.event_hash,
    out.status, prior.revision, out.memory.revision, out.memory_committed};
  out.receipt_id = identity(&receipt, sizeof(receipt));
  brief.struct_size = sizeof(brief); brief.abi_version = 237; brief.status = out.status;
  brief.accepted = 1; brief.quarantined = out.quarantined;
  brief.memory_committed = out.memory_committed; brief.prior_revision = prior.revision;
  brief.result_revision = out.memory.revision; brief.relation = out.memory.relation;
  brief.retry_close = out.memory.retry_close; brief.transaction_id = request->transaction_id;
  brief.reconciliation_id = supplied.reconciliation_id;
  brief.output_memory_identity = out.output_memory_identity; brief.receipt_id = out.receipt_id;
  *certificate = out;
  *summary = brief;
  return 0;
}
