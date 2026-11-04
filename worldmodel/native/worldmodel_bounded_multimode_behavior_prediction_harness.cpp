#define WM_OCCLUSION_IDENTITY_HARNESS_MAIN multimode_occlusion_embedded_main
#include "worldmodel_occlusion_aware_identity_survival_reacquisition_harness.cpp"
#undef main

#include "worldmodel_bounded_multimode_behavior_prediction.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>

namespace {

constexpr double kPi = 3.141592653589793238462643383279502884;

struct BehaviorFixture {
  std::unique_ptr<PersistenceFixture> identity;
  std::unique_ptr<OcclusionFixture> predicted;
  wm_multimode_behavior_prediction_request request{};
  wm_multimode_behavior_prediction_certificate certificate{};
  wm_multimode_behavior_prediction_summary summary{};

  BehaviorFixture()
      : identity(std::make_unique<PersistenceFixture>(true)) {
    if (!run_persistence(*identity)) std::abort();
    predicted = std::make_unique<OcclusionFixture>(identity->certificate, 12.0);
    if (!run_occlusion(*predicted)) std::abort();
    bind(predicted->certificate);
  }

  explicit BehaviorFixture(const wm_occlusion_identity_certificate &prior) {
    bind(prior);
  }

  void bind(const wm_occlusion_identity_certificate &prior) {
    request.struct_size = sizeof(request);
    request.abi_version = WM_MULTIMODE_BEHAVIOR_ABI_VERSION;
    request.analysis_only = 1U;
    request.revision = 1U;
    request.enabled_mode_mask = UINT32_C(15);
    request.maximum_output_modes = WM_MULTIMODE_BEHAVIOR_MAX_MODES;
    request.evidence_hash = 50001U;
    request.request_id = 50002U;
    request.provenance_hash = 50003U;
    request.sealing_identity = 50004U;
    request.world_frame_id = prior.world_frame_id;
    request.environment_snapshot_id = prior.environment_snapshot_id;
    request.prediction_epoch_id = prior.prediction_epoch_id;
    request.expected_occlusion_certificate_identity = prior.certificate_id;
    request.reasoning_time_s = prior.reasoning_time_s;
    request.prediction_horizon_s = 1.0;
    request.braking_deceleration_m_s2 = 0.1;
    request.turn_rate_rad_s = 0.5 * kPi;
    request.up_axis_world[2] = 1.0;
    request.model_uncertainty_growth_m_s = 0.01;
    request.occlusion_certificate = &prior;
  }
};

bool run_behavior(BehaviorFixture &fixture) {
  return wm_predict_bounded_multimode_behaviors(
             &fixture.request, &fixture.certificate, &fixture.summary) == 0U;
}

bool rejects_atomically(BehaviorFixture &fixture) {
  const auto old_certificate = fixture.certificate;
  const auto old_summary = fixture.summary;
  return wm_predict_bounded_multimode_behaviors(
             &fixture.request, &fixture.certificate, &fixture.summary) != 0U &&
         std::memcmp(&old_certificate, &fixture.certificate,
                     sizeof(old_certificate)) == 0 &&
         std::memcmp(&old_summary, &fixture.summary, sizeof(old_summary)) == 0;
}

const wm_behavior_mode_prediction *find_mode(
    const wm_multimode_behavior_prediction_certificate &certificate,
    uint32_t parent, uint32_t track, uint32_t mode) {
  for (uint32_t index = 0; index < certificate.mode_count; ++index) {
    const auto &candidate = certificate.modes[index];
    if (candidate.source_hypothesis_index == parent &&
        candidate.source_track_index == track && candidate.mode == mode) {
      return &candidate;
    }
  }
  return nullptr;
}

bool near(double a, double b, double tolerance = 1e-12) {
  return std::abs(a - b) <= tolerance;
}

void reseal(wm_occlusion_identity_certificate &certificate) {
  certificate.certificate_id = 0U;
  certificate.certificate_id = id(&certificate, sizeof(certificate));
}

}  // namespace

#ifndef WM_BOUNDED_MULTIMODE_BEHAVIOR_HARNESS_MAIN
#define WM_BOUNDED_MULTIMODE_BEHAVIOR_HARNESS_MAIN main
#endif
#define main WM_BOUNDED_MULTIMODE_BEHAVIOR_HARNESS_MAIN
int main() {
  auto fixture = std::make_unique<BehaviorFixture>();
  const auto prior_before = fixture->predicted->certificate;
  if (!run_behavior(*fixture) || fixture->certificate.mode_count != 16U ||
      fixture->certificate.source_hypothesis_count != 2U ||
      fixture->certificate.source_track_count != 4U ||
      fixture->certificate.coast_count != 4U ||
      fixture->certificate.brake_count != 4U ||
      fixture->certificate.left_turn_count != 4U ||
      fixture->certificate.right_turn_count != 4U ||
      fixture->certificate.alternatives_preserved != 1U ||
      fixture->certificate.intent_truth_selected != 0U ||
      fixture->certificate.mode_probabilities_calibrated != 0U ||
      fixture->certificate.execution_authorized != 0U ||
      std::memcmp(&prior_before, &fixture->predicted->certificate,
                  sizeof(prior_before)) != 0) {
    return 1;
  }

  const auto *coast = find_mode(fixture->certificate, 0U, 0U,
                                WM_BEHAVIOR_MODE_COAST);
  const auto *brake = find_mode(fixture->certificate, 0U, 0U,
                                WM_BEHAVIOR_MODE_BRAKE);
  const auto *left = find_mode(fixture->certificate, 0U, 0U,
                               WM_BEHAVIOR_MODE_TURN_LEFT);
  const auto *right = find_mode(fixture->certificate, 0U, 0U,
                                WM_BEHAVIOR_MODE_TURN_RIGHT);
  const auto &track = fixture->predicted->certificate.hypotheses[0].tracks[0];
  const uint32_t last = WM_MULTIMODE_BEHAVIOR_SAMPLE_COUNT - 1U;
  if (coast == nullptr || brake == nullptr || left == nullptr || right == nullptr ||
      !near(coast->centers_world_m[last][0], track.center_world_m[0] + 0.2) ||
      !near(coast->velocities_world_m_s[last][0], 0.2) ||
      !near(brake->centers_world_m[last][0], track.center_world_m[0] + 0.15) ||
      !near(brake->velocities_world_m_s[last][0], 0.1) ||
      !near(left->centers_world_m[last][0],
            track.center_world_m[0] + 0.2 / (0.5 * kPi)) ||
      !near(left->centers_world_m[last][1],
            track.center_world_m[1] + 0.2 / (0.5 * kPi)) ||
      !near(left->velocities_world_m_s[last][0], 0.0) ||
      !near(left->velocities_world_m_s[last][1], 0.2) ||
      !near(right->centers_world_m[last][1],
            track.center_world_m[1] - 0.2 / (0.5 * kPi)) ||
      !near(right->velocities_world_m_s[last][1], -0.2) ||
      coast->uncertainty_radii_m[last] < coast->uncertainty_radii_m[0]) {
    return 2;
  }
  for (uint32_t mode_index = 0; mode_index < fixture->certificate.mode_count;
       ++mode_index) {
    const auto &mode = fixture->certificate.modes[mode_index];
    const auto &obstacle = mode.conservative_obstacle;
    if (obstacle.hypothesis_id != mode.mode_prediction_id) return 3;
    for (uint32_t sample = 0; sample < WM_MULTIMODE_BEHAVIOR_SAMPLE_COUNT;
         ++sample) {
      const double time = mode.sample_times_s[sample] - mode.reference_time_s;
      double squared_deviation = 0.0;
      for (uint32_t axis = 0; axis < 3U; ++axis) {
        const double tube_center = obstacle.center_at_reference_world_m[axis] +
                                   time * obstacle.velocity_world_m_s[axis];
        const double difference = mode.centers_world_m[sample][axis] - tube_center;
        squared_deviation += difference * difference;
      }
      const double tube_uncertainty = obstacle.initial_uncertainty_radius_m +
                                      time * obstacle.uncertainty_growth_m_s;
      if (std::sqrt(squared_deviation) + mode.uncertainty_radii_m[sample] >
          tube_uncertainty + 1e-12) {
        return 3;
      }
    }
  }

  auto decision_prior = fixture->predicted->certificate;
  decision_prior.reasoning_time_s = 10.0;
  for (uint32_t parent = 0; parent < decision_prior.hypothesis_count; ++parent) {
    decision_prior.hypotheses[parent].last_fresh_time_s -= 2.0;
    for (uint32_t track_index = 0;
         track_index < decision_prior.hypotheses[parent].pair_count;
         ++track_index) {
      decision_prior.hypotheses[parent].tracks[track_index].timestamp_s = 10.0;
    }
  }
  reseal(decision_prior);
  auto decision_modes = std::make_unique<BehaviorFixture>(decision_prior);
  decision_modes->request.prediction_horizon_s = 4.0;
  if (!run_behavior(*decision_modes) ||
      decision_modes->certificate.mode_count != 16U) {
    return 4;
  }
  uint32_t conservative_decision = WM_START_TIME_DECISION_EXECUTE_NOW;
  for (uint32_t mode_index = 0;
       mode_index < decision_modes->certificate.mode_count; ++mode_index) {
    auto branch = std::make_unique<ScheduleFixture>();
    branch->moving.q.obstacles[0] =
        decision_modes->certificate.modes[mode_index].conservative_obstacle;
    branch->refresh();
    if (!run_schedule(*branch) || branch->c.execution_authorized != 0U ||
        branch->c.decision < WM_START_TIME_DECISION_EXECUTE_NOW ||
        branch->c.decision > WM_START_TIME_DECISION_REPLAN) {
      return 4;
    }
    conservative_decision = std::max(conservative_decision, branch->c.decision);
  }
  if (conservative_decision < WM_START_TIME_DECISION_EXECUTE_NOW ||
      conservative_decision > WM_START_TIME_DECISION_REPLAN) {
    return 4;
  }

  auto replay = std::make_unique<BehaviorFixture>();
  if (!run_behavior(*replay) ||
      std::memcmp(&fixture->certificate, &replay->certificate,
                  sizeof(fixture->certificate)) != 0) {
    return 5;
  }

  auto coast_only = std::make_unique<BehaviorFixture>();
  coast_only->request.enabled_mode_mask = WM_BEHAVIOR_MODE_MASK_COAST;
  if (!run_behavior(*coast_only) || coast_only->certificate.mode_count != 4U ||
      coast_only->certificate.alternatives_preserved != 0U) {
    return 6;
  }

  auto stationary_prior = fixture->predicted->certificate;
  for (uint32_t parent = 0; parent < stationary_prior.hypothesis_count; ++parent) {
    for (uint32_t track_index = 0;
         track_index < stationary_prior.hypotheses[parent].pair_count;
         ++track_index) {
      std::memset(stationary_prior.hypotheses[parent]
                      .tracks[track_index]
                      .velocity_world_m_s,
                  0, sizeof(stationary_prior.hypotheses[parent]
                                .tracks[track_index]
                                .velocity_world_m_s));
    }
  }
  reseal(stationary_prior);
  auto stationary = std::make_unique<BehaviorFixture>(stationary_prior);
  if (!run_behavior(*stationary) || stationary->certificate.mode_count != 4U ||
      stationary->certificate.coast_count != 4U ||
      stationary->certificate.brake_count != 0U ||
      stationary->certificate.left_turn_count != 0U ||
      stationary->certificate.right_turn_count != 0U) {
    return 7;
  }

  auto retired = std::make_unique<OcclusionFixture>(
      fixture->predicted->certificate, 17.0, false);
  if (!run_occlusion(*retired)) return 8;
  auto retired_behavior = std::make_unique<BehaviorFixture>(retired->certificate);
  if (!rejects_atomically(*retired_behavior)) return 9;

  auto bad = std::make_unique<BehaviorFixture>();
  bad->request.maximum_output_modes = 15U;
  if (!rejects_atomically(*bad)) return 10;
  bad = std::make_unique<BehaviorFixture>();
  bad->request.up_axis_world[2] = 2.0;
  if (!rejects_atomically(*bad)) return 11;
  bad = std::make_unique<BehaviorFixture>();
  bad->request.reasoning_time_s += 1.0;
  if (!rejects_atomically(*bad)) return 12;
  bad = std::make_unique<BehaviorFixture>();
  bad->predicted->certificate.certificate_id ^= 1U;
  if (!rejects_atomically(*bad)) return 13;
  bad = std::make_unique<BehaviorFixture>();
  const auto old = bad->certificate;
  if (wm_predict_bounded_multimode_behaviors(
          &bad->request, &bad->certificate,
          reinterpret_cast<wm_multimode_behavior_prediction_summary *>(
              &bad->certificate)) != 7U ||
      std::memcmp(&old, &bad->certificate, sizeof(old)) != 0) {
    return 14;
  }

  std::printf("ABI258 behavior modes: coast=%u brake=%u left=%u right=%u decision=%u\n",
              fixture->certificate.coast_count,
              fixture->certificate.brake_count,
              fixture->certificate.left_turn_count,
              fixture->certificate.right_turn_count, conservative_decision);
  return 0;
}
