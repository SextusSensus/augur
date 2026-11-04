#include "worldmodel_shared_bus.h"
#include <cmath>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2, ALIAS = 7;
bool f(double x) { return std::isfinite(x) != 0; }
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
} // namespace
extern "C" uint32_t
wm_evaluate_shared_bus(const wm_source_request *r, const wm_source_model *m,
                       uint32_t n, const wm_electrothermal_result *a,
                       uint32_t na, const wm_source_state *p, uint32_t np,
                       wm_bus_result *out, uint32_t cap, wm_source_state *next,
                       uint32_t scap, wm_bus_summary *sum) {
  if (!r || !m || !a || !p || !out || !next || !sum || n == 0 || n > 16 ||
      np != n || cap < n || scap < n || r->struct_size != sizeof(*r) ||
      r->abi_version != 13 || r->time_unit != 3 || r->proposal_only != 1 ||
      r->input_evidence_hash == 0 || !f(r->timestamp_s))
    return INVALID;
  auto aliases = [&](const void *p, size_t z) {
    return p && (ov(out, sizeof(*out) * cap, p, z) ||
                 ov(next, sizeof(*next) * scap, p, z) ||
                 ov(sum, sizeof(*sum), p, z));
  };
  if (ov(out, sizeof(*out) * cap, next, sizeof(*next) * scap) ||
      ov(out, sizeof(*out) * cap, sum, sizeof(*sum)) ||
      ov(next, sizeof(*next) * scap, sum, sizeof(*sum)) ||
      aliases(r, sizeof(*r)) || aliases(m, sizeof(*m) * n) ||
      aliases(a, sizeof(*a) * na) || aliases(p, sizeof(*p) * np))
    return ALIAS;
  for (uint32_t j = 0; j < na; ++j) {
    uint32_t matches = 0;
    for (uint32_t k = 0; k < n; ++k)
      if (a[j].bus_id == m[k].bus_id)
        ++matches;
    if (matches != 1)
      return INVALID;
    for (uint32_t k = 0; k < j; ++k)
      if (a[j].actuator_id == a[k].actuator_id)
        return INVALID;
  }
  for (uint32_t k = 0; k < n; ++k) {
    bool found = false;
    for (uint32_t j = 0; j < na; ++j)
      if (a[j].bus_id == m[k].bus_id)
        found = true;
    if (!found)
      return INVALID;
  }
  wm_bus_result ro[16]{};
  wm_source_state ns[16]{};
  bool all = true;
  double worst = -1;
  uint64_t ws = 0, wb = 0;
  uint32_t wc = 0;
  for (uint32_t i = 0; i < n; ++i) {
    const auto &x = m[i];
    if (x.struct_size != sizeof(x) || x.abi_version != 13 || x.source_id == 0 ||
        x.bus_id == 0 || x.voltage_unit != 7 || x.current_unit != 8 ||
        x.power_unit != 9 || x.proposal_only != 1 ||
        !f(x.open_circuit_voltage_v) || x.open_circuit_voltage_v <= 0 ||
        !f(x.internal_resistance_ohm) || x.internal_resistance_ohm <= 0 ||
        !f(x.minimum_bus_voltage_v) || !f(x.maximum_bus_voltage_v) ||
        x.minimum_bus_voltage_v <= 0 ||
        x.maximum_bus_voltage_v < x.minimum_bus_voltage_v ||
        !f(x.maximum_discharge_current_a) ||
        x.maximum_discharge_current_a <= 0 || !f(x.maximum_charge_current_a) ||
        x.maximum_charge_current_a <= 0 || !f(x.maximum_discharge_power_w) ||
        x.maximum_discharge_power_w <= 0 || !f(x.maximum_charge_power_w) ||
        x.maximum_charge_power_w <= 0 || !f(x.capacity_ah) ||
        x.capacity_ah <= 0 || !f(x.discharge_efficiency) ||
        x.discharge_efficiency <= 0 || x.discharge_efficiency > 1 ||
        !f(x.charge_efficiency) || x.charge_efficiency <= 0 ||
        x.charge_efficiency > 1 || !f(x.minimum_soc) || !f(x.maximum_soc) ||
        x.minimum_soc < 0 || x.maximum_soc > 1 ||
        x.minimum_soc >= x.maximum_soc || !f(x.bus_capacitance_f) ||
        x.bus_capacitance_f < 0 || !f(x.auxiliary_power_w) ||
        x.auxiliary_power_w < 0 || !f(x.max_step_s) || x.max_step_s <= 0)
      return INVALID;
    for (uint32_t j = 0; j < i; ++j)
      if (m[j].source_id == x.source_id || m[j].bus_id == x.bus_id)
        return INVALID;
    int pi = -1;
    for (uint32_t j = 0; j < np; ++j)
      if (p[j].source_id == x.source_id) {
        if (pi >= 0)
          return INVALID;
        pi = j;
      }
    if (pi < 0 || p[pi].struct_size != sizeof(p[pi]) ||
        p[pi].abi_version != 13 || p[pi].initialized != 1 ||
        p[pi].bus_id != x.bus_id || !f(p[pi].timestamp_s) ||
        !f(p[pi].state_of_charge) || !f(p[pi].bus_voltage_v) ||
        p[pi].state_of_charge < x.minimum_soc ||
        p[pi].state_of_charge > x.maximum_soc ||
        r->timestamp_s < p[pi].timestamp_s ||
        r->timestamp_s - p[pi].timestamp_s > x.max_step_s)
      return INVALID;
    double pa = 0;
    uint32_t count = 0;
    for (uint32_t j = 0; j < na; ++j)
      if (a[j].bus_id == x.bus_id) {
        if (a[j].struct_size != sizeof(a[j]) || a[j].abi_version != 11 ||
            !f(a[j].electrical_power_w))
          return INVALID;
        pa += a[j].electrical_power_w;
        ++count;
      }
    double P = pa + x.auxiliary_power_w,
           dt = r->timestamp_s - p[pi].timestamp_s, V = p[pi].bus_voltage_v,
           I = 0,
           disc = x.open_circuit_voltage_v * x.open_circuit_voltage_v -
                  4 * x.internal_resistance_ohm * P;
    bool pf = disc >= 0;
    if (dt > 0 && x.bus_capacitance_f > 0) {
      double A = 2 * x.bus_capacitance_f * x.internal_resistance_ohm / dt + 1,
             B = -(2 * x.bus_capacitance_f * x.internal_resistance_ohm *
                       p[pi].bus_voltage_v / dt +
                   x.open_circuit_voltage_v),
             D = B * B - 4 * A * P * x.internal_resistance_ohm;
      pf = D >= 0;
      double vm =
          pf ? (-B + std::sqrt(D)) / (2 * A) : x.open_circuit_voltage_v / 2;
      V = 2 * vm - p[pi].bus_voltage_v;
      I = (x.open_circuit_voltage_v - vm) / x.internal_resistance_ohm;
    } else if (dt > 0) {
      I = pf ? (x.open_circuit_voltage_v - std::sqrt(disc)) /
                   (2 * x.internal_resistance_ohm)
             : x.open_circuit_voltage_v / (2 * x.internal_resistance_ohm);
      V = x.open_circuit_voltage_v - x.internal_resistance_ohm * I;
    }
    double loss = I * I * x.internal_resistance_ohm,
           source_energy = x.open_circuit_voltage_v * I * dt,
           load_energy = P * dt, loss_energy = loss * dt,
           cap_energy = .5 * x.bus_capacitance_f *
                        (V * V - p[pi].bus_voltage_v * p[pi].bus_voltage_v),
           energy_residual =
               source_energy - load_energy - loss_energy - cap_energy;
    bool regen = P >= 0 || -P <= x.maximum_charge_power_w;
    double dq = I >= 0 ? -I * dt / x.discharge_efficiency
                       : -I * dt * x.charge_efficiency,
           soc = p[pi].state_of_charge + dq / (x.capacity_ah * 3600),
           rejected = 0;
    if (soc > x.maximum_soc) {
      rejected = (soc - x.maximum_soc) * x.capacity_ah * 3600 *
                 x.open_circuit_voltage_v / (dt > 0 ? dt : 1);
      soc = x.maximum_soc;
      regen = false;
    }
    if (soc < x.minimum_soc)
      soc = x.minimum_soc;
    bool vf = V >= x.minimum_bus_voltage_v && V <= x.maximum_bus_voltage_v,
         cf = I <= x.maximum_discharge_current_a &&
              I >= -x.maximum_charge_current_a,
         socf = soc >= x.minimum_soc && soc <= x.maximum_soc &&
                (p[pi].state_of_charge > x.minimum_soc || I <= 0);
    pf = pf && (P <= x.maximum_discharge_power_w) &&
         (-P <= x.maximum_charge_power_w);
    double ratios[6] = {P >= 0 ? P / x.maximum_discharge_power_w
                               : -P / x.maximum_charge_power_w,
                        V < x.minimum_bus_voltage_v
                            ? x.minimum_bus_voltage_v / V
                            : V / x.maximum_bus_voltage_v,
                        I >= 0 ? I / x.maximum_discharge_current_a
                               : -I / x.maximum_charge_current_a,
                        socf ? 0 : INFINITY,
                        regen ? 0 : INFINITY,
                        0};
    uint32_t cons[6] = {1, 2, I >= 0 ? 3U : 4U, 5, 6, 0};
    double mx = ratios[0];
    uint32_t lc = cons[0];
    for (int k = 1; k < 5; ++k)
      if (ratios[k] > mx) {
        mx = ratios[k];
        lc = cons[k];
      }
    bool ok = pf && vf && cf && socf && regen;
    all &= ok;
    if (mx > worst || (mx == worst && x.source_id < ws)) {
      worst = mx;
      ws = x.source_id;
      wb = x.bus_id;
      wc = lc;
    }
    auto &z = ro[i];
    z.struct_size = sizeof(z);
    z.abi_version = 13;
    z.source_id = x.source_id;
    z.bus_id = x.bus_id;
    z.feasible = ok;
    z.power_feasible = pf;
    z.voltage_feasible = vf;
    z.current_feasible = cf;
    z.soc_feasible = socf;
    z.regeneration_feasible = regen;
    z.limiting_constraint = lc;
    z.actuator_count = count;
    z.actuator_power_w = pa;
    z.auxiliary_power_w = x.auxiliary_power_w;
    z.total_bus_power_w = P;
    z.bus_voltage_v = V;
    z.source_current_a = I;
    z.source_power_w = x.open_circuit_voltage_v * I;
    z.internal_loss_w = loss;
    z.rejected_regeneration_w = rejected;
    z.soc_before = p[pi].state_of_charge;
    z.soc_after = soc;
    z.stored_charge_change_c = dq;
    z.capacitor_energy_change_j = cap_energy;
    z.source_energy_j = source_energy;
    z.load_energy_j = load_energy;
    z.loss_energy_j = loss_energy;
    z.energy_balance_residual_j = energy_residual;
    ns[i].struct_size = sizeof(ns[i]);
    ns[i].abi_version = 13;
    ns[i].initialized = 1;
    ns[i].source_id = x.source_id;
    ns[i].bus_id = x.bus_id;
    ns[i].timestamp_s = r->timestamp_s;
    ns[i].state_of_charge = soc;
    ns[i].bus_voltage_v = V;
  }
  wm_bus_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 13;
  s.bus_count = n;
  s.feasible = all;
  s.proposal_only = 1;
  s.candidate_id = r->candidate_id;
  s.model_identity = r->model_identity;
  s.trajectory_identity = r->trajectory_identity;
  s.input_evidence_hash = r->input_evidence_hash;
  s.limiting_source_id = ws;
  s.limiting_bus_id = wb;
  s.limiting_constraint = wc;
  s.maximum_constraint_ratio = worst;
  std::memcpy(out, ro, n * sizeof(*out));
  *sum = s;
  if (all)
    std::memcpy(next, ns, n * sizeof(*next));
  return 0;
}
