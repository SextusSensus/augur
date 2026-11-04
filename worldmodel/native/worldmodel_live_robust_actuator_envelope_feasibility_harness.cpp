#include "worldmodel_live_robust_actuator_envelope_feasibility.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>

#define CHECK(x) do { if (!(x)) { std::fprintf(stderr, "CHECK failed at line %d: %s\n", __LINE__, #x); std::abort(); } } while (false)

namespace {
uint64_t id(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}

struct Fixture {
  wm_live_joint_effort_demand_binding_certificate demands{};
  wm_live_actuator_model_registry registry{};
  wm_live_robust_actuator_envelope_request request{};

  Fixture() {
    demands.struct_size = sizeof(demands); demands.abi_version = 205; demands.accepted = 1;
    demands.status = WM_LIVE_JOINT_EFFORT_DEMANDS_BOUND; demands.bound = 1;
    demands.revision = 1; demands.target_class = WM_ADAPTER_TARGET_ROBOT;
    demands.action_dimension = 2; demands.effort_demand_count = 2;
    demands.torque_demand_count = 1; demands.force_demand_count = 1;
    demands.lineage_valid = 1; demands.dimensional_semantics_valid = 1;
    demands.same_joint_velocity_valid = 1; demands.finite_intervals = 1;
    demands.proposal_only = 1; demands.evidence_hash = 1; demands.demand_binding_id = 2;
    demands.provenance_hash = 3; demands.dimensional_semantics_identity = 4;
    demands.dimensional_semantics_id = 5; demands.semantic_binding_identity = 6;
    demands.semantic_binding_id = 7; demands.materialization_identity = 8;
    demands.materialization_id = 9; demands.inference_identity = 10;
    demands.inference_id = 11; demands.action_schema_identity = 12;
    demands.current_ingress_identity = 13; demands.current_ingress_id = 14;
    demands.current_snapshot_identity = 15; demands.current_snapshot_id = 16;
    demands.embodiment_id = 17; demands.action_space_id = 18; demands.current_tick = 100;
    make_demand(0, WM_LIVE_ACTION_DIMENSION_TORQUE, 100, 200, 300, 1.0, -2.0, 0.0, 2.0);
    make_demand(1, WM_LIVE_ACTION_DIMENSION_FORCE, 101, 201, 301, -1.5, -1.0, 0.0, 1.0);

    registry.struct_size = sizeof(registry); registry.abi_version = 206;
    registry.proposal_only = 1; registry.revision = 1; registry.model_count = 2;
    registry.prior_exposure_count = 2; registry.evidence_hash = 20;
    registry.registry_id = 21; registry.provenance_hash = 22; registry.sealing_identity = 23;
    /* Registry order is force then torque, opposite the demand order. */
    make_model(0, WM_LIVE_ACTION_DIMENSION_FORCE, 501, 101, -3.0);
    make_model(1, WM_LIVE_ACTION_DIMENSION_TORQUE, 500, 100, 2.0);
    /* Exposure order is torque then force, different from model order. */
    make_exposure(0, 500, 1.0, 0.2); make_exposure(1, 501, 1.0, 0.3);
    refresh();
  }

  void make_demand(uint32_t index, uint32_t dimension, uint64_t joint,
                   uint64_t coordinate, uint64_t channel, double effort,
                   double lower, double nominal, double upper) {
    auto &d = demands.demands[index]; d.struct_size = sizeof(d); d.abi_version = 205;
    d.target_index = index; d.dimension_kind = dimension; d.component_index = 0;
    d.canonical_effort_unit = dimension == WM_LIVE_ACTION_DIMENSION_TORQUE
        ? WM_LIVE_ACTION_SI_UNIT_NEWTON_METER : WM_LIVE_ACTION_SI_UNIT_NEWTON;
    d.canonical_velocity_unit = dimension == WM_LIVE_ACTION_DIMENSION_TORQUE
        ? WM_STATE_UNIT_RADIAN_PER_SECOND : WM_STATE_UNIT_METER_PER_SECOND;
    d.source_coordinate_id = coordinate; d.target_channel_id = channel; d.joint_id = joint;
    d.canonical_effort = effort; d.velocity_lower = lower;
    d.velocity_nominal = nominal; d.velocity_upper = upper;
  }

  void make_model(uint32_t index, uint32_t dimension, uint64_t actuator,
                  uint64_t joint, double ratio) {
    auto &entry = registry.models[index]; entry.struct_size = sizeof(entry);
    entry.abi_version = 206; entry.dimension_kind = dimension;
    auto &m = entry.model; m.struct_size = sizeof(m); m.abi_version = 10;
    m.actuator_id = actuator; m.joint_id = joint;
    const bool torque = dimension == WM_LIVE_ACTION_DIMENSION_TORQUE;
    m.joint_type = torque ? 1 : 2; m.effort_unit = torque ? 5 : 4;
    m.speed_unit = torque ? 2 : 1; m.quadrant_mask = 15;
    m.signed_motor_per_joint_ratio = ratio; m.efficiency = 0.8;
    m.continuous_effort_limit = 5; m.peak_effort_limit = 8;
    m.maximum_peak_duration_s = 2; m.no_load_speed = 10; m.max_sample_gap_s = 1;
    m.knot_count = 3; m.speed_knots[0] = 0; m.speed_knots[1] = 5; m.speed_knots[2] = 10;
    m.positive_effort_limits[0] = 8; m.positive_effort_limits[1] = 6;
    m.positive_effort_limits[2] = 0; m.negative_effort_limits[0] = 7;
    m.negative_effort_limits[1] = 5; m.negative_effort_limits[2] = 0;
  }

  void make_exposure(uint32_t index, uint64_t actuator, double timestamp, double exposure) {
    auto &p = registry.prior_exposures[index]; p.struct_size = sizeof(p); p.abi_version = 10;
    p.initialized = 1; p.actuator_id = actuator;
    p.last_timestamp_s = timestamp; p.peak_exposure_s = exposure;
  }

  void refresh() {
    request = {}; request.struct_size = sizeof(request); request.abi_version = 206;
    request.proposal_only = 1; request.revision = 1;
    request.time_unit = WM_LIVE_ROBUST_ACTUATOR_TIME_UNIT_SECOND;
    request.evidence_hash = 30; request.evaluation_id = 31; request.provenance_hash = 32;
    request.timestamp_s = 1.1;
    request.expected_demand_binding_identity = id(&demands, sizeof(demands));
    request.expected_registry_identity = id(&registry, sizeof(registry));
    request.demand_binding = &demands; request.registry = &registry;
  }
};

wm_live_robust_actuator_envelope_certificate run(Fixture &f, uint32_t expected = 0) {
  f.refresh(); wm_live_robust_actuator_envelope_certificate c{};
  wm_live_robust_actuator_envelope_summary s{};
  const auto actual = wm_evaluate_live_robust_actuator_envelope(&f.request, &c, &s);
  if (actual != expected) std::fprintf(stderr, "return mismatch actual=%u expected=%u\n", actual, expected);
  CHECK(actual == expected);
  if (!actual) {
    CHECK(c.accepted == 1 && c.proposal_only == 1 && s.status == c.status);
    CHECK(!c.model_truth_proven && !c.inverse_dynamics_proven);
    CHECK(!c.calibration_correctness_proven && !c.collision_free);
    CHECK(!c.runtime_active && !c.controller_authorized && !c.hardware_approved);
    CHECK(!c.safety_authorized && !c.execution_authorized);
  }
  return c;
}

double interpolate(const wm_actuator_model &m, double speed, bool positive) {
  const double *y = positive ? m.positive_effort_limits : m.negative_effort_limits;
  if (speed <= 0) return y[0];
  for (uint32_t k = 1; k < m.knot_count; ++k) if (speed <= m.speed_knots[k]) {
    const double t = (speed - m.speed_knots[k - 1]) /
                     (m.speed_knots[k] - m.speed_knots[k - 1]);
    return y[k - 1] + t * (y[k] - y[k - 1]);
  }
  return 0;
}

double dense_envelope_oracle(const wm_live_joint_effort_demand &d,
                             const wm_actuator_model &m) {
  double worst = 0;
  constexpr uint32_t samples = 10000;
  for (uint32_t k = 0; k <= samples; ++k) {
    const double v = d.velocity_lower +
        (d.velocity_upper - d.velocity_lower) * static_cast<double>(k) / samples;
    const double power = d.canonical_effort * v;
    const double me = power >= 0
        ? d.canonical_effort / (m.signed_motor_per_joint_ratio * m.efficiency)
        : m.efficiency * d.canonical_effort / m.signed_motor_per_joint_ratio;
    const double limit = interpolate(m, std::fabs(m.signed_motor_per_joint_ratio * v), me >= 0);
    const double ratio = limit > 0 ? std::fabs(me) / limit : INFINITY;
    worst = std::max(worst, ratio);
  }
  return worst;
}
}

int main() {
  Fixture nominal; const auto c = run(nominal);
  CHECK(c.evaluated && c.robust_feasible && c.evaluated_count == 2);
  CHECK(c.torque_count == 1 && c.force_count == 1 && c.exact_interval_extrema);
  CHECK(c.exposure_updated_once && c.results[0].joint_id == 100 && c.results[1].joint_id == 101);
  CHECK(std::fabs(c.results[0].next_peak_exposure_s - 0.2) < 1e-12);
  CHECK(std::fabs(c.results[1].next_peak_exposure_s - 0.3) < 1e-12);
  CHECK(std::fabs(c.results[0].maximum_envelope_ratio -
                  dense_envelope_oracle(nominal.demands.demands[0], nominal.registry.models[1].model)) < 1e-12);

  Fixture envelope_failure; envelope_failure.registry.models[1].model.positive_effort_limits[0] = 1;
  envelope_failure.registry.models[1].model.positive_effort_limits[1] = 0.5;
  envelope_failure.registry.models[1].model.positive_effort_limits[2] = 0;
  auto ef = run(envelope_failure); CHECK(!ef.robust_feasible && !ef.results[0].envelope_feasible);
  Fixture quadrant_failure; quadrant_failure.registry.models[1].model.quadrant_mask = 1;
  auto qf = run(quadrant_failure); CHECK(!qf.robust_feasible && !qf.results[0].quadrant_feasible);
  CHECK(qf.results[0].limiting_constraint == WM_ACTUATOR_LIMIT_QUADRANT);
  Fixture exact_speed; exact_speed.demands.demands[0].velocity_lower = 5;
  exact_speed.demands.demands[0].velocity_nominal = 5; exact_speed.demands.demands[0].velocity_upper = 5;
  exact_speed.registry.models[1].model.positive_effort_limits[0] = 8;
  exact_speed.registry.models[1].model.positive_effort_limits[1] = 8;
  exact_speed.registry.models[1].model.positive_effort_limits[2] = 8;
  auto es = run(exact_speed); CHECK(es.results[0].speed_feasible && es.results[0].maximum_speed_ratio == 1);
  Fixture peak_failure; peak_failure.registry.models[1].model.peak_effort_limit = 0.5;
  peak_failure.registry.models[1].model.continuous_effort_limit = 0.25;
  auto pf = run(peak_failure); CHECK(!pf.results[0].peak_feasible);
  Fixture duration_failure; duration_failure.registry.models[1].model.continuous_effort_limit = 0.5;
  duration_failure.registry.prior_exposures[0].peak_exposure_s = 1.95;
  auto df = run(duration_failure); CHECK(!df.results[0].peak_duration_feasible);
  CHECK(std::fabs(df.results[0].next_peak_exposure_s - 2.05) < 1e-12);
  Fixture missing; missing.registry.model_count = 1;
  missing.registry.prior_exposure_count = 1;
  std::memset(&missing.registry.models[1], 0, sizeof(missing.registry.models[1]));
  std::memset(&missing.registry.prior_exposures[1], 0, sizeof(missing.registry.prior_exposures[1]));
  CHECK(run(missing).abstention_reason == WM_LIVE_ROBUST_ACTUATOR_ABSTAIN_MODEL_MISSING);
  Fixture duplicate; duplicate.registry.models[1].model.joint_id = 101; run(duplicate, 1);
  Fixture stale; stale.registry.prior_exposures[0].last_timestamp_s = 0; run(stale, 1);
  Fixture collision; collision.registry.models[0].model.effort_unit = WM_LIVE_ACTION_SI_UNIT_NEWTON;
  run(collision, 1);
  Fixture trailing; trailing.registry.models[2].model.actuator_id = 1; run(trailing, 1);
  Fixture substituted; substituted.refresh(); substituted.request.expected_registry_identity = 1;
  wm_live_robust_actuator_envelope_certificate output{};
  wm_live_robust_actuator_envelope_summary summary{};
  CHECK(wm_evaluate_live_robust_actuator_envelope(&substituted.request, &output, &summary) == 1);
  Fixture deterministic; const auto first = run(deterministic); const auto second = run(deterministic);
  CHECK(std::memcmp(&first, &second, sizeof(first)) == 0);
  Fixture aliases; aliases.refresh();
  CHECK(wm_evaluate_live_robust_actuator_envelope(
            &aliases.request, &output,
            reinterpret_cast<wm_live_robust_actuator_envelope_summary *>(&output)) == 7);

  /* Deterministic generated dense-oracle comparison over varied intervals and signs. */
  uint32_t state = 0x13579bdu;
  for (uint32_t trial = 0; trial < 200; ++trial) {
    state = state * 1664525u + 1013904223u;
    const double a = (static_cast<int32_t>(state % 1601u) - 800) / 200.0;
    state = state * 1664525u + 1013904223u;
    const double width = (state % 401u) / 200.0;
    Fixture generated; auto &d = generated.demands.demands[0];
    d.velocity_lower = a; d.velocity_upper = a + width;
    d.velocity_nominal = (d.velocity_lower + d.velocity_upper) / 2;
    d.canonical_effort = trial & 1 ? -1.0 : 1.0;
    auto &m = generated.registry.models[1].model;
    m.signed_motor_per_joint_ratio = trial & 2 ? -1.5 : 1.5;
    const auto result = run(generated).results[0];
    const double oracle = dense_envelope_oracle(d, m);
    CHECK(std::fabs(result.maximum_envelope_ratio - oracle) < 1e-10 ||
          (std::isinf(result.maximum_envelope_ratio) && std::isinf(oracle)));
  }
}
