#define WM_AMBIGUOUS_IDENTITY_BRANCH_HARNESS_MAIN ambiguous_identity_branch_integration_embedded_main
#include "worldmodel_ambiguous_identity_causal_branch_decision_harness.cpp"
#undef main

#include <cmath>
#include <utility>

namespace {

void refresh_association(DecisionFixture &fixture) {
  fixture.association.certificate = {};
  fixture.association.summary = {};
  if (wm_associate_structured_tracks(&fixture.association.request,
                                     &fixture.association.certificate,
                                     &fixture.association.summary) != 0U) {
    std::abort();
  }
  fixture.request.expected_association_request_identity =
      id(&fixture.association.request, sizeof(fixture.association.request));
  fixture.request.expected_association_certificate_identity =
      fixture.association.certificate.certificate_id;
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

void rotate_obstacle(wm_moving_sphere_hypothesis &obstacle) {
  rotate_vector(obstacle.center_at_reference_world_m);
  rotate_vector(obstacle.velocity_world_m_s);
}

void rotate_moving_fixture(MovingFixture &moving) {
  auto &path = moving.dynamic.collision.path;
  path.s.translation_delta_world_m[0] = 0.0;
  path.s.translation_delta_world_m[1] = 0.2;
  for (uint32_t index = 0; index < 4U; ++index) {
    auto &contact = path.s.base_force_template.contacts[index];
    rotate_vector(contact.point_world_m);
    rotate_vector(contact.inward_normal_world);
    rotate_vector(contact.tangent_direction_world);
  }
  for (uint32_t candidate = 0; candidate < 3U; ++candidate) {
    for (uint32_t node = 0; node < 8U; ++node) {
      path.vq.models[candidate][node].spatial_jacobian_world[0] = 0.0;
      path.vq.models[candidate][node].spatial_jacobian_world[1] = 1.0;
    }
  }
  path.q.joints[0].space_screw_model[3] = 0.0;
  path.q.joints[0].space_screw_model[4] = 1.0;
  path.resynthesize();
  rotate_obstacle(moving.q.obstacles[0]);
}

}  // namespace

int main() {
  auto base = std::make_unique<DecisionFixture>(true);
  if (!run(*base) ||
      base->certificate.result != WM_IDENTITY_BRANCH_ROBUST_PROPOSAL) {
    return 1;
  }

  auto permuted = std::make_unique<DecisionFixture>(true);
  std::swap(permuted->request.branch_mapping_indices[0],
            permuted->request.branch_mapping_indices[1]);
  std::swap(permuted->request.branch_revalidation_requests[0],
            permuted->request.branch_revalidation_requests[1]);
  if (!run(*permuted) || permuted->certificate.result != base->certificate.result ||
      permuted->certificate.robust_decision != base->certificate.robust_decision) {
    return 2;
  }

  auto shifted = std::make_unique<DecisionFixture>(true);
  shifted->association.request.reasoning_time_s += 100.0;
  for (uint32_t index = 0; index < 2U; ++index) {
    shifted->association.request.tracks[index].predicted.timestamp_s += 100.0;
    shifted->association.request.detections[index].timestamp_s += 100.0;
    auto &branch = *shifted->branches[index];
    branch.prior.moving.q.time_origin_s += 100.0;
    branch.prior.moving.q.observation_time_s += 100.0;
    branch.prior.moving.q.obstacles[0].reference_time_s += 100.0;
    branch.updated.q.time_origin_s += 100.0;
    branch.updated.q.observation_time_s += 100.0;
    for (uint32_t obstacle = 0; obstacle < branch.updated.q.obstacle_count;
         ++obstacle) {
      branch.updated.q.obstacles[obstacle].reference_time_s += 100.0;
    }
    branch.q.revalidation_time_s += 100.0;
    branch.refresh();
  }
  refresh_association(*shifted);
  if (!run(*shifted) || shifted->certificate.result != base->certificate.result ||
      shifted->certificate.robust_decision != base->certificate.robust_decision) {
    return 3;
  }

  auto rotated = std::make_unique<DecisionFixture>(true);
  for (uint32_t index = 0; index < 2U; ++index) {
    auto &track = rotated->association.request.tracks[index].predicted;
    auto &detection = rotated->association.request.detections[index];
    rotate_vector(track.center_world_m);
    rotate_vector(track.velocity_world_m_s);
    rotate_covariance(track.position_covariance_m2);
    rotate_covariance(track.velocity_covariance_m2_s2);
    rotate_vector(detection.center_world_m);
    rotate_vector(detection.velocity_world_m_s);
    rotate_covariance(detection.position_covariance_m2);
    rotate_covariance(detection.velocity_covariance_m2_s2);
    auto &branch = *rotated->branches[index];
    rotate_moving_fixture(branch.prior.moving);
    rotate_moving_fixture(branch.updated);
    rotate_obstacle(branch.updated.q.obstacles[1]);
    branch.refresh();
  }
  refresh_association(*rotated);
  if (!run(*rotated) || rotated->certificate.result != base->certificate.result ||
      rotated->certificate.robust_decision != base->certificate.robust_decision) {
    return 4;
  }

  auto uncertain = std::make_unique<DecisionFixture>(true);
  uncertain->branches[1]->updated.q.obstacles[0].center_at_reference_world_m[0] = 1.0;
  uncertain->branches[1]->updated.q.obstacles[0].velocity_world_m_s[0] = 0.0;
  uncertain->branches[1]->updated.q.obstacles[0].initial_uncertainty_radius_m = 10.0;
  uncertain->branches[1]->updated.q.obstacles[0].uncertainty_growth_m_s = 0.0;
  uncertain->branches[1]->refresh();
  if (!run(*uncertain) ||
      uncertain->certificate.result != WM_IDENTITY_BRANCH_CONSERVATIVE_REPLAN ||
      uncertain->certificate.robust_decision != WM_START_TIME_DECISION_REPLAN) {
    return 5;
  }

  std::printf("ABI255 branch/order/time/frame invariance and uncertainty monotonicity pass\n");
  return 0;
}
