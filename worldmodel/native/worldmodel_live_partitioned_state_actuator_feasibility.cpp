#include "worldmodel_live_partitioned_state_actuator_feasibility.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
#include <memory>
#include <new>

namespace {
constexpr uint32_t invalid = 1, alias = 7;
constexpr double infinity = std::numeric_limits<double>::infinity();

struct Interval { double lower, upper; };

uint64_t content_id(const void* data, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char*>(data), size);
}
bool is_finite(double value) { return std::isfinite(value) != 0; }
bool overlaps(const void* a, size_t an, const void* b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  if (!an || !bn) return false;
  return x < y ? y - x < an : x - y < bn;
}
double down(double value) { return std::nextafter(value, -infinity); }
double up(double value) { return std::nextafter(value, infinity); }
Interval add(Interval a, Interval b) {
  return {down(a.lower + b.lower), up(a.upper + b.upper)};
}
Interval multiply(double gain, Interval value) {
  const double first = gain * value.lower;
  const double second = gain * value.upper;
  return {down(std::min(first, second)), up(std::max(first, second))};
}

int witness_index(const wm_live_affine_acceleration_witness_certificate& witnesses,
                  uint64_t target_channel_id, uint64_t entity_id) {
  int found = -1;
  for (uint32_t i = 0; i < witnesses.witness_count; ++i) {
    const auto& witness = witnesses.witnesses[i];
    if (witness.target_channel_id == target_channel_id && witness.entity_id == entity_id) {
      if (found >= 0) return -2;
      found = static_cast<int>(i);
    }
  }
  return found;
}

bool exact_source_affine_image(
    const wm_live_inverse_dynamics_joint_state_interval& state,
    const wm_live_affine_acceleration_channel_witness& witness) {
  const double bias = state.acceleration_nominal -
      witness.position_gain * state.position_nominal -
      witness.velocity_gain * state.velocity_nominal;
  const double q0 = witness.position_gain * state.position_lower;
  const double q1 = witness.position_gain * state.position_upper;
  const double v0 = witness.velocity_gain * state.velocity_lower;
  const double v1 = witness.velocity_gain * state.velocity_upper;
  const double lower = std::min(q0, q1) + std::min(v0, v1) + bias;
  const double upper = std::max(q0, q1) + std::max(v0, v1) + bias;
  return is_finite(bias) && lower == state.acceleration_lower &&
         upper == state.acceleration_upper;
}

bool update_affine_image(wm_live_inverse_dynamics_joint_state_interval& state,
                         const wm_live_affine_acceleration_channel_witness& witness) {
  const double bias = state.acceleration_nominal -
      witness.position_gain * state.position_nominal -
      witness.velocity_gain * state.velocity_nominal;
  Interval acceleration = add(
      add(multiply(witness.position_gain,
                   {state.position_lower, state.position_upper}),
          multiply(witness.velocity_gain,
                   {state.velocity_lower, state.velocity_upper})),
      {bias, bias});
  if (!is_finite(acceleration.lower) || !is_finite(acceleration.upper) ||
      acceleration.lower > state.acceleration_nominal ||
      state.acceleration_nominal > acceleration.upper)
    return false;
  state.position_width = state.position_upper - state.position_lower;
  state.velocity_width = state.velocity_upper - state.velocity_lower;
  state.acceleration_lower = acceleration.lower;
  state.acceleration_upper = acceleration.upper;
  state.acceleration_width = acceleration.upper - acceleration.lower;
  return is_finite(state.position_width) && is_finite(state.velocity_width) &&
         is_finite(state.acceleration_width);
}

void reaggregate(wm_live_inverse_dynamics_state_intervals_certificate& state) {
  state.maximum_position_width = -1;
  state.maximum_velocity_width = -1;
  state.maximum_acceleration_width = -1;
  state.widest_position_joint_id = 0;
  state.widest_velocity_joint_id = 0;
  state.widest_acceleration_joint_id = 0;
  auto consider = [](double width, double& maximum, uint64_t joint_id,
                     uint64_t& widest_joint_id) {
    if (width > maximum ||
        (width == maximum && (!widest_joint_id || joint_id < widest_joint_id))) {
      maximum = width;
      widest_joint_id = joint_id;
    }
  };
  for (uint32_t i = 0; i < state.active_joint_count; ++i) {
    const auto& result = state.results[i];
    consider(result.position_width, state.maximum_position_width, result.joint_id,
             state.widest_position_joint_id);
    consider(result.velocity_width, state.maximum_velocity_width, result.joint_id,
             state.widest_velocity_joint_id);
    consider(result.acceleration_width, state.maximum_acceleration_width,
             result.joint_id, state.widest_acceleration_joint_id);
  }
}

bool no_worse(double refined, double baseline) {
  if (std::isinf(baseline)) return true;
  double allowance = baseline;
  for (uint32_t i = 0; i < 8; ++i)
    allowance = std::nextafter(allowance, infinity);
  return refined <= allowance;
}

void summarize(const wm_live_partitioned_state_actuator_certificate& certificate,
               wm_live_partitioned_state_actuator_summary& summary) {
  std::memset(&summary, 0, sizeof(summary));
  summary.struct_size = sizeof(summary);
  summary.abi_version = 216;
  summary.status = certificate.status;
  summary.accepted = certificate.accepted;
  summary.evaluated = certificate.evaluated;
  summary.requested_cell_budget = certificate.requested_cell_budget;
  summary.achieved_cell_count = certificate.achieved_cell_count;
  summary.split_count = certificate.split_count;
  summary.active_joint_count = certificate.active_joint_count;
  summary.robust_actuator_feasible = certificate.robust_actuator_feasible;
  summary.cover_complete = certificate.cover_complete;
  summary.nominal_star_partition = certificate.nominal_star_partition;
  summary.partition_bound_nonworsening = certificate.partition_bound_nonworsening;
  summary.finite_partition_correlation_recovered =
      certificate.finite_partition_correlation_recovered;
  summary.full_effort_velocity_correlation_preserved =
      certificate.full_effort_velocity_correlation_preserved;
  summary.execution_authorized = certificate.execution_authorized;
  summary.limiting_constraint = certificate.limiting_constraint;
  summary.evaluation_id = certificate.evaluation_id;
  summary.witness_id = certificate.witness_id;
  summary.state_intervals_id = certificate.state_intervals_id;
  summary.registry_id = certificate.registry_id;
  summary.limiting_cell_id = certificate.limiting_cell_id;
  summary.limiting_actuator_id = certificate.limiting_actuator_id;
  summary.limiting_joint_id = certificate.limiting_joint_id;
  summary.baseline_maximum_constraint_ratio =
      certificate.baseline_maximum_constraint_ratio;
  summary.maximum_constraint_ratio = certificate.maximum_constraint_ratio;
}
}

extern "C" uint32_t wm_evaluate_live_partitioned_state_actuator_feasibility(
    const wm_live_partitioned_state_actuator_request* request,
    wm_live_partitioned_state_actuator_certificate* output,
    wm_live_partitioned_state_actuator_summary* output_summary) {
  if (!request || !output || !output_summary || !request->baseline_request ||
      !request->baseline_certificate || !request->witnesses)
    return invalid;
  const void* inputs[] = {request, request->baseline_request,
                          request->baseline_certificate, request->witnesses};
  const size_t sizes[] = {sizeof(*request), sizeof(*request->baseline_request),
                          sizeof(*request->baseline_certificate),
                          sizeof(*request->witnesses)};
  if (overlaps(output, sizeof(*output), output_summary, sizeof(*output_summary)))
    return alias;
  for (uint32_t i = 0; i < 4; ++i)
    if (overlaps(output, sizeof(*output), inputs[i], sizes[i]) ||
        overlaps(output_summary, sizeof(*output_summary), inputs[i], sizes[i]))
      return alias;
  if (request->struct_size != sizeof(*request) || request->abi_version != 216 ||
      request->proposal_only != 1 || !request->revision || request->reserved0 ||
      request->reserved1 || request->reserved2 || !request->evidence_hash ||
      !request->evaluation_id || !request->provenance_hash ||
      !request->requested_cell_budget ||
      request->requested_cell_budget > WM_LIVE_PARTITIONED_STATE_ACTUATOR_MAX_CELLS ||
      !request->expected_baseline_certificate_identity ||
      !request->expected_witness_identity ||
      request->expected_baseline_certificate_identity !=
          content_id(request->baseline_certificate,
                     sizeof(*request->baseline_certificate)) ||
      request->expected_witness_identity !=
          content_id(request->witnesses, sizeof(*request->witnesses)))
    return invalid;

  const auto& baseline_request = *request->baseline_request;
  const auto& baseline = *request->baseline_certificate;
  const auto& witnesses = *request->witnesses;
  if (!baseline_request.state_intervals || !baseline_request.combined_dynamics ||
      !baseline_request.parameter_interval || !baseline_request.assembly ||
      !baseline_request.effort || !baseline_request.uncertainty ||
      !baseline_request.registry || baseline.abi_version != 215 ||
      baseline.evaluated != 1 || baseline.abstained || !baseline.accepted ||
      baseline.state_intervals_identity !=
          content_id(baseline_request.state_intervals,
                     sizeof(*baseline_request.state_intervals)) ||
      witnesses.struct_size != sizeof(witnesses) || witnesses.abi_version != 207 ||
      witnesses.accepted != 1 || witnesses.evaluated != 1 || witnesses.abstained ||
      witnesses.lineage_valid != 1 || witnesses.interval_images_exact != 1 ||
      witnesses.proposal_only != 1 ||
      baseline_request.state_intervals->witness_id != witnesses.witness_id ||
      baseline_request.state_intervals->witness_identity !=
          request->expected_witness_identity)
    return invalid;
  wm_live_combined_interval_actuator_certificate replayed{};
  wm_live_combined_interval_actuator_summary replayed_summary{};
  if (wm_evaluate_live_combined_interval_actuator_feasibility(
          &baseline_request, &replayed, &replayed_summary) != 0 ||
      std::memcmp(&replayed, &baseline, sizeof(baseline)) != 0)
    return invalid;

  const auto& source = *baseline_request.state_intervals;
  if (!source.active_joint_count ||
      source.active_joint_count > WM_MAX_DYNAMICS_BODIES ||
      witnesses.witness_count != source.active_joint_count)
    return invalid;
  int witness_for_joint[WM_MAX_DYNAMICS_BODIES]{};
  for (uint32_t i = 0; i < source.active_joint_count; ++i) {
    const auto& state = source.results[i];
    const int wi = witness_index(witnesses, state.target_channel_id, state.entity_id);
    if (wi < 0)
      return invalid;
    const auto& witness = witnesses.witnesses[wi];
    if (witness.struct_size != sizeof(witness) || witness.abi_version != 207 ||
        witness.interval_image_exact != 1 || witness.endpoint_equation_exact != 1 ||
        witness.reserved0 || !witness.target_channel_id || !witness.entity_id ||
        !is_finite(witness.position_gain) || !is_finite(witness.velocity_gain) ||
        !is_finite(witness.bias) ||
        !exact_source_affine_image(state, witness) ||
        !is_finite(request->position_scales[i]) || request->position_scales[i] <= 0 ||
        !is_finite(request->velocity_scales[i]) || request->velocity_scales[i] <= 0)
      return invalid;
    witness_for_joint[i] = wi;
  }
  for (uint32_t i = source.active_joint_count; i < WM_MAX_DYNAMICS_BODIES; ++i)
    if (request->position_scales[i] != 0 || request->velocity_scales[i] != 0)
      return invalid;

  std::unique_ptr<wm_live_inverse_dynamics_state_intervals_certificate[]> owned_states(
      new (std::nothrow) wm_live_inverse_dynamics_state_intervals_certificate[
          WM_LIVE_PARTITIONED_STATE_ACTUATOR_MAX_CELLS]);
  if (!owned_states) return invalid;
  auto* cell_states = owned_states.get();
  std::memset(cell_states, 0,
              sizeof(*cell_states) *
                  WM_LIVE_PARTITIONED_STATE_ACTUATOR_MAX_CELLS);
  uint32_t cell_depths[WM_LIVE_PARTITIONED_STATE_ACTUATOR_MAX_CELLS]{};
  cell_states[0] = source;
  cell_depths[0] = 0;
  uint32_t cell_count = 1;
  while (cell_count < request->requested_cell_budget) {
    bool found = false;
    double best_score = -1;
    uint64_t best_joint_id = 0;
    uint32_t best_cell = 0, best_joint = 0, best_kind = 0;
    for (uint32_t cell = 0; cell < cell_count; ++cell) {
      for (uint32_t joint = 0; joint < source.active_joint_count; ++joint) {
        const auto& state = cell_states[cell].results[joint];
        const double lower[] = {state.position_lower, state.velocity_lower};
        const double nominal[] = {state.position_nominal, state.velocity_nominal};
        const double upper[] = {state.position_upper, state.velocity_upper};
        const double scales[] = {request->position_scales[joint],
                                 request->velocity_scales[joint]};
        for (uint32_t kind = 0; kind < 2; ++kind) {
          if (!(lower[kind] < nominal[kind] && nominal[kind] < upper[kind]))
            continue;
          const double score = (upper[kind] - lower[kind]) / scales[kind];
          const bool better = !found || score > best_score ||
              (score == best_score &&
               (state.joint_id < best_joint_id ||
                (state.joint_id == best_joint_id &&
                 (kind < best_kind ||
                  (kind == best_kind && cell < best_cell)))));
          if (better) {
            found = true;
            best_score = score;
            best_joint_id = state.joint_id;
            best_cell = cell;
            best_joint = joint;
            best_kind = kind;
          }
        }
      }
    }
    if (!found) break;
    cell_states[cell_count] = cell_states[best_cell];
    cell_depths[cell_count] = cell_depths[best_cell] + 1;
    ++cell_depths[best_cell];
    auto& lower_half = cell_states[best_cell].results[best_joint];
    auto& upper_half = cell_states[cell_count].results[best_joint];
    if (best_kind == 0) {
      lower_half.position_upper = lower_half.position_nominal;
      upper_half.position_lower = upper_half.position_nominal;
    } else {
      lower_half.velocity_upper = lower_half.velocity_nominal;
      upper_half.velocity_lower = upper_half.velocity_nominal;
    }
    if (!update_affine_image(lower_half,
                             witnesses.witnesses[witness_for_joint[best_joint]]) ||
        !update_affine_image(upper_half,
                             witnesses.witnesses[witness_for_joint[best_joint]]))
      return invalid;
    reaggregate(cell_states[best_cell]);
    reaggregate(cell_states[cell_count]);
    ++cell_count;
  }

  std::unique_ptr<wm_live_partitioned_state_actuator_certificate> owned_certificate(
      new (std::nothrow) wm_live_partitioned_state_actuator_certificate{});
  if (!owned_certificate) return invalid;
  auto& certificate = *owned_certificate;
  std::memset(&certificate, 0, sizeof(certificate));
  certificate.struct_size = sizeof(certificate);
  certificate.abi_version = 216;
  certificate.accepted = 1;
  certificate.status = WM_LIVE_PARTITIONED_STATE_ACTUATOR_EVALUATED;
  certificate.requested_cell_budget = request->requested_cell_budget;
  certificate.achieved_cell_count = cell_count;
  certificate.stop_reason = cell_count == request->requested_cell_budget
      ? WM_LIVE_PARTITIONED_STATE_ACTUATOR_STOP_BUDGET
      : WM_LIVE_PARTITIONED_STATE_ACTUATOR_STOP_UNSPLITTABLE;
  certificate.split_count = cell_count - 1;
  certificate.active_joint_count = source.active_joint_count;
  certificate.baseline_robust_actuator_feasible = baseline.robust_actuator_feasible;
  certificate.baseline_reproduced = 1;
  certificate.affine_laws_revalidated = 1;
  certificate.cover_complete = 1;
  certificate.cells_inside_source = 1;
  certificate.nominal_star_partition = 1;
  certificate.outward_rounding_applied = 1;
  certificate.proposal_only = 1;
  certificate.evidence_hash = request->evidence_hash;
  certificate.evaluation_id = request->evaluation_id;
  certificate.provenance_hash = request->provenance_hash;
  certificate.baseline_certificate_identity =
      request->expected_baseline_certificate_identity;
  certificate.witness_identity = request->expected_witness_identity;
  certificate.witness_id = witnesses.witness_id;
  certificate.state_intervals_id = source.state_intervals_id;
  certificate.parameter_interval_id = baseline.parameter_interval_id;
  certificate.registry_id = baseline.registry_id;
  certificate.model_id = baseline.model_id;
  certificate.embodiment_id = baseline.embodiment_id;
  certificate.action_space_id = baseline.action_space_id;
  certificate.baseline_maximum_constraint_ratio = baseline.maximum_constraint_ratio;
  bool all_feasible = true;
  double system_worst = -1;

  for (uint32_t cell = 0; cell < cell_count; ++cell) {
    auto& state = cell_states[cell];
    const uint64_t state_identity = content_id(&state, sizeof(state));
    wm_live_state_parameter_interval_dynamics_request dynamics{};
    dynamics.struct_size = sizeof(dynamics);
    dynamics.abi_version = 214;
    dynamics.proposal_only = 1;
    dynamics.revision = request->revision;
    dynamics.evidence_hash = baseline_request.combined_dynamics->evidence_hash;
    dynamics.interval_effort_id = baseline_request.combined_dynamics->interval_effort_id;
    dynamics.provenance_hash = baseline_request.combined_dynamics->provenance_hash;
    dynamics.expected_state_intervals_identity = state_identity;
    dynamics.expected_parameter_interval_identity =
        baseline_request.expected_parameter_interval_identity;
    dynamics.expected_assembly_identity = baseline_request.expected_assembly_identity;
    dynamics.expected_effort_identity = baseline_request.expected_effort_identity;
    dynamics.expected_uncertainty_identity = baseline_request.expected_uncertainty_identity;
    dynamics.state_intervals = &state;
    dynamics.parameter_interval = baseline_request.parameter_interval;
    dynamics.assembly = baseline_request.assembly;
    dynamics.effort = baseline_request.effort;
    dynamics.uncertainty = baseline_request.uncertainty;
    wm_live_state_parameter_interval_dynamics_certificate combined{};
    wm_live_state_parameter_interval_dynamics_summary dynamics_summary{};
    if (wm_evaluate_live_state_parameter_interval_inverse_dynamics(
            &dynamics, &combined, &dynamics_summary) != 0)
      return invalid;
    wm_live_combined_interval_actuator_request actuator = baseline_request;
    actuator.revision = request->revision;
    actuator.evidence_hash = request->evidence_hash;
    actuator.evaluation_id = request->evaluation_id;
    actuator.provenance_hash = request->provenance_hash;
    actuator.expected_combined_dynamics_identity =
        content_id(&combined, sizeof(combined));
    actuator.expected_state_intervals_identity = state_identity;
    actuator.combined_dynamics = &combined;
    actuator.state_intervals = &state;
    wm_live_combined_interval_actuator_certificate evaluated{};
    wm_live_combined_interval_actuator_summary actuator_summary{};
    if (wm_evaluate_live_combined_interval_actuator_feasibility(
            &actuator, &evaluated, &actuator_summary) != 0 || evaluated.abstained ||
        !evaluated.evaluated)
      return invalid;

    auto& cell_result = certificate.cells[cell];
    cell_result.struct_size = sizeof(cell_result);
    cell_result.abi_version = 216;
    cell_result.cell_index = cell;
    cell_result.split_depth = cell_depths[cell];
    cell_result.active_joint_count = source.active_joint_count;
    cell_result.robust_actuator_feasible = evaluated.robust_actuator_feasible;
    cell_result.limiting_constraint = evaluated.limiting_constraint;
    cell_result.cell_id = content_id(&state, sizeof(state));
    cell_result.limiting_actuator_id = evaluated.limiting_actuator_id;
    cell_result.limiting_joint_id = evaluated.limiting_joint_id;
    cell_result.maximum_constraint_ratio = evaluated.maximum_constraint_ratio;
    for (uint32_t joint = 0; joint < source.active_joint_count; ++joint) {
      const auto& state_result = state.results[joint];
      cell_result.position_lower[joint] = state_result.position_lower;
      cell_result.position_upper[joint] = state_result.position_upper;
      cell_result.velocity_lower[joint] = state_result.velocity_lower;
      cell_result.velocity_upper[joint] = state_result.velocity_upper;
      cell_result.acceleration_lower[joint] = state_result.acceleration_lower;
      cell_result.acceleration_upper[joint] = state_result.acceleration_upper;
      cell_result.effort_lower[joint] =
          combined.results[state_result.body_index].effort_lower;
      cell_result.effort_upper[joint] =
          combined.results[state_result.body_index].effort_upper;
    }
    all_feasible = all_feasible && evaluated.robust_actuator_feasible;
    if (evaluated.maximum_constraint_ratio > system_worst ||
        (evaluated.maximum_constraint_ratio == system_worst &&
         (!certificate.limiting_cell_id ||
          cell_result.cell_id < certificate.limiting_cell_id))) {
      system_worst = evaluated.maximum_constraint_ratio;
      certificate.maximum_constraint_ratio = evaluated.maximum_constraint_ratio;
      certificate.limiting_constraint = evaluated.limiting_constraint;
      certificate.limiting_cell_id = cell_result.cell_id;
      certificate.limiting_actuator_id = evaluated.limiting_actuator_id;
      certificate.limiting_joint_id = evaluated.limiting_joint_id;
    }
    for (uint32_t joint = 0; joint < evaluated.evaluated_count; ++joint) {
      const auto& source_result = evaluated.results[joint];
      auto& result = certificate.results[joint];
      if (cell == 0) {
        result.struct_size = sizeof(result);
        result.abi_version = 216;
        result.result_index = joint;
        result.body_index = source_result.body_index;
        result.joint_type = source_result.joint_type;
        result.dimension_kind = source_result.dimension_kind;
        result.robust_actuator_feasible = 1;
        result.actuator_id = source_result.actuator_id;
        result.body_id = source_result.body_id;
        result.joint_id = source_result.joint_id;
      } else if (result.joint_id != source_result.joint_id ||
                 result.actuator_id != source_result.actuator_id) {
        return invalid;
      }
      result.robust_actuator_feasible =
          result.robust_actuator_feasible && source_result.robust_feasible;
      const double finite_candidate_ratio = std::max(
          std::max(source_result.maximum_continuous_ratio,
                   source_result.maximum_peak_ratio),
          std::max(std::max(source_result.maximum_speed_ratio,
                            source_result.maximum_envelope_ratio),
                   source_result.peak_duration_ratio));
      const double candidate_ratio = source_result.quadrant_feasible
          ? finite_candidate_ratio : infinity;
      if (cell == 0 || candidate_ratio > result.maximum_constraint_ratio) {
        result.maximum_constraint_ratio = candidate_ratio;
        result.limiting_constraint = source_result.limiting_constraint;
        result.limiting_cell_id = cell_result.cell_id;
        result.limiting_joint_effort = source_result.limiting_joint_effort;
        result.limiting_joint_velocity = source_result.limiting_joint_velocity;
      }
      result.next_peak_exposure_s =
          std::max(result.next_peak_exposure_s, source_result.next_peak_exposure_s);
      auto& next = certificate.next_exposures[joint];
      if (cell == 0) next = evaluated.next_exposures[joint];
      else next.peak_exposure_s =
          std::max(next.peak_exposure_s,
                   evaluated.next_exposures[joint].peak_exposure_s);
    }
  }
  certificate.robust_actuator_feasible = all_feasible;
  certificate.cell_dynamics_replayed = 1;
  certificate.same_cell_actuator_evaluated = 1;
  certificate.exposure_updated_once = 1;
  certificate.partition_bound_nonworsening =
      no_worse(certificate.maximum_constraint_ratio,
               certificate.baseline_maximum_constraint_ratio);
  if (!certificate.partition_bound_nonworsening) return invalid;
  certificate.finite_partition_correlation_recovered =
      certificate.split_count != 0;
  certificate.evaluated = 1;
  summarize(certificate, *output_summary);
  std::memcpy(output, &certificate, sizeof(certificate));
  return 0;
}
