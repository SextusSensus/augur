#include "worldmodel_multicontact_grasp_trajectory_analysis.h"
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
struct child_identity_material {
  uint64_t trajectory, step, profile, prior;
  uint32_t step_index, contact_index;
};
struct dynamic_identity_material {
  uint64_t trajectory, step, base, contact_evidence;
  uint32_t step_index, revision;
};
struct certificate_material {
  uint64_t input, base;
  uint32_t viable, reason, step, contact;
  uint64_t final_states[WM_GRASP_TRAJECTORY_MAX_CONTACTS];
  double peak_utilization, total_dissipation;
};
void record_failure(wm_multicontact_grasp_trajectory_certificate &out,
                    uint32_t reason, uint32_t step, uint32_t contact) {
  if (out.first_failure_reason == WM_GRASP_TRAJECTORY_FAILURE_NONE) {
    out.first_failure_reason = reason;
    out.first_failure_step = step + 1;
    out.first_failure_contact = contact == UINT32_MAX ? 0 : contact + 1;
  }
}
}

extern "C" uint32_t wm_analyze_multicontact_grasp_trajectory(
    const wm_multicontact_grasp_trajectory_request *q,
    wm_multicontact_grasp_trajectory_certificate *certificate,
    wm_multicontact_grasp_trajectory_summary *summary) {
  if (!q || !certificate || !summary) return invalid;
  if (overlaps(q, sizeof(*q), certificate, sizeof(*certificate)) ||
      overlaps(q, sizeof(*q), summary, sizeof(*summary)) ||
      overlaps(certificate, sizeof(*certificate), summary, sizeof(*summary))) return alias;
  if (q->struct_size != sizeof(*q) || q->abi_version != 242 || q->analysis_only != 1 ||
      q->reserved0 || q->reserved1 || q->contact_count < 2 ||
      q->contact_count > WM_GRASP_TRAJECTORY_MAX_CONTACTS || q->step_count == 0 ||
      q->step_count > WM_GRASP_TRAJECTORY_MAX_STEPS || !q->evidence_hash ||
      !q->trajectory_request_id || !q->provenance_hash || !q->sealing_identity ||
      !q->world_frame_id || q->inertia_frame_id != q->world_frame_id ||
      !q->expected_base_template_identity || !std::isfinite(q->mass_kg) || q->mass_kg <= 0 ||
      !spd(q->inertia_com_world_kg_m2) ||
      q->base_force_template.struct_size != sizeof(q->base_force_template) ||
      q->base_force_template.abi_version != 238 || q->base_force_template.proposal_only != 1 ||
      q->base_force_template.revision != q->revision ||
      q->base_force_template.contact_count != q->contact_count ||
      q->base_force_template.tick > std::numeric_limits<uint64_t>::max() - q->step_count ||
      q->expected_base_template_identity != id(&q->base_force_template, sizeof(q->base_force_template))) return invalid;
  wm_polyhedral_force_closure_certificate template_certificate{};
  wm_polyhedral_force_closure_summary template_summary{};
  if (wm_certify_polyhedral_force_closure(&q->base_force_template,
      &template_certificate, &template_summary) != 0) return invalid;
  bool mapped[WM_GRASP_TRAJECTORY_MAX_CONTACTS]{};
  for (uint32_t c = 0; c < q->contact_count; ++c) {
    const auto &p = q->contacts[c];
    if (p.geometry_contact_index >= q->contact_count || mapped[p.geometry_contact_index] ||
        p.require_stick > 1 || p.reserved0 ||
        p.expected_initial_revision != p.initial_state.revision || !p.contact_frame_id ||
        !p.profile_id || !p.expected_initial_state_identity ||
        p.expected_initial_state_identity != id(&p.initial_state, sizeof(p.initial_state)) ||
        !std::isfinite(p.normal_stiffness_n_m) || p.normal_stiffness_n_m <= 0 ||
        !std::isfinite(p.normal_damping_n_s_m) || p.normal_damping_n_s_m < 0 ||
        !std::isfinite(p.tangential_stiffness_n_m) || p.tangential_stiffness_n_m <= 0 ||
        !std::isfinite(p.friction_coefficient) || p.friction_coefficient < 0 ||
        !std::isfinite(p.energy_tolerance_j) || p.energy_tolerance_j <= 0 ||
        p.friction_coefficient != q->base_force_template.contacts[p.geometry_contact_index].friction_coefficient)
      return invalid;
    mapped[p.geometry_contact_index] = true;
    for (uint32_t s = 0; s < q->step_count; ++s)
      if (!std::isfinite(p.normal_compression_rate_m_s[s]) ||
          !std::isfinite(p.tangential_relative_velocity_m_s[s][0]) ||
          !std::isfinite(p.tangential_relative_velocity_m_s[s][1])) return invalid;
  }
  for (uint32_t s = 0; s < q->step_count; ++s) {
    const auto &m = q->steps[s];
    if (!m.step_id || m.reserved0 || m.reserved1 || m.reserved2 ||
        !std::isfinite(m.step_s) || m.step_s <= 0 ||
        m.external_wrench_count == 0 || m.external_wrench_count > WM_FORCE_CLOSURE_MAX_SCENARIOS ||
        !finite3(m.gravity_world_m_s2) || !finite3(m.linear_acceleration_world_m_s2) ||
        !finite3(m.angular_velocity_world_rad_s) || !finite3(m.angular_acceleration_world_rad_s2))
      return invalid;
    for (uint32_t w = 0; w < m.external_wrench_count; ++w)
      if (!finite3(m.external_wrenches[w].force_world_n) ||
          !finite3(m.external_wrenches[w].torque_world_nm)) return invalid;
  }

  wm_multicontact_grasp_trajectory_certificate out{};
  out.struct_size = sizeof(out); out.abi_version = 242; out.accepted = 1;
  out.status = WM_MULTICONTACT_GRASP_TRAJECTORY_COMPLETE;
  out.contact_count = q->contact_count; out.step_count = q->step_count;
  out.analysis_complete = 1; out.bounded_supplied_motion_rollout_only = 1;
  out.evidence_hash = q->evidence_hash; out.trajectory_request_id = q->trajectory_request_id;
  out.provenance_hash = q->provenance_hash; out.input_content_identity = id(q, sizeof(*q));
  out.base_template_identity = q->expected_base_template_identity;
  wm_stick_slip_contact_state states[WM_GRASP_TRAJECTORY_MAX_CONTACTS]{};
  for (uint32_t c = 0; c < q->contact_count; ++c) states[c] = q->contacts[c].initial_state;
  double total_dissipation = 0, peak_utilization = 0;

  for (uint32_t s = 0; s < q->step_count; ++s) {
    bool all_contacts_active = true;
    wm_polyhedral_force_closure_request base = q->base_force_template;
    double maximum_cap = 0;
    uint64_t combined_contact_evidence = UINT64_C(1469598103934665603);
    for (uint32_t c = 0; c < q->contact_count; ++c) {
      const auto &profile = q->contacts[c];
      child_identity_material child_material{q->trajectory_request_id, q->steps[s].step_id,
          profile.profile_id, id(&states[c], sizeof(states[c])), s, c};
      wm_compliant_stick_slip_contact_request child{};
      child.struct_size = sizeof(child); child.abi_version = 241; child.transition_only = 1;
      child.expected_revision = states[c].revision; child.evidence_hash = id(&child_material, sizeof(child_material));
      child.transition_request_id = child.evidence_hash ^ UINT64_C(0x9e3779b97f4a7c15);
      child.provenance_hash = q->provenance_hash; child.sealing_identity = q->sealing_identity;
      child.contact_frame_id = profile.contact_frame_id;
      child.expected_prior_state_identity = id(&states[c], sizeof(states[c]));
      child.step_s = q->steps[s].step_s; child.normal_stiffness_n_m = profile.normal_stiffness_n_m;
      child.normal_damping_n_s_m = profile.normal_damping_n_s_m;
      child.tangential_stiffness_n_m = profile.tangential_stiffness_n_m;
      child.friction_coefficient = profile.friction_coefficient;
      child.next_normal_compression_rate_m_s = profile.normal_compression_rate_m_s[s];
      child.next_tangential_relative_velocity_m_s[0] = profile.tangential_relative_velocity_m_s[s][0];
      child.next_tangential_relative_velocity_m_s[1] = profile.tangential_relative_velocity_m_s[s][1];
      child.energy_tolerance_j = profile.energy_tolerance_j; child.prior_state = states[c];
      wm_compliant_stick_slip_contact_summary child_summary{};
      auto &child_certificate = out.contact_transitions[s][c];
      if (wm_step_compliant_stick_slip_contact(&child, &child_certificate, &child_summary) != 0) return invalid;
      if (!child_certificate.accepted || child_certificate.evidence_hash != child.evidence_hash ||
          child_certificate.transition_request_id != child.transition_request_id ||
          child_certificate.prior_state_identity != child.expected_prior_state_identity ||
          child_certificate.next_state_identity != id(&child_certificate.next_state,
              sizeof(child_certificate.next_state)) ||
          child_summary.transition_certificate_id != child_certificate.transition_certificate_id ||
          child_summary.next_state_identity != child_certificate.next_state_identity) return invalid;
      states[c] = child_certificate.next_state;
      total_dissipation += child_summary.total_dissipation_j;
      combined_contact_evidence ^= child_certificate.transition_certificate_id;
      combined_contact_evidence *= UINT64_C(1099511628211);
      if (child_certificate.separated) {
        all_contacts_active = false;
        record_failure(out, WM_GRASP_TRAJECTORY_FAILURE_SEPARATION, s, c);
      } else if (profile.require_stick && !child_certificate.sticking) {
        record_failure(out, WM_GRASP_TRAJECTORY_FAILURE_REQUIRED_STICK_LOST, s, c);
      }
      const uint32_t g = profile.geometry_contact_index;
      base.contacts[g].normal_force_cap_n = child_certificate.normal_force_n;
      maximum_cap = std::max(maximum_cap, child_certificate.normal_force_n);
    }
    if (!all_contacts_active) continue;
    base.maximum_normal_force_per_contact_n = maximum_cap;
    base.external_wrench_count = q->steps[s].external_wrench_count;
    std::memset(base.external_wrenches, 0, sizeof(base.external_wrenches));
    std::memcpy(base.external_wrenches, q->steps[s].external_wrenches,
        sizeof(base.external_wrenches[0]) * base.external_wrench_count);
    dynamic_identity_material dm{q->trajectory_request_id, q->steps[s].step_id,
        id(&base, sizeof(base)), combined_contact_evidence, s, base.revision};
    base.evidence_hash = combined_contact_evidence; base.request_id = id(&dm, sizeof(dm));
    base.provenance_hash = q->provenance_hash; base.sealing_identity = q->sealing_identity;
    base.contact_evidence_id = combined_contact_evidence; base.tick = q->base_force_template.tick + s;
    wm_dynamic_grasp_stability_request dynamic{};
    dynamic.struct_size = sizeof(dynamic); dynamic.abi_version = 240; dynamic.proposal_only = 1;
    dynamic.revision = base.revision; dynamic.evidence_hash = combined_contact_evidence;
    dynamic.dynamic_request_id = base.request_id ^ UINT64_C(0xd6e8feb86659fd93);
    dynamic.provenance_hash = q->provenance_hash; dynamic.sealing_identity = q->sealing_identity;
    dynamic.expected_base_force_request_identity = id(&base, sizeof(base));
    dynamic.world_frame_id = q->world_frame_id; dynamic.inertia_frame_id = q->inertia_frame_id;
    dynamic.mass_kg = q->mass_kg;
    std::memcpy(dynamic.inertia_com_world_kg_m2, q->inertia_com_world_kg_m2,
        sizeof(dynamic.inertia_com_world_kg_m2));
    std::memcpy(dynamic.gravity_world_m_s2, q->steps[s].gravity_world_m_s2,
        sizeof(dynamic.gravity_world_m_s2));
    std::memcpy(dynamic.linear_acceleration_world_m_s2, q->steps[s].linear_acceleration_world_m_s2,
        sizeof(dynamic.linear_acceleration_world_m_s2));
    std::memcpy(dynamic.angular_velocity_world_rad_s, q->steps[s].angular_velocity_world_rad_s,
        sizeof(dynamic.angular_velocity_world_rad_s));
    std::memcpy(dynamic.angular_acceleration_world_rad_s2, q->steps[s].angular_acceleration_world_rad_s2,
        sizeof(dynamic.angular_acceleration_world_rad_s2));
    dynamic.base_force_request = &base;
    wm_dynamic_grasp_stability_summary dynamic_summary{};
    if (wm_certify_dynamic_grasp_stability(&dynamic, &out.dynamic_certificates[s], &dynamic_summary) != 0)
      return invalid;
    if (!out.dynamic_certificates[s].accepted ||
        out.dynamic_certificates[s].evidence_hash != dynamic.evidence_hash ||
        out.dynamic_certificates[s].dynamic_request_id != dynamic.dynamic_request_id ||
        out.dynamic_certificates[s].base_force_request_identity != dynamic.expected_base_force_request_identity ||
        dynamic_summary.dynamic_certificate_id != out.dynamic_certificates[s].dynamic_certificate_id ||
        dynamic_summary.force_closure_certificate_id !=
            out.dynamic_certificates[s].force_certificate.force_closure_certificate_id) return invalid;
    out.dynamic_step_evaluated[s] = 1;
    out.dynamic_step_stable[s] = out.dynamic_certificates[s].grasp_stable;
    out.maximum_step_utilization[s] = dynamic_summary.maximum_scenario_utilization;
    peak_utilization = std::max(peak_utilization, dynamic_summary.maximum_scenario_utilization);
    if (!out.dynamic_step_stable[s])
      record_failure(out, WM_GRASP_TRAJECTORY_FAILURE_WRENCH_RESISTANCE, s, UINT32_MAX);
  }
  out.trajectory_viable = out.first_failure_reason == WM_GRASP_TRAJECTORY_FAILURE_NONE;
  for (uint32_t c = 0; c < q->contact_count; ++c) out.final_contact_states[c] = states[c];
  certificate_material cm{}; cm.input = out.input_content_identity; cm.base = out.base_template_identity;
  cm.viable = out.trajectory_viable; cm.reason = out.first_failure_reason;
  cm.step = out.first_failure_step; cm.contact = out.first_failure_contact;
  for (uint32_t c = 0; c < q->contact_count; ++c)
    cm.final_states[c] = id(&states[c], sizeof(states[c]));
  cm.peak_utilization = peak_utilization; cm.total_dissipation = total_dissipation;
  out.trajectory_certificate_id = id(&cm, sizeof(cm));
  wm_multicontact_grasp_trajectory_summary brief{};
  brief.struct_size = sizeof(brief); brief.abi_version = 242; brief.status = out.status;
  brief.accepted = 1; brief.trajectory_viable = out.trajectory_viable;
  brief.first_failure_reason = out.first_failure_reason;
  brief.first_failure_step = out.first_failure_step;
  brief.first_failure_contact = out.first_failure_contact;
  brief.steps_evaluated = q->step_count; brief.contacts_evaluated = q->step_count * q->contact_count;
  brief.trajectory_request_id = q->trajectory_request_id;
  brief.trajectory_certificate_id = out.trajectory_certificate_id;
  brief.peak_utilization = peak_utilization; brief.total_dissipation_j = total_dissipation;
  *certificate = out; *summary = brief; return 0;
}
