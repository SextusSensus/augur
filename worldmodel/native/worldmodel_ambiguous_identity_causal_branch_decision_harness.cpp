#define WM_OBSERVATION_REVALIDATION_HARNESS_MAIN branch_revalidation_embedded_main
#include "worldmodel_observation_driven_schedule_revalidation_harness.cpp"
#undef main

#include "worldmodel_ambiguous_identity_causal_branch_decision.h"

#include <cstdio>
#include <cstring>
#include <memory>

namespace {

void diagonal(double matrix[9], double value) {
  matrix[0] = value;
  matrix[4] = value;
  matrix[8] = value;
}

struct AssociationFixture {
  wm_track_association_request request{};
  wm_track_association_certificate certificate{};
  wm_track_association_summary summary{};

  explicit AssociationFixture(bool ambiguous) {
    request.struct_size = sizeof(request);
    request.abi_version = WM_TRACK_ASSOCIATION_ABI_VERSION;
    request.analysis_only = 1U;
    request.revision = 1U;
    request.track_count = 2U;
    request.detection_count = 2U;
    request.evidence_hash = 101U;
    request.request_id = 102U;
    request.provenance_hash = 103U;
    request.sealing_identity = 104U;
    request.world_frame_id = 905U;
    request.environment_snapshot_id = 106U;
    request.prediction_epoch_id = 7007U;
    request.reasoning_time_s = 11.0;
    request.maximum_age_s = 1.0;
    request.mahalanobis_gate = 100.0;
    request.ambiguity_margin = ambiguous ? 1.0 : 0.1;
    request.maximum_radius_difference_m = 0.2;
    request.covariance_floor = 1e-9;
    for (uint32_t index = 0; index < 2U; ++index) {
      auto &track = request.tracks[index];
      track.struct_size = sizeof(track);
      track.abi_version = WM_TRACK_ASSOCIATION_ABI_VERSION;
      track.physical_class = 1U;
      auto &predicted = track.predicted;
      predicted.struct_size = sizeof(predicted);
      predicted.abi_version = WM_TRACKED_OBJECT_ADAPTER_ABI_VERSION;
      predicted.position_unit = 1U;
      predicted.time_unit = 3U;
      predicted.velocity_unit = 6U;
      predicted.covariance_semantics = 1U;
      predicted.observation_id = 200U + index;
      predicted.entity_id = 300U + index;
      predicted.track_id = 400U + index;
      predicted.source_id = 500U + index;
      predicted.world_frame_id = 905U;
      predicted.association_lineage_id = 600U;
      predicted.uncertainty_lineage_id = 700U + index;
      predicted.timestamp_s = 11.0;
      predicted.center_world_m[0] = ambiguous ? (index == 0U ? -1.0 : 1.0)
                                                   : static_cast<double>(index) * 10.0;
      predicted.physical_radius_m = 0.001;
      diagonal(predicted.position_covariance_m2, 0.1);
      diagonal(predicted.velocity_covariance_m2_s2, 0.1);
      predicted.confidence_multiplier = 1.0;

      auto &detection = request.detections[index];
      detection.struct_size = sizeof(detection);
      detection.abi_version = WM_TRACK_ASSOCIATION_ABI_VERSION;
      detection.position_unit = 1U;
      detection.time_unit = 3U;
      detection.velocity_unit = 6U;
      detection.covariance_semantics = 1U;
      detection.physical_class = 1U;
      detection.detection_id = 800U + index;
      detection.source_id = 900U + index;
      detection.world_frame_id = 905U;
      detection.uncertainty_lineage_id = 1000U + index;
      detection.timestamp_s = 11.0;
      detection.center_world_m[0] = ambiguous ? 0.0
                                               : static_cast<double>(index) * 9.9 + 0.1;
      detection.physical_radius_m = 0.001;
      diagonal(detection.position_covariance_m2, 0.1);
      diagonal(detection.velocity_covariance_m2_s2, 0.1);
      detection.confidence_multiplier = 1.0;
    }
    if (wm_associate_structured_tracks(&request, &certificate, &summary) != 0U) {
      std::abort();
    }
  }
};

void bind_branch(RevalidationFixture &branch,
                 const wm_track_association_pair *pairs,
                 bool crossing_path) {
  branch.updated.q.obstacle_count = 2U;
  branch.updated.q.obstacles[1] = branch.updated.q.obstacles[0];
  for (uint32_t index = 0; index < 2U; ++index) {
    auto &obstacle = branch.updated.q.obstacles[index];
    obstacle.entity_id = pairs[index].entity_id;
    obstacle.obstacle_id = pairs[index].track_id;
    obstacle.observation_identity = pairs[index].detection_id;
    obstacle.hypothesis_id = 1100U + index;
    obstacle.uncertainty_lineage_id = 1200U + index;
    obstacle.center_at_reference_world_m[0] = 5.0 + static_cast<double>(index);
    obstacle.center_at_reference_world_m[1] = 0.0;
    obstacle.velocity_world_m_s[0] = 0.1;
    obstacle.velocity_world_m_s[1] = 0.0;
    obstacle.initial_uncertainty_radius_m = 0.001;
    obstacle.uncertainty_growth_m_s = 0.001;
  }
  if (crossing_path) {
    crossing(branch.updated);
  }
  branch.refresh();
}

struct DecisionFixture {
  AssociationFixture association;
  std::unique_ptr<RevalidationFixture> branches[2];
  wm_ambiguous_identity_branch_request request{};
  wm_ambiguous_identity_branch_certificate certificate{};
  wm_ambiguous_identity_branch_summary summary{};

  DecisionFixture(bool ambiguous, bool disagreement = false)
      : association(ambiguous),
        branches{std::make_unique<RevalidationFixture>(),
                 ambiguous ? std::make_unique<RevalidationFixture>() : nullptr} {
    bind_branch(*branches[0], association.certificate.pairs, false);
    if (ambiguous) {
      bind_branch(*branches[1], association.certificate.runner_up_pairs, disagreement);
    }
    request.struct_size = sizeof(request);
    request.abi_version = WM_AMBIGUOUS_IDENTITY_BRANCH_ABI_VERSION;
    request.analysis_only = 1U;
    request.revision = 1U;
    request.branch_count = ambiguous ? 2U : 1U;
    request.branch_mapping_indices[0] = 0U;
    request.branch_mapping_indices[1] = ambiguous ? 1U : 0U;
    request.evidence_hash = 1301U;
    request.request_id = 1302U;
    request.provenance_hash = 1303U;
    request.sealing_identity = 1304U;
    request.expected_association_request_identity =
        id(&association.request, sizeof(association.request));
    request.expected_association_certificate_identity = association.certificate.certificate_id;
    request.association_request = &association.request;
    request.association_certificate = &association.certificate;
    request.branch_revalidation_requests[0] = &branches[0]->q;
    request.branch_revalidation_requests[1] = ambiguous ? &branches[1]->q : nullptr;
  }
};

bool run(DecisionFixture &fixture) {
  return wm_decide_across_ambiguous_identity_branches(
             &fixture.request, &fixture.certificate, &fixture.summary) == 0U;
}

bool rejects_atomically(DecisionFixture &fixture) {
  const auto old_certificate = fixture.certificate;
  const auto old_summary = fixture.summary;
  return wm_decide_across_ambiguous_identity_branches(
             &fixture.request, &fixture.certificate, &fixture.summary) != 0U &&
         std::memcmp(&old_certificate, &fixture.certificate,
                     sizeof(old_certificate)) == 0 &&
         std::memcmp(&old_summary, &fixture.summary, sizeof(old_summary)) == 0;
}

}  // namespace

#ifndef WM_AMBIGUOUS_IDENTITY_BRANCH_HARNESS_MAIN
#define WM_AMBIGUOUS_IDENTITY_BRANCH_HARNESS_MAIN main
#endif
#define main WM_AMBIGUOUS_IDENTITY_BRANCH_HARNESS_MAIN
int main() {
  auto robust = std::make_unique<DecisionFixture>(true);
  const auto request_before = robust->request;
  if (!run(*robust) || robust->certificate.branch_count != 2U ||
      robust->certificate.result != WM_IDENTITY_BRANCH_ROBUST_PROPOSAL ||
      robust->certificate.robust_decision != WM_START_TIME_DECISION_EXECUTE_NOW ||
      robust->certificate.branch_disagreement != 0U ||
      robust->certificate.identity_truth_selected != 0U ||
      robust->certificate.execution_authorized != 0U ||
      std::memcmp(&request_before, &robust->request, sizeof(request_before)) != 0) {
    return 1;
  }

  auto replay = std::make_unique<DecisionFixture>(true);
  if (!run(*replay) ||
      std::memcmp(&robust->certificate, &replay->certificate,
                  sizeof(robust->certificate)) != 0) {
    return 2;
  }

  auto disagreement = std::make_unique<DecisionFixture>(true, true);
  if (!run(*disagreement) ||
      disagreement->certificate.result != WM_IDENTITY_BRANCH_CONSERVATIVE_REPLAN ||
      disagreement->certificate.robust_decision != WM_START_TIME_DECISION_REPLAN ||
      disagreement->certificate.branch_disagreement != 1U) {
    return 3;
  }

  auto unique = std::make_unique<DecisionFixture>(false);
  wm_observation_driven_schedule_revalidation_certificate direct{};
  wm_observation_driven_schedule_revalidation_summary direct_summary{};
  if (!run(*unique) ||
      wm_revalidate_schedule_with_observation(&unique->branches[0]->q, &direct,
                                               &direct_summary) != 0U ||
      unique->certificate.branch_count != 1U ||
      unique->certificate.branch_decisions[0] != direct.updated_decision ||
      std::memcmp(&unique->certificate.branch_certificates[0], &direct,
                  sizeof(direct)) != 0) {
    return 4;
  }

  auto bad = std::make_unique<DecisionFixture>(true);
  bad->branches[0]->updated.q.obstacles[0].observation_identity ^= 1U;
  bad->branches[0]->refresh();
  if (!rejects_atomically(*bad)) {
    return 5;
  }
  bad = std::make_unique<DecisionFixture>(true);
  bad->request.branch_mapping_indices[1] = 0U;
  if (!rejects_atomically(*bad)) {
    return 6;
  }
  bad = std::make_unique<DecisionFixture>(true);
  bad->association.certificate.certificate_id ^= 1U;
  if (!rejects_atomically(*bad)) {
    return 7;
  }
  bad = std::make_unique<DecisionFixture>(true);
  bad->request.branch_revalidation_requests[1] = nullptr;
  if (!rejects_atomically(*bad)) {
    return 8;
  }
  bad = std::make_unique<DecisionFixture>(true);
  const auto old = bad->certificate;
  if (wm_decide_across_ambiguous_identity_branches(
          &bad->request, &bad->certificate,
          reinterpret_cast<wm_ambiguous_identity_branch_summary *>(
              &bad->certificate)) != 7U ||
      std::memcmp(&old, &bad->certificate, sizeof(old)) != 0) {
    return 9;
  }

  std::printf("ABI255 identity branches: robust=%u disagreement=%u unique=%u\n",
              robust->certificate.robust_decision,
              disagreement->certificate.robust_decision,
              unique->certificate.robust_decision);
  return 0;
}
