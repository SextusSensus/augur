#define WM_BOUNDED_MULTIMODE_BEHAVIOR_HARNESS_MAIN multimode_behavior_embedded_main
#include "worldmodel_bounded_multimode_behavior_prediction_harness.cpp"
#undef main

#include <algorithm>
#include <array>
#include <tuple>
#include <vector>

namespace {

using Key = std::tuple<uint64_t, uint64_t, uint64_t, uint32_t>;

std::vector<std::pair<Key, const wm_behavior_mode_prediction *>> modes(
    const wm_multimode_behavior_prediction_certificate &certificate) {
  std::vector<std::pair<Key, const wm_behavior_mode_prediction *>> result;
  for (uint32_t index = 0; index < certificate.mode_count; ++index) {
    const auto &mode = certificate.modes[index];
    result.push_back({Key{mode.identity_history_id, mode.entity_id, mode.track_id,
                              mode.mode},
                      &mode});
  }
  std::sort(result.begin(), result.end(),
            [](const auto &a, const auto &b) { return a.first < b.first; });
  return result;
}

void rotate_xy(double value[3]) {
  const double x = value[0];
  value[0] = -value[1];
  value[1] = x;
}

void rotate_covariance_xy(double covariance[9]) {
  const double rotation[9] = {0.0, -1.0, 0.0, 1.0, 0.0,
                              0.0, 0.0,  0.0, 1.0};
  double temporary[9]{};
  double result[9]{};
  for (uint32_t row = 0; row < 3U; ++row)
    for (uint32_t column = 0; column < 3U; ++column)
      for (uint32_t inner = 0; inner < 3U; ++inner)
        temporary[row * 3U + column] +=
            rotation[row * 3U + inner] * covariance[inner * 3U + column];
  for (uint32_t row = 0; row < 3U; ++row)
    for (uint32_t column = 0; column < 3U; ++column)
      for (uint32_t inner = 0; inner < 3U; ++inner)
        result[row * 3U + column] +=
            temporary[row * 3U + inner] * rotation[column * 3U + inner];
  std::memcpy(covariance, result, sizeof(result));
}

}  // namespace

int main() {
  auto baseline = std::make_unique<BehaviorFixture>();
  if (!run_behavior(*baseline)) return 1;
  const auto baseline_modes = modes(baseline->certificate);

  auto permuted_prior = baseline->predicted->certificate;
  std::swap(permuted_prior.hypotheses[0], permuted_prior.hypotheses[1]);
  reseal(permuted_prior);
  auto permuted = std::make_unique<BehaviorFixture>(permuted_prior);
  if (!run_behavior(*permuted)) return 2;
  const auto permuted_modes = modes(permuted->certificate);
  if (baseline_modes.size() != permuted_modes.size()) return 3;
  for (size_t index = 0; index < baseline_modes.size(); ++index) {
    const auto &a = *baseline_modes[index].second;
    const auto &b = *permuted_modes[index].second;
    if (baseline_modes[index].first != permuted_modes[index].first ||
        std::memcmp(a.centers_world_m, b.centers_world_m,
                    sizeof(a.centers_world_m)) != 0 ||
        std::memcmp(a.velocities_world_m_s, b.velocities_world_m_s,
                    sizeof(a.velocities_world_m_s)) != 0) {
      return 4;
    }
  }

  auto shifted_prior = baseline->predicted->certificate;
  shifted_prior.reasoning_time_s += 100.0;
  for (uint32_t parent = 0; parent < shifted_prior.hypothesis_count; ++parent) {
    shifted_prior.hypotheses[parent].last_fresh_time_s += 100.0;
    for (uint32_t track = 0;
         track < shifted_prior.hypotheses[parent].pair_count; ++track)
      shifted_prior.hypotheses[parent].tracks[track].timestamp_s += 100.0;
  }
  reseal(shifted_prior);
  auto shifted = std::make_unique<BehaviorFixture>(shifted_prior);
  if (!run_behavior(*shifted)) return 5;
  const auto shifted_modes = modes(shifted->certificate);
  for (size_t index = 0; index < baseline_modes.size(); ++index) {
    const auto &a = *baseline_modes[index].second;
    const auto &b = *shifted_modes[index].second;
    for (uint32_t sample = 0; sample < WM_MULTIMODE_BEHAVIOR_SAMPLE_COUNT;
         ++sample) {
      if (!near(b.sample_times_s[sample] - a.sample_times_s[sample], 100.0) ||
          std::memcmp(a.centers_world_m[sample], b.centers_world_m[sample],
                      sizeof(a.centers_world_m[sample])) != 0) {
        return 6;
      }
    }
  }

  auto rotated_prior = baseline->predicted->certificate;
  for (uint32_t parent = 0; parent < rotated_prior.hypothesis_count; ++parent) {
    for (uint32_t track = 0;
         track < rotated_prior.hypotheses[parent].pair_count; ++track) {
      auto &observation = rotated_prior.hypotheses[parent].tracks[track];
      rotate_xy(observation.center_world_m);
      rotate_xy(observation.velocity_world_m_s);
      rotate_covariance_xy(observation.position_covariance_m2);
      rotate_covariance_xy(observation.velocity_covariance_m2_s2);
    }
  }
  reseal(rotated_prior);
  auto rotated = std::make_unique<BehaviorFixture>(rotated_prior);
  if (!run_behavior(*rotated)) return 7;
  const auto rotated_modes = modes(rotated->certificate);
  for (size_t index = 0; index < baseline_modes.size(); ++index) {
    const auto &a = *baseline_modes[index].second;
    const auto &b = *rotated_modes[index].second;
    for (uint32_t sample = 0; sample < WM_MULTIMODE_BEHAVIOR_SAMPLE_COUNT;
         ++sample) {
      double expected_center[3];
      double expected_velocity[3];
      std::memcpy(expected_center, a.centers_world_m[sample],
                  sizeof(expected_center));
      std::memcpy(expected_velocity, a.velocities_world_m_s[sample],
                  sizeof(expected_velocity));
      rotate_xy(expected_center);
      rotate_xy(expected_velocity);
      for (uint32_t axis = 0; axis < 3U; ++axis) {
        if (!near(expected_center[axis], b.centers_world_m[sample][axis]) ||
            !near(expected_velocity[axis],
                  b.velocities_world_m_s[sample][axis])) {
          return 8;
        }
      }
    }
  }

  auto uncertain = std::make_unique<BehaviorFixture>();
  uncertain->request.model_uncertainty_growth_m_s = 1.0;
  if (!run_behavior(*uncertain) || uncertain->certificate.execution_authorized != 0U)
    return 9;
  const auto uncertain_modes = modes(uncertain->certificate);
  for (size_t index = 0; index < baseline_modes.size(); ++index) {
    for (uint32_t sample = 0; sample < WM_MULTIMODE_BEHAVIOR_SAMPLE_COUNT;
         ++sample) {
      if (uncertain_modes[index].second->uncertainty_radii_m[sample] <
          baseline_modes[index].second->uncertainty_radii_m[sample]) {
        return 10;
      }
    }
  }

  std::printf("ABI258 parent/time/frame invariance and uncertainty monotonicity pass\n");
  return 0;
}
