#include "worldmodel_compliant_stick_slip_contact.h"
#include "worldmodel_certificate_arena.h"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>

namespace {
uint64_t id(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool close(double a, double b, double tolerance = 1e-10) {
  return std::fabs(a - b) <= tolerance * std::fmax(1.0, std::fmax(std::fabs(a), std::fabs(b)));
}
struct Fixture {
  wm_compliant_stick_slip_contact_request q{};
  wm_compliant_stick_slip_contact_certificate c{};
  wm_compliant_stick_slip_contact_summary s{};
  Fixture() {
    q.struct_size = sizeof(q); q.abi_version = 241; q.transition_only = 1;
    q.evidence_hash = 101; q.transition_request_id = 102; q.provenance_hash = 103;
    q.sealing_identity = 104; q.contact_frame_id = 105; q.step_s = 0.01;
    q.normal_stiffness_n_m = 1000; q.normal_damping_n_s_m = 0;
    q.tangential_stiffness_n_m = 100; q.friction_coefficient = 0.5;
    q.energy_tolerance_j = 1e-12;
    q.prior_state.struct_size = sizeof(q.prior_state); q.prior_state.abi_version = 241;
    q.prior_state.revision = 7; q.prior_state.mode = WM_COMPLIANT_CONTACT_STICKING;
    q.prior_state.contact_frame_id = q.contact_frame_id; q.prior_state.state_id = 106;
    q.prior_state.normal_compression_m = 0.01;
    q.prior_state.stored_elastic_energy_j = 0.05; fresh();
  }
  void fresh() {
    q.expected_revision = q.prior_state.revision;
    q.expected_prior_state_identity = id(&q.prior_state, sizeof(q.prior_state));
  }
};
bool run(Fixture &f) { return wm_step_compliant_stick_slip_contact(&f.q, &f.c, &f.s) == 0; }
bool reject(Fixture &f) {
  const auto c = f.c; const auto s = f.s;
  return wm_step_compliant_stick_slip_contact(&f.q, &f.c, &f.s) != 0 &&
      std::memcmp(&c, &f.c, sizeof(c)) == 0 && std::memcmp(&s, &f.s, sizeof(s)) == 0;
}
}

int main() {
  Fixture resting; const auto q0 = resting.q;
  if (!run(resting) || !resting.c.sticking || resting.c.sliding || resting.c.separated ||
      !close(resting.c.normal_force_n, 10) || !close(resting.s.tangential_force_norm_n, 0) ||
      !close(resting.c.next_stored_energy_j, 0.05) || !resting.c.energy_accounting_valid ||
      resting.c.whole_grasp_stability_proven || resting.c.execution_authorized ||
      std::memcmp(&q0, &resting.q, sizeof(q0)) != 0) return 1;
  Fixture replay; if (!run(replay) || std::memcmp(&replay.c, &resting.c, sizeof(resting.c)) != 0 ||
      std::memcmp(&replay.s, &resting.s, sizeof(resting.s)) != 0) return 2;

  Fixture stick; stick.q.next_tangential_relative_velocity_m_s[0] = 1;
  if (!run(stick) || !stick.c.sticking || !close(stick.c.next_state.tangential_spring_displacement_m[0], 0.01) ||
      !close(stick.c.tangential_force_contact_n[0], -1) || !close(stick.c.next_stored_energy_j, 0.055)) return 3;

  Fixture slide; slide.q.next_tangential_relative_velocity_m_s[0] = 100;
  if (!run(slide) || !slide.c.sliding || !slide.c.radial_return_applied ||
      !close(slide.s.tangential_force_norm_n, 5) ||
      !close(slide.c.next_state.tangential_spring_displacement_m[0], 0.05) ||
      !close(slide.c.plastic_slip_increment_m, 0.95) ||
      !close(slide.c.friction_dissipation_j, 4.75) || slide.s.total_dissipation_j < 0) return 4;
  Fixture chained; chained.q.prior_state = slide.c.next_state; chained.q.transition_request_id++;
  chained.fresh();
  if (!run(chained) || chained.c.next_state.revision != slide.c.next_state.revision + 1 ||
      chained.c.prior_state_identity != slide.c.next_state_identity || !chained.c.sticking ||
      !close(chained.s.tangential_force_norm_n, 5)) return 20;

  Fixture opening; opening.q.next_normal_compression_rate_m_s = -2;
  opening.q.next_tangential_relative_velocity_m_s[0] = 10;
  if (!run(opening) || !opening.c.separated || opening.c.normal_force_n != 0 ||
      opening.s.tangential_force_norm_n != 0 || opening.c.next_state.normal_compression_m != 0 ||
      opening.c.next_state.tangential_spring_displacement_m[0] != 0) return 5;

  Fixture damped; damped.q.normal_damping_n_s_m = 10;
  damped.q.next_normal_compression_rate_m_s = 0.1;
  if (!run(damped) || !close(damped.c.next_state.normal_compression_m, 0.011) ||
      !close(damped.c.normal_force_n, 12) || !close(damped.c.normal_damping_dissipation_j, 0.001)) return 6;

  Fixture vector; vector.q.next_tangential_relative_velocity_m_s[0] = 1;
  vector.q.next_tangential_relative_velocity_m_s[1] = 2;
  if (!run(vector)) return 7;
  Fixture rotated; rotated.q.next_tangential_relative_velocity_m_s[0] = -2;
  rotated.q.next_tangential_relative_velocity_m_s[1] = 1;
  if (!run(rotated) || vector.c.mode != rotated.c.mode ||
      !close(vector.s.tangential_force_norm_n, rotated.s.tangential_force_norm_n) ||
      !close(vector.c.next_stored_energy_j, rotated.c.next_stored_energy_j) ||
      !close(vector.s.total_dissipation_j, rotated.s.total_dissipation_j) ||
      !close(rotated.c.tangential_force_contact_n[0], -vector.c.tangential_force_contact_n[1]) ||
      !close(rotated.c.tangential_force_contact_n[1], vector.c.tangential_force_contact_n[0])) return 8;

  Fixture bad; bad.q.step_s = 0; if (!reject(bad)) return 9;
  bad = Fixture{}; bad.q.normal_stiffness_n_m = 0; if (!reject(bad)) return 10;
  bad = Fixture{}; bad.q.normal_damping_n_s_m = -1; if (!reject(bad)) return 11;
  bad = Fixture{}; bad.q.friction_coefficient = -1; if (!reject(bad)) return 12;
  bad = Fixture{}; bad.q.next_tangential_relative_velocity_m_s[0] = std::numeric_limits<double>::quiet_NaN(); if (!reject(bad)) return 13;
  bad = Fixture{}; bad.q.contact_frame_id++; if (!reject(bad)) return 14;
  bad = Fixture{}; bad.q.expected_revision++; if (!reject(bad)) return 15;
  bad = Fixture{}; bad.q.expected_prior_state_identity ^= 1; if (!reject(bad)) return 16;
  bad = Fixture{}; bad.q.prior_state.stored_elastic_energy_j = 1; bad.fresh(); if (!reject(bad)) return 17;
  bad = Fixture{}; bad.q.reserved0 = 1; if (!reject(bad)) return 18;
  bad = Fixture{}; bad.q.prior_state.mode = WM_COMPLIANT_CONTACT_SEPARATED; bad.fresh(); if (!reject(bad)) return 21;
  bad = Fixture{}; const auto before = bad.c;
  if (wm_step_compliant_stick_slip_contact(&bad.q, &bad.c,
      reinterpret_cast<wm_compliant_stick_slip_contact_summary *>(&bad.c)) != 7 ||
      std::memcmp(&before, &bad.c, sizeof(before)) != 0) return 19;
  std::printf("ABI241 compliant contact: normal=%.17g stick_t=%.17g slide_t=%.17g dissipation=%.17g\n",
      resting.c.normal_force_n, stick.s.tangential_force_norm_n,
      slide.s.tangential_force_norm_n, slide.s.total_dissipation_j);
  return 0;
}
