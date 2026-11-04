#include "worldmodel_bounded_multimode_behavior_prediction.h"

#include "worldmodel_certificate_arena.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace {

constexpr uint32_t kComplete = 1U;
constexpr double kUnitTolerance = 1e-12;
constexpr double kSpeedEpsilon = 1e-12;

bool overlaps(const void *a, size_t a_size, const void *b, size_t b_size) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  return x < y ? y - x < a_size : x - y < b_size;
}

uint64_t identity(const void *value, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(value), size);
}

bool finite3(const double value[3]) {
  return std::isfinite(value[0]) && std::isfinite(value[1]) &&
         std::isfinite(value[2]);
}

double dot3(const double a[3], const double b[3]) {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}

void cross3(const double a[3], const double b[3], double result[3]) {
  result[0] = a[1] * b[2] - a[2] * b[1];
  result[1] = a[2] * b[0] - a[0] * b[2];
  result[2] = a[0] * b[1] - a[1] * b[0];
}

double norm3(const double value[3]) {
  return std::sqrt(dot3(value, value));
}

double covariance_radius(const double covariance[9], double multiplier) {
  double upper = 0.0;
  for (uint32_t row = 0; row < 3U; ++row) {
    double row_sum = 0.0;
    for (uint32_t column = 0; column < 3U; ++column) {
      row_sum += std::abs(covariance[row * 3U + column]);
    }
    upper = std::max(upper, row_sum);
  }
  return multiplier * std::sqrt(std::max(upper, 0.0));
}

uint64_t occlusion_identity(
    const wm_occlusion_identity_certificate &certificate) {
  auto material = certificate;
  material.certificate_id = 0U;
  return identity(&material, sizeof(material));
}

uint64_t request_identity(
    const wm_multimode_behavior_prediction_request &request) {
  auto material = request;
  material.occlusion_certificate = nullptr;
  return identity(&material, sizeof(material));
}

uint64_t certificate_identity(
    const wm_multimode_behavior_prediction_certificate &certificate) {
  auto material = certificate;
  material.certificate_id = 0U;
  return identity(&material, sizeof(material));
}

uint64_t mode_identity(const wm_behavior_mode_prediction &mode) {
  auto material = mode;
  material.mode_prediction_id = 0U;
  material.conservative_obstacle.hypothesis_id = 0U;
  return identity(&material, sizeof(material));
}

void coast_state(const wm_tracked_object_observation &track, double time,
                 double center[3], double velocity[3]) {
  for (uint32_t axis = 0; axis < 3U; ++axis) {
    center[axis] = track.center_world_m[axis] +
                   time * track.velocity_world_m_s[axis];
    velocity[axis] = track.velocity_world_m_s[axis];
  }
}

void brake_state(const wm_tracked_object_observation &track, double time,
                 double deceleration, double center[3], double velocity[3]) {
  const double speed = norm3(track.velocity_world_m_s);
  const double active_time = std::min(time, speed / deceleration);
  const double remaining_speed = std::max(speed - deceleration * active_time, 0.0);
  for (uint32_t axis = 0; axis < 3U; ++axis) {
    const double direction = track.velocity_world_m_s[axis] / speed;
    center[axis] = track.center_world_m[axis] +
                   direction * (speed * active_time -
                                0.5 * deceleration * active_time * active_time);
    velocity[axis] = direction * remaining_speed;
  }
}

void turn_state(const wm_tracked_object_observation &track, const double up[3],
                double signed_rate, double time, double center[3],
                double velocity[3]) {
  const double parallel_scale = dot3(track.velocity_world_m_s, up);
  double parallel[3]{};
  double perpendicular[3]{};
  for (uint32_t axis = 0; axis < 3U; ++axis) {
    parallel[axis] = parallel_scale * up[axis];
    perpendicular[axis] = track.velocity_world_m_s[axis] - parallel[axis];
  }
  double cross[3]{};
  cross3(up, perpendicular, cross);
  const double theta = signed_rate * time;
  const double cosine = std::cos(theta);
  const double sine = std::sin(theta);
  const double perpendicular_position_scale = sine / signed_rate;
  const double cross_position_scale = (1.0 - cosine) / signed_rate;
  for (uint32_t axis = 0; axis < 3U; ++axis) {
    velocity[axis] = parallel[axis] + cosine * perpendicular[axis] +
                     sine * cross[axis];
    center[axis] = track.center_world_m[axis] + time * parallel[axis] +
                   perpendicular_position_scale * perpendicular[axis] +
                   cross_position_scale * cross[axis];
  }
}

void fill_mode(wm_behavior_mode_prediction &output, uint32_t mode,
               uint32_t hypothesis_index, uint32_t track_index,
               const wm_occlusion_identity_hypothesis &parent,
               const wm_tracked_object_observation &track,
               const wm_multimode_behavior_prediction_request &request) {
  output.struct_size = sizeof(output);
  output.abi_version = WM_MULTIMODE_BEHAVIOR_ABI_VERSION;
  output.mode = mode;
  output.parent_state = parent.state;
  output.sample_count = WM_MULTIMODE_BEHAVIOR_SAMPLE_COUNT;
  output.source_hypothesis_index = hypothesis_index;
  output.source_track_index = track_index;
  output.parent_hypothesis_id = parent.hypothesis_id;
  output.identity_history_id = parent.identity_history_id;
  output.evidence_identity = parent.evidence_identity;
  output.entity_id = track.entity_id;
  output.track_id = track.track_id;
  output.world_frame_id = track.world_frame_id;
  output.reference_time_s = request.reasoning_time_s;
  output.horizon_s = request.prediction_horizon_s;
  output.sphere_radius_m = track.physical_radius_m;
  output.required_clearance_m = track.required_clearance_m;
  const double position_radius = covariance_radius(
      track.position_covariance_m2, track.confidence_multiplier);
  const double velocity_radius = covariance_radius(
      track.velocity_covariance_m2_s2, track.confidence_multiplier);
  double acceleration_envelope = 0.0;
  if (mode == WM_BEHAVIOR_MODE_BRAKE) {
    acceleration_envelope = request.braking_deceleration_m_s2;
  } else if (mode == WM_BEHAVIOR_MODE_TURN_LEFT ||
             mode == WM_BEHAVIOR_MODE_TURN_RIGHT) {
    acceleration_envelope =
        request.turn_rate_rad_s * norm3(track.velocity_world_m_s);
  }
  for (uint32_t sample = 0; sample < WM_MULTIMODE_BEHAVIOR_SAMPLE_COUNT;
       ++sample) {
    const double time = request.prediction_horizon_s *
                        static_cast<double>(sample) /
                        static_cast<double>(WM_MULTIMODE_BEHAVIOR_SAMPLE_COUNT - 1U);
    output.sample_times_s[sample] = request.reasoning_time_s + time;
    if (mode == WM_BEHAVIOR_MODE_COAST) {
      coast_state(track, time, output.centers_world_m[sample],
                  output.velocities_world_m_s[sample]);
    } else if (mode == WM_BEHAVIOR_MODE_BRAKE) {
      brake_state(track, time, request.braking_deceleration_m_s2,
                  output.centers_world_m[sample],
                  output.velocities_world_m_s[sample]);
    } else {
      const double sign = mode == WM_BEHAVIOR_MODE_TURN_LEFT ? 1.0 : -1.0;
      turn_state(track, request.up_axis_world,
                 sign * request.turn_rate_rad_s, time,
                 output.centers_world_m[sample],
                 output.velocities_world_m_s[sample]);
    }
    output.uncertainty_radii_m[sample] =
        position_radius +
        time * (velocity_radius + request.model_uncertainty_growth_m_s);
  }
  auto &obstacle = output.conservative_obstacle;
  obstacle.struct_size = sizeof(obstacle);
  obstacle.abi_version = WM_TIME_INDEXED_MOVING_OBSTACLE_ABI_VERSION;
  obstacle.motion_model = WM_MOVING_OBSTACLE_CONSTANT_VELOCITY;
  obstacle.obstacle_id = track.track_id;
  obstacle.entity_id = track.entity_id;
  obstacle.world_frame_id = track.world_frame_id;
  obstacle.observation_identity = track.observation_id;
  obstacle.uncertainty_lineage_id = track.uncertainty_lineage_id;
  obstacle.reference_time_s = request.reasoning_time_s;
  std::memcpy(obstacle.center_at_reference_world_m, track.center_world_m,
              sizeof(obstacle.center_at_reference_world_m));
  std::memcpy(obstacle.velocity_world_m_s, track.velocity_world_m_s,
              sizeof(obstacle.velocity_world_m_s));
  obstacle.sphere_radius_m = track.physical_radius_m;
  obstacle.initial_uncertainty_radius_m = position_radius;
  obstacle.uncertainty_growth_m_s =
      velocity_radius + request.model_uncertainty_growth_m_s +
      0.5 * acceleration_envelope * request.prediction_horizon_s;
  obstacle.required_clearance_m = track.required_clearance_m;
  output.mode_prediction_id = mode_identity(output);
  obstacle.hypothesis_id = output.mode_prediction_id;
}

}  // namespace

extern "C" uint32_t wm_predict_bounded_multimode_behaviors(
    const wm_multimode_behavior_prediction_request *request,
    wm_multimode_behavior_prediction_certificate *certificate,
    wm_multimode_behavior_prediction_summary *summary) {
  if (request == nullptr || certificate == nullptr || summary == nullptr) {
    return 1U;
  }
  if (overlaps(request, sizeof(*request), certificate, sizeof(*certificate)) ||
      overlaps(request, sizeof(*request), summary, sizeof(*summary)) ||
      overlaps(certificate, sizeof(*certificate), summary, sizeof(*summary))) {
    return 7U;
  }
  if (request->struct_size != sizeof(*request) ||
      request->abi_version != WM_MULTIMODE_BEHAVIOR_ABI_VERSION ||
      request->analysis_only != 1U || request->revision == 0U ||
      request->reserved0 != 0U || request->reserved1 != 0U ||
      request->evidence_hash == 0U || request->request_id == 0U ||
      request->provenance_hash == 0U || request->sealing_identity == 0U ||
      request->world_frame_id == 0U || request->environment_snapshot_id == 0U ||
      request->prediction_epoch_id == 0U ||
      request->expected_occlusion_certificate_identity == 0U ||
      request->occlusion_certificate == nullptr ||
      request->enabled_mode_mask == 0U ||
      (request->enabled_mode_mask & ~UINT32_C(15)) != 0U ||
      (request->enabled_mode_mask & WM_BEHAVIOR_MODE_MASK_COAST) == 0U ||
      request->maximum_output_modes == 0U ||
      request->maximum_output_modes > WM_MULTIMODE_BEHAVIOR_MAX_MODES ||
      !std::isfinite(request->reasoning_time_s) ||
      !std::isfinite(request->prediction_horizon_s) ||
      request->prediction_horizon_s <= 0.0 ||
      !std::isfinite(request->braking_deceleration_m_s2) ||
      request->braking_deceleration_m_s2 < 0.0 ||
      !std::isfinite(request->turn_rate_rad_s) ||
      request->turn_rate_rad_s < 0.0 || !finite3(request->up_axis_world) ||
      !std::isfinite(request->model_uncertainty_growth_m_s) ||
      request->model_uncertainty_growth_m_s < 0.0) {
    return 1U;
  }
  const double up_norm = norm3(request->up_axis_world);
  if (std::abs(up_norm - 1.0) > kUnitTolerance) {
    return 1U;
  }
  const auto &prior = *request->occlusion_certificate;
  if (prior.struct_size != sizeof(prior) ||
      prior.abi_version != WM_OCCLUSION_IDENTITY_ABI_VERSION ||
      prior.accepted != 1U || prior.status != kComplete ||
      prior.certificate_id != request->expected_occlusion_certificate_identity ||
      occlusion_identity(prior) != prior.certificate_id ||
      prior.world_frame_id != request->world_frame_id ||
      prior.environment_snapshot_id != request->environment_snapshot_id ||
      prior.prediction_epoch_id != request->prediction_epoch_id ||
      prior.reasoning_time_s != request->reasoning_time_s ||
      prior.hypothesis_count == 0U ||
      prior.hypothesis_count > WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES) {
    return 1U;
  }

  wm_multimode_behavior_prediction_certificate result{};
  result.struct_size = sizeof(result);
  result.abi_version = WM_MULTIMODE_BEHAVIOR_ABI_VERSION;
  result.accepted = 1U;
  result.status = kComplete;
  result.source_hypothesis_count = prior.hypothesis_count;
  result.evidence_hash = request->evidence_hash;
  result.request_id = request->request_id;
  result.provenance_hash = request->provenance_hash;
  result.world_frame_id = request->world_frame_id;
  result.environment_snapshot_id = request->environment_snapshot_id;
  result.prediction_epoch_id = request->prediction_epoch_id;
  result.occlusion_certificate_identity = prior.certificate_id;
  result.reasoning_time_s = request->reasoning_time_s;
  result.prediction_horizon_s = request->prediction_horizon_s;

  for (uint32_t hypothesis_index = 0;
       hypothesis_index < prior.hypothesis_count; ++hypothesis_index) {
    const auto &parent = prior.hypotheses[hypothesis_index];
    if (parent.state == WM_OCCLUSION_IDENTITY_RETIRED) {
      ++result.retired_parent_count;
      continue;
    }
    if (parent.active != 1U || parent.pair_count == 0U ||
        parent.pair_count > WM_TRACK_ASSOCIATION_MAX_ITEMS ||
        (parent.state != WM_OCCLUSION_IDENTITY_OBSERVED &&
         parent.state != WM_OCCLUSION_IDENTITY_PREDICTED_ONLY &&
         parent.state != WM_OCCLUSION_IDENTITY_STALE)) {
      return 1U;
    }
    if (parent.state == WM_OCCLUSION_IDENTITY_STALE) {
      ++result.stale_parent_count;
    }
    for (uint32_t track_index = 0; track_index < parent.pair_count;
         ++track_index) {
      const auto &track = parent.tracks[track_index];
      if (track.struct_size != sizeof(track) ||
          track.abi_version != WM_TRACKED_OBJECT_ADAPTER_ABI_VERSION ||
          track.entity_id == 0U || track.track_id == 0U ||
          track.world_frame_id != request->world_frame_id ||
          !finite3(track.center_world_m) || !finite3(track.velocity_world_m_s) ||
          !std::isfinite(track.physical_radius_m) ||
          track.physical_radius_m < 0.0 ||
          !std::isfinite(track.required_clearance_m) ||
          track.required_clearance_m < 0.0 ||
          !std::isfinite(track.confidence_multiplier) ||
          track.confidence_multiplier <= 0.0) {
        return 1U;
      }
      ++result.source_track_count;
      const double speed = norm3(track.velocity_world_m_s);
      const uint32_t modes[] = {WM_BEHAVIOR_MODE_COAST, WM_BEHAVIOR_MODE_BRAKE,
                                WM_BEHAVIOR_MODE_TURN_LEFT,
                                WM_BEHAVIOR_MODE_TURN_RIGHT};
      const uint32_t masks[] = {WM_BEHAVIOR_MODE_MASK_COAST,
                                WM_BEHAVIOR_MODE_MASK_BRAKE,
                                WM_BEHAVIOR_MODE_MASK_TURN_LEFT,
                                WM_BEHAVIOR_MODE_MASK_TURN_RIGHT};
      for (uint32_t mode_index = 0; mode_index < 4U; ++mode_index) {
        if ((request->enabled_mode_mask & masks[mode_index]) == 0U) {
          continue;
        }
        if (modes[mode_index] == WM_BEHAVIOR_MODE_BRAKE &&
            (speed <= kSpeedEpsilon ||
             request->braking_deceleration_m_s2 <= 0.0)) {
          continue;
        }
        if ((modes[mode_index] == WM_BEHAVIOR_MODE_TURN_LEFT ||
             modes[mode_index] == WM_BEHAVIOR_MODE_TURN_RIGHT) &&
            (speed <= kSpeedEpsilon || request->turn_rate_rad_s <= 0.0)) {
          continue;
        }
        if (result.mode_count >= request->maximum_output_modes) {
          return 1U;
        }
        auto &mode = result.modes[result.mode_count++];
        fill_mode(mode, modes[mode_index], hypothesis_index, track_index,
                  parent, track, *request);
        if (modes[mode_index] == WM_BEHAVIOR_MODE_COAST) {
          ++result.coast_count;
        } else if (modes[mode_index] == WM_BEHAVIOR_MODE_BRAKE) {
          ++result.brake_count;
        } else if (modes[mode_index] == WM_BEHAVIOR_MODE_TURN_LEFT) {
          ++result.left_turn_count;
        } else {
          ++result.right_turn_count;
        }
      }
    }
  }
  if (result.mode_count == 0U || result.source_track_count == 0U) {
    return 1U;
  }
  result.alternatives_preserved = result.mode_count > result.source_track_count;
  result.input_content_identity = request_identity(*request);
  result.certificate_id = certificate_identity(result);

  wm_multimode_behavior_prediction_summary result_summary{};
  result_summary.struct_size = sizeof(result_summary);
  result_summary.abi_version = WM_MULTIMODE_BEHAVIOR_ABI_VERSION;
  result_summary.status = kComplete;
  result_summary.accepted = 1U;
  result_summary.mode_count = result.mode_count;
  result_summary.source_hypothesis_count = result.source_hypothesis_count;
  result_summary.source_track_count = result.source_track_count;
  result_summary.alternatives_preserved = result.alternatives_preserved;
  result_summary.request_id = result.request_id;
  result_summary.certificate_id = result.certificate_id;
  result_summary.prediction_epoch_id = result.prediction_epoch_id;
  *certificate = result;
  *summary = result_summary;
  return 0U;
}
