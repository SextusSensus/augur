#include "worldmodel_observed_attachment_memory.h"
#include "worldmodel_certificate_arena.h"

#include <cstdint>
#include <cstdio>
#include <cstring>

namespace {
uint64_t id(const void* data, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char*>(data), size);
}

struct Fixture {
  wm_observed_attachment_memory_state memory{};
  wm_force_aware_attachment_proposal proposal{};
  wm_observed_attachment_relation observation{};
  wm_attachment_reconciliation_record reconciliation{};
  wm_observed_attachment_memory_request request{};
  wm_observed_attachment_memory_certificate certificate{};
  wm_observed_attachment_memory_summary summary{};

  Fixture(uint32_t proposed = 1,
          uint32_t relation = WM_ATTACHMENT_RELATION_ATTACHMENT) {
    memory.struct_size = sizeof(memory); memory.abi_version = 237;
    memory.relation = WM_ATTACHMENT_RELATION_SOURCE_SUPPORT; memory.proposal_only = 1;
    memory.robot_id = 101; memory.object_id = 202; memory.observed_tick = 9;
    memory.observation_id = 9009; memory.provenance_hash = 7001;
    memory.sealing_identity = 7002;
    proposal.struct_size = sizeof(proposal); proposal.abi_version = 237;
    proposal.proposal_only = 1; proposal.prior_relation = WM_ATTACHMENT_RELATION_SOURCE_SUPPORT;
    proposal.attachment_transition_proposed = proposed; proposal.proposal_id = 1001;
    proposal.observation_id = 9010; proposal.action_id = 3010;
    proposal.contact_evidence_id = 4010; proposal.robot_id = 101;
    proposal.object_id = 202; proposal.tick = 10;
    proposal.force_closure_certificate_id = 5010;
    proposal.within_grasp_distance = proposed; proposal.force_closure = proposed;
    proposal.all_external_wrenches_resisted = proposed;
    observation.struct_size = sizeof(observation); observation.abi_version = 237;
    observation.relation = relation; observation.observation_id = 9011;
    observation.tick = 11; observation.robot_id = 101; observation.object_id = 202;
    observation.causal_action_id = 3010;
    reconciliation.struct_size = sizeof(reconciliation); reconciliation.abi_version = 237;
    reconciliation.reconciliation_id = proposed ? (relation == WM_ATTACHMENT_RELATION_ATTACHMENT ? 6001 : 6002) : (relation == WM_ATTACHMENT_RELATION_ATTACHMENT ? 6004 : 6003);
    reconciliation.proposal_id = proposal.proposal_id;
    reconciliation.next_observation_id = observation.observation_id;
    reconciliation.causal_action_id = proposal.action_id;
    reconciliation.fresh_observation_required = 1;
    if (!proposed && relation == WM_ATTACHMENT_RELATION_ATTACHMENT) {
      reconciliation.status = WM_ATTACHMENT_RECONCILIATION_QUARANTINED;
    } else if (proposed && relation == WM_ATTACHMENT_RELATION_ATTACHMENT) {
      reconciliation.status = WM_ATTACHMENT_RECONCILIATION_ACCEPTED;
      reconciliation.accepted_relation = WM_ATTACHMENT_RELATION_ATTACHMENT;
      reconciliation.attachment_accepted = 1;
    } else if (proposed) {
      reconciliation.status = WM_ATTACHMENT_RECONCILIATION_MISSED_RETRY;
      reconciliation.accepted_relation = WM_ATTACHMENT_RELATION_SOURCE_SUPPORT;
      reconciliation.retry_close = 1;
    } else {
      reconciliation.status = WM_ATTACHMENT_RECONCILIATION_REJECTED_SUPPORTED;
      reconciliation.accepted_relation = WM_ATTACHMENT_RELATION_SOURCE_SUPPORT;
    }
    request.struct_size = sizeof(request); request.abi_version = 237;
    request.proposal_only = 1; request.evidence_hash = 8001;
    request.transaction_id = reconciliation.reconciliation_id + 1000;
    request.provenance_hash = 8002; request.sealing_identity = 8003;
    request.prior_memory = &memory; request.proposal = &proposal;
    request.observation = &observation; request.reconciliation = &reconciliation;
    refresh();
  }

  void refresh() {
    request.expected_prior_memory_identity = id(&memory, sizeof(memory));
    request.expected_proposal_identity = id(&proposal, sizeof(proposal));
    request.expected_observation_identity = id(&observation, sizeof(observation));
    request.expected_reconciliation_identity = id(&reconciliation, sizeof(reconciliation));
  }
};

bool apply(Fixture& f) {
  return wm_apply_observed_attachment_memory(&f.request, &f.certificate, &f.summary) == 0;
}

bool refuses_unchanged(Fixture& f) {
  const auto certificate = f.certificate;
  const auto summary = f.summary;
  return wm_apply_observed_attachment_memory(&f.request, &f.certificate, &f.summary) != 0 &&
      std::memcmp(&certificate, &f.certificate, sizeof(certificate)) == 0 &&
      std::memcmp(&summary, &f.summary, sizeof(summary)) == 0;
}
}

int main() {
  Fixture accepted;
  const auto accepted_memory_before = accepted.memory;
  const auto accepted_proposal_before = accepted.proposal;
  const auto accepted_observation_before = accepted.observation;
  const auto accepted_reconciliation_before = accepted.reconciliation;
  if (!apply(accepted) || !accepted.certificate.accepted ||
      !accepted.certificate.memory_committed || accepted.certificate.quarantined ||
      accepted.certificate.memory.revision != 1 ||
      accepted.certificate.memory.relation != WM_ATTACHMENT_RELATION_ATTACHMENT ||
      accepted.certificate.memory.retry_close || !accepted.certificate.event_hash ||
      accepted.certificate.prediction_committed ||
      accepted.certificate.execution_authorized ||
      std::memcmp(&accepted.memory, &accepted_memory_before, sizeof(accepted.memory)) ||
      std::memcmp(&accepted.proposal, &accepted_proposal_before, sizeof(accepted.proposal)) ||
      std::memcmp(&accepted.observation, &accepted_observation_before, sizeof(accepted.observation)) ||
      std::memcmp(&accepted.reconciliation, &accepted_reconciliation_before, sizeof(accepted.reconciliation)))
    return 1;

  Fixture repeat;
  if (!apply(repeat) || std::memcmp(&repeat.certificate, &accepted.certificate,
                                    sizeof(repeat.certificate)) ||
      std::memcmp(&repeat.summary, &accepted.summary, sizeof(repeat.summary)))
    return 2;

  Fixture missed(1, WM_ATTACHMENT_RELATION_SOURCE_SUPPORT);
  if (!apply(missed) || !missed.certificate.memory_committed ||
      missed.certificate.memory.relation != WM_ATTACHMENT_RELATION_SOURCE_SUPPORT ||
      !missed.certificate.memory.retry_close) return 3;

  Fixture rejected(0, WM_ATTACHMENT_RELATION_SOURCE_SUPPORT);
  if (!apply(rejected) || !rejected.certificate.memory_committed ||
      rejected.certificate.memory.relation != WM_ATTACHMENT_RELATION_SOURCE_SUPPORT ||
      rejected.certificate.memory.retry_close) return 4;

  Fixture quarantine(0, WM_ATTACHMENT_RELATION_ATTACHMENT);
  const auto quarantine_before = quarantine.memory;
  if (!apply(quarantine) || !quarantine.certificate.quarantined ||
      quarantine.certificate.memory_committed || quarantine.certificate.event_hash ||
      std::memcmp(&quarantine.certificate.memory, &quarantine_before,
                  sizeof(quarantine_before)) || quarantine.summary.result_revision != 0)
    return 5;

  accepted.request.base_revision = 1;
  if (!refuses_unchanged(accepted)) return 6;
  accepted.request.base_revision = 0;
  accepted.reconciliation.accepted_relation = WM_ATTACHMENT_RELATION_SOURCE_SUPPORT;
  accepted.refresh();
  if (!refuses_unchanged(accepted)) return 7;
  accepted.reconciliation.accepted_relation = WM_ATTACHMENT_RELATION_ATTACHMENT;
  accepted.refresh();
  accepted.observation.tick = 10;
  accepted.refresh();
  if (!refuses_unchanged(accepted)) return 8;
  accepted.observation.tick = 11;
  accepted.refresh();
  accepted.observation.robot_id = 999;
  accepted.refresh();
  if (!refuses_unchanged(accepted)) return 9;
  accepted.observation.robot_id = 101;
  accepted.refresh();
  accepted.request.expected_proposal_identity ^= UINT64_C(1);
  if (!refuses_unchanged(accepted)) return 10;
  accepted.refresh();
  accepted.request.reserved0 = 1;
  if (!refuses_unchanged(accepted)) return 11;
  accepted.request.reserved0 = 0;

  Fixture duplicate;
  duplicate.memory.revision = 1; duplicate.memory.event_count = 1;
  duplicate.memory.last_reconciliation_id = duplicate.reconciliation.reconciliation_id;
  duplicate.memory.chain_head = 77; duplicate.request.base_revision = 1;
  duplicate.refresh();
  if (!refuses_unchanged(duplicate)) return 12;

  const auto certificate_before_alias = accepted.certificate;
  if (wm_apply_observed_attachment_memory(
          &accepted.request, &accepted.certificate,
          reinterpret_cast<wm_observed_attachment_memory_summary*>(&accepted.certificate)) != 7 ||
      std::memcmp(&certificate_before_alias, &accepted.certificate,
                  sizeof(certificate_before_alias))) return 13;

  std::puts("ABI237 observed attachment memory transaction: valid");
  return 0;
}
