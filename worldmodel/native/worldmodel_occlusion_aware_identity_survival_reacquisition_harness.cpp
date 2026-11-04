#define WM_MULTISCAN_IDENTITY_HARNESS_MAIN occlusion_multiscan_embedded_main
#include "worldmodel_multiscan_identity_hypothesis_persistence_harness.cpp"
#undef main

#include "worldmodel_occlusion_aware_identity_survival_reacquisition.h"

#include <array>
#include <cstdio>
#include <memory>

namespace {

wm_tracked_object_observation initial_track(
    const wm_track_association_pair &pair, uint32_t slot) {
  wm_tracked_object_observation track{};
  track.struct_size = sizeof(track);
  track.abi_version = WM_TRACKED_OBJECT_ADAPTER_ABI_VERSION;
  track.position_unit = 1U;
  track.time_unit = 3U;
  track.velocity_unit = 6U;
  track.covariance_semantics = 1U;
  track.observation_id = 30000U + slot;
  track.entity_id = pair.entity_id;
  track.track_id = pair.track_id;
  track.source_id = 31000U + slot;
  track.world_frame_id = 905U;
  track.association_lineage_id = 32000U;
  track.uncertainty_lineage_id = 33000U + slot;
  track.timestamp_s = 11.0;
  track.center_world_m[0] = static_cast<double>(pair.track_index) * 2.0;
  track.velocity_world_m_s[0] = 0.2;
  track.physical_radius_m = 0.1;
  track.position_covariance_m2[0] = 0.04;
  track.position_covariance_m2[4] = 0.04;
  track.position_covariance_m2[8] = 0.04;
  track.velocity_covariance_m2_s2[0] = 0.01;
  track.velocity_covariance_m2_s2[4] = 0.01;
  track.velocity_covariance_m2_s2[8] = 0.01;
  track.confidence_multiplier = 1.0;
  track.required_clearance_m = 0.02;
  return track;
}

struct OcclusionFixture {
  std::array<std::unique_ptr<wm_multi_source_track_fusion_request>,
             WM_OCCLUSION_IDENTITY_MAX_TRACK_RESULTS>
      track_requests{};
  std::array<std::unique_ptr<wm_multi_source_track_fusion_certificate>,
             WM_OCCLUSION_IDENTITY_MAX_TRACK_RESULTS>
      track_certificates{};
  std::array<std::unique_ptr<wm_track_association_request>,
             WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES>
      association_requests{};
  std::array<std::unique_ptr<wm_track_association_certificate>,
             WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES>
      association_certificates{};
  wm_occlusion_identity_request request{};
  wm_occlusion_identity_certificate certificate{};
  wm_occlusion_identity_summary summary{};

  OcclusionFixture(
      const wm_multiscan_identity_hypothesis_certificate &prior,
      double reasoning_time) {
    initialize_common(prior.current_scan_sequence, prior.hypothesis_count,
                      reasoning_time);
    request.update_mode = WM_OCCLUSION_IDENTITY_UPDATE_MISSED;
    request.initial_identity_certificate = &prior;
    request.expected_prior_certificate_identity = prior.certificate_id;
    for (uint32_t parent = 0; parent < prior.hypothesis_count; ++parent) {
      request.parent_hypothesis_ids[parent] =
          prior.hypotheses[parent].hypothesis_id;
      for (uint32_t track = 0; track < prior.hypotheses[parent].pair_count;
           ++track) {
        const uint32_t slot = parent * WM_TRACK_ASSOCIATION_MAX_ITEMS + track;
        bind_dropout(slot, initial_track(prior.hypotheses[parent].pairs[track], slot),
                     prior.hypotheses[parent].association_certificate_id, 11.0,
                     reasoning_time);
        ++request.track_evidence_count;
      }
    }
  }

  OcclusionFixture(const wm_occlusion_identity_certificate &prior,
                   double reasoning_time, bool reacquire) {
    initialize_common(prior.current_scan_sequence, prior.hypothesis_count,
                      reasoning_time);
    request.update_mode = reacquire
                              ? WM_OCCLUSION_IDENTITY_UPDATE_REACQUIRE
                              : WM_OCCLUSION_IDENTITY_UPDATE_MISSED;
    request.prior_occlusion_certificate = &prior;
    request.expected_prior_certificate_identity = prior.certificate_id;
    request.association_branch_count = reacquire ? prior.hypothesis_count : 0U;
    for (uint32_t parent = 0; parent < prior.hypothesis_count; ++parent) {
      const auto &hypothesis = prior.hypotheses[parent];
      request.parent_hypothesis_ids[parent] = hypothesis.hypothesis_id;
      if (reacquire) {
        if (hypothesis.state != WM_OCCLUSION_IDENTITY_RETIRED) {
          bind_reacquisition(parent, hypothesis, reasoning_time);
        }
      } else {
        for (uint32_t track = 0; track < hypothesis.pair_count; ++track) {
          const uint32_t slot = parent * WM_TRACK_ASSOCIATION_MAX_ITEMS + track;
          bind_dropout(slot, hypothesis.tracks[track], hypothesis.evidence_identity,
                       hypothesis.last_fresh_time_s, reasoning_time);
          ++request.track_evidence_count;
        }
      }
    }
  }

  void initialize_common(uint32_t prior_scan, uint32_t count,
                         double reasoning_time) {
    request.struct_size = sizeof(request);
    request.abi_version = WM_OCCLUSION_IDENTITY_ABI_VERSION;
    request.analysis_only = 1U;
    request.revision = 1U;
    request.prior_scan_sequence = prior_scan;
    request.current_scan_sequence = prior_scan + 1U;
    request.prior_hypothesis_count = count;
    request.maximum_retained_hypotheses =
        WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES;
    request.evidence_hash = 34001U + prior_scan;
    request.request_id = 34011U + prior_scan;
    request.provenance_hash = 34021U + prior_scan;
    request.sealing_identity = 34031U + prior_scan;
    request.world_frame_id = 905U;
    request.environment_snapshot_id = 35000U + prior_scan;
    request.prediction_epoch_id = 36000U + prior_scan;
    request.reasoning_time_s = reasoning_time;
    request.retention_cost_margin = 1.0;
  }

  void bind_dropout(uint32_t slot, const wm_tracked_object_observation &prior,
                    uint64_t association_evidence_id, double last_fresh_time,
                    double reasoning_time) {
    track_requests[slot] =
        std::make_unique<wm_multi_source_track_fusion_request>();
    track_certificates[slot] =
        std::make_unique<wm_multi_source_track_fusion_certificate>();
    auto &track_request = *track_requests[slot];
    track_request.struct_size = sizeof(track_request);
    track_request.abi_version = WM_MULTI_SOURCE_TRACK_FUSION_ABI_VERSION;
    track_request.analysis_only = 1U;
    track_request.revision = 1U;
    track_request.has_prior = 1U;
    track_request.evidence_hash = 37000U + slot;
    track_request.request_id = 37100U + slot;
    track_request.provenance_hash = 37200U + slot;
    track_request.sealing_identity = 37300U + slot;
    track_request.world_frame_id = request.world_frame_id;
    track_request.environment_snapshot_id = request.environment_snapshot_id;
    track_request.prediction_epoch_id = request.prediction_epoch_id;
    track_request.association_evidence_id = association_evidence_id;
    track_request.reasoning_time_s = reasoning_time;
    track_request.maximum_observation_age_s = 20.0;
    track_request.maximum_dropout_age_s = 2.0;
    track_request.retirement_age_s = 5.0;
    track_request.covariance_floor = 1e-9;
    track_request.disagreement_scale = 1.0;
    track_request.prior = prior;
    track_request.prior_last_fresh_time_s = last_fresh_time;
    wm_multi_source_track_fusion_summary track_summary{};
    if (wm_fuse_and_persist_tracked_object_observations(
            &track_request, track_certificates[slot].get(), &track_summary) != 0U) {
      std::abort();
    }
    request.expected_track_request_identities[slot] =
        id(&track_request, sizeof(track_request));
    request.expected_track_certificate_identities[slot] =
        track_certificates[slot]->certificate_id;
    request.track_requests[slot] = &track_request;
    request.track_certificates[slot] = track_certificates[slot].get();
  }

  void bind_reacquisition(uint32_t slot,
                          const wm_occlusion_identity_hypothesis &parent,
                          double reasoning_time) {
    association_requests[slot] =
        std::make_unique<wm_track_association_request>();
    association_certificates[slot] =
        std::make_unique<wm_track_association_certificate>();
    auto &association = *association_requests[slot];
    association.struct_size = sizeof(association);
    association.abi_version = WM_TRACK_ASSOCIATION_ABI_VERSION;
    association.analysis_only = 1U;
    association.revision = 1U;
    association.track_count = parent.pair_count;
    association.detection_count = parent.pair_count;
    association.evidence_hash = 38000U + slot;
    association.request_id = 38100U + slot;
    association.provenance_hash = 38200U + slot;
    association.sealing_identity = 38300U + slot;
    association.world_frame_id = request.world_frame_id;
    association.environment_snapshot_id = request.environment_snapshot_id;
    association.prediction_epoch_id = request.prediction_epoch_id;
    association.reasoning_time_s = reasoning_time;
    association.maximum_age_s = 20.0;
    association.mahalanobis_gate = 100.0;
    association.ambiguity_margin = 0.1;
    association.maximum_radius_difference_m = 0.2;
    association.covariance_floor = 1e-9;
    for (uint32_t track = 0; track < parent.pair_count; ++track) {
      association.tracks[track].struct_size = sizeof(association.tracks[track]);
      association.tracks[track].abi_version = WM_TRACK_ASSOCIATION_ABI_VERSION;
      association.tracks[track].physical_class = 1U;
      association.tracks[track].predicted = parent.tracks[track];
      auto &detection = association.detections[track];
      detection.struct_size = sizeof(detection);
      detection.abi_version = WM_TRACK_ASSOCIATION_ABI_VERSION;
      detection.position_unit = 1U;
      detection.time_unit = 3U;
      detection.velocity_unit = 6U;
      detection.covariance_semantics = 1U;
      detection.physical_class = 1U;
      detection.detection_id = 39000U + slot * 10U + track;
      detection.source_id = 40000U + slot * 10U + track;
      detection.world_frame_id = request.world_frame_id;
      detection.uncertainty_lineage_id = 41000U + slot * 10U + track;
      detection.timestamp_s = reasoning_time;
      std::memcpy(detection.center_world_m, parent.tracks[track].center_world_m,
                  sizeof(detection.center_world_m));
      std::memcpy(detection.velocity_world_m_s,
                  parent.tracks[track].velocity_world_m_s,
                  sizeof(detection.velocity_world_m_s));
      detection.center_world_m[0] += 0.001 * static_cast<double>(track + 1U);
      detection.physical_radius_m = parent.tracks[track].physical_radius_m;
      std::memcpy(detection.position_covariance_m2,
                  parent.tracks[track].position_covariance_m2,
                  sizeof(detection.position_covariance_m2));
      std::memcpy(detection.velocity_covariance_m2_s2,
                  parent.tracks[track].velocity_covariance_m2_s2,
                  sizeof(detection.velocity_covariance_m2_s2));
      detection.confidence_multiplier = 1.0;
      detection.required_clearance_m = parent.tracks[track].required_clearance_m;
    }
    wm_track_association_summary association_summary{};
    if (wm_associate_structured_tracks(
            &association, association_certificates[slot].get(),
            &association_summary) != 0U) {
      std::abort();
    }
    request.expected_association_request_identities[slot] =
        id(&association, sizeof(association));
    request.expected_association_certificate_identities[slot] =
        association_certificates[slot]->certificate_id;
    request.association_requests[slot] = &association;
    request.association_certificates[slot] =
        association_certificates[slot].get();
  }
};

bool run_occlusion(OcclusionFixture &fixture) {
  return wm_update_occlusion_aware_identity_histories(
             &fixture.request, &fixture.certificate, &fixture.summary) == 0U;
}

bool rejects_atomically(OcclusionFixture &fixture) {
  const auto old_certificate = fixture.certificate;
  const auto old_summary = fixture.summary;
  return wm_update_occlusion_aware_identity_histories(
             &fixture.request, &fixture.certificate, &fixture.summary) != 0U &&
         std::memcmp(&old_certificate, &fixture.certificate,
                     sizeof(old_certificate)) == 0 &&
         std::memcmp(&old_summary, &fixture.summary, sizeof(old_summary)) == 0;
}

}  // namespace

#ifndef WM_OCCLUSION_IDENTITY_HARNESS_MAIN
#define WM_OCCLUSION_IDENTITY_HARNESS_MAIN main
#endif
#define main WM_OCCLUSION_IDENTITY_HARNESS_MAIN
int main() {
  auto identity_prior = std::make_unique<PersistenceFixture>(true);
  if (!run_persistence(*identity_prior)) {
    return 1;
  }
  const auto identity_before = identity_prior->certificate;

  auto predicted =
      std::make_unique<OcclusionFixture>(identity_prior->certificate, 12.0);
  if (!run_occlusion(*predicted) || predicted->certificate.hypothesis_count != 2U ||
      predicted->certificate.predicted_count != 2U ||
      predicted->certificate.fresh_observation_used != 0U ||
      predicted->certificate.observation_receipt_fabricated != 0U ||
      predicted->certificate.identity_truth_selected != 0U ||
      predicted->certificate.execution_authorized != 0U ||
      std::memcmp(&identity_before, &identity_prior->certificate,
                  sizeof(identity_before)) != 0) {
    return 2;
  }

  auto replay =
      std::make_unique<OcclusionFixture>(identity_prior->certificate, 12.0);
  if (!run_occlusion(*replay) ||
      std::memcmp(&predicted->certificate, &replay->certificate,
                  sizeof(predicted->certificate)) != 0) {
    return 3;
  }

  auto repeated =
      std::make_unique<OcclusionFixture>(predicted->certificate, 13.0, false);
  if (!run_occlusion(*repeated) || repeated->certificate.predicted_count != 2U ||
      repeated->certificate.hypotheses[0].missed_scan_count != 2U) {
    return 4;
  }

  auto stale =
      std::make_unique<OcclusionFixture>(predicted->certificate, 14.0, false);
  if (!run_occlusion(*stale) || stale->certificate.stale_count != 2U ||
      stale->certificate.predicted_count != 0U) {
    return 5;
  }

  auto retired =
      std::make_unique<OcclusionFixture>(predicted->certificate, 17.0, false);
  if (!run_occlusion(*retired) || retired->certificate.retired_count != 2U ||
      retired->certificate.active_count != 0U) {
    return 6;
  }

  auto reacquired =
      std::make_unique<OcclusionFixture>(predicted->certificate, 13.0, true);
  if (!run_occlusion(*reacquired) ||
      reacquired->certificate.hypothesis_count != 2U ||
      reacquired->certificate.active_count != 2U ||
      reacquired->certificate.fresh_observation_used != 1U ||
      reacquired->certificate.hypotheses[0].state !=
          WM_OCCLUSION_IDENTITY_OBSERVED ||
      reacquired->certificate.hypotheses[0].age_since_fresh_s != 0.0 ||
      reacquired->certificate.observation_receipt_fabricated != 0U) {
    return 7;
  }

  /* Prove that ambiguity created during reacquisition remains a causal branch
     set that ABI255 can evaluate conservatively, rather than being collapsed
     to an invented identity truth inside ABI257. */
  auto unique_identity_prior = std::make_unique<PersistenceFixture>(false);
  if (!run_persistence(*unique_identity_prior)) {
    return 8;
  }
  auto unique_predicted = std::make_unique<OcclusionFixture>(
      unique_identity_prior->certificate, 12.0);
  if (!run_occlusion(*unique_predicted) ||
      unique_predicted->certificate.hypothesis_count != 1U) {
    return 9;
  }
  auto ambiguous_reacquisition = std::make_unique<OcclusionFixture>(
      unique_predicted->certificate, 13.0, true);
  auto &ambiguous_request = *ambiguous_reacquisition->association_requests[0];
  const double midpoint =
      0.5 * (ambiguous_request.tracks[0].predicted.center_world_m[0] +
             ambiguous_request.tracks[1].predicted.center_world_m[0]);
  ambiguous_request.ambiguity_margin = 100.0;
  ambiguous_request.detections[0].center_world_m[0] = midpoint;
  ambiguous_request.detections[1].center_world_m[0] = midpoint;
  wm_track_association_summary ambiguous_association_summary{};
  *ambiguous_reacquisition->association_certificates[0] = {};
  if (wm_associate_structured_tracks(
          &ambiguous_request,
          ambiguous_reacquisition->association_certificates[0].get(),
          &ambiguous_association_summary) != 0U) {
    return 10;
  }
  ambiguous_reacquisition->request
      .expected_association_request_identities[0] =
      id(&ambiguous_request, sizeof(ambiguous_request));
  ambiguous_reacquisition->request
      .expected_association_certificate_identities[0] =
      ambiguous_reacquisition->association_certificates[0]->certificate_id;
  if (!run_occlusion(*ambiguous_reacquisition) ||
      ambiguous_reacquisition->certificate.hypothesis_count != 2U ||
      ambiguous_reacquisition->certificate.ambiguity_retained != 1U ||
      ambiguous_reacquisition->certificate.identity_truth_selected != 0U) {
    return 11;
  }

  auto decision_branch0 = std::make_unique<RevalidationFixture>();
  auto decision_branch1 = std::make_unique<RevalidationFixture>();
  const auto &ambiguous_certificate =
      *ambiguous_reacquisition->association_certificates[0];
  bind_branch(*decision_branch0, ambiguous_certificate.pairs, false);
  bind_branch(*decision_branch1, ambiguous_certificate.runner_up_pairs, false);
  wm_ambiguous_identity_branch_request decision_request{};
  decision_request.struct_size = sizeof(decision_request);
  decision_request.abi_version = WM_AMBIGUOUS_IDENTITY_BRANCH_ABI_VERSION;
  decision_request.analysis_only = 1U;
  decision_request.revision = 1U;
  decision_request.branch_count = 2U;
  decision_request.branch_mapping_indices[0] = 0U;
  decision_request.branch_mapping_indices[1] = 1U;
  decision_request.evidence_hash = 42001U;
  decision_request.request_id = 42002U;
  decision_request.provenance_hash = 42003U;
  decision_request.sealing_identity = 42004U;
  decision_request.expected_association_request_identity =
      id(&ambiguous_request, sizeof(ambiguous_request));
  decision_request.expected_association_certificate_identity =
      ambiguous_certificate.certificate_id;
  decision_request.association_request = &ambiguous_request;
  decision_request.association_certificate = &ambiguous_certificate;
  decision_request.branch_revalidation_requests[0] = &decision_branch0->q;
  decision_request.branch_revalidation_requests[1] = &decision_branch1->q;
  wm_ambiguous_identity_branch_certificate decision_certificate{};
  wm_ambiguous_identity_branch_summary decision_summary{};
  if (wm_decide_across_ambiguous_identity_branches(
          &decision_request, &decision_certificate, &decision_summary) != 0U ||
      decision_certificate.branch_count != 2U ||
      decision_certificate.result != WM_IDENTITY_BRANCH_ROBUST_PROPOSAL ||
      decision_certificate.identity_truth_selected != 0U ||
      decision_certificate.execution_authorized != 0U) {
    return 12;
  }

  auto retired_reacquisition =
      std::make_unique<OcclusionFixture>(retired->certificate, 18.0, true);
  if (!rejects_atomically(*retired_reacquisition)) {
    return 13;
  }

  auto bad =
      std::make_unique<OcclusionFixture>(identity_prior->certificate, 12.0);
  bad->request.current_scan_sequence += 1U;
  if (!rejects_atomically(*bad)) {
    return 14;
  }
  bad = std::make_unique<OcclusionFixture>(identity_prior->certificate, 12.0);
  bad->track_certificates[0]->certificate_id ^= 1U;
  if (!rejects_atomically(*bad)) {
    return 15;
  }
  auto stale_reacquisition =
      std::make_unique<OcclusionFixture>(predicted->certificate, 13.0, true);
  stale_reacquisition->association_requests[0]->detections[0].timestamp_s = 12.0;
  wm_track_association_summary stale_summary{};
  *stale_reacquisition->association_certificates[0] = {};
  wm_associate_structured_tracks(
      stale_reacquisition->association_requests[0].get(),
      stale_reacquisition->association_certificates[0].get(), &stale_summary);
  stale_reacquisition->request.expected_association_request_identities[0] =
      id(stale_reacquisition->association_requests[0].get(),
         sizeof(wm_track_association_request));
  stale_reacquisition->request.expected_association_certificate_identities[0] =
      stale_reacquisition->association_certificates[0]->certificate_id;
  if (!rejects_atomically(*stale_reacquisition)) {
    return 16;
  }
  bad = std::make_unique<OcclusionFixture>(identity_prior->certificate, 12.0);
  const auto old = bad->certificate;
  if (wm_update_occlusion_aware_identity_histories(
          &bad->request, &bad->certificate,
          reinterpret_cast<wm_occlusion_identity_summary *>(&bad->certificate)) !=
          7U ||
      std::memcmp(&old, &bad->certificate, sizeof(old)) != 0) {
    return 17;
  }

  std::printf("ABI257 occlusion: predicted=%u stale=%u retired=%u reacquired=%u\n",
              predicted->certificate.predicted_count,
              stale->certificate.stale_count, retired->certificate.retired_count,
              reacquired->certificate.active_count);
  return 0;
}
