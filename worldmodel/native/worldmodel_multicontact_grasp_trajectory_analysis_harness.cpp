#include "worldmodel_multicontact_grasp_trajectory_analysis.h"
#include "worldmodel_certificate_arena.h"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>

namespace {
uint64_t id(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
void cross(const double a[3], const double b[3], double y[3]) {
  y[0] = a[1] * b[2] - a[2] * b[1];
  y[1] = a[2] * b[0] - a[0] * b[2];
  y[2] = a[0] * b[1] - a[1] * b[0];
}
void rz(double v[3]) { const double x = v[0]; v[0] = -v[1]; v[1] = x; }
bool close(double a, double b, double tolerance = 1e-9) {
  return std::fabs(a - b) <= tolerance * std::fmax(1.0, std::fmax(std::fabs(a), std::fabs(b)));
}
struct Fixture {
  wm_multicontact_grasp_trajectory_request q{};
  wm_multicontact_grasp_trajectory_certificate c{};
  wm_multicontact_grasp_trajectory_summary s{};
  Fixture() {
    q.struct_size = sizeof(q); q.abi_version = 242; q.analysis_only = 1; q.revision = 4;
    q.contact_count = 4; q.step_count = 3; q.evidence_hash = 201;
    q.trajectory_request_id = 202; q.provenance_hash = 203; q.sealing_identity = 204;
    q.world_frame_id = q.inertia_frame_id = 205; q.mass_kg = 1;
    q.inertia_com_world_kg_m2[0] = q.inertia_com_world_kg_m2[4] = q.inertia_com_world_kg_m2[8] = 1;
    auto &b = q.base_force_template;
    b.struct_size = sizeof(b); b.abi_version = 238; b.proposal_only = 1; b.revision = q.revision;
    b.contact_count = 4; b.cone_sides = 8; b.external_wrench_count = 1;
    b.evidence_hash = 206; b.request_id = 207; b.provenance_hash = 208; b.sealing_identity = 209;
    b.observation_id = 210; b.action_id = 211; b.contact_evidence_id = 212;
    b.robot_id = 213; b.object_id = 214; b.tick = 100;
    b.characteristic_length_m = 1; b.rank_tolerance = 1e-9; b.solver_tolerance = 1e-10;
    b.relative_distance_m = .02; b.grasp_distance_m = .04; b.maximum_normal_force_per_contact_n = 20;
    const double z[4][3] = {{1,1,1},{1,-1,-1},{-1,1,-1},{-1,-1,1}};
    for (uint32_t i = 0; i < 4; ++i) {
      auto &g = b.contacts[i];
      for (int j = 0; j < 3; ++j) {
        g.point_world_m[j] = z[i][j] / std::sqrt(3.0);
        g.inward_normal_world[j] = -g.point_world_m[j];
      }
      const double axis[3] = {1,0,0}; cross(g.inward_normal_world, axis, g.tangent_direction_world);
      const double n = std::hypot(g.tangent_direction_world[1], g.tangent_direction_world[2]);
      for (double &x : g.tangent_direction_world) x /= n;
      g.friction_coefficient = .8; g.normal_force_cap_n = 20;
      auto &p = q.contacts[i]; p.geometry_contact_index = i; p.require_stick = 1;
      p.expected_initial_revision = 10;
      p.contact_frame_id = 300 + i; p.profile_id = 400 + i;
      p.normal_stiffness_n_m = 1000; p.tangential_stiffness_n_m = 100;
      p.friction_coefficient = .8; p.energy_tolerance_j = 1e-12;
      p.initial_state.struct_size = sizeof(p.initial_state); p.initial_state.abi_version = 241;
      p.initial_state.revision = 10; p.initial_state.mode = WM_COMPLIANT_CONTACT_STICKING;
      p.initial_state.contact_frame_id = p.contact_frame_id; p.initial_state.state_id = 500 + i;
      p.initial_state.normal_compression_m = .02; p.initial_state.stored_elastic_energy_j = .2;
    }
    for (uint32_t j = 0; j < q.step_count; ++j) {
      q.steps[j].external_wrench_count = 1; q.steps[j].step_id = 600 + j;
      q.steps[j].step_s = .01; q.steps[j].gravity_world_m_s2[2] = -10;
    }
    fresh();
  }
  void fresh() {
    for (uint32_t i = 0; i < q.contact_count && i < WM_GRASP_TRAJECTORY_MAX_CONTACTS; ++i)
      q.contacts[i].expected_initial_state_identity = id(&q.contacts[i].initial_state, sizeof(q.contacts[i].initial_state));
    q.expected_base_template_identity = id(&q.base_force_template, sizeof(q.base_force_template));
  }
};
bool run(Fixture &f) { return wm_analyze_multicontact_grasp_trajectory(&f.q, &f.c, &f.s) == 0; }
bool reject(Fixture &f) {
  const auto c = f.c; const auto s = f.s;
  return wm_analyze_multicontact_grasp_trajectory(&f.q, &f.c, &f.s) != 0 &&
      std::memcmp(&c, &f.c, sizeof(c)) == 0 && std::memcmp(&s, &f.s, sizeof(s)) == 0;
}
}

int main() {
  Fixture stationary; const auto input = stationary.q;
  if (!run(stationary) || !stationary.c.trajectory_viable || stationary.c.first_failure_reason ||
      stationary.s.steps_evaluated != 3 || stationary.s.contacts_evaluated != 12 ||
      !stationary.c.dynamic_step_stable[0] || !stationary.c.dynamic_step_stable[1] ||
      !stationary.c.dynamic_step_stable[2] || stationary.c.action_selected ||
      stationary.c.execution_authorized || std::memcmp(&input, &stationary.q, sizeof(input)) != 0) return 1;
  Fixture replay; if (!run(replay) || std::memcmp(&replay.c, &stationary.c, sizeof(replay.c)) != 0 ||
      std::memcmp(&replay.s, &stationary.s, sizeof(replay.s)) != 0) return 2;

  Fixture moderate; for (uint32_t j = 0; j < moderate.q.step_count; ++j)
    moderate.q.steps[j].linear_acceleration_world_m_s2[0] = 5;
  if (!run(moderate) || !moderate.c.trajectory_viable || !(moderate.s.peak_utilization > stationary.s.peak_utilization)) return 3;

  Fixture opening; opening.q.contacts[2].normal_compression_rate_m_s[0] = -3;
  opening.q.contacts[2].normal_compression_rate_m_s[1] = 3;
  if (!run(opening) || opening.c.trajectory_viable ||
      opening.c.first_failure_reason != WM_GRASP_TRAJECTORY_FAILURE_SEPARATION ||
      opening.c.first_failure_step != 1 || opening.c.first_failure_contact != 3 ||
      opening.c.dynamic_step_evaluated[0] || !opening.c.dynamic_step_evaluated[1] ||
      !opening.c.dynamic_step_stable[1]) return 4;

  Fixture slipping; slipping.q.contacts[0].tangential_relative_velocity_m_s[0][0] = 100;
  if (!run(slipping) || slipping.c.first_failure_reason != WM_GRASP_TRAJECTORY_FAILURE_REQUIRED_STICK_LOST ||
      slipping.c.first_failure_step != 1 || slipping.c.first_failure_contact != 1 ||
      !slipping.c.contact_transitions[0][0].sliding || !slipping.c.dynamic_step_evaluated[0]) return 5;

  Fixture weak; for (uint32_t i = 0; i < weak.q.contact_count; ++i)
    weak.q.contacts[i].normal_compression_rate_m_s[0] = -1.9;
  if (!run(weak) || weak.c.first_failure_reason != WM_GRASP_TRAJECTORY_FAILURE_WRENCH_RESISTANCE ||
      weak.c.first_failure_step != 1 || weak.c.first_failure_contact != 0 ||
      weak.c.dynamic_step_stable[0]) return 6;

  Fixture rotated;
  for (uint32_t i = 0; i < rotated.q.contact_count; ++i) {
    rz(rotated.q.base_force_template.contacts[i].point_world_m);
    rz(rotated.q.base_force_template.contacts[i].inward_normal_world);
    rz(rotated.q.base_force_template.contacts[i].tangent_direction_world);
  }
  for (uint32_t j = 0; j < rotated.q.step_count; ++j) rz(rotated.q.steps[j].gravity_world_m_s2);
  rotated.fresh();
  if (!run(rotated) || rotated.c.trajectory_viable != stationary.c.trajectory_viable ||
      !close(rotated.s.peak_utilization, stationary.s.peak_utilization) ||
      !close(rotated.s.total_dissipation_j, stationary.s.total_dissipation_j)) return 7;

  Fixture bad; bad.q.contact_count = 1; if (!reject(bad)) return 8;
  bad = Fixture{}; bad.q.steps[0].step_s = 0; if (!reject(bad)) return 9;
  bad = Fixture{}; bad.q.contacts[1].geometry_contact_index = 0; if (!reject(bad)) return 10;
  bad = Fixture{}; bad.q.contacts[0].initial_state.revision++; bad.fresh(); if (!reject(bad)) return 11;
  bad = Fixture{}; bad.q.steps[0].linear_acceleration_world_m_s2[0] = std::numeric_limits<double>::quiet_NaN(); if (!reject(bad)) return 12;
  bad = Fixture{}; bad.q.inertia_frame_id++; if (!reject(bad)) return 13;
  bad = Fixture{}; bad.q.expected_base_template_identity ^= 1; if (!reject(bad)) return 14;
  bad = Fixture{}; bad.q.reserved0 = 1; if (!reject(bad)) return 15;
  bad = Fixture{}; bad.q.inertia_com_world_kg_m2[8] = -1; if (!reject(bad)) return 17;
  bad = Fixture{}; bad.q.base_force_template.cone_sides = 3; bad.fresh(); if (!reject(bad)) return 18;
  bad = Fixture{}; bad.q.base_force_template.tick = std::numeric_limits<uint64_t>::max(); bad.fresh(); if (!reject(bad)) return 19;
  bad = Fixture{}; const auto before = bad.c;
  if (wm_analyze_multicontact_grasp_trajectory(&bad.q, &bad.c,
      reinterpret_cast<wm_multicontact_grasp_trajectory_summary *>(&bad.c)) != 7 ||
      std::memcmp(&before, &bad.c, sizeof(before)) != 0) return 16;
  std::printf("ABI242 trajectory: stationary_peak=%.17g moderate_peak=%.17g weak_reason=%u recovery_stable=%u\n",
      stationary.s.peak_utilization, moderate.s.peak_utilization, weak.c.first_failure_reason,
      opening.c.dynamic_step_stable[1]);
  return 0;
}
