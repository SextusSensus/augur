#define WM_OCCLUSION_IDENTITY_HARNESS_MAIN occlusion_identity_integration_embedded_main
#include "worldmodel_occlusion_aware_identity_survival_reacquisition_harness.cpp"
#undef main

#include <algorithm>
#include <array>
#include <cmath>
#include <utility>

namespace {

using semantic_history = std::array<uint64_t, 12>;
using semantic_histories =
    std::array<semantic_history, WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES>;

semantic_histories semantics(const wm_occlusion_identity_certificate &certificate) {
  semantic_histories result{};
  for (uint32_t history = 0; history < certificate.hypothesis_count; ++history) {
    result[history][0] = certificate.hypotheses[history].state;
    for (uint32_t pair = 0; pair < certificate.hypotheses[history].pair_count;
         ++pair) {
      result[history][1U + pair * 3U] =
          certificate.hypotheses[history].pairs[pair].entity_id;
      result[history][2U + pair * 3U] =
          certificate.hypotheses[history].pairs[pair].track_id;
      result[history][3U + pair * 3U] =
          certificate.hypotheses[history].pairs[pair].detection_id;
    }
  }
  std::sort(result.begin(), result.begin() + certificate.hypothesis_count);
  return result;
}

void rerun_track(OcclusionFixture &fixture, uint32_t slot) {
  *fixture.track_certificates[slot] = {};
  wm_multi_source_track_fusion_summary summary{};
  if (wm_fuse_and_persist_tracked_object_observations(
          fixture.track_requests[slot].get(),
          fixture.track_certificates[slot].get(), &summary) != 0U) {
    std::abort();
  }
  fixture.request.expected_track_request_identities[slot] =
      id(fixture.track_requests[slot].get(),
         sizeof(wm_multi_source_track_fusion_request));
  fixture.request.expected_track_certificate_identities[slot] =
      fixture.track_certificates[slot]->certificate_id;
}

void rerun_association(OcclusionFixture &fixture, uint32_t slot) {
  *fixture.association_certificates[slot] = {};
  wm_track_association_summary summary{};
  if (wm_associate_structured_tracks(fixture.association_requests[slot].get(),
                                     fixture.association_certificates[slot].get(),
                                     &summary) != 0U) {
    std::abort();
  }
  fixture.request.expected_association_request_identities[slot] =
      id(fixture.association_requests[slot].get(),
         sizeof(wm_track_association_request));
  fixture.request.expected_association_certificate_identities[slot] =
      fixture.association_certificates[slot]->certificate_id;
}

void rotate_vector(double vector[3]) {
  const double x = vector[0];
  const double y = vector[1];
  vector[0] = -y;
  vector[1] = x;
}

void rotate_covariance(double covariance[9]) {
  double rotated[9]{};
  rotated[0] = covariance[4];
  rotated[1] = -covariance[3];
  rotated[2] = -covariance[5];
  rotated[3] = -covariance[1];
  rotated[4] = covariance[0];
  rotated[5] = covariance[2];
  rotated[6] = -covariance[7];
  rotated[7] = covariance[6];
  rotated[8] = covariance[8];
  std::memcpy(covariance, rotated, sizeof(rotated));
}

double covariance_trace(const wm_tracked_object_observation &track) {
  return track.position_covariance_m2[0] + track.position_covariance_m2[4] +
         track.position_covariance_m2[8];
}

}  // namespace

int main() {
  auto identity_prior = std::make_unique<PersistenceFixture>(true);
  if (!run_persistence(*identity_prior)) {
    return 1;
  }
  auto base =
      std::make_unique<OcclusionFixture>(identity_prior->certificate, 12.0);
  if (!run_occlusion(*base)) {
    return 2;
  }
  const auto base_semantics = semantics(base->certificate);

  auto parent_order =
      std::make_unique<OcclusionFixture>(identity_prior->certificate, 12.0);
  std::swap(parent_order->request.parent_hypothesis_ids[0],
            parent_order->request.parent_hypothesis_ids[1]);
  for (uint32_t track = 0; track < WM_TRACK_ASSOCIATION_MAX_ITEMS; ++track) {
    const uint32_t left = track;
    const uint32_t right = WM_TRACK_ASSOCIATION_MAX_ITEMS + track;
    std::swap(parent_order->request.expected_track_request_identities[left],
              parent_order->request.expected_track_request_identities[right]);
    std::swap(parent_order->request.expected_track_certificate_identities[left],
              parent_order->request.expected_track_certificate_identities[right]);
    std::swap(parent_order->request.track_requests[left],
              parent_order->request.track_requests[right]);
    std::swap(parent_order->request.track_certificates[left],
              parent_order->request.track_certificates[right]);
  }
  if (!run_occlusion(*parent_order) ||
      semantics(parent_order->certificate) != base_semantics) {
    return 3;
  }

  auto shifted =
      std::make_unique<OcclusionFixture>(identity_prior->certificate, 12.0);
  shifted->request.reasoning_time_s += 100.0;
  for (uint32_t parent = 0; parent < 2U; ++parent) {
    for (uint32_t track = 0; track < 2U; ++track) {
      const uint32_t slot = parent * WM_TRACK_ASSOCIATION_MAX_ITEMS + track;
      shifted->track_requests[slot]->reasoning_time_s += 100.0;
      shifted->track_requests[slot]->prior.timestamp_s += 100.0;
      shifted->track_requests[slot]->prior_last_fresh_time_s += 100.0;
      rerun_track(*shifted, slot);
    }
  }
  if (!run_occlusion(*shifted) || shifted->certificate.predicted_count != 2U ||
      std::fabs(shifted->certificate.hypotheses[0].age_since_fresh_s -
                base->certificate.hypotheses[0].age_since_fresh_s) > 1e-12) {
    return 4;
  }

  auto rotated =
      std::make_unique<OcclusionFixture>(identity_prior->certificate, 12.0);
  for (uint32_t parent = 0; parent < 2U; ++parent) {
    for (uint32_t track = 0; track < 2U; ++track) {
      const uint32_t slot = parent * WM_TRACK_ASSOCIATION_MAX_ITEMS + track;
      auto &observation = rotated->track_requests[slot]->prior;
      rotate_vector(observation.center_world_m);
      rotate_vector(observation.velocity_world_m_s);
      rotate_covariance(observation.position_covariance_m2);
      rotate_covariance(observation.velocity_covariance_m2_s2);
      rerun_track(*rotated, slot);
    }
  }
  if (!run_occlusion(*rotated) ||
      std::fabs(covariance_trace(rotated->certificate.hypotheses[0].tracks[0]) -
                covariance_trace(base->certificate.hypotheses[0].tracks[0])) >
          1e-12) {
    return 5;
  }

  auto uncertain =
      std::make_unique<OcclusionFixture>(identity_prior->certificate, 12.0);
  for (uint32_t parent = 0; parent < 2U; ++parent) {
    for (uint32_t track = 0; track < 2U; ++track) {
      const uint32_t slot = parent * WM_TRACK_ASSOCIATION_MAX_ITEMS + track;
      auto &observation = uncertain->track_requests[slot]->prior;
      observation.velocity_covariance_m2_s2[0] *= 4.0;
      observation.velocity_covariance_m2_s2[4] *= 4.0;
      observation.velocity_covariance_m2_s2[8] *= 4.0;
      rerun_track(*uncertain, slot);
    }
  }
  if (!run_occlusion(*uncertain) ||
      covariance_trace(uncertain->certificate.hypotheses[0].tracks[0]) <
          covariance_trace(base->certificate.hypotheses[0].tracks[0]) ||
      uncertain->certificate.identity_truth_selected != 0U ||
      uncertain->certificate.execution_authorized != 0U) {
    return 6;
  }

  auto predicted =
      std::make_unique<OcclusionFixture>(identity_prior->certificate, 12.0);
  if (!run_occlusion(*predicted)) {
    return 7;
  }
  auto reacquired =
      std::make_unique<OcclusionFixture>(predicted->certificate, 13.0, true);
  if (!run_occlusion(*reacquired)) {
    return 8;
  }
  const auto reacquired_semantics = semantics(reacquired->certificate);
  auto detection_order =
      std::make_unique<OcclusionFixture>(predicted->certificate, 13.0, true);
  for (uint32_t branch = 0; branch < 2U; ++branch) {
    std::swap(detection_order->association_requests[branch]->detections[0],
              detection_order->association_requests[branch]->detections[1]);
    rerun_association(*detection_order, branch);
  }
  if (!run_occlusion(*detection_order) ||
      semantics(detection_order->certificate) != reacquired_semantics) {
    return 9;
  }

  std::printf("ABI257 parent/detection/time/frame invariance and uncertainty monotonicity pass\n");
  return 0;
}
