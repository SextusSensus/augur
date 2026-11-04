#include "worldmodel_canonical_continuous_actuator_derating.h"
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2;
thread_local unsigned char
    scratch[WM_MAX_CANONICAL_CONTINUOUS_ACTUATOR_DERATING_BYTES];
thread_local wm_canonical_continuous_actuator_derating_certificate decoded;
thread_local wm_continuous_actuator_derating_certificate resolved;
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
double down(double x) {
  return std::nextafter(x, -std::numeric_limits<double>::infinity());
}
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
size_t size(uint32_t d) { return 128 + (size_t)d * 176; }
bool interval(double lo, double hi, bool positive = false, bool unit = false) {
  return std::isfinite(lo) && std::isfinite(hi) && lo <= hi &&
         (!positive || lo > 0) && (!unit || (lo >= 0 && hi <= 1));
}
bool state(uint32_t s, uint32_t valid, uint32_t abst, uint32_t d,
           uint64_t candidate, bool feasible, bool childvalid) {
  if (s == WM_CONTINUOUS_ACTUATOR_VALID)
    return valid == 1 && !abst && d && candidate && feasible && childvalid;
  if (s == WM_CONTINUOUS_ACTUATOR_ABSTAINED) {
    if (valid || abst != 1 || candidate)
      return false;
    return childvalid ? d && !feasible : d == 0;
  }
  return false;
}
bool evidence(const wm_canonical_continuous_actuator_derating_certificate &c,
              const wm_dynamic_envelope_coupling_certificate *child,
              bool inactive, bool &feasible) {
  feasible = true;
  for (uint32_t k = 0; k < c.dimension; ++k) {
    if (!c.channel_ids[k] || !c.actuator_ids[k])
      return false;
    for (uint32_t j = 0; j < k; ++j)
      if (c.channel_ids[j] == c.channel_ids[k] ||
          c.actuator_ids[j] == c.actuator_ids[k])
        return false;
    if (!interval(c.motor_constant_lower[k], c.motor_constant_upper[k], true) ||
        !interval(c.continuous_current_lower[k],
                  c.continuous_current_upper[k]) ||
        c.continuous_current_lower[k] < 0 ||
        !interval(c.transmission_lower[k], c.transmission_upper[k], true) ||
        !interval(c.efficiency_lower[k], c.efficiency_upper[k], false, true) ||
        !interval(c.supply_voltage_lower[k], c.supply_voltage_upper[k]) ||
        c.supply_voltage_lower[k] < 0 ||
        !interval(c.back_emf_abs_lower[k], c.back_emf_abs_upper[k]) ||
        c.back_emf_abs_lower[k] < 0 ||
        !interval(c.resistance_lower[k], c.resistance_upper[k], true) ||
        !interval(c.thermal_factor_lower[k], c.thermal_factor_upper[k], false,
                  true) ||
        !interval(c.demand_lower[k], c.demand_upper[k]))
      return false;
    double head =
        std::max(0.0, c.supply_voltage_lower[k] - c.back_emf_abs_upper[k]);
    double vc = std::max(0.0, down(head / c.resistance_upper[k]));
    double current = std::min(c.continuous_current_upper[k], vc);
    current = std::max(0.0, down(current * c.thermal_factor_lower[k]));
    double cap = std::max(
        0.0,
        down(std::max(0.0, down(std::max(0.0, down(current *
                                                   c.motor_constant_lower[k])) *
                                c.transmission_lower[k])) *
             c.efficiency_lower[k]));
    if (!std::isfinite(current) || !std::isfinite(cap) ||
        bits(current) != bits(c.current_capacity[k]) ||
        bits(cap) != bits(c.derated_force_capacity[k]))
      return false;
    if (child && (c.channel_ids[k] != child->channel_ids[k] ||
                  bits(c.demand_lower[k]) != bits(child->force_lower[k]) ||
                  bits(c.demand_upper[k]) != bits(child->force_upper[k])))
      return false;
    if (c.demand_lower[k] < -cap || c.demand_upper[k] > cap)
      feasible = false;
  }
  if (inactive) {
    const unsigned char *base = (const unsigned char *)&c.channel_ids[0];
    (void)base;
    for (uint32_t k = c.dimension; k < 32; ++k) {
      if (c.channel_ids[k] || c.actuator_ids[k])
        return false;
      const double *x[] = {&c.motor_constant_lower[k],
                           &c.motor_constant_upper[k],
                           &c.continuous_current_lower[k],
                           &c.continuous_current_upper[k],
                           &c.transmission_lower[k],
                           &c.transmission_upper[k],
                           &c.efficiency_lower[k],
                           &c.efficiency_upper[k],
                           &c.supply_voltage_lower[k],
                           &c.supply_voltage_upper[k],
                           &c.back_emf_abs_lower[k],
                           &c.back_emf_abs_upper[k],
                           &c.resistance_lower[k],
                           &c.resistance_upper[k],
                           &c.thermal_factor_lower[k],
                           &c.thermal_factor_upper[k],
                           &c.demand_lower[k],
                           &c.demand_upper[k],
                           &c.current_capacity[k],
                           &c.derated_force_capacity[k]};
      for (auto q : x)
        if (bits(*q))
          return false;
    }
  }
  return true;
}
void from_native(const wm_continuous_actuator_derating_certificate &n,
                 wm_canonical_continuous_actuator_derating_certificate &c) {
  c.dimension = n.dimension;
  std::memcpy(&c.channel_ids, &n.channel_ids, sizeof(n.channel_ids));
  std::memcpy(&c.actuator_ids, &n.actuator_ids, sizeof(n.actuator_ids));
  std::memcpy(c.motor_constant_lower, n.motor_constant_lower,
              sizeof(n.motor_constant_lower));
  std::memcpy(c.motor_constant_upper, n.motor_constant_upper,
              sizeof(n.motor_constant_upper));
  std::memcpy(c.continuous_current_lower, n.continuous_current_lower,
              sizeof(n.continuous_current_lower));
  std::memcpy(c.continuous_current_upper, n.continuous_current_upper,
              sizeof(n.continuous_current_upper));
  std::memcpy(c.transmission_lower, n.transmission_lower,
              sizeof(n.transmission_lower));
  std::memcpy(c.transmission_upper, n.transmission_upper,
              sizeof(n.transmission_upper));
  std::memcpy(c.efficiency_lower, n.efficiency_lower,
              sizeof(n.efficiency_lower));
  std::memcpy(c.efficiency_upper, n.efficiency_upper,
              sizeof(n.efficiency_upper));
  std::memcpy(c.supply_voltage_lower, n.supply_voltage_lower,
              sizeof(n.supply_voltage_lower));
  std::memcpy(c.supply_voltage_upper, n.supply_voltage_upper,
              sizeof(n.supply_voltage_upper));
  std::memcpy(c.back_emf_abs_lower, n.back_emf_abs_lower,
              sizeof(n.back_emf_abs_lower));
  std::memcpy(c.back_emf_abs_upper, n.back_emf_abs_upper,
              sizeof(n.back_emf_abs_upper));
  std::memcpy(c.resistance_lower, n.resistance_lower,
              sizeof(n.resistance_lower));
  std::memcpy(c.resistance_upper, n.resistance_upper,
              sizeof(n.resistance_upper));
  std::memcpy(c.thermal_factor_lower, n.thermal_factor_lower,
              sizeof(n.thermal_factor_lower));
  std::memcpy(c.thermal_factor_upper, n.thermal_factor_upper,
              sizeof(n.thermal_factor_upper));
  std::memcpy(c.demand_lower, n.demand_lower, sizeof(n.demand_lower));
  std::memcpy(c.demand_upper, n.demand_upper, sizeof(n.demand_upper));
  std::memcpy(c.current_capacity, n.current_capacity,
              sizeof(n.current_capacity));
  std::memcpy(c.derated_force_capacity, n.derated_force_capacity,
              sizeof(n.derated_force_capacity));
}
bool native(const wm_continuous_actuator_derating_certificate &n,
            uint64_t &digest) {
  wm_canonical_continuous_actuator_derating_certificate c{};
  from_native(n, c);
  bool feasible = false;
  if (n.struct_size != sizeof(n) || n.abi_version != 60 || n.accepted != 1 ||
      !n.actuator_revision || !n.actuator_evidence_hash ||
      !n.actuator_model_id || !n.actuator_provenance_hash ||
      !n.electrical_thermal_sample_id || !n.embodiment_id ||
      !n.state_sample_id || !n.action_space_id || n.dimension > 32 ||
      wm_digest_canonical_dynamic_envelope_coupling(&n.dynamics, &digest) ||
      !evidence(c, &n.dynamics, true, feasible))
    return false;
  if (n.accepted != n.dynamics.accepted ||
      n.dimension != n.dynamics.dimension ||
      n.embodiment_id != n.dynamics.embodiment_id ||
      n.state_sample_id != n.dynamics.state_sample_id ||
      n.action_space_id != n.dynamics.action_space_id)
    return false;
  return state(n.status, n.valid, n.abstained, n.dimension, n.candidate_id,
               feasible, n.dynamics.valid != 0) &&
         (!n.valid || n.candidate_id == n.dynamics.candidate_id);
}
bool portable(const wm_canonical_continuous_actuator_derating_certificate &c) {
  bool feasible = false;
  if (c.struct_size != sizeof(c) || c.abi_version != 80 || c.accepted != 1 ||
      !c.actuator_revision || c.reserved0 || c.child_kind != 10 ||
      c.child_logical_abi != 59 || c.child_canonical_abi != 79 ||
      !c.child_digest || !c.actuator_evidence_hash || !c.actuator_model_id ||
      !c.actuator_provenance_hash || !c.electrical_thermal_sample_id ||
      !c.embodiment_id || !c.state_sample_id || !c.action_space_id ||
      c.dimension > 32 || !evidence(c, nullptr, true, feasible))
    return false;
  return c.status == WM_CONTINUOUS_ACTUATOR_VALID
             ? c.valid == 1 && !c.abstained && c.dimension && c.candidate_id
             : c.status == WM_CONTINUOUS_ACTUATOR_ABSTAINED && !c.valid &&
                   c.abstained == 1 && !c.candidate_id;
}
void encode(const wm_continuous_actuator_derating_certificate &c,
            uint64_t child, unsigned char *out) {
  auto *p = out;
  *p++ = 'W';
  *p++ = 'M';
  *p++ = 'C';
  *p++ = 'A';
  u32(p, 1);
  u32(p, WM_CANONICAL_BYTE_ORDER_MARKER);
  u32(p, (uint32_t)size(c.dimension));
  u32(p, c.accepted);
  u32(p, c.status);
  u32(p, c.valid);
  u32(p, c.abstained);
  u32(p, c.dimension);
  u32(p, c.actuator_revision);
  u64(p, c.actuator_evidence_hash);
  u64(p, c.actuator_model_id);
  u64(p, c.actuator_provenance_hash);
  u64(p, c.electrical_thermal_sample_id);
  u64(p, c.embodiment_id);
  u64(p, c.state_sample_id);
  u64(p, c.candidate_id);
  u64(p, c.action_space_id);
  u32(p, 10);
  u32(p, 59);
  u32(p, 79);
  u32(p, 0);
  u64(p, child);
  for (uint32_t k = 0; k < c.dimension; ++k) {
    u64(p, c.channel_ids[k]);
    u64(p, c.actuator_ids[k]);
    const double *x[] = {&c.motor_constant_lower[k],
                         &c.motor_constant_upper[k],
                         &c.continuous_current_lower[k],
                         &c.continuous_current_upper[k],
                         &c.transmission_lower[k],
                         &c.transmission_upper[k],
                         &c.efficiency_lower[k],
                         &c.efficiency_upper[k],
                         &c.supply_voltage_lower[k],
                         &c.supply_voltage_upper[k],
                         &c.back_emf_abs_lower[k],
                         &c.back_emf_abs_upper[k],
                         &c.resistance_lower[k],
                         &c.resistance_upper[k],
                         &c.thermal_factor_lower[k],
                         &c.thermal_factor_upper[k],
                         &c.demand_lower[k],
                         &c.demand_upper[k],
                         &c.current_capacity[k],
                         &c.derated_force_capacity[k]};
    for (auto q : x)
      u64(p, bits(*q));
  }
}
} // namespace
extern "C" uint32_t wm_canonical_continuous_actuator_derating_size(
    const wm_continuous_actuator_derating_certificate *c, size_t *out) {
  uint64_t d = 0;
  if (!c || !out || !native(*c, d))
    return INVALID;
  *out = size(c->dimension);
  return 0;
}
extern "C" uint32_t wm_encode_canonical_continuous_actuator_derating(
    const wm_continuous_actuator_derating_certificate *c, unsigned char *out,
    size_t cap, size_t *written) {
  uint64_t child = 0;
  if (!c || !out || !written || !native(*c, child))
    return INVALID;
  size_t n = size(c->dimension);
  if (cap < n)
    return CAPACITY;
  encode(*c, child, scratch);
  std::memcpy(out, scratch, n);
  *written = n;
  return 0;
}
extern "C" uint32_t wm_decode_canonical_continuous_actuator_derating(
    const unsigned char *in, size_t n,
    wm_canonical_continuous_actuator_derating_certificate *out) {
  if (!in || !out || n < 128 || n > 5760)
    return INVALID;
  const auto *p = in, *e = in + n;
  if (*p++ != 'W' || *p++ != 'M' || *p++ != 'C' || *p++ != 'A')
    return INVALID;
  uint32_t schema = 0, order = 0, length = 0;
  if (!r32(p, e, schema) || !r32(p, e, order) || !r32(p, e, length) ||
      schema != 1 || order != WM_CANONICAL_BYTE_ORDER_MARKER || length != n)
    return INVALID;
  auto &c = decoded;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 80;
  if (!r32(p, e, c.accepted) || !r32(p, e, c.status) || !r32(p, e, c.valid) ||
      !r32(p, e, c.abstained) || !r32(p, e, c.dimension) ||
      !r32(p, e, c.actuator_revision) || !r64(p, e, c.actuator_evidence_hash) ||
      !r64(p, e, c.actuator_model_id) ||
      !r64(p, e, c.actuator_provenance_hash) ||
      !r64(p, e, c.electrical_thermal_sample_id) ||
      !r64(p, e, c.embodiment_id) || !r64(p, e, c.state_sample_id) ||
      !r64(p, e, c.candidate_id) || !r64(p, e, c.action_space_id) ||
      !r32(p, e, c.child_kind) || !r32(p, e, c.child_logical_abi) ||
      !r32(p, e, c.child_canonical_abi) || !r32(p, e, c.reserved0) ||
      !r64(p, e, c.child_digest) || n != size(c.dimension))
    return INVALID;
  for (uint32_t k = 0; k < c.dimension; ++k) {
    uint64_t x[20]{};
    if (!r64(p, e, c.channel_ids[k]) || !r64(p, e, c.actuator_ids[k]))
      return INVALID;
    for (auto &v : x)
      if (!r64(p, e, v))
        return INVALID;
    double *dst[] = {&c.motor_constant_lower[k],
                     &c.motor_constant_upper[k],
                     &c.continuous_current_lower[k],
                     &c.continuous_current_upper[k],
                     &c.transmission_lower[k],
                     &c.transmission_upper[k],
                     &c.efficiency_lower[k],
                     &c.efficiency_upper[k],
                     &c.supply_voltage_lower[k],
                     &c.supply_voltage_upper[k],
                     &c.back_emf_abs_lower[k],
                     &c.back_emf_abs_upper[k],
                     &c.resistance_lower[k],
                     &c.resistance_upper[k],
                     &c.thermal_factor_lower[k],
                     &c.thermal_factor_upper[k],
                     &c.demand_lower[k],
                     &c.demand_upper[k],
                     &c.current_capacity[k],
                     &c.derated_force_capacity[k]};
    for (unsigned q = 0; q < 20; ++q)
      *dst[q] = dbl(x[q]);
  }
  if (p != e || !portable(c))
    return INVALID;
  *out = c;
  return 0;
}
extern "C" uint32_t wm_digest_canonical_continuous_actuator_derating(
    const wm_continuous_actuator_derating_certificate *c, uint64_t *out) {
  uint64_t child = 0;
  if (!c || !out || !native(*c, child))
    return INVALID;
  size_t n = size(c->dimension);
  encode(*c, child, scratch);
  *out = wm_certificate_content_id(scratch, n);
  return 0;
}
extern "C" uint32_t wm_resolve_canonical_continuous_actuator_derating(
    const wm_canonical_continuous_actuator_derating_certificate *c,
    const wm_dynamic_envelope_coupling_certificate *child,
    wm_continuous_actuator_derating_certificate *out) {
  if (!c || !child || !out || !portable(*c))
    return INVALID;
  uint64_t digest = 0;
  if (wm_digest_canonical_dynamic_envelope_coupling(child, &digest) ||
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
  r.abi_version = 60;
  r.accepted = c->accepted;
  r.status = c->status;
  r.valid = c->valid;
  r.abstained = c->abstained;
  r.dimension = c->dimension;
  r.actuator_revision = c->actuator_revision;
  r.actuator_evidence_hash = c->actuator_evidence_hash;
  r.actuator_model_id = c->actuator_model_id;
  r.actuator_provenance_hash = c->actuator_provenance_hash;
  r.electrical_thermal_sample_id = c->electrical_thermal_sample_id;
  r.embodiment_id = c->embodiment_id;
  r.state_sample_id = c->state_sample_id;
  r.candidate_id = c->candidate_id;
  r.action_space_id = c->action_space_id;
  std::memcpy(r.channel_ids, c->channel_ids, sizeof(r.channel_ids));
  std::memcpy(r.actuator_ids, c->actuator_ids, sizeof(r.actuator_ids));
  std::memcpy(r.motor_constant_lower, c->motor_constant_lower,
              sizeof(r.motor_constant_lower));
  std::memcpy(r.motor_constant_upper, c->motor_constant_upper,
              sizeof(r.motor_constant_upper));
  std::memcpy(r.continuous_current_lower, c->continuous_current_lower,
              sizeof(r.continuous_current_lower));
  std::memcpy(r.continuous_current_upper, c->continuous_current_upper,
              sizeof(r.continuous_current_upper));
  std::memcpy(r.transmission_lower, c->transmission_lower,
              sizeof(r.transmission_lower));
  std::memcpy(r.transmission_upper, c->transmission_upper,
              sizeof(r.transmission_upper));
  std::memcpy(r.efficiency_lower, c->efficiency_lower,
              sizeof(r.efficiency_lower));
  std::memcpy(r.efficiency_upper, c->efficiency_upper,
              sizeof(r.efficiency_upper));
  std::memcpy(r.supply_voltage_lower, c->supply_voltage_lower,
              sizeof(r.supply_voltage_lower));
  std::memcpy(r.supply_voltage_upper, c->supply_voltage_upper,
              sizeof(r.supply_voltage_upper));
  std::memcpy(r.back_emf_abs_lower, c->back_emf_abs_lower,
              sizeof(r.back_emf_abs_lower));
  std::memcpy(r.back_emf_abs_upper, c->back_emf_abs_upper,
              sizeof(r.back_emf_abs_upper));
  std::memcpy(r.resistance_lower, c->resistance_lower,
              sizeof(r.resistance_lower));
  std::memcpy(r.resistance_upper, c->resistance_upper,
              sizeof(r.resistance_upper));
  std::memcpy(r.thermal_factor_lower, c->thermal_factor_lower,
              sizeof(r.thermal_factor_lower));
  std::memcpy(r.thermal_factor_upper, c->thermal_factor_upper,
              sizeof(r.thermal_factor_upper));
  std::memcpy(r.demand_lower, c->demand_lower, sizeof(r.demand_lower));
  std::memcpy(r.demand_upper, c->demand_upper, sizeof(r.demand_upper));
  std::memcpy(r.current_capacity, c->current_capacity,
              sizeof(r.current_capacity));
  std::memcpy(r.derated_force_capacity, c->derated_force_capacity,
              sizeof(r.derated_force_capacity));
  r.dynamics = *child;
  *out = r;
  return 0;
}
