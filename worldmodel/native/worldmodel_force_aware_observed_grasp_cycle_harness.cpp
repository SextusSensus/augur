#include "worldmodel_force_aware_observed_grasp_cycle.h"
#include "worldmodel_certificate_arena.h"

#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>

namespace {
uint64_t id(const void* data, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char*>(data), size);
}
void cross(const double* a, const double* b, double* out) {
  out[0] = a[1] * b[2] - a[2] * b[1];
  out[1] = a[2] * b[0] - a[0] * b[2];
  out[2] = a[0] * b[1] - a[1] * b[0];
}

struct Fixture {
  wm_polyhedral_force_closure_request force{};
  wm_observed_attachment_memory_state memory{};
  wm_observed_attachment_relation observation{};
  wm_force_aware_observed_grasp_cycle_request request{};
  wm_force_aware_observed_grasp_cycle_certificate certificate{};
  wm_force_aware_observed_grasp_cycle_summary summary{};

  Fixture(uint32_t observed_relation = WM_ATTACHMENT_RELATION_ATTACHMENT,
          double friction = .8) {
    force.struct_size = sizeof(force); force.abi_version = 238;
    force.proposal_only = 1; force.contact_count = 4; force.cone_sides = 8;
    force.external_wrench_count = 1; force.evidence_hash = 701;
    force.request_id = 702; force.provenance_hash = 703; force.sealing_identity = 704;
    force.observation_id = 801; force.action_id = 802; force.contact_evidence_id = 803;
    force.robot_id = 101; force.object_id = 202; force.tick = 10;
    force.characteristic_length_m = 1; force.rank_tolerance = 1e-9;
    force.solver_tolerance = 1e-10; force.relative_distance_m = .02;
    force.grasp_distance_m = .04; force.maximum_normal_force_per_contact_n = 25;
    const double signs[4][3] = {{1,1,1},{1,-1,-1},{-1,1,-1},{-1,-1,1}};
    for (uint32_t i = 0; i < 4; ++i) {
      auto& c = force.contacts[i];
      for (int j = 0; j < 3; ++j) {
        c.point_world_m[j] = signs[i][j] / std::sqrt(3.0);
        c.inward_normal_world[j] = -c.point_world_m[j];
      }
      const double axis[3] = {1,0,0};
      cross(c.inward_normal_world, axis, c.tangent_direction_world);
      const double norm = std::sqrt(c.tangent_direction_world[1]*c.tangent_direction_world[1] +
                                    c.tangent_direction_world[2]*c.tangent_direction_world[2]);
      for (double& x : c.tangent_direction_world) x /= norm;
      c.friction_coefficient = friction; c.normal_force_cap_n = 20;
    }
    force.external_wrenches[0].force_world_n[2] = -10;
    memory.struct_size = sizeof(memory); memory.abi_version = 237;
    memory.relation = WM_ATTACHMENT_RELATION_SOURCE_SUPPORT;
    memory.proposal_only = 1; memory.robot_id = 101; memory.object_id = 202;
    memory.observed_tick = 9; memory.observation_id = 800;
    memory.provenance_hash = 901; memory.sealing_identity = 902;
    observation.struct_size = sizeof(observation); observation.abi_version = 237;
    observation.relation = observed_relation; observation.observation_id = 804;
    observation.tick = 11; observation.robot_id = 101; observation.object_id = 202;
    observation.causal_action_id = 802;
    request.struct_size = sizeof(request); request.abi_version = 239;
    request.proposal_only = 1; request.evidence_hash = 1001; request.cycle_id = 1002;
    request.provenance_hash = 1003; request.sealing_identity = 1004;
    request.force_request = &force; request.prior_memory = &memory;
    request.next_observation = &observation;
    refresh();
  }
  void refresh() {
    request.expected_force_request_identity = id(&force, sizeof(force));
    request.expected_prior_memory_identity = id(&memory, sizeof(memory));
    request.expected_next_observation_identity = id(&observation, sizeof(observation));
  }
};

bool apply(Fixture& f) {
  return wm_run_force_aware_observed_grasp_cycle(&f.request, &f.certificate,
                                                  &f.summary) == 0;
}
bool refuses_unchanged(Fixture& f) {
  const auto certificate = f.certificate;
  const auto summary = f.summary;
  return wm_run_force_aware_observed_grasp_cycle(&f.request, &f.certificate,
                                                  &f.summary) != 0 &&
      std::memcmp(&certificate, &f.certificate, sizeof(certificate)) == 0 &&
      std::memcmp(&summary, &f.summary, sizeof(summary)) == 0;
}
}

int main() {
  Fixture accepted;
  const auto force_before = accepted.force;
  const auto memory_before = accepted.memory;
  const auto observation_before = accepted.observation;
  if (!apply(accepted) || !accepted.certificate.complete || accepted.certificate.quarantined ||
      !accepted.certificate.force_certificate.grasp_stable ||
      !accepted.certificate.force_certificate.proposal.attachment_transition_proposed ||
      accepted.certificate.reconciliation.status != WM_ATTACHMENT_RECONCILIATION_ACCEPTED ||
      !accepted.certificate.memory_committed ||
      accepted.certificate.memory_certificate.memory.relation != WM_ATTACHMENT_RELATION_ATTACHMENT ||
      accepted.certificate.memory_certificate.memory.revision != 1 ||
      accepted.certificate.prediction_committed || accepted.certificate.execution_authorized ||
      std::memcmp(&force_before, &accepted.force, sizeof(force_before)) ||
      std::memcmp(&memory_before, &accepted.memory, sizeof(memory_before)) ||
      std::memcmp(&observation_before, &accepted.observation, sizeof(observation_before))) return 1;

  Fixture repeat;
  if (!apply(repeat) || std::memcmp(&repeat.certificate, &accepted.certificate,
                                    sizeof(repeat.certificate)) ||
      std::memcmp(&repeat.summary, &accepted.summary, sizeof(repeat.summary))) return 2;

  Fixture missed(WM_ATTACHMENT_RELATION_SOURCE_SUPPORT);
  if (!apply(missed) || !missed.certificate.memory_committed ||
      !missed.certificate.retry_close ||
      missed.certificate.memory_certificate.memory.relation != WM_ATTACHMENT_RELATION_SOURCE_SUPPORT) return 3;

  Fixture rejected(WM_ATTACHMENT_RELATION_SOURCE_SUPPORT, 0);
  if (!apply(rejected) || !rejected.certificate.memory_committed ||
      rejected.certificate.retry_close ||
      rejected.certificate.force_certificate.proposal.attachment_transition_proposed ||
      rejected.certificate.reconciliation.status != WM_ATTACHMENT_RECONCILIATION_REJECTED_SUPPORTED) return 4;

  Fixture quarantine(WM_ATTACHMENT_RELATION_ATTACHMENT, 0);
  const auto quarantine_memory = quarantine.memory;
  if (!apply(quarantine) || !quarantine.certificate.quarantined ||
      quarantine.certificate.memory_committed ||
      quarantine.certificate.reconciliation.status != WM_ATTACHMENT_RECONCILIATION_QUARANTINED ||
      std::memcmp(&quarantine.certificate.memory_certificate.memory,
                  &quarantine_memory, sizeof(quarantine_memory))) return 5;

  accepted.request.base_revision = 1;
  if (!refuses_unchanged(accepted)) return 6;
  accepted.request.base_revision = 0;
  accepted.request.expected_force_request_identity ^= UINT64_C(1);
  if (!refuses_unchanged(accepted)) return 7;
  accepted.refresh(); accepted.observation.robot_id = 999; accepted.refresh();
  if (!refuses_unchanged(accepted)) return 8;
  accepted.observation.robot_id = 101; accepted.observation.causal_action_id = 999; accepted.refresh();
  if (!refuses_unchanged(accepted)) return 9;
  accepted.observation.causal_action_id = 802; accepted.observation.tick = 10; accepted.refresh();
  if (!refuses_unchanged(accepted)) return 10;
  accepted.observation.tick = 11; accepted.force.contacts[0].normal_force_cap_n = 30; accepted.refresh();
  if (!refuses_unchanged(accepted)) return 11;
  accepted.force.contacts[0].normal_force_cap_n = 20; accepted.request.reserved0 = 1; accepted.refresh();
  if (!refuses_unchanged(accepted)) return 12;
  accepted.request.reserved0 = 0; accepted.refresh();
  const auto before_alias = accepted.certificate;
  if (wm_run_force_aware_observed_grasp_cycle(
          &accepted.request, &accepted.certificate,
          reinterpret_cast<wm_force_aware_observed_grasp_cycle_summary*>(&accepted.certificate)) != 7 ||
      std::memcmp(&before_alias, &accepted.certificate, sizeof(before_alias))) return 13;

  std::printf("ABI239 force-aware observed grasp cycle: receipt=%llu reconciliation=%llu\n",
      static_cast<unsigned long long>(repeat.certificate.cycle_receipt_id),
      static_cast<unsigned long long>(repeat.certificate.reconciliation.reconciliation_id));
  return 0;
}
