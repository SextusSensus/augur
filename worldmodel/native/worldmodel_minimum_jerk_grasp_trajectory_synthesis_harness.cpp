#include "worldmodel_minimum_jerk_grasp_trajectory_synthesis.h"
#include "worldmodel_certificate_arena.h"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>
#include <memory>

namespace {
uint64_t id(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
void cross(const double a[3], const double b[3], double y[3]) {
  y[0] = a[1] * b[2] - a[2] * b[1]; y[1] = a[2] * b[0] - a[0] * b[2];
  y[2] = a[0] * b[1] - a[1] * b[0];
}
void rz(double v[3]) { const double x = v[0]; v[0] = -v[1]; v[1] = x; }
bool close(double a, double b, double tolerance = 1e-8) {
  return std::fabs(a - b) <= tolerance * std::fmax(1.0, std::fmax(std::fabs(a), std::fabs(b)));
}
double shape(double t) { return 10*t*t*t - 15*t*t*t*t + 6*t*t*t*t*t; }
double shape_d(double t) { return 30*t*t - 60*t*t*t + 30*t*t*t*t; }
double shape_dd(double t) { return 60*t - 180*t*t + 120*t*t*t; }
struct Fixture {
  wm_minimum_jerk_grasp_synthesis_request q{};
  wm_minimum_jerk_grasp_synthesis_certificate c{};
  wm_minimum_jerk_grasp_synthesis_summary s{};
  Fixture() {
    q.struct_size = sizeof(q); q.abi_version = 244; q.synthesis_only = 1; q.revision = 4;
    q.candidate_count = 3; q.contact_count = 4; q.external_wrench_count = 1;
    q.evidence_hash = 901; q.synthesis_request_id = 902; q.provenance_hash = 903;
    q.sealing_identity = 904; q.world_frame_id = q.inertia_frame_id = 905;
    q.mass_kg = 1; q.inertia_com_world_kg_m2[0] = q.inertia_com_world_kg_m2[4] =
        q.inertia_com_world_kg_m2[8] = 1;
    q.translation_delta_world_m[0] = .2; q.rotation_axis_world[2] = 1;
    q.rotation_angle_rad = .1; q.minimum_duration_s = .05; q.maximum_duration_s = 2;
    q.gravity_world_m_s2[2] = -10; q.goal_weight = 1; q.utilization_weight = .5;
    q.energy_reference_j = 1; q.cost_tie_tolerance = 1e-12;
    auto &b = q.base_force_template; b.struct_size = sizeof(b); b.abi_version = 238;
    b.proposal_only = 1; b.revision = q.revision; b.contact_count = 4; b.cone_sides = 8;
    b.external_wrench_count = 1; b.evidence_hash = 906; b.request_id = 907;
    b.provenance_hash = 908; b.sealing_identity = 909; b.observation_id = 910;
    b.action_id = 911; b.contact_evidence_id = 912; b.robot_id = 913;
    b.object_id = 914; b.tick = 100; b.characteristic_length_m = 1;
    b.rank_tolerance = 1e-9; b.solver_tolerance = 1e-10; b.relative_distance_m = .02;
    b.grasp_distance_m = .04; b.maximum_normal_force_per_contact_n = 20;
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
      auto &seed = q.contacts[i]; seed.geometry_contact_index = i; seed.require_stick = 1;
      seed.expected_initial_revision = 10; seed.contact_frame_id = 1000 + i;
      seed.profile_id = 1100 + i; seed.normal_stiffness_n_m = 1000;
      seed.tangential_stiffness_n_m = 100; seed.friction_coefficient = .8;
      seed.energy_tolerance_j = 1e-12; seed.initial_state.struct_size = sizeof(seed.initial_state);
      seed.initial_state.abi_version = 241; seed.initial_state.revision = 10;
      seed.initial_state.mode = WM_COMPLIANT_CONTACT_STICKING;
      seed.initial_state.contact_frame_id = seed.contact_frame_id;
      seed.initial_state.state_id = 1200 + i; seed.initial_state.normal_compression_m = .02;
      seed.initial_state.stored_elastic_energy_j = .2;
    }
    fresh();
  }
  void fresh() {
    for (uint32_t i = 0; i < q.contact_count; ++i)
      q.contacts[i].expected_initial_state_identity = id(&q.contacts[i].initial_state,
          sizeof(q.contacts[i].initial_state));
    q.expected_base_template_identity = id(&q.base_force_template, sizeof(q.base_force_template));
  }
};
bool run(Fixture &f) { return wm_synthesize_minimum_jerk_grasp_trajectory(&f.q, &f.c, &f.s) == 0; }
bool reject(Fixture &f) {
  const auto c = f.c; const auto s = f.s;
  return wm_synthesize_minimum_jerk_grasp_trajectory(&f.q, &f.c, &f.s) != 0 &&
      std::memcmp(&c, &f.c, sizeof(c)) == 0 && std::memcmp(&s, &f.s, sizeof(s)) == 0;
}
}

int main() {
  const double h = 1e-5, tau = .37;
  const double fd1 = (shape(tau + h) - shape(tau - h)) / (2*h);
  const double fd2 = (shape(tau + h) - 2*shape(tau) + shape(tau - h)) / (h*h);
  if (shape(0) != 0 || shape(1) != 1 || shape_d(0) != 0 || shape_d(1) != 0 ||
      shape_dd(0) != 0 || shape_dd(1) != 0 || !close(fd1, shape_d(tau), 1e-8) ||
      !close(fd2, shape_dd(tau), 2e-5)) return 1;

  auto gentle = std::make_unique<Fixture>(); const auto input = gentle->q;
  if (!run(*gentle) || !gentle->c.trajectories_generated ||
      !gentle->c.analytic_endpoint_constraints_satisfied || !gentle->c.recommendation_emitted ||
      gentle->c.abstained || !gentle->c.selected_candidate_index ||
      gentle->c.robot_kinematic_feasibility_proven || gentle->c.execution_authorized ||
      std::memcmp(&input, &gentle->q, sizeof(input)) != 0) return 2;
  if (gentle->c.generated_durations_s[0] != .05 ||
      !close(gentle->c.generated_durations_s[1], std::sqrt(.1)) ||
      gentle->c.generated_durations_s[2] != 2 ||
      !(gentle->c.generated_durations_s[0] < gentle->c.generated_durations_s[1] &&
        gentle->c.generated_durations_s[1] < gentle->c.generated_durations_s[2])) return 3;
  auto replay = std::make_unique<Fixture>(); if (!run(*replay) ||
      std::memcmp(&replay->c, &gentle->c, sizeof(gentle->c)) != 0 ||
      std::memcmp(&replay->s, &gentle->s, sizeof(gentle->s)) != 0) return 4;

  const auto &fast_step = gentle->c.generated_decision_request.candidates[0].trajectory_request.steps[0];
  const auto &slow_step = gentle->c.generated_decision_request.candidates[2].trajectory_request.steps[0];
  const double duration_ratio = gentle->c.generated_durations_s[2] / gentle->c.generated_durations_s[0];
  if (!close(fast_step.linear_acceleration_world_m_s2[0] /
      slow_step.linear_acceleration_world_m_s2[0], duration_ratio * duration_ratio) ||
      !close(fast_step.angular_velocity_world_rad_s[2] /
      slow_step.angular_velocity_world_rad_s[2], duration_ratio)) return 5;

  auto impossible = std::make_unique<Fixture>(); impossible->q.translation_delta_world_m[0] = 100;
  impossible->q.maximum_duration_s = .1; impossible->fresh();
  if (!run(*impossible) || !impossible->c.abstained || impossible->c.recommendation_emitted ||
      impossible->c.selected_duration_s != 0) return 6;

  auto zero = std::make_unique<Fixture>();
  std::memset(zero->q.translation_delta_world_m, 0, sizeof(zero->q.translation_delta_world_m));
  std::memset(zero->q.rotation_axis_world, 0, sizeof(zero->q.rotation_axis_world));
  zero->q.rotation_angle_rad = 0; zero->fresh();
  if (!run(*zero) || !zero->c.recommendation_emitted ||
      zero->c.selected_duration_s != zero->q.minimum_duration_s) return 7;
  for (uint32_t k = 0; k < zero->q.candidate_count; ++k)
    for (uint32_t s = 0; s < 8; ++s) {
      const auto &m = zero->c.generated_decision_request.candidates[k].trajectory_request.steps[s];
      for (double x : m.linear_acceleration_world_m_s2) if (x != 0) return 8;
      for (double x : m.angular_velocity_world_rad_s) if (x != 0) return 8;
      for (double x : m.angular_acceleration_world_rad_s2) if (x != 0) return 8;
    }

  auto rotated = std::make_unique<Fixture>(); rz(rotated->q.translation_delta_world_m);
  rz(rotated->q.rotation_axis_world); rz(rotated->q.gravity_world_m_s2);
  for (uint32_t i = 0; i < rotated->q.contact_count; ++i) {
    rz(rotated->q.base_force_template.contacts[i].point_world_m);
    rz(rotated->q.base_force_template.contacts[i].inward_normal_world);
    rz(rotated->q.base_force_template.contacts[i].tangent_direction_world);
  }
  rotated->fresh();
  if (!run(*rotated) || rotated->c.selected_duration_s != gentle->c.selected_duration_s ||
      !close(rotated->s.selected_score, gentle->s.selected_score)) return 9;

  auto bad = std::make_unique<Fixture>(); bad->q.candidate_count = 1; if (!reject(*bad)) return 10;
  bad = std::make_unique<Fixture>(); bad->q.minimum_duration_s = 0; if (!reject(*bad)) return 11;
  bad = std::make_unique<Fixture>(); bad->q.maximum_duration_s = bad->q.minimum_duration_s; if (!reject(*bad)) return 12;
  bad = std::make_unique<Fixture>(); bad->q.translation_delta_world_m[0] =
      std::numeric_limits<double>::quiet_NaN(); if (!reject(*bad)) return 13;
  bad = std::make_unique<Fixture>(); bad->q.rotation_axis_world[2] = 2; if (!reject(*bad)) return 14;
  bad = std::make_unique<Fixture>(); bad->q.contacts[0].initial_state.revision++; bad->fresh(); if (!reject(*bad)) return 15;
  bad = std::make_unique<Fixture>(); bad->q.expected_base_template_identity ^= 1; if (!reject(*bad)) return 16;
  bad = std::make_unique<Fixture>(); bad->q.goal_weight = -1; if (!reject(*bad)) return 17;
  bad = std::make_unique<Fixture>(); bad->q.reserved0 = 1; if (!reject(*bad)) return 18;
  bad = std::make_unique<Fixture>(); const auto before = bad->c;
  if (wm_synthesize_minimum_jerk_grasp_trajectory(&bad->q, &bad->c,
      reinterpret_cast<wm_minimum_jerk_grasp_synthesis_summary *>(&bad->c)) != 7 ||
      std::memcmp(&before, &bad->c, sizeof(before)) != 0) return 19;
  std::printf("ABI244 synthesis: durations=%.17g,%.17g,%.17g selected=%.17g impossible_abstain=%u\n",
      gentle->c.generated_durations_s[0], gentle->c.generated_durations_s[1],
      gentle->c.generated_durations_s[2], gentle->c.selected_duration_s, impossible->c.abstained);
  return 0;
}
