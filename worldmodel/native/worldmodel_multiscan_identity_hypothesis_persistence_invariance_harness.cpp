#define WM_MULTISCAN_IDENTITY_HARNESS_MAIN multiscan_identity_integration_embedded_main
#include "worldmodel_multiscan_identity_hypothesis_persistence_harness.cpp"
#undef main

#include <algorithm>
#include <array>
#include <cmath>
#include <utility>

namespace {

using semantic_hypothesis = std::array<uint64_t, 12>;
using semantic_set =
    std::array<semantic_hypothesis, WM_MULTISCAN_IDENTITY_MAX_HYPOTHESES>;

semantic_set semantics(
    const wm_multiscan_identity_hypothesis_certificate &certificate) {
  semantic_set result{};
  for (uint32_t hypothesis = 0; hypothesis < certificate.hypothesis_count;
       ++hypothesis) {
    for (uint32_t pair = 0;
         pair < certificate.hypotheses[hypothesis].pair_count; ++pair) {
      result[hypothesis][pair * 3U] =
          certificate.hypotheses[hypothesis].pairs[pair].entity_id;
      result[hypothesis][pair * 3U + 1U] =
          certificate.hypotheses[hypothesis].pairs[pair].track_id;
      result[hypothesis][pair * 3U + 2U] =
          certificate.hypotheses[hypothesis].pairs[pair].detection_id;
    }
  }
  std::sort(result.begin(), result.begin() + certificate.hypothesis_count);
  return result;
}

void rebind(PersistenceFixture &fixture, uint32_t index) {
  rerun_association(*fixture.associations[index]);
  fixture.bind_association(index, fixture.request.parent_hypothesis_ids[index]);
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

}  // namespace

int main() {
  auto base = std::make_unique<PersistenceFixture>(true);
  if (!run_persistence(*base) || base->certificate.hypothesis_count != 2U) {
    return 1;
  }
  const auto base_semantics = semantics(base->certificate);

  auto detection_order = std::make_unique<PersistenceFixture>(true);
  std::swap(detection_order->associations[0]->request.detections[0],
            detection_order->associations[0]->request.detections[1]);
  rebind(*detection_order, 0U);
  if (!run_persistence(*detection_order) ||
      semantics(detection_order->certificate) != base_semantics) {
    return 2;
  }

  auto shifted = std::make_unique<PersistenceFixture>(true);
  shifted->associations[0]->request.reasoning_time_s += 100.0;
  for (uint32_t index = 0; index < 2U; ++index) {
    shifted->associations[0]->request.tracks[index].predicted.timestamp_s += 100.0;
    shifted->associations[0]->request.detections[index].timestamp_s += 100.0;
  }
  shifted->request.reasoning_time_s += 100.0;
  rebind(*shifted, 0U);
  if (!run_persistence(*shifted) ||
      semantics(shifted->certificate) != base_semantics ||
      std::fabs(shifted->certificate.best_cumulative_cost -
                base->certificate.best_cumulative_cost) > 1e-9) {
    return 3;
  }

  auto rotated = std::make_unique<PersistenceFixture>(true);
  for (uint32_t index = 0; index < 2U; ++index) {
    auto &track = rotated->associations[0]->request.tracks[index].predicted;
    auto &detection = rotated->associations[0]->request.detections[index];
    rotate_vector(track.center_world_m);
    rotate_vector(track.velocity_world_m_s);
    rotate_covariance(track.position_covariance_m2);
    rotate_covariance(track.velocity_covariance_m2_s2);
    rotate_vector(detection.center_world_m);
    rotate_vector(detection.velocity_world_m_s);
    rotate_covariance(detection.position_covariance_m2);
    rotate_covariance(detection.velocity_covariance_m2_s2);
  }
  rebind(*rotated, 0U);
  if (!run_persistence(*rotated) ||
      semantics(rotated->certificate) != base_semantics ||
      std::fabs(rotated->certificate.best_cumulative_cost -
                base->certificate.best_cumulative_cost) > 1e-9) {
    return 4;
  }

  auto wider = std::make_unique<PersistenceFixture>(true);
  for (uint32_t item = 0; item < 2U; ++item) {
    for (uint32_t diagonal_index : {0U, 4U, 8U}) {
      wider->associations[0]
          ->request.tracks[item]
          .predicted.position_covariance_m2[diagonal_index] *= 100.0;
      wider->associations[0]
          ->request.detections[item]
          .position_covariance_m2[diagonal_index] *= 100.0;
    }
  }
  rebind(*wider, 0U);
  if (!run_persistence(*wider) || wider->certificate.hypothesis_count < 2U ||
      wider->certificate.identity_truth_selected != 0U ||
      wider->certificate.association_correctness_proven != 0U ||
      wider->certificate.execution_authorized != 0U) {
    return 5;
  }

  auto prior = std::make_unique<PersistenceFixture>(true);
  if (!run_persistence(*prior)) {
    return 6;
  }
  auto ordered =
      std::make_unique<PersistenceFixture>(prior->certificate, true);
  auto permuted =
      std::make_unique<PersistenceFixture>(prior->certificate, true);
  if (!run_persistence(*ordered)) {
    return 7;
  }
  std::swap(permuted->request.parent_hypothesis_ids[0],
            permuted->request.parent_hypothesis_ids[1]);
  std::swap(permuted->request.expected_association_request_identities[0],
            permuted->request.expected_association_request_identities[1]);
  std::swap(permuted->request.expected_association_certificate_identities[0],
            permuted->request.expected_association_certificate_identities[1]);
  std::swap(permuted->request.association_requests[0],
            permuted->request.association_requests[1]);
  std::swap(permuted->request.association_certificates[0],
            permuted->request.association_certificates[1]);
  if (!run_persistence(*permuted) ||
      semantics(permuted->certificate) != semantics(ordered->certificate) ||
      std::memcmp(permuted->certificate.hypotheses,
                  ordered->certificate.hypotheses,
                  sizeof(ordered->certificate.hypotheses)) != 0) {
    return 8;
  }

  std::printf("ABI256 scan/branch/detection/time/frame invariance and uncertainty non-authority pass\n");
  return 0;
}
