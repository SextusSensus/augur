#include "worldmodel_compliant_stick_slip_contact.h"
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
bool finite(double x) { return std::isfinite(x); }
bool close_scaled(double a, double b, double tolerance) {
  return std::fabs(a - b) <= tolerance * std::max({1.0, std::fabs(a), std::fabs(b)});
}
double norm2(const double x[2]) { return std::hypot(x[0], x[1]); }
double elastic_energy(double kn, double delta, double kt, const double xi[2]) {
  return 0.5 * kn * delta * delta + 0.5 * kt * (xi[0] * xi[0] + xi[1] * xi[1]);
}
struct input_material {
  uint64_t evidence, request, provenance, sealing, frame, prior;
  double step, kn, cn, kt, mu, vn, vt[2], tolerance;
};
struct next_state_material {
  uint64_t prior, request, frame;
  uint32_t revision, mode;
  double delta, vn, xi[2], energy;
};
struct certificate_material {
  uint64_t input, prior, next;
  uint32_t mode, radial_return;
  double normal_force, tangential_force[2], dissipation, residual;
};
}

extern "C" uint32_t wm_step_compliant_stick_slip_contact(
    const wm_compliant_stick_slip_contact_request *q,
    wm_compliant_stick_slip_contact_certificate *certificate,
    wm_compliant_stick_slip_contact_summary *summary) {
  if (!q || !certificate || !summary) return invalid;
  if (overlaps(q, sizeof(*q), certificate, sizeof(*certificate)) ||
      overlaps(q, sizeof(*q), summary, sizeof(*summary)) ||
      overlaps(certificate, sizeof(*certificate), summary, sizeof(*summary))) return alias;
  const auto &p = q->prior_state;
  if (q->struct_size != sizeof(*q) || q->abi_version != 241 || q->transition_only != 1 ||
      q->reserved0 || q->reserved1 || q->reserved2 || q->reserved3 ||
      !q->evidence_hash || !q->transition_request_id || !q->provenance_hash ||
      !q->sealing_identity || !q->contact_frame_id || !q->expected_prior_state_identity ||
      !finite(q->step_s) || q->step_s <= 0 ||
      !finite(q->normal_stiffness_n_m) || q->normal_stiffness_n_m <= 0 ||
      !finite(q->normal_damping_n_s_m) || q->normal_damping_n_s_m < 0 ||
      !finite(q->tangential_stiffness_n_m) || q->tangential_stiffness_n_m <= 0 ||
      !finite(q->friction_coefficient) || q->friction_coefficient < 0 ||
      !finite(q->next_normal_compression_rate_m_s) ||
      !finite(q->next_tangential_relative_velocity_m_s[0]) ||
      !finite(q->next_tangential_relative_velocity_m_s[1]) ||
      !finite(q->energy_tolerance_j) || q->energy_tolerance_j <= 0 ||
      p.struct_size != sizeof(p) || p.abi_version != 241 ||
      p.revision != q->expected_revision || p.revision == std::numeric_limits<uint32_t>::max() ||
      p.mode > WM_COMPLIANT_CONTACT_SLIDING || p.reserved0 || p.reserved1 ||
      p.reserved2 || p.reserved3 || !p.contact_frame_id || !p.state_id ||
      p.contact_frame_id != q->contact_frame_id ||
      !finite(p.normal_compression_m) || p.normal_compression_m < 0 ||
      !finite(p.normal_compression_rate_m_s) ||
      !finite(p.tangential_spring_displacement_m[0]) ||
      !finite(p.tangential_spring_displacement_m[1]) ||
      !finite(p.stored_elastic_energy_j) || p.stored_elastic_energy_j < 0 ||
      q->expected_prior_state_identity != id(&p, sizeof(p))) return invalid;
  const double prior_energy = elastic_energy(q->normal_stiffness_n_m,
      p.normal_compression_m, q->tangential_stiffness_n_m,
      p.tangential_spring_displacement_m);
  if (!close_scaled(prior_energy, p.stored_elastic_energy_j, q->energy_tolerance_j)) return invalid;
  const double prior_xi_norm = norm2(p.tangential_spring_displacement_m);
  const double prior_normal_force = std::max(0.0, q->normal_stiffness_n_m *
      p.normal_compression_m + q->normal_damping_n_s_m * p.normal_compression_rate_m_s);
  const double prior_tangential_force = q->tangential_stiffness_n_m * prior_xi_norm;
  const double prior_friction_limit = q->friction_coefficient * prior_normal_force;
  const double force_roundoff = 32.0 * std::numeric_limits<double>::epsilon() *
      std::max({1.0, prior_tangential_force, prior_friction_limit});
  if ((p.mode == WM_COMPLIANT_CONTACT_SEPARATED &&
       (p.normal_compression_m != 0 || prior_xi_norm != 0 || p.stored_elastic_energy_j != 0)) ||
      (p.mode != WM_COMPLIANT_CONTACT_SEPARATED &&
       (!(p.normal_compression_m > 0) || !(prior_normal_force > 0) ||
        prior_tangential_force > prior_friction_limit + force_roundoff)) ||
      (p.mode == WM_COMPLIANT_CONTACT_SLIDING &&
       std::fabs(prior_tangential_force - prior_friction_limit) > force_roundoff)) return invalid;

  input_material im{};
  im.evidence = q->evidence_hash; im.request = q->transition_request_id;
  im.provenance = q->provenance_hash; im.sealing = q->sealing_identity;
  im.frame = q->contact_frame_id; im.prior = q->expected_prior_state_identity;
  im.step = q->step_s; im.kn = q->normal_stiffness_n_m;
  im.cn = q->normal_damping_n_s_m; im.kt = q->tangential_stiffness_n_m;
  im.mu = q->friction_coefficient; im.vn = q->next_normal_compression_rate_m_s;
  im.vt[0] = q->next_tangential_relative_velocity_m_s[0];
  im.vt[1] = q->next_tangential_relative_velocity_m_s[1];
  im.tolerance = q->energy_tolerance_j;

  const double unclamped_delta = p.normal_compression_m + q->step_s * q->next_normal_compression_rate_m_s;
  const double next_delta = std::max(0.0, unclamped_delta);
  const double trial_normal = q->normal_stiffness_n_m * next_delta +
      q->normal_damping_n_s_m * q->next_normal_compression_rate_m_s;
  const double normal_force = std::max(0.0, trial_normal);
  const bool active = next_delta > 0 && normal_force > 0;
  double xi_trial[2] = {
      p.tangential_spring_displacement_m[0] + q->step_s * q->next_tangential_relative_velocity_m_s[0],
      p.tangential_spring_displacement_m[1] + q->step_s * q->next_tangential_relative_velocity_m_s[1]};
  const double trial_force_norm = q->tangential_stiffness_n_m * norm2(xi_trial);
  const double friction_limit = q->friction_coefficient * normal_force;
  uint32_t mode = WM_COMPLIANT_CONTACT_SEPARATED;
  double xi_next[2] = {0, 0}, tangential_force[2] = {0, 0};
  double plastic_slip = 0;
  bool radial_return = false;
  if (active && trial_force_norm <= friction_limit) {
    mode = WM_COMPLIANT_CONTACT_STICKING;
    xi_next[0] = xi_trial[0]; xi_next[1] = xi_trial[1];
    tangential_force[0] = -q->tangential_stiffness_n_m * xi_next[0];
    tangential_force[1] = -q->tangential_stiffness_n_m * xi_next[1];
  } else if (active) {
    const double xi_norm = norm2(xi_trial);
    if (!(xi_norm > 0)) return invalid;
    mode = WM_COMPLIANT_CONTACT_SLIDING; radial_return = true;
    const double retained = friction_limit / q->tangential_stiffness_n_m;
    xi_next[0] = retained * xi_trial[0] / xi_norm;
    xi_next[1] = retained * xi_trial[1] / xi_norm;
    tangential_force[0] = -q->tangential_stiffness_n_m * xi_next[0];
    tangential_force[1] = -q->tangential_stiffness_n_m * xi_next[1];
    const double dx0 = xi_trial[0] - xi_next[0], dx1 = xi_trial[1] - xi_next[1];
    plastic_slip = std::hypot(dx0, dx1);
  }
  const double next_energy = elastic_energy(q->normal_stiffness_n_m, next_delta,
      q->tangential_stiffness_n_m, xi_next);
  const double normal_dissipation = active ? q->normal_damping_n_s_m *
      q->next_normal_compression_rate_m_s * q->next_normal_compression_rate_m_s * q->step_s : 0.0;
  const double friction_dissipation = friction_limit * plastic_slip;
  const double total_dissipation = normal_dissipation + friction_dissipation;
  const double accounted_work = next_energy - prior_energy + total_dissipation;
  const double residual = accounted_work - (next_energy - prior_energy) - total_dissipation;
  const bool energy_valid = normal_dissipation >= 0 && friction_dissipation >= 0 &&
      std::fabs(residual) <= q->energy_tolerance_j *
          std::max({1.0, std::fabs(accounted_work), prior_energy, next_energy, total_dissipation});
  if (!energy_valid) return invalid;

  wm_compliant_stick_slip_contact_certificate out{};
  out.struct_size = sizeof(out); out.abi_version = 241; out.accepted = 1;
  out.status = WM_COMPLIANT_STICK_SLIP_CONTACT_COMPLETE; out.mode = mode;
  out.separated = mode == WM_COMPLIANT_CONTACT_SEPARATED;
  out.sticking = mode == WM_COMPLIANT_CONTACT_STICKING;
  out.sliding = mode == WM_COMPLIANT_CONTACT_SLIDING;
  out.radial_return_applied = radial_return; out.energy_accounting_valid = energy_valid;
  out.local_contact_only = 1; out.evidence_hash = q->evidence_hash;
  out.transition_request_id = q->transition_request_id; out.provenance_hash = q->provenance_hash;
  out.input_content_identity = id(&im, sizeof(im));
  out.prior_state_identity = q->expected_prior_state_identity;
  out.normal_force_n = normal_force; out.tangential_force_contact_n[0] = tangential_force[0];
  out.tangential_force_contact_n[1] = tangential_force[1];
  out.friction_limit_n = friction_limit; out.trial_tangential_force_norm_n = trial_force_norm;
  out.plastic_slip_increment_m = plastic_slip; out.prior_stored_energy_j = prior_energy;
  out.next_stored_energy_j = next_energy; out.normal_damping_dissipation_j = normal_dissipation;
  out.friction_dissipation_j = friction_dissipation; out.external_work_accounted_j = accounted_work;
  out.energy_balance_residual_j = residual;
  out.next_state.struct_size = sizeof(out.next_state); out.next_state.abi_version = 241;
  out.next_state.revision = p.revision + 1; out.next_state.mode = mode;
  out.next_state.contact_frame_id = q->contact_frame_id;
  out.next_state.normal_compression_m = next_delta;
  out.next_state.normal_compression_rate_m_s = q->next_normal_compression_rate_m_s;
  out.next_state.tangential_spring_displacement_m[0] = xi_next[0];
  out.next_state.tangential_spring_displacement_m[1] = xi_next[1];
  out.next_state.stored_elastic_energy_j = next_energy;
  next_state_material nm{}; nm.prior = out.prior_state_identity;
  nm.request = q->transition_request_id; nm.frame = q->contact_frame_id;
  nm.revision = out.next_state.revision; nm.mode = mode; nm.delta = next_delta;
  nm.vn = q->next_normal_compression_rate_m_s; nm.xi[0] = xi_next[0]; nm.xi[1] = xi_next[1];
  nm.energy = next_energy; out.next_state.state_id = id(&nm, sizeof(nm));
  out.next_state_identity = id(&out.next_state, sizeof(out.next_state));
  certificate_material cm{}; cm.input = out.input_content_identity;
  cm.prior = out.prior_state_identity; cm.next = out.next_state_identity;
  cm.mode = mode; cm.radial_return = radial_return; cm.normal_force = normal_force;
  cm.tangential_force[0] = tangential_force[0]; cm.tangential_force[1] = tangential_force[1];
  cm.dissipation = total_dissipation; cm.residual = residual;
  out.transition_certificate_id = id(&cm, sizeof(cm));

  wm_compliant_stick_slip_contact_summary brief{};
  brief.struct_size = sizeof(brief); brief.abi_version = 241; brief.status = out.status;
  brief.accepted = 1; brief.mode = mode; brief.separated = out.separated;
  brief.sticking = out.sticking; brief.sliding = out.sliding;
  brief.energy_accounting_valid = out.energy_accounting_valid;
  brief.transition_request_id = q->transition_request_id;
  brief.transition_certificate_id = out.transition_certificate_id;
  brief.next_state_identity = out.next_state_identity; brief.normal_force_n = normal_force;
  brief.tangential_force_norm_n = norm2(tangential_force);
  brief.total_dissipation_j = total_dissipation; brief.energy_balance_residual_j = residual;
  *certificate = out; *summary = brief; return 0;
}
