#include "worldmodel_canonical_transient_energy_budget.h"
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2;
thread_local unsigned char
    scratch[WM_MAX_CANONICAL_TRANSIENT_ENERGY_BUDGET_BYTES];
thread_local wm_canonical_transient_energy_budget_certificate decoded;
thread_local wm_transient_energy_budget_certificate resolved;
uint64_t bits(double x) {
  uint64_t v;
  std::memcpy(&v, &x, 8);
  return v;
}
double dbl(uint64_t v) {
  double x;
  std::memcpy(&x, &v, 8);
  return x;
}
double up(double x) {
  return std::nextafter(x, std::numeric_limits<double>::infinity());
}
double mag(double a, double b) { return std::max(std::fabs(a), std::fabs(b)); }
void u32(unsigned char *&p, uint32_t v) {
  for (unsigned k = 0; k < 4; ++k)
    *p++ = (unsigned char)(v >> (8 * k));
}
void u64(unsigned char *&p, uint64_t v) {
  for (unsigned k = 0; k < 8; ++k)
    *p++ = (unsigned char)(v >> (8 * k));
}
bool r32(const unsigned char *&p, const unsigned char *e, uint32_t &v) {
  if ((size_t)(e - p) < 4)
    return false;
  v = 0;
  for (unsigned k = 0; k < 4; ++k)
    v |= (uint32_t)*p++ << (8 * k);
  return true;
}
bool r64(const unsigned char *&p, const unsigned char *e, uint64_t &v) {
  if ((size_t)(e - p) < 8)
    return false;
  v = 0;
  for (unsigned k = 0; k < 8; ++k)
    v |= (uint64_t)*p++ << (8 * k);
  return true;
}
size_t size(uint32_t d, uint32_t b, uint32_t t) {
  return 136 + (size_t)d * 72 + (size_t)b * 24 + (size_t)t * 24;
}
bool state(uint32_t s, uint32_t valid, uint32_t abst, uint32_t d,
           uint64_t candidate, bool feasible, bool childvalid) {
  if (s == WM_TRANSIENT_ENERGY_VALID)
    return valid == 1 && !abst && d && candidate && feasible && childvalid;
  if (s == WM_TRANSIENT_ENERGY_ABSTAINED) {
    if (valid || abst != 1 || candidate)
      return false;
    return childvalid ? d && !feasible : d == 0;
  }
  return false;
}
bool evidence(const wm_canonical_transient_energy_budget_certificate &c,
              const wm_continuous_actuator_derating_certificate *child,
              bool inactive, bool &feasible) {
  feasible = true;
  if (c.dimension > 32 || c.bus_count > 32 || c.thermal_count > 32)
    return false;
  double duration = child ? child->dynamics.temporal.duration : 0;
  for (uint32_t k = 0; k < c.dimension; ++k) {
    if (!c.channel_ids[k] || !c.bus_ids[k] || !c.thermal_node_ids[k] ||
        !std::isfinite(c.conversion_lower[k]) || c.conversion_lower[k] <= 0 ||
        !std::isfinite(c.resistance_upper[k]) || c.resistance_upper[k] <= 0 ||
        !std::isfinite(c.supply_voltage_upper[k]) ||
        c.supply_voltage_upper[k] < 0)
      return false;
    for (uint32_t j = 0; j < k; ++j)
      if (c.channel_ids[j] == c.channel_ids[k])
        return false;
    bool hb = false, ht = false;
    for (uint32_t q = 0; q < c.bus_count; ++q)
      hb |= c.bus_resource_ids[q] == c.bus_ids[k];
    for (uint32_t q = 0; q < c.thermal_count; ++q)
      ht |= c.thermal_resource_ids[q] == c.thermal_node_ids[k];
    if (!hb || !ht)
      return false;
    if (child) {
      if (c.channel_ids[k] != child->channel_ids[k])
        return false;
      double current = up(mag(child->demand_lower[k], child->demand_upper[k]) /
                          c.conversion_lower[k]);
      double ee = up(up(c.supply_voltage_upper[k] * current) * duration);
      double heat =
          up(up(up(current * current) * c.resistance_upper[k]) * duration);
      if (!std::isfinite(current) || !std::isfinite(ee) ||
          !std::isfinite(heat) ||
          bits(current) != bits(c.required_current_upper[k]) ||
          bits(ee) != bits(c.electrical_energy_upper[k]) ||
          bits(heat) != bits(c.copper_heat_upper[k]))
        return false;
    }
  }
  for (uint32_t a = 0; a < c.bus_count; ++a) {
    if (!c.bus_resource_ids[a] || !std::isfinite(c.bus_remaining[a]) ||
        c.bus_remaining[a] < 0 ||
        (a && c.bus_resource_ids[a - 1] >= c.bus_resource_ids[a]))
      return false;
    double total = 0;
    for (uint32_t k = 0; k < c.dimension; ++k)
      if (c.bus_ids[k] == c.bus_resource_ids[a])
        total = up(total + c.electrical_energy_upper[k]);
    if (bits(total) != bits(c.bus_aggregate_upper[a]))
      return false;
    if (total > c.bus_remaining[a])
      feasible = false;
  }
  for (uint32_t a = 0; a < c.thermal_count; ++a) {
    if (!c.thermal_resource_ids[a] || !std::isfinite(c.thermal_remaining[a]) ||
        c.thermal_remaining[a] < 0 ||
        (a && c.thermal_resource_ids[a - 1] >= c.thermal_resource_ids[a]))
      return false;
    double total = 0;
    for (uint32_t k = 0; k < c.dimension; ++k)
      if (c.thermal_node_ids[k] == c.thermal_resource_ids[a])
        total = up(total + c.copper_heat_upper[k]);
    if (bits(total) != bits(c.thermal_aggregate_upper[a]))
      return false;
    if (total > c.thermal_remaining[a])
      feasible = false;
  }
  if (inactive) {
    for (uint32_t k = c.dimension; k < 32; ++k)
      if (c.channel_ids[k] || c.bus_ids[k] || c.thermal_node_ids[k] ||
          bits(c.conversion_lower[k]) || bits(c.resistance_upper[k]) ||
          bits(c.supply_voltage_upper[k]) ||
          bits(c.required_current_upper[k]) ||
          bits(c.electrical_energy_upper[k]) || bits(c.copper_heat_upper[k]))
        return false;
    for (uint32_t k = c.bus_count; k < 32; ++k)
      if (c.bus_resource_ids[k] || bits(c.bus_aggregate_upper[k]) ||
          bits(c.bus_remaining[k]))
        return false;
    for (uint32_t k = c.thermal_count; k < 32; ++k)
      if (c.thermal_resource_ids[k] || bits(c.thermal_aggregate_upper[k]) ||
          bits(c.thermal_remaining[k]))
        return false;
  }
  return true;
}
void from_native(const wm_transient_energy_budget_certificate &n,
                 wm_canonical_transient_energy_budget_certificate &c) {
  c.dimension = n.dimension;
  c.bus_count = n.bus_count;
  c.thermal_count = n.thermal_count;
  std::memcpy(c.channel_ids, n.channel_ids, sizeof(n.channel_ids));
  std::memcpy(c.bus_ids, n.bus_ids, sizeof(n.bus_ids));
  std::memcpy(c.thermal_node_ids, n.thermal_node_ids,
              sizeof(n.thermal_node_ids));
  std::memcpy(c.conversion_lower, n.conversion_lower,
              sizeof(n.conversion_lower));
  std::memcpy(c.resistance_upper, n.resistance_upper,
              sizeof(n.resistance_upper));
  std::memcpy(c.supply_voltage_upper, n.supply_voltage_upper,
              sizeof(n.supply_voltage_upper));
  std::memcpy(c.required_current_upper, n.required_current_upper,
              sizeof(n.required_current_upper));
  std::memcpy(c.electrical_energy_upper, n.electrical_energy_upper,
              sizeof(n.electrical_energy_upper));
  std::memcpy(c.copper_heat_upper, n.copper_heat_upper,
              sizeof(n.copper_heat_upper));
  std::memcpy(c.bus_resource_ids, n.bus_resource_ids,
              sizeof(n.bus_resource_ids));
  std::memcpy(c.thermal_resource_ids, n.thermal_resource_ids,
              sizeof(n.thermal_resource_ids));
  std::memcpy(c.bus_aggregate_upper, n.bus_aggregate_upper,
              sizeof(n.bus_aggregate_upper));
  std::memcpy(c.bus_remaining, n.bus_remaining, sizeof(n.bus_remaining));
  std::memcpy(c.thermal_aggregate_upper, n.thermal_aggregate_upper,
              sizeof(n.thermal_aggregate_upper));
  std::memcpy(c.thermal_remaining, n.thermal_remaining,
              sizeof(n.thermal_remaining));
}
bool native(const wm_transient_energy_budget_certificate &n, uint64_t &digest) {
  wm_canonical_transient_energy_budget_certificate c{};
  from_native(n, c);
  bool feasible = false;
  if (n.struct_size != sizeof(n) || n.abi_version != 61 || n.accepted != 1 ||
      n.energy_unit != 1 || n.reserved0 || n.reserved1 ||
      !n.budget_evidence_hash || !n.budget_set_id ||
      !n.budget_provenance_hash || !n.budget_sample_id || !n.embodiment_id ||
      !n.state_sample_id || !n.action_space_id ||
      wm_digest_canonical_continuous_actuator_derating(&n.actuator, &digest) ||
      !evidence(c, &n.actuator, true, feasible))
    return false;
  if (n.accepted != n.actuator.accepted ||
      n.dimension != n.actuator.dimension ||
      n.embodiment_id != n.actuator.embodiment_id ||
      n.state_sample_id != n.actuator.state_sample_id ||
      n.action_space_id != n.actuator.action_space_id)
    return false;
  return state(n.status, n.valid, n.abstained, n.dimension, n.candidate_id,
               feasible, n.actuator.valid != 0) &&
         (!n.valid || n.candidate_id == n.actuator.candidate_id);
}
bool portable(const wm_canonical_transient_energy_budget_certificate &c) {
  bool feasible = false;
  if (c.struct_size != sizeof(c) || c.abi_version != 81 || c.accepted != 1 ||
      c.energy_unit != 1 || c.reserved0 || c.child_kind != 11 ||
      c.child_logical_abi != 60 || c.child_canonical_abi != 80 ||
      !c.child_digest || !c.budget_evidence_hash || !c.budget_set_id ||
      !c.budget_provenance_hash || !c.budget_sample_id || !c.embodiment_id ||
      !c.state_sample_id || !c.action_space_id ||
      !evidence(c, nullptr, true, feasible))
    return false;
  return c.status == WM_TRANSIENT_ENERGY_VALID
             ? c.valid == 1 && !c.abstained && c.dimension && c.candidate_id
             : c.status == WM_TRANSIENT_ENERGY_ABSTAINED && !c.valid &&
                   c.abstained == 1 && !c.candidate_id;
}
void encode(const wm_transient_energy_budget_certificate &c, uint64_t child,
            unsigned char *out) {
  auto *p = out;
  *p++ = 'W';
  *p++ = 'M';
  *p++ = 'E';
  *p++ = 'B';
  u32(p, 1);
  u32(p, WM_CANONICAL_BYTE_ORDER_MARKER);
  u32(p, (uint32_t)size(c.dimension, c.bus_count, c.thermal_count));
  u32(p, c.accepted);
  u32(p, c.status);
  u32(p, c.valid);
  u32(p, c.abstained);
  u32(p, c.dimension);
  u32(p, c.energy_unit);
  u32(p, c.bus_count);
  u32(p, c.thermal_count);
  u64(p, c.budget_evidence_hash);
  u64(p, c.budget_set_id);
  u64(p, c.budget_provenance_hash);
  u64(p, c.budget_sample_id);
  u64(p, c.embodiment_id);
  u64(p, c.state_sample_id);
  u64(p, c.candidate_id);
  u64(p, c.action_space_id);
  u32(p, 11);
  u32(p, 60);
  u32(p, 80);
  u32(p, 0);
  u64(p, child);
  for (uint32_t k = 0; k < c.dimension; ++k) {
    u64(p, c.channel_ids[k]);
    u64(p, c.bus_ids[k]);
    u64(p, c.thermal_node_ids[k]);
    u64(p, bits(c.conversion_lower[k]));
    u64(p, bits(c.resistance_upper[k]));
    u64(p, bits(c.supply_voltage_upper[k]));
    u64(p, bits(c.required_current_upper[k]));
    u64(p, bits(c.electrical_energy_upper[k]));
    u64(p, bits(c.copper_heat_upper[k]));
  }
  for (uint32_t a = 0; a < c.bus_count; ++a) {
    u64(p, c.bus_resource_ids[a]);
    u64(p, bits(c.bus_aggregate_upper[a]));
    u64(p, bits(c.bus_remaining[a]));
  }
  for (uint32_t a = 0; a < c.thermal_count; ++a) {
    u64(p, c.thermal_resource_ids[a]);
    u64(p, bits(c.thermal_aggregate_upper[a]));
    u64(p, bits(c.thermal_remaining[a]));
  }
}
} // namespace
extern "C" uint32_t wm_canonical_transient_energy_budget_size(
    const wm_transient_energy_budget_certificate *c, size_t *out) {
  uint64_t d = 0;
  if (!c || !out || !native(*c, d))
    return INVALID;
  *out = size(c->dimension, c->bus_count, c->thermal_count);
  return 0;
}
extern "C" uint32_t wm_encode_canonical_transient_energy_budget(
    const wm_transient_energy_budget_certificate *c, unsigned char *out,
    size_t cap, size_t *written) {
  uint64_t child = 0;
  if (!c || !out || !written || !native(*c, child))
    return INVALID;
  size_t n = size(c->dimension, c->bus_count, c->thermal_count);
  if (cap < n)
    return CAPACITY;
  encode(*c, child, scratch);
  std::memcpy(out, scratch, n);
  *written = n;
  return 0;
}
extern "C" uint32_t wm_decode_canonical_transient_energy_budget(
    const unsigned char *in, size_t n,
    wm_canonical_transient_energy_budget_certificate *out) {
  if (!in || !out || n < 136 || n > 3976)
    return INVALID;
  const auto *p = in, *e = in + n;
  if (*p++ != 'W' || *p++ != 'M' || *p++ != 'E' || *p++ != 'B')
    return INVALID;
  uint32_t schema = 0, order = 0, length = 0;
  if (!r32(p, e, schema) || !r32(p, e, order) || !r32(p, e, length) ||
      schema != 1 || order != WM_CANONICAL_BYTE_ORDER_MARKER || length != n)
    return INVALID;
  auto &c = decoded;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 81;
  if (!r32(p, e, c.accepted) || !r32(p, e, c.status) || !r32(p, e, c.valid) ||
      !r32(p, e, c.abstained) || !r32(p, e, c.dimension) ||
      !r32(p, e, c.energy_unit) || !r32(p, e, c.bus_count) ||
      !r32(p, e, c.thermal_count) || !r64(p, e, c.budget_evidence_hash) ||
      !r64(p, e, c.budget_set_id) || !r64(p, e, c.budget_provenance_hash) ||
      !r64(p, e, c.budget_sample_id) || !r64(p, e, c.embodiment_id) ||
      !r64(p, e, c.state_sample_id) || !r64(p, e, c.candidate_id) ||
      !r64(p, e, c.action_space_id) || !r32(p, e, c.child_kind) ||
      !r32(p, e, c.child_logical_abi) || !r32(p, e, c.child_canonical_abi) ||
      !r32(p, e, c.reserved0) || !r64(p, e, c.child_digest) ||
      n != size(c.dimension, c.bus_count, c.thermal_count))
    return INVALID;
  for (uint32_t k = 0; k < c.dimension; ++k) {
    uint64_t x[6]{};
    if (!r64(p, e, c.channel_ids[k]) || !r64(p, e, c.bus_ids[k]) ||
        !r64(p, e, c.thermal_node_ids[k]))
      return INVALID;
    for (auto &v : x)
      if (!r64(p, e, v))
        return INVALID;
    c.conversion_lower[k] = dbl(x[0]);
    c.resistance_upper[k] = dbl(x[1]);
    c.supply_voltage_upper[k] = dbl(x[2]);
    c.required_current_upper[k] = dbl(x[3]);
    c.electrical_energy_upper[k] = dbl(x[4]);
    c.copper_heat_upper[k] = dbl(x[5]);
  }
  for (uint32_t a = 0; a < c.bus_count; ++a) {
    uint64_t x = 0, y = 0;
    if (!r64(p, e, c.bus_resource_ids[a]) || !r64(p, e, x) || !r64(p, e, y))
      return INVALID;
    c.bus_aggregate_upper[a] = dbl(x);
    c.bus_remaining[a] = dbl(y);
  }
  for (uint32_t a = 0; a < c.thermal_count; ++a) {
    uint64_t x = 0, y = 0;
    if (!r64(p, e, c.thermal_resource_ids[a]) || !r64(p, e, x) || !r64(p, e, y))
      return INVALID;
    c.thermal_aggregate_upper[a] = dbl(x);
    c.thermal_remaining[a] = dbl(y);
  }
  if (p != e || !portable(c))
    return INVALID;
  *out = c;
  return 0;
}
extern "C" uint32_t wm_digest_canonical_transient_energy_budget(
    const wm_transient_energy_budget_certificate *c, uint64_t *out) {
  uint64_t child = 0;
  if (!c || !out || !native(*c, child))
    return INVALID;
  size_t n = size(c->dimension, c->bus_count, c->thermal_count);
  encode(*c, child, scratch);
  *out = wm_certificate_content_id(scratch, n);
  return 0;
}
extern "C" uint32_t wm_resolve_canonical_transient_energy_budget(
    const wm_canonical_transient_energy_budget_certificate *c,
    const wm_continuous_actuator_derating_certificate *child,
    wm_transient_energy_budget_certificate *out) {
  if (!c || !child || !out || !portable(*c))
    return INVALID;
  uint64_t digest = 0;
  if (wm_digest_canonical_continuous_actuator_derating(child, &digest) ||
      digest != c->child_digest || c->accepted != child->accepted ||
      c->dimension != child->dimension ||
      c->embodiment_id != child->embodiment_id ||
      c->state_sample_id != child->state_sample_id ||
      c->action_space_id != child->action_space_id)
    return INVALID;
  bool feasible = false;
  if (!evidence(*c, child, true, feasible) ||
      !state(c->status, c->valid, c->abstained, c->dimension, c->candidate_id,
             feasible, child->valid != 0) ||
      (c->valid && c->candidate_id != child->candidate_id))
    return INVALID;
  auto &r = resolved;
  std::memset(&r, 0, sizeof(r));
  r.struct_size = sizeof(r);
  r.abi_version = 61;
  r.accepted = c->accepted;
  r.status = c->status;
  r.valid = c->valid;
  r.abstained = c->abstained;
  r.dimension = c->dimension;
  r.energy_unit = c->energy_unit;
  r.bus_count = c->bus_count;
  r.thermal_count = c->thermal_count;
  r.budget_evidence_hash = c->budget_evidence_hash;
  r.budget_set_id = c->budget_set_id;
  r.budget_provenance_hash = c->budget_provenance_hash;
  r.budget_sample_id = c->budget_sample_id;
  r.embodiment_id = c->embodiment_id;
  r.state_sample_id = c->state_sample_id;
  r.candidate_id = c->candidate_id;
  r.action_space_id = c->action_space_id;
  std::memcpy(r.channel_ids, c->channel_ids, sizeof(r.channel_ids));
  std::memcpy(r.bus_ids, c->bus_ids, sizeof(r.bus_ids));
  std::memcpy(r.thermal_node_ids, c->thermal_node_ids,
              sizeof(r.thermal_node_ids));
  std::memcpy(r.conversion_lower, c->conversion_lower,
              sizeof(r.conversion_lower));
  std::memcpy(r.resistance_upper, c->resistance_upper,
              sizeof(r.resistance_upper));
  std::memcpy(r.supply_voltage_upper, c->supply_voltage_upper,
              sizeof(r.supply_voltage_upper));
  std::memcpy(r.required_current_upper, c->required_current_upper,
              sizeof(r.required_current_upper));
  std::memcpy(r.electrical_energy_upper, c->electrical_energy_upper,
              sizeof(r.electrical_energy_upper));
  std::memcpy(r.copper_heat_upper, c->copper_heat_upper,
              sizeof(r.copper_heat_upper));
  std::memcpy(r.bus_resource_ids, c->bus_resource_ids,
              sizeof(r.bus_resource_ids));
  std::memcpy(r.thermal_resource_ids, c->thermal_resource_ids,
              sizeof(r.thermal_resource_ids));
  std::memcpy(r.bus_aggregate_upper, c->bus_aggregate_upper,
              sizeof(r.bus_aggregate_upper));
  std::memcpy(r.bus_remaining, c->bus_remaining, sizeof(r.bus_remaining));
  std::memcpy(r.thermal_aggregate_upper, c->thermal_aggregate_upper,
              sizeof(r.thermal_aggregate_upper));
  std::memcpy(r.thermal_remaining, c->thermal_remaining,
              sizeof(r.thermal_remaining));
  r.actuator = *child;
  *out = r;
  return 0;
}
