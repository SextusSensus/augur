#include "worldmodel_live_dynamics_actuator_feasibility.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>

#define CHECK(x) do { if (!(x)) { std::fprintf(stderr, "CHECK failed line %d: %s\n", __LINE__, #x); std::abort(); } } while (false)

namespace {
uint64_t id(const void *p, size_t n) { return wm_certificate_content_id(
    static_cast<const unsigned char *>(p), n); }

struct Fixture {
  wm_live_inverse_dynamics_effort_certificate effort{};
  wm_live_actuator_model_registry registry{};
  wm_live_dynamics_actuator_request request{};
  Fixture() {
    effort.struct_size = sizeof(effort); effort.abi_version = 209; effort.accepted = 1;
    effort.status = WM_LIVE_INVERSE_DYNAMICS_EFFORT_COMPUTED; effort.evaluated = 1;
    effort.body_count = 3; effort.active_joint_count = 2; effort.torque_count = 1;
    effort.force_count = 1; effort.lineage_valid = 1; effort.assembly_valid = 1;
    effort.finite_outputs = 1; effort.declared_inverse_dynamics_evaluated = 1;
    effort.required_effort_computed = 1; effort.proposal_only = 1;
    effort.evidence_hash = 1; effort.effort_id = 2; effort.provenance_hash = 3;
    effort.assembly_identity = 4; effort.assembly_id = 5; effort.model_identity = 6;
    effort.model_id = 7; effort.witness_identity = 8; effort.witness_id = 9;
    effort.embodiment_id = 10; effort.action_space_id = 11;
    effort.limiting_body_id = 100; effort.limiting_joint_id = 200;
    effort.maximum_absolute_effort = 4;
    make_effort(0, WM_JOINT_REVOLUTE, 100, 200, 4, 1);
    make_effort(1, WM_JOINT_PRISMATIC, 101, 201, -3, 2);
    make_effort(2, WM_JOINT_FIXED, 102, 202, 0, 0);
    registry.struct_size = sizeof(registry); registry.abi_version = 206;
    registry.proposal_only = 1; registry.revision = 1; registry.model_count = 2;
    registry.prior_exposure_count = 2; registry.evidence_hash = 12;
    registry.registry_id = 13; registry.provenance_hash = 14; registry.sealing_identity = 15;
    make_model(0, WM_LIVE_ACTION_DIMENSION_FORCE, 301, 201, -2);
    make_model(1, WM_LIVE_ACTION_DIMENSION_TORQUE, 300, 200, 2);
    make_exposure(0, 300, 1, .2); make_exposure(1, 301, 1, .3);
    refresh();
  }
  void make_effort(uint32_t i, uint32_t type, uint64_t body, uint64_t joint,
                   double required, double velocity) {
    auto &r = effort.results[i]; r.struct_size = sizeof(r); r.abi_version = 209;
    r.body_index = i; r.joint_type = type; r.body_id = body; r.joint_id = joint;
    r.required_effort = required;
    if (type == WM_JOINT_REVOLUTE) { r.active_joint = 1;
      r.dimension_kind = WM_LIVE_ACTION_DIMENSION_TORQUE;
      r.effort_unit = WM_LIVE_ACTION_SI_UNIT_NEWTON_METER; r.joint_velocity = velocity; }
    else if (type == WM_JOINT_PRISMATIC) { r.active_joint = 1;
      r.dimension_kind = WM_LIVE_ACTION_DIMENSION_FORCE;
      r.effort_unit = WM_LIVE_ACTION_SI_UNIT_NEWTON; r.joint_velocity = velocity; }
  }
  void make_model(uint32_t i, uint32_t dimension, uint64_t actuator,
                  uint64_t joint, double ratio) {
    auto &e = registry.models[i]; e.struct_size = sizeof(e); e.abi_version = 206;
    e.dimension_kind = dimension; auto &m = e.model; m.struct_size = sizeof(m);
    m.abi_version = 10; m.actuator_id = actuator; m.joint_id = joint;
    const bool torque = dimension == WM_LIVE_ACTION_DIMENSION_TORQUE;
    m.joint_type = torque ? 1 : 2; m.effort_unit = torque ? 5 : 4;
    m.speed_unit = torque ? 2 : 1; m.quadrant_mask = 15;
    m.signed_motor_per_joint_ratio = ratio; m.efficiency = .8;
    m.continuous_effort_limit = 5; m.peak_effort_limit = 8;
    m.maximum_peak_duration_s = 2; m.no_load_speed = 10; m.max_sample_gap_s = 1;
    m.knot_count = 3; m.speed_knots[0] = 0; m.speed_knots[1] = 5; m.speed_knots[2] = 10;
    m.positive_effort_limits[0] = 8; m.positive_effort_limits[1] = 6;
    m.negative_effort_limits[0] = 7; m.negative_effort_limits[1] = 5;
  }
  void make_exposure(uint32_t i, uint64_t actuator, double timestamp, double exposure) {
    auto &p = registry.prior_exposures[i]; p.struct_size = sizeof(p); p.abi_version = 10;
    p.initialized = 1; p.actuator_id = actuator; p.last_timestamp_s = timestamp;
    p.peak_exposure_s = exposure;
  }
  void refresh() {
    request = {}; request.struct_size = sizeof(request); request.abi_version = 210;
    request.proposal_only = 1; request.revision = 1;
    request.time_unit = WM_LIVE_DYNAMICS_ACTUATOR_TIME_UNIT_SECOND;
    request.evidence_hash = 20; request.evaluation_id = 21; request.provenance_hash = 22;
    request.timestamp_s = 1.1; request.expected_effort_identity = id(&effort, sizeof(effort));
    request.expected_registry_identity = id(&registry, sizeof(registry));
    request.effort = &effort; request.registry = &registry;
  }
};

wm_live_dynamics_actuator_certificate run(Fixture &f, uint32_t expected = 0) {
  f.refresh(); wm_live_dynamics_actuator_certificate c{}; wm_live_dynamics_actuator_summary s{};
  const uint32_t rc = wm_evaluate_live_dynamics_actuator_feasibility(&f.request, &c, &s);
  CHECK(rc == expected);
  if (!rc) { CHECK(c.accepted && c.proposal_only && s.status == c.status);
    CHECK(!c.model_truth_proven && !c.parameter_identification_proven);
    CHECK(!c.uncertainty_robustness_proven && !c.calibration_correctness_proven);
    CHECK(!c.continuous_feedback_proven && !c.collision_free && !c.runtime_active);
    CHECK(!c.controller_authorized && !c.hardware_approved && !c.safety_authorized);
    CHECK(!c.execution_authorized); }
  return c;
}

double env(const wm_actuator_model &m, double speed, bool positive) {
  const double *v = positive ? m.positive_effort_limits : m.negative_effort_limits;
  if (speed <= 0) return v[0];
  for (uint32_t k = 1; k < m.knot_count; ++k) if (speed <= m.speed_knots[k]) {
    const double t = (speed - m.speed_knots[k - 1]) /
                     (m.speed_knots[k] - m.speed_knots[k - 1]);
    return v[k - 1] + t * (v[k] - v[k - 1]); }
  return 0;
}
}

int main() {
  Fixture f; auto c = run(f);
  CHECK(c.evaluated && c.inverse_dynamics_proven && c.required_effort_used);
  CHECK(c.exact_state_evaluated && c.declared_actuator_feasible && c.evaluated_count == 2);
  CHECK(c.results[0].joint_id == 200 && c.results[1].joint_id == 201);
  CHECK(std::fabs(c.results[0].motor_speed - 2) < 1e-15);
  CHECK(std::fabs(c.results[0].motor_effort - 2.5) < 1e-15); /* motoring */
  CHECK(std::fabs(c.results[1].motor_speed + 4) < 1e-15);
  CHECK(std::fabs(c.results[1].motor_effort - 1.2) < 1e-15); /* regeneration */
  CHECK(std::fabs(c.results[0].next_peak_exposure_s - .2) < 1e-15);
  CHECK(std::fabs(c.results[1].next_peak_exposure_s - .3) < 1e-15);

  Fixture negative_ratio; negative_ratio.registry.models[1].model.signed_motor_per_joint_ratio = -2;
  auto nr = run(negative_ratio); CHECK(nr.results[0].motor_speed == -2);
  CHECK(std::fabs(nr.results[0].motor_effort + 2.5) < 1e-15);
  Fixture regeneration; regeneration.effort.results[0].joint_velocity = -1;
  auto rg = run(regeneration); CHECK(std::fabs(rg.results[0].motor_effort - 1.6) < 1e-15);
  Fixture boundary; boundary.effort.results[0].required_effort = 8;
  boundary.effort.maximum_absolute_effort = 8;
  auto bd = run(boundary); CHECK(bd.results[0].continuous_ratio == 1);
  Fixture envelope_fail; envelope_fail.registry.models[1].model.positive_effort_limits[0] = 1;
  envelope_fail.registry.models[1].model.positive_effort_limits[1] = .5;
  auto ef = run(envelope_fail); CHECK(!ef.declared_actuator_feasible && !ef.results[0].envelope_feasible);
  Fixture quadrant_fail; quadrant_fail.registry.models[1].model.quadrant_mask = 2;
  auto qf = run(quadrant_fail); CHECK(!qf.results[0].quadrant_feasible);
  Fixture peak; peak.registry.models[1].model.continuous_effort_limit = 1;
  peak.registry.prior_exposures[0].peak_exposure_s = 1.95;
  auto pk = run(peak); CHECK(!pk.results[0].peak_duration_feasible);
  CHECK(std::fabs(pk.results[0].next_peak_exposure_s - 2.05) < 1e-12);
  Fixture permuted; std::swap(permuted.registry.models[0], permuted.registry.models[1]);
  auto pm = run(permuted); CHECK(pm.results[0].actuator_id == 300 && pm.results[1].actuator_id == 301);
  Fixture tie; tie.effort.results[1].required_effort = 4;
  tie.registry.models[0].model.signed_motor_per_joint_ratio = 2;
  auto ti = run(tie); CHECK(ti.limiting_actuator_id == 300); /* stable smallest id */
  Fixture missing; missing.registry.model_count = 1; missing.registry.prior_exposure_count = 1;
  std::memset(&missing.registry.models[1], 0, sizeof(missing.registry.models[1]));
  std::memset(&missing.registry.prior_exposures[1], 0, sizeof(missing.registry.prior_exposures[1]));
  CHECK(run(missing).abstention_reason == WM_LIVE_DYNAMICS_ACTUATOR_ABSTAIN_MODEL_MISSING);
  Fixture duplicate; duplicate.registry.models[1].model.joint_id = 201; run(duplicate, 1);
  Fixture mismatch; mismatch.registry.models[1].dimension_kind = WM_LIVE_ACTION_DIMENSION_FORCE;
  run(mismatch, 1);
  Fixture stale; stale.registry.prior_exposures[0].last_timestamp_s = 0; run(stale, 1);
  Fixture trailing; trailing.effort.results[3].body_id = 9; run(trailing, 1);
  Fixture substituted; substituted.refresh(); substituted.request.expected_effort_identity = 1;
  wm_live_dynamics_actuator_certificate output; wm_live_dynamics_actuator_summary summary;
  std::memset(&output, 0xa5, sizeof(output)); std::memset(&summary, 0x5a, sizeof(summary));
  const auto output_before = output; const auto summary_before = summary;
  CHECK(wm_evaluate_live_dynamics_actuator_feasibility(&substituted.request, &output, &summary) == 1);
  CHECK(std::memcmp(&output, &output_before, sizeof(output)) == 0);
  CHECK(std::memcmp(&summary, &summary_before, sizeof(summary)) == 0);
  Fixture deterministic; auto first = run(deterministic); auto second = run(deterministic);
  CHECK(std::memcmp(&first, &second, sizeof(first)) == 0);
  Fixture aliases; aliases.refresh(); CHECK(wm_evaluate_live_dynamics_actuator_feasibility(
      &aliases.request, &output, reinterpret_cast<wm_live_dynamics_actuator_summary *>(&output)) == 7);

  uint32_t state = 0x2468ace1u;
  for (uint32_t trial = 0; trial < 500; ++trial) {
    state = state * 1664525u + 1013904223u;
    const double effort = (static_cast<int32_t>(state % 2001u) - 1000) / 250.0;
    state = state * 1664525u + 1013904223u;
    const double velocity = (static_cast<int32_t>(state % 1601u) - 800) / 200.0;
    Fixture g; auto &d = g.effort.results[0]; auto &m = g.registry.models[1].model;
    d.required_effort = effort; d.joint_velocity = velocity;
    g.effort.maximum_absolute_effort = std::fmax(std::fabs(effort), 3.0);
    m.signed_motor_per_joint_ratio = (trial & 1 ? -1.0 : 1.0) * (1.0 + (trial % 7) * .25);
    const auto z = run(g).results[0]; const double speed = m.signed_motor_per_joint_ratio * velocity;
    const double motor = effort * velocity >= 0
        ? effort / (m.signed_motor_per_joint_ratio * m.efficiency)
        : m.efficiency * effort / m.signed_motor_per_joint_ratio;
    const double limit = env(m, std::fabs(speed), motor >= 0);
    const double ratio = limit > 0 ? std::fabs(motor) / limit
        : (motor == 0 ? 0 : INFINITY);
    CHECK(std::fabs(z.motor_speed - speed) < 1e-12);
    CHECK(std::fabs(z.motor_effort - motor) < 1e-12);
    CHECK((std::isinf(z.envelope_ratio) && std::isinf(ratio)) ||
          std::fabs(z.envelope_ratio - ratio) < 1e-12);
  }
}
