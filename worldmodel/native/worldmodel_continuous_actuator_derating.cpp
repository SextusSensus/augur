#include "worldmodel_continuous_actuator_derating.h"
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
double down(double x) {
  return std::nextafter(x, -std::numeric_limits<double>::infinity());
}
thread_local wm_dynamic_envelope_coupling_certificate dynamics_scratch;
thread_local wm_continuous_actuator_derating_certificate certificate_scratch;
} // namespace
extern "C" uint32_t wm_validate_continuous_actuator_derating(
    const wm_continuous_actuator_derating_request *r,
    const wm_continuous_actuator_derating_inputs *i,
    wm_continuous_actuator_derating_certificate *out,
    wm_continuous_actuator_derating_summary *sum) {
  if (!r || !i || !out || !sum || !r->dynamics_request || !i->dynamics_inputs ||
      !i->dynamics_certificate || (!i->actuators && i->actuator_count))
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), r->dynamics_request,
         sizeof(*r->dynamics_request)) ||
      ov(out, sizeof(*out), i->dynamics_inputs, sizeof(*i->dynamics_inputs)) ||
      ov(out, sizeof(*out), i->dynamics_certificate,
         sizeof(*i->dynamics_certificate)) ||
      ov(out, sizeof(*out), i->actuators,
         sizeof(*i->actuators) * i->actuator_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 60 ||
      r->proposal_only != 1 || !r->actuator_revision ||
      !r->actuator_evidence_hash || !r->actuator_model_id ||
      !r->actuator_provenance_hash || !r->electrical_thermal_sample_id ||
      !r->embodiment_id || !r->state_sample_id ||
      i->struct_size != sizeof(*i) || i->abi_version != 60 ||
      i->actuator_count > WM_MAX_ACTION_INTENT_AXES)
    return INVALID;
  auto &base = dynamics_scratch;
  std::memset(&base, 0, sizeof(base));
  wm_dynamic_envelope_coupling_summary ds{};
  uint32_t rc = wm_validate_dynamic_envelope_coupling(
      r->dynamics_request, i->dynamics_inputs, &base, &ds);
  if (rc || std::memcmp(&base, i->dynamics_certificate, sizeof(base)))
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 60;
  c.accepted = base.accepted;
  c.dimension = base.dimension;
  c.actuator_revision = r->actuator_revision;
  c.actuator_evidence_hash = r->actuator_evidence_hash;
  c.actuator_model_id = r->actuator_model_id;
  c.actuator_provenance_hash = r->actuator_provenance_hash;
  c.electrical_thermal_sample_id = r->electrical_thermal_sample_id;
  c.embodiment_id = r->embodiment_id;
  c.state_sample_id = r->state_sample_id;
  c.candidate_id = base.candidate_id;
  c.action_space_id = base.action_space_id;
  c.dynamics = base;
  wm_continuous_actuator_derating_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 60;
  s.accepted = c.accepted;
  s.proposal_only = 1;
  s.dimension = c.dimension;
  s.actuator_revision = c.actuator_revision;
  s.actuator_evidence_hash = c.actuator_evidence_hash;
  s.actuator_model_id = c.actuator_model_id;
  s.actuator_provenance_hash = c.actuator_provenance_hash;
  s.electrical_thermal_sample_id = c.electrical_thermal_sample_id;
  s.embodiment_id = c.embodiment_id;
  s.state_sample_id = c.state_sample_id;
  s.candidate_id = c.candidate_id;
  s.action_space_id = c.action_space_id;
  if (!base.valid) {
    if (i->actuator_count)
      return INVALID;
    c.status = WM_CONTINUOUS_ACTUATOR_ABSTAINED;
    c.abstained = 1;
    s.status = c.status;
    s.abstained = 1;
    *out = c;
    *sum = s;
    return 0;
  }
  if (r->state_sample_id != base.state_sample_id ||
      r->embodiment_id != base.embodiment_id ||
      i->actuator_count != base.dimension)
    return INVALID;
  bool feasible = true;
  for (uint32_t a = 0; a < i->actuator_count; ++a) {
    const auto &z = i->actuators[a];
    if (z.struct_size != sizeof(z) || z.abi_version != 60 ||
        z.force_unit != base.force_unit ||
        z.presence_mask != WM_ACTUATOR_ALL_DERATING_PRESENT || !z.channel_id ||
        !z.actuator_id)
      return INVALID;
    uint32_t k = base.dimension;
    for (uint32_t q = 0; q < base.dimension; ++q)
      if (base.channel_ids[q] == z.channel_id) {
        k = q;
        break;
      }
    if (k == base.dimension)
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->actuators[b].channel_id == z.channel_id ||
          i->actuators[b].actuator_id == z.actuator_id)
        return INVALID;
    const double vals[] = {
        z.motor_constant_lower,     z.motor_constant_upper,
        z.continuous_current_lower, z.continuous_current_upper,
        z.transmission_lower,       z.transmission_upper,
        z.efficiency_lower,         z.efficiency_upper,
        z.supply_voltage_lower,     z.supply_voltage_upper,
        z.back_emf_abs_lower,       z.back_emf_abs_upper,
        z.resistance_lower,         z.resistance_upper,
        z.thermal_factor_lower,     z.thermal_factor_upper};
    for (double v : vals)
      if (!std::isfinite(v))
        return INVALID;
    if (z.motor_constant_lower <= 0 ||
        z.motor_constant_lower > z.motor_constant_upper ||
        z.continuous_current_lower < 0 ||
        z.continuous_current_lower > z.continuous_current_upper ||
        z.transmission_lower <= 0 ||
        z.transmission_lower > z.transmission_upper || z.efficiency_lower < 0 ||
        z.efficiency_lower > z.efficiency_upper || z.efficiency_upper > 1 ||
        z.supply_voltage_lower < 0 ||
        z.supply_voltage_lower > z.supply_voltage_upper ||
        z.back_emf_abs_lower < 0 ||
        z.back_emf_abs_lower > z.back_emf_abs_upper ||
        z.resistance_lower <= 0 || z.resistance_lower > z.resistance_upper ||
        z.thermal_factor_lower < 0 ||
        z.thermal_factor_lower > z.thermal_factor_upper ||
        z.thermal_factor_upper > 1)
      return INVALID;
    double headroom =
        std::max(0.0, z.supply_voltage_lower - z.back_emf_abs_upper);
    double voltage_current = std::max(0.0, down(headroom / z.resistance_upper));
    double current = std::min(z.continuous_current_upper, voltage_current);
    current = std::max(0.0, down(current * z.thermal_factor_lower));
    double capacity = std::max(
        0.0,
        down(std::max(0.0, down(std::max(0.0, down(current *
                                                   z.motor_constant_lower)) *
                                z.transmission_lower)) *
             z.efficiency_lower));
    if (!std::isfinite(current) || !std::isfinite(capacity))
      return INVALID;
    c.channel_ids[k] = z.channel_id;
    c.actuator_ids[k] = z.actuator_id;
    c.motor_constant_lower[k] = z.motor_constant_lower;
    c.motor_constant_upper[k] = z.motor_constant_upper;
    c.continuous_current_lower[k] = z.continuous_current_lower;
    c.continuous_current_upper[k] = z.continuous_current_upper;
    c.transmission_lower[k] = z.transmission_lower;
    c.transmission_upper[k] = z.transmission_upper;
    c.efficiency_lower[k] = z.efficiency_lower;
    c.efficiency_upper[k] = z.efficiency_upper;
    c.supply_voltage_lower[k] = z.supply_voltage_lower;
    c.supply_voltage_upper[k] = z.supply_voltage_upper;
    c.back_emf_abs_lower[k] = z.back_emf_abs_lower;
    c.back_emf_abs_upper[k] = z.back_emf_abs_upper;
    c.resistance_lower[k] = z.resistance_lower;
    c.resistance_upper[k] = z.resistance_upper;
    c.thermal_factor_lower[k] = z.thermal_factor_lower;
    c.thermal_factor_upper[k] = z.thermal_factor_upper;
    c.demand_lower[k] = base.force_lower[k];
    c.demand_upper[k] = base.force_upper[k];
    c.current_capacity[k] = current;
    c.derated_force_capacity[k] = capacity;
    if (base.force_lower[k] < -capacity || base.force_upper[k] > capacity)
      feasible = false;
  }
  if (feasible) {
    c.status = WM_CONTINUOUS_ACTUATOR_VALID;
    c.valid = 1;
    s.status = c.status;
    s.valid = 1;
  } else {
    c.status = WM_CONTINUOUS_ACTUATOR_ABSTAINED;
    c.abstained = 1;
    c.candidate_id = 0;
    s.status = c.status;
    s.abstained = 1;
    s.candidate_id = 0;
  }
  *out = c;
  *sum = s;
  return 0;
}
