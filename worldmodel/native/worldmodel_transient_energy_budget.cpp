#include "worldmodel_transient_energy_budget.h"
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
double up(double x) {
  return std::nextafter(x, std::numeric_limits<double>::infinity());
}
double mag(double a, double b) { return std::max(std::fabs(a), std::fabs(b)); }
thread_local wm_continuous_actuator_derating_certificate actuator_scratch;
thread_local wm_transient_energy_budget_certificate certificate_scratch;
} // namespace
extern "C" uint32_t
wm_validate_transient_energy_budget(const wm_transient_energy_budget_request *r,
                                    const wm_transient_energy_budget_inputs *i,
                                    wm_transient_energy_budget_certificate *out,
                                    wm_transient_energy_budget_summary *sum) {
  if (!r || !i || !out || !sum || !r->actuator_request || !i->actuator_inputs ||
      !i->actuator_certificate || (!i->memberships && i->membership_count) ||
      (!i->bus_budgets && i->bus_budget_count) ||
      (!i->thermal_budgets && i->thermal_budget_count))
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), r->actuator_request,
         sizeof(*r->actuator_request)) ||
      ov(out, sizeof(*out), i->actuator_inputs, sizeof(*i->actuator_inputs)) ||
      ov(out, sizeof(*out), i->actuator_certificate,
         sizeof(*i->actuator_certificate)) ||
      ov(out, sizeof(*out), i->memberships,
         sizeof(*i->memberships) * i->membership_count) ||
      ov(out, sizeof(*out), i->bus_budgets,
         sizeof(*i->bus_budgets) * i->bus_budget_count) ||
      ov(out, sizeof(*out), i->thermal_budgets,
         sizeof(*i->thermal_budgets) * i->thermal_budget_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 61 ||
      r->proposal_only != 1 || r->energy_unit != WM_ENERGY_UNIT_JOULE ||
      !r->budget_evidence_hash || !r->budget_set_id ||
      !r->budget_provenance_hash || !r->budget_sample_id || !r->embodiment_id ||
      !r->state_sample_id || i->struct_size != sizeof(*i) ||
      i->abi_version != 61 || i->membership_count > WM_MAX_ACTION_INTENT_AXES ||
      i->bus_budget_count > WM_MAX_ACTION_INTENT_AXES ||
      i->thermal_budget_count > WM_MAX_ACTION_INTENT_AXES)
    return INVALID;
  auto &base = actuator_scratch;
  std::memset(&base, 0, sizeof(base));
  wm_continuous_actuator_derating_summary as{};
  uint32_t rc = wm_validate_continuous_actuator_derating(
      r->actuator_request, i->actuator_inputs, &base, &as);
  if (rc || std::memcmp(&base, i->actuator_certificate, sizeof(base)))
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 61;
  c.accepted = base.accepted;
  c.dimension = base.dimension;
  c.energy_unit = r->energy_unit;
  c.budget_evidence_hash = r->budget_evidence_hash;
  c.budget_set_id = r->budget_set_id;
  c.budget_provenance_hash = r->budget_provenance_hash;
  c.budget_sample_id = r->budget_sample_id;
  c.embodiment_id = r->embodiment_id;
  c.state_sample_id = r->state_sample_id;
  c.candidate_id = base.candidate_id;
  c.action_space_id = base.action_space_id;
  c.actuator = base;
  wm_transient_energy_budget_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 61;
  s.accepted = c.accepted;
  s.proposal_only = 1;
  s.dimension = c.dimension;
  s.energy_unit = c.energy_unit;
  s.budget_evidence_hash = c.budget_evidence_hash;
  s.budget_set_id = c.budget_set_id;
  s.budget_provenance_hash = c.budget_provenance_hash;
  s.budget_sample_id = c.budget_sample_id;
  s.embodiment_id = c.embodiment_id;
  s.state_sample_id = c.state_sample_id;
  s.candidate_id = c.candidate_id;
  s.action_space_id = c.action_space_id;
  if (!base.valid) {
    if (i->membership_count || i->bus_budget_count || i->thermal_budget_count)
      return INVALID;
    c.status = WM_TRANSIENT_ENERGY_ABSTAINED;
    c.abstained = 1;
    s.status = c.status;
    s.abstained = 1;
    *out = c;
    *sum = s;
    return 0;
  }
  if (r->state_sample_id != base.state_sample_id ||
      r->embodiment_id != base.embodiment_id ||
      i->membership_count != base.dimension)
    return INVALID;
  double duration = base.dynamics.temporal.duration;
  c.bus_count = i->bus_budget_count;
  c.thermal_count = i->thermal_budget_count;
  const wm_shared_energy_budget_record *buses[WM_MAX_ACTION_INTENT_AXES]{};
  const wm_shared_energy_budget_record *thermals[WM_MAX_ACTION_INTENT_AXES]{};
  for (uint32_t a = 0; a < i->bus_budget_count; ++a) {
    const auto &z = i->bus_budgets[a];
    if (z.struct_size != sizeof(z) || z.abi_version != 61 ||
        z.energy_unit != r->energy_unit || !z.resource_id ||
        !std::isfinite(z.remaining_energy) || z.remaining_energy < 0)
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->bus_budgets[b].resource_id == z.resource_id)
        return INVALID;
  }
  for (uint32_t a = 0; a < i->thermal_budget_count; ++a) {
    const auto &z = i->thermal_budgets[a];
    if (z.struct_size != sizeof(z) || z.abi_version != 61 ||
        z.energy_unit != r->energy_unit || !z.resource_id ||
        !std::isfinite(z.remaining_energy) || z.remaining_energy < 0)
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->thermal_budgets[b].resource_id == z.resource_id)
        return INVALID;
  }
  for (uint32_t a = 0; a < i->bus_budget_count; ++a) {
    buses[a] = &i->bus_budgets[a];
    for (uint32_t b = a;
         b > 0 && buses[b]->resource_id < buses[b - 1]->resource_id; --b)
      std::swap(buses[b], buses[b - 1]);
  }
  for (uint32_t a = 0; a < i->thermal_budget_count; ++a) {
    thermals[a] = &i->thermal_budgets[a];
    for (uint32_t b = a;
         b > 0 && thermals[b]->resource_id < thermals[b - 1]->resource_id; --b)
      std::swap(thermals[b], thermals[b - 1]);
  }
  for (uint32_t a = 0; a < i->membership_count; ++a) {
    const auto &z = i->memberships[a];
    if (z.struct_size != sizeof(z) || z.abi_version != 61 || !z.channel_id ||
        !z.bus_id || !z.thermal_node_id || !std::isfinite(z.conversion_lower) ||
        !std::isfinite(z.resistance_upper) ||
        !std::isfinite(z.supply_voltage_upper) || z.conversion_lower <= 0 ||
        z.resistance_upper <= 0 || z.supply_voltage_upper < 0)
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
      if (i->memberships[b].channel_id == z.channel_id)
        return INVALID;
    bool hb = false, ht = false;
    for (uint32_t q = 0; q < i->bus_budget_count; ++q)
      hb |= i->bus_budgets[q].resource_id == z.bus_id;
    for (uint32_t q = 0; q < i->thermal_budget_count; ++q)
      ht |= i->thermal_budgets[q].resource_id == z.thermal_node_id;
    if (!hb || !ht)
      return INVALID;
    double current = up(mag(base.demand_lower[k], base.demand_upper[k]) /
                        z.conversion_lower);
    double ee = up(up(z.supply_voltage_upper * current) * duration);
    double heat = up(up(up(current * current) * z.resistance_upper) * duration);
    if (!std::isfinite(current) || !std::isfinite(ee) || !std::isfinite(heat))
      return INVALID;
    c.channel_ids[k] = z.channel_id;
    c.bus_ids[k] = z.bus_id;
    c.thermal_node_ids[k] = z.thermal_node_id;
    c.conversion_lower[k] = z.conversion_lower;
    c.resistance_upper[k] = z.resistance_upper;
    c.supply_voltage_upper[k] = z.supply_voltage_upper;
    c.required_current_upper[k] = current;
    c.electrical_energy_upper[k] = ee;
    c.copper_heat_upper[k] = heat;
  }
  bool feasible = true;
  for (uint32_t a = 0; a < i->bus_budget_count; ++a) {
    double total = 0;
    for (uint32_t k = 0; k < base.dimension; ++k)
      if (c.bus_ids[k] == buses[a]->resource_id)
        total = up(total + c.electrical_energy_upper[k]);
    c.bus_resource_ids[a] = buses[a]->resource_id;
    c.bus_aggregate_upper[a] = total;
    c.bus_remaining[a] = buses[a]->remaining_energy;
    if (total > c.bus_remaining[a])
      feasible = false;
  }
  for (uint32_t a = 0; a < i->thermal_budget_count; ++a) {
    double total = 0;
    for (uint32_t k = 0; k < base.dimension; ++k)
      if (c.thermal_node_ids[k] == thermals[a]->resource_id)
        total = up(total + c.copper_heat_upper[k]);
    c.thermal_resource_ids[a] = thermals[a]->resource_id;
    c.thermal_aggregate_upper[a] = total;
    c.thermal_remaining[a] = thermals[a]->remaining_energy;
    if (total > c.thermal_remaining[a])
      feasible = false;
  }
  if (feasible) {
    c.status = WM_TRANSIENT_ENERGY_VALID;
    c.valid = 1;
    s.status = c.status;
    s.valid = 1;
  } else {
    c.status = WM_TRANSIENT_ENERGY_ABSTAINED;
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
