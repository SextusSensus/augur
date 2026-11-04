#include "worldmodel_physical_grasp_trajectory_decision.h"
#include "worldmodel_certificate_arena.h"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>
#include <memory>
#include <utility>

namespace {
uint64_t id(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
void cross(const double a[3], const double b[3], double y[3]) {
  y[0] = a[1] * b[2] - a[2] * b[1]; y[1] = a[2] * b[0] - a[0] * b[2];
  y[2] = a[0] * b[1] - a[1] * b[0];
}
void rz(double v[3]) { const double x = v[0]; v[0] = -v[1]; v[1] = x; }
bool close(double a, double b, double tolerance = 1e-9) {
  return std::fabs(a - b) <= tolerance * std::fmax(1.0, std::fmax(std::fabs(a), std::fabs(b)));
}
wm_multicontact_grasp_trajectory_request trajectory(uint64_t lineage, double acceleration) {
  wm_multicontact_grasp_trajectory_request q{};
  q.struct_size = sizeof(q); q.abi_version = 242; q.analysis_only = 1; q.revision = 4;
  q.contact_count = 4; q.step_count = 3; q.evidence_hash = lineage + 1;
  q.trajectory_request_id = lineage + 2; q.provenance_hash = lineage + 3;
  q.sealing_identity = lineage + 4; q.world_frame_id = q.inertia_frame_id = 205;
  q.mass_kg = 1; q.inertia_com_world_kg_m2[0] = q.inertia_com_world_kg_m2[4] =
      q.inertia_com_world_kg_m2[8] = 1;
  auto &b = q.base_force_template; b.struct_size = sizeof(b); b.abi_version = 238;
  b.proposal_only = 1; b.revision = q.revision; b.contact_count = 4; b.cone_sides = 8;
  b.external_wrench_count = 1; b.evidence_hash = lineage + 5; b.request_id = lineage + 6;
  b.provenance_hash = lineage + 7; b.sealing_identity = lineage + 8;
  b.observation_id = lineage + 9; b.action_id = lineage + 10;
  b.contact_evidence_id = lineage + 11; b.robot_id = lineage + 12;
  b.object_id = lineage + 13; b.tick = 100; b.characteristic_length_m = 1;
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
    auto &p = q.contacts[i]; p.geometry_contact_index = i; p.require_stick = 1;
    p.expected_initial_revision = 10; p.contact_frame_id = lineage + 100 + i;
    p.profile_id = lineage + 200 + i; p.normal_stiffness_n_m = 1000;
    p.tangential_stiffness_n_m = 100; p.friction_coefficient = .8;
    p.energy_tolerance_j = 1e-12; p.initial_state.struct_size = sizeof(p.initial_state);
    p.initial_state.abi_version = 241; p.initial_state.revision = 10;
    p.initial_state.mode = WM_COMPLIANT_CONTACT_STICKING;
    p.initial_state.contact_frame_id = p.contact_frame_id;
    p.initial_state.state_id = lineage + 300 + i;
    p.initial_state.normal_compression_m = .02; p.initial_state.stored_elastic_energy_j = .2;
    p.expected_initial_state_identity = id(&p.initial_state, sizeof(p.initial_state));
  }
  for (uint32_t s = 0; s < q.step_count; ++s) {
    q.steps[s].external_wrench_count = 1; q.steps[s].step_id = lineage + 400 + s;
    q.steps[s].step_s = .01; q.steps[s].gravity_world_m_s2[2] = -10;
    q.steps[s].linear_acceleration_world_m_s2[0] = acceleration;
  }
  q.expected_base_template_identity = id(&b, sizeof(b)); return q;
}
void refresh_trajectory(wm_multicontact_grasp_trajectory_request &q) {
  for (uint32_t i = 0; i < q.contact_count; ++i)
    q.contacts[i].expected_initial_state_identity = id(&q.contacts[i].initial_state,
        sizeof(q.contacts[i].initial_state));
  q.expected_base_template_identity = id(&q.base_force_template, sizeof(q.base_force_template));
}
void rotate_trajectory(wm_multicontact_grasp_trajectory_request &q) {
  for (uint32_t i = 0; i < q.contact_count; ++i) {
    rz(q.base_force_template.contacts[i].point_world_m);
    rz(q.base_force_template.contacts[i].inward_normal_world);
    rz(q.base_force_template.contacts[i].tangent_direction_world);
  }
  for (uint32_t s = 0; s < q.step_count; ++s) {
    rz(q.steps[s].gravity_world_m_s2); rz(q.steps[s].linear_acceleration_world_m_s2);
    rz(q.steps[s].angular_velocity_world_rad_s); rz(q.steps[s].angular_acceleration_world_rad_s2);
  }
  refresh_trajectory(q);
}
struct Fixture {
  wm_physical_grasp_trajectory_decision_request q{};
  wm_physical_grasp_trajectory_decision_certificate c{};
  wm_physical_grasp_trajectory_decision_summary s{};
  Fixture() {
    q.struct_size = sizeof(q); q.abi_version = 243; q.recommendation_only = 1;
    q.candidate_count = 2; q.evidence_hash = 701; q.decision_request_id = 702;
    q.provenance_hash = 703; q.sealing_identity = 704; q.goal_weight = 1;
    q.utilization_weight = 1; q.energy_reference_j = 1; q.cost_tie_tolerance = 1e-12;
    q.candidates[0].priority = 2; q.candidates[0].candidate_id = 801;
    q.candidates[0].normalized_goal_cost = .2;
    q.candidates[0].trajectory_request = trajectory(1000, 0);
    q.candidates[1].priority = 1; q.candidates[1].candidate_id = 802;
    q.candidates[1].normalized_goal_cost = .1;
    q.candidates[1].trajectory_request = trajectory(2000, 5);
    fresh();
  }
  void fresh() {
    for (uint32_t i = 0; i < q.candidate_count; ++i) {
      refresh_trajectory(q.candidates[i].trajectory_request);
      q.candidates[i].expected_trajectory_request_identity = id(&q.candidates[i].trajectory_request,
          sizeof(q.candidates[i].trajectory_request));
    }
  }
};
bool run(Fixture &f) { return wm_decide_physical_grasp_trajectory(&f.q, &f.c, &f.s) == 0; }
bool reject(Fixture &f) {
  const auto c = f.c; const auto s = f.s;
  return wm_decide_physical_grasp_trajectory(&f.q, &f.c, &f.s) != 0 &&
      std::memcmp(&c, &f.c, sizeof(c)) == 0 && std::memcmp(&s, &f.s, sizeof(s)) == 0;
}
}

int main() {
  auto base = std::make_unique<Fixture>(); const auto input = base->q;
  if (!run(*base) || !base->c.recommendation_emitted || base->c.abstained ||
      base->c.selected_candidate_id != 802 || base->c.selected_priority != 1 ||
      base->c.selected_candidate_index != 2 || !base->c.candidate_viable[0] ||
      !base->c.candidate_viable[1] || base->c.execution_authorized ||
      std::memcmp(&input, &base->q, sizeof(input)) != 0) return 1;
  auto replay = std::make_unique<Fixture>(); if (!run(*replay) ||
      std::memcmp(&replay->c, &base->c, sizeof(base->c)) != 0 ||
      std::memcmp(&replay->s, &base->s, sizeof(base->s)) != 0) return 2;

  auto excluded = std::make_unique<Fixture>();
  excluded->q.candidates[1].normalized_goal_cost = 0;
  excluded->q.candidates[1].trajectory_request.contacts[0].normal_compression_rate_m_s[0] = -3;
  excluded->fresh();
  if (!run(*excluded) || excluded->c.candidate_viable[1] ||
      excluded->c.selected_candidate_id != 801) return 3;

  auto abstain = std::make_unique<Fixture>();
  abstain->q.candidates[0].trajectory_request.contacts[0].normal_compression_rate_m_s[0] = -3;
  abstain->q.candidates[1].trajectory_request.contacts[1].normal_compression_rate_m_s[0] = -3;
  abstain->fresh();
  if (!run(*abstain) || !abstain->c.abstained || abstain->c.recommendation_emitted ||
      abstain->c.selected_candidate_id || abstain->c.viable_candidate_count) return 4;

  auto goal_only = std::make_unique<Fixture>(); goal_only->q.utilization_weight = 0;
  if (!run(*goal_only) || goal_only->c.selected_candidate_id != 802) return 5;
  auto utilization_only = std::make_unique<Fixture>(); utilization_only->q.goal_weight = 0;
  if (!run(*utilization_only) || utilization_only->c.selected_candidate_id != 801) return 6;

  auto utilization_tie = std::make_unique<Fixture>(); utilization_tie->q.cost_tie_tolerance = 1;
  if (!run(*utilization_tie) || utilization_tie->c.selected_candidate_id != 801) return 7;

  auto dissipation_tie = std::make_unique<Fixture>();
  dissipation_tie->q.utilization_weight = 0;
  dissipation_tie->q.candidates[1].normalized_goal_cost = .2;
  dissipation_tie->q.candidates[1].trajectory_request = trajectory(2000, 0);
  dissipation_tie->q.candidates[1].trajectory_request.contacts[0].require_stick = 0;
  dissipation_tie->q.candidates[1].trajectory_request.contacts[0].tangential_relative_velocity_m_s[0][0] = 100;
  dissipation_tie->fresh();
  if (!run(*dissipation_tie) || dissipation_tie->c.selected_candidate_id != 801 ||
      !(dissipation_tie->c.candidate_dissipations_j[1] > 0)) return 8;

  auto priority_tie = std::make_unique<Fixture>(); priority_tie->q.utilization_weight = 0;
  priority_tie->q.candidates[1].normalized_goal_cost = .2;
  priority_tie->q.candidates[1].trajectory_request = trajectory(2000, 0); priority_tie->fresh();
  if (!run(*priority_tie) || priority_tie->c.selected_candidate_id != 802) return 9;

  auto chained_ties = std::make_unique<Fixture>(); chained_ties->q.candidate_count = 3;
  chained_ties->q.goal_weight = 1; chained_ties->q.utilization_weight = 0;
  chained_ties->q.cost_tie_tolerance = 1;
  chained_ties->q.candidates[0].normalized_goal_cost = 0;
  chained_ties->q.candidates[0].priority = 3;
  chained_ties->q.candidates[1].normalized_goal_cost = .75;
  chained_ties->q.candidates[1].priority = 2;
  chained_ties->q.candidates[1].trajectory_request = trajectory(2000, 0);
  chained_ties->q.candidates[2].candidate_id = 803;
  chained_ties->q.candidates[2].priority = 1;
  chained_ties->q.candidates[2].normalized_goal_cost = 1.5;
  chained_ties->q.candidates[2].trajectory_request = trajectory(3000, 0);
  chained_ties->fresh();
  if (!run(*chained_ties) || chained_ties->c.selected_candidate_id != 802) return 20;

  auto permuted = std::make_unique<Fixture>();
  std::swap(permuted->q.candidates[0], permuted->q.candidates[1]); permuted->fresh();
  if (!run(*permuted) || permuted->c.selected_candidate_id != base->c.selected_candidate_id ||
      !close(permuted->s.selected_score, base->s.selected_score)) return 10;

  auto rotated = std::make_unique<Fixture>();
  rotate_trajectory(rotated->q.candidates[0].trajectory_request);
  rotate_trajectory(rotated->q.candidates[1].trajectory_request); rotated->fresh();
  if (!run(*rotated) || rotated->c.selected_candidate_id != base->c.selected_candidate_id ||
      !close(rotated->s.selected_score, base->s.selected_score)) return 11;

  auto bad = std::make_unique<Fixture>(); bad->q.candidates[1].candidate_id = 801; if (!reject(*bad)) return 12;
  bad = std::make_unique<Fixture>(); bad->q.candidates[1].priority = 2; if (!reject(*bad)) return 13;
  bad = std::make_unique<Fixture>(); bad->q.goal_weight = -1; if (!reject(*bad)) return 14;
  bad = std::make_unique<Fixture>(); bad->q.energy_reference_j = 0; if (!reject(*bad)) return 15;
  bad = std::make_unique<Fixture>(); bad->q.candidates[0].normalized_goal_cost =
      std::numeric_limits<double>::quiet_NaN(); if (!reject(*bad)) return 16;
  bad = std::make_unique<Fixture>(); bad->q.candidates[0].expected_trajectory_request_identity ^= 1;
  if (!reject(*bad)) return 17;
  bad = std::make_unique<Fixture>(); bad->q.candidates[0].trajectory_request.steps[0].step_s = 0;
  bad->fresh(); if (!reject(*bad)) return 21;
  bad = std::make_unique<Fixture>(); bad->q.reserved0 = 1; if (!reject(*bad)) return 18;
  bad = std::make_unique<Fixture>(); const auto before = bad->c;
  if (wm_decide_physical_grasp_trajectory(&bad->q, &bad->c,
      reinterpret_cast<wm_physical_grasp_trajectory_decision_summary *>(&bad->c)) != 7 ||
      std::memcmp(&before, &bad->c, sizeof(before)) != 0) return 19;
  std::printf("ABI243 decision: selected=%llu score=%.17g excluded=%u abstained=%u\n",
      static_cast<unsigned long long>(base->c.selected_candidate_id), base->s.selected_score,
      excluded->c.candidate_viable[1] == 0, abstain->c.abstained);
  return 0;
}
