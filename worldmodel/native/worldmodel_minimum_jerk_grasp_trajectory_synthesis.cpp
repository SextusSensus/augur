#include "worldmodel_minimum_jerk_grasp_trajectory_synthesis.h"
#include "worldmodel_certificate_arena.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t invalid = 1, alias = 7;
uint64_t id(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  if (!a || !b || !an || !bn) return false;
  const auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y ? y - x < an : x - y < bn;
}
bool finite3(const double x[3]) {
  return std::isfinite(x[0]) && std::isfinite(x[1]) && std::isfinite(x[2]);
}
bool spd(const double *a) {
  for (int i = 0; i < 3; ++i) for (int j = 0; j < 3; ++j)
    if (!std::isfinite(a[3 * i + j]) || std::fabs(a[3 * i + j] - a[3 * j + i]) > 1e-12)
      return false;
  const double d1 = a[0], d2 = a[0] * a[4] - a[1] * a[3];
  const double d3 = a[0] * (a[4] * a[8] - a[5] * a[7]) -
      a[1] * (a[3] * a[8] - a[5] * a[6]) +
      a[2] * (a[3] * a[7] - a[4] * a[6]);
  return d1 > 0 && d2 > 0 && d3 > 0;
}
double ds(double tau, double duration) {
  return (30 * tau * tau - 60 * tau * tau * tau + 30 * tau * tau * tau * tau) / duration;
}
double dds(double tau, double duration) {
  return (60 * tau - 180 * tau * tau + 120 * tau * tau * tau) / (duration * duration);
}
struct generated_identity_material {
  uint64_t synthesis, candidate;
  uint32_t index, count;
  double duration;
};
struct certificate_material {
  uint64_t input, decision_request, decision_certificate;
  uint32_t count, selected, abstained, reserved;
  double durations[WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES];
  double selected_duration;
};
}

extern "C" uint32_t wm_synthesize_minimum_jerk_grasp_trajectory(
    const wm_minimum_jerk_grasp_synthesis_request *q,
    wm_minimum_jerk_grasp_synthesis_certificate *certificate,
    wm_minimum_jerk_grasp_synthesis_summary *summary) {
  if (!q || !certificate || !summary) return invalid;
  if (overlaps(q, sizeof(*q), certificate, sizeof(*certificate)) ||
      overlaps(q, sizeof(*q), summary, sizeof(*summary)) ||
      overlaps(certificate, sizeof(*certificate), summary, sizeof(*summary))) return alias;
  if (q->struct_size != sizeof(*q) || q->abi_version != 244 || q->synthesis_only != 1 ||
      q->reserved0 || q->candidate_count < 2 ||
      q->candidate_count > WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES ||
      q->contact_count < 2 || q->contact_count > WM_GRASP_TRAJECTORY_MAX_CONTACTS ||
      q->external_wrench_count == 0 || q->external_wrench_count > WM_FORCE_CLOSURE_MAX_SCENARIOS ||
      !q->evidence_hash || !q->synthesis_request_id || !q->provenance_hash || !q->sealing_identity ||
      !q->world_frame_id || q->inertia_frame_id != q->world_frame_id ||
      !q->expected_base_template_identity || !std::isfinite(q->mass_kg) || q->mass_kg <= 0 ||
      !spd(q->inertia_com_world_kg_m2) || !finite3(q->translation_delta_world_m) ||
      !finite3(q->rotation_axis_world) || !std::isfinite(q->rotation_angle_rad) ||
      !std::isfinite(q->minimum_duration_s) || q->minimum_duration_s <= 0 ||
      !std::isfinite(q->maximum_duration_s) || q->maximum_duration_s <= q->minimum_duration_s ||
      !finite3(q->gravity_world_m_s2) || !std::isfinite(q->goal_weight) || q->goal_weight < 0 ||
      !std::isfinite(q->utilization_weight) || q->utilization_weight < 0 ||
      !std::isfinite(q->dissipation_weight) || q->dissipation_weight < 0 ||
      (q->goal_weight == 0 && q->utilization_weight == 0 && q->dissipation_weight == 0) ||
      !std::isfinite(q->energy_reference_j) || q->energy_reference_j <= 0 ||
      !std::isfinite(q->cost_tie_tolerance) || q->cost_tie_tolerance < 0 ||
      q->base_force_template.struct_size != sizeof(q->base_force_template) ||
      q->base_force_template.abi_version != 238 || q->base_force_template.proposal_only != 1 ||
      q->base_force_template.revision != q->revision ||
      q->base_force_template.contact_count != q->contact_count ||
      q->expected_base_template_identity != id(&q->base_force_template,
          sizeof(q->base_force_template))) return invalid;
  const double axis_norm = std::hypot(q->rotation_axis_world[0],
      std::hypot(q->rotation_axis_world[1], q->rotation_axis_world[2]));
  if (q->rotation_angle_rad != 0 && std::fabs(axis_norm - 1) > 1e-10) return invalid;
  for (uint32_t w = 0; w < q->external_wrench_count; ++w)
    if (!finite3(q->external_wrenches[w].force_world_n) ||
        !finite3(q->external_wrenches[w].torque_world_nm)) return invalid;
  bool mapped[WM_GRASP_TRAJECTORY_MAX_CONTACTS]{};
  for (uint32_t c = 0; c < q->contact_count; ++c) {
    const auto &seed = q->contacts[c];
    if (seed.geometry_contact_index >= q->contact_count || mapped[seed.geometry_contact_index] ||
        seed.require_stick > 1 || seed.reserved0 || !seed.contact_frame_id || !seed.profile_id ||
        seed.expected_initial_revision != seed.initial_state.revision ||
        !seed.expected_initial_state_identity || seed.expected_initial_state_identity !=
            id(&seed.initial_state, sizeof(seed.initial_state)) ||
        !std::isfinite(seed.normal_stiffness_n_m) || seed.normal_stiffness_n_m <= 0 ||
        !std::isfinite(seed.normal_damping_n_s_m) || seed.normal_damping_n_s_m < 0 ||
        !std::isfinite(seed.tangential_stiffness_n_m) || seed.tangential_stiffness_n_m <= 0 ||
        !std::isfinite(seed.friction_coefficient) || seed.friction_coefficient < 0 ||
        !std::isfinite(seed.energy_tolerance_j) || seed.energy_tolerance_j <= 0 ||
        seed.friction_coefficient !=
            q->base_force_template.contacts[seed.geometry_contact_index].friction_coefficient)
      return invalid;
    mapped[seed.geometry_contact_index] = true;
  }

  wm_minimum_jerk_grasp_synthesis_certificate out{};
  out.struct_size = sizeof(out); out.abi_version = 244; out.accepted = 1;
  out.status = WM_MINIMUM_JERK_GRASP_SYNTHESIS_COMPLETE;
  out.candidate_count = q->candidate_count; out.generated_step_count = 8;
  out.trajectories_generated = 1; out.analytic_endpoint_constraints_satisfied = 1;
  out.rigid_grasp_relative_velocity_assumption = 1; out.evidence_hash = q->evidence_hash;
  out.synthesis_request_id = q->synthesis_request_id; out.provenance_hash = q->provenance_hash;
  out.input_content_identity = id(q, sizeof(*q));
  auto &decision = out.generated_decision_request;
  decision.struct_size = sizeof(decision); decision.abi_version = 243;
  decision.recommendation_only = 1; decision.candidate_count = q->candidate_count;
  decision.evidence_hash = q->evidence_hash; decision.decision_request_id =
      q->synthesis_request_id ^ UINT64_C(0x9e3779b97f4a7c15);
  decision.provenance_hash = q->provenance_hash; decision.sealing_identity = q->sealing_identity;
  decision.goal_weight = q->goal_weight; decision.utilization_weight = q->utilization_weight;
  decision.dissipation_weight = q->dissipation_weight;
  decision.energy_reference_j = q->energy_reference_j;
  decision.cost_tie_tolerance = q->cost_tie_tolerance;
  const double ratio = q->maximum_duration_s / q->minimum_duration_s;
  for (uint32_t k = 0; k < q->candidate_count; ++k) {
    double duration = q->minimum_duration_s * std::pow(ratio,
        static_cast<double>(k) / static_cast<double>(q->candidate_count - 1));
    if (k == 0) duration = q->minimum_duration_s;
    if (k + 1 == q->candidate_count) duration = q->maximum_duration_s;
    if (!std::isfinite(duration) || (k && !(duration > out.generated_durations_s[k - 1]))) return invalid;
    out.generated_durations_s[k] = duration;
    auto &candidate = decision.candidates[k]; candidate.priority = k + 1;
    generated_identity_material gm{q->synthesis_request_id, q->evidence_hash, k, q->candidate_count,
        duration};
    candidate.candidate_id = id(&gm, sizeof(gm));
    candidate.normalized_goal_cost = duration / q->maximum_duration_s;
    auto &trajectory = candidate.trajectory_request;
    trajectory.struct_size = sizeof(trajectory); trajectory.abi_version = 242;
    trajectory.analysis_only = 1; trajectory.revision = q->revision;
    trajectory.contact_count = q->contact_count; trajectory.step_count = 8;
    trajectory.evidence_hash = candidate.candidate_id;
    trajectory.trajectory_request_id = candidate.candidate_id ^ UINT64_C(0xd6e8feb86659fd93);
    trajectory.provenance_hash = q->provenance_hash; trajectory.sealing_identity = q->sealing_identity;
    trajectory.world_frame_id = q->world_frame_id; trajectory.inertia_frame_id = q->inertia_frame_id;
    trajectory.mass_kg = q->mass_kg;
    std::memcpy(trajectory.inertia_com_world_kg_m2, q->inertia_com_world_kg_m2,
        sizeof(trajectory.inertia_com_world_kg_m2));
    trajectory.base_force_template = q->base_force_template;
    trajectory.expected_base_template_identity = q->expected_base_template_identity;
    for (uint32_t c = 0; c < q->contact_count; ++c) {
      const auto &seed = q->contacts[c]; auto &profile = trajectory.contacts[c];
      profile.geometry_contact_index = seed.geometry_contact_index;
      profile.require_stick = seed.require_stick;
      profile.expected_initial_revision = seed.expected_initial_revision;
      profile.contact_frame_id = seed.contact_frame_id; profile.profile_id = seed.profile_id;
      profile.expected_initial_state_identity = seed.expected_initial_state_identity;
      profile.normal_stiffness_n_m = seed.normal_stiffness_n_m;
      profile.normal_damping_n_s_m = seed.normal_damping_n_s_m;
      profile.tangential_stiffness_n_m = seed.tangential_stiffness_n_m;
      profile.friction_coefficient = seed.friction_coefficient;
      profile.energy_tolerance_j = seed.energy_tolerance_j;
      profile.initial_state = seed.initial_state;
    }
    for (uint32_t s = 0; s < 8; ++s) {
      const double tau = (static_cast<double>(s) + 0.5) / 8.0;
      const double velocity_scale = ds(tau, duration), acceleration_scale = dds(tau, duration);
      auto &step = trajectory.steps[s]; step.external_wrench_count = q->external_wrench_count;
      generated_identity_material sm{candidate.candidate_id, q->synthesis_request_id, s, 8,
          duration};
      step.step_id = id(&sm, sizeof(sm)); step.step_s = duration / 8.0;
      std::memcpy(step.gravity_world_m_s2, q->gravity_world_m_s2,
          sizeof(step.gravity_world_m_s2));
      for (int j = 0; j < 3; ++j) {
        step.linear_acceleration_world_m_s2[j] = q->translation_delta_world_m[j] * acceleration_scale;
        const double axis = q->rotation_angle_rad == 0 ? 0 : q->rotation_axis_world[j];
        step.angular_velocity_world_rad_s[j] = axis * q->rotation_angle_rad * velocity_scale;
        step.angular_acceleration_world_rad_s2[j] = axis * q->rotation_angle_rad * acceleration_scale;
      }
      std::memcpy(step.external_wrenches, q->external_wrenches,
          sizeof(step.external_wrenches[0]) * q->external_wrench_count);
    }
    candidate.expected_trajectory_request_identity = id(&trajectory, sizeof(trajectory));
  }
  out.generated_decision_request_identity = id(&decision, sizeof(decision));
  wm_physical_grasp_trajectory_decision_summary decision_summary{};
  if (wm_decide_physical_grasp_trajectory(&decision, &out.decision_certificate,
      &decision_summary) != 0) return invalid;
  if (!out.decision_certificate.accepted || out.decision_certificate.input_content_identity !=
          out.generated_decision_request_identity ||
      out.decision_certificate.decision_request_id != decision.decision_request_id ||
      decision_summary.decision_certificate_id != out.decision_certificate.decision_certificate_id)
    return invalid;
  out.recommendation_emitted = out.decision_certificate.recommendation_emitted;
  out.abstained = out.decision_certificate.abstained;
  out.selected_candidate_index = out.decision_certificate.selected_candidate_index;
  if (out.selected_candidate_index)
    out.selected_duration_s = out.generated_durations_s[out.selected_candidate_index - 1];
  certificate_material cm{}; cm.input = out.input_content_identity;
  cm.decision_request = out.generated_decision_request_identity;
  cm.decision_certificate = out.decision_certificate.decision_certificate_id;
  cm.count = q->candidate_count; cm.selected = out.selected_candidate_index; cm.abstained = out.abstained;
  std::memcpy(cm.durations, out.generated_durations_s, sizeof(cm.durations));
  cm.selected_duration = out.selected_duration_s;
  out.synthesis_certificate_id = id(&cm, sizeof(cm));
  wm_minimum_jerk_grasp_synthesis_summary brief{};
  brief.struct_size = sizeof(brief); brief.abi_version = 244; brief.status = out.status;
  brief.accepted = 1; brief.candidate_count = q->candidate_count;
  brief.recommendation_emitted = out.recommendation_emitted; brief.abstained = out.abstained;
  brief.selected_candidate_index = out.selected_candidate_index;
  brief.synthesis_request_id = q->synthesis_request_id;
  brief.synthesis_certificate_id = out.synthesis_certificate_id;
  brief.selected_candidate_id = out.decision_certificate.selected_candidate_id;
  brief.decision_certificate_id = out.decision_certificate.decision_certificate_id;
  brief.selected_duration_s = out.selected_duration_s;
  brief.selected_score = decision_summary.selected_score;
  brief.selected_peak_utilization = decision_summary.selected_peak_utilization;
  *certificate = out; *summary = brief; return 0;
}
