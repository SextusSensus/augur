#include "worldmodel_electrothermal.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2, UNITS = 5, ALIAS = 7;
bool f(double x) { return std::isfinite(x) != 0; }
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
void exp2(double a, double b, double c, double d, double t, double &E00,
          double &E01, double &E10, double &E11) {
  double h = .5 * (a + d), x = .5 * (a - d), delta = std::sqrt(x * x + b * c),
         eh = std::exp(h * t), co = std::cosh(delta * t),
         si = delta > 1e-14 ? std::sinh(delta * t) / delta : t;
  E00 = eh * (co + si * x);
  E01 = eh * si * b;
  E10 = eh * si * c;
  E11 = eh * (co - si * x);
}
} // namespace
extern "C" uint32_t wm_evaluate_electrothermal_state(
    const wm_electrothermal_request *r, const wm_electrothermal_model *m,
    uint32_t n, const wm_electrical_bus_bound *b, uint32_t nb,
    const wm_electrothermal_input *in, uint32_t ni,
    const wm_electrothermal_state *p, uint32_t np,
    wm_electrothermal_result *out, uint32_t cap, wm_electrothermal_state *next,
    uint32_t scap, wm_electrothermal_summary *sum) {
  if (!r || !m || !b || !in || !p || !out || !next || !sum || n == 0 ||
      n > 32 || ni != n || np != n || cap < n || scap < n || nb == 0)
    return INVALID;
  size_t on = sizeof(*out) * cap, sn = sizeof(*next) * scap;
  if (ov(out, on, r, sizeof(*r)) || ov(out, on, m, sizeof(*m) * n) ||
      ov(out, on, b, sizeof(*b) * nb) || ov(out, on, in, sizeof(*in) * ni) ||
      ov(out, on, p, sizeof(*p) * np) || ov(out, on, next, sn) ||
      ov(out, on, sum, sizeof(*sum)) || ov(next, sn, r, sizeof(*r)) ||
      ov(next, sn, m, sizeof(*m) * n) || ov(next, sn, b, sizeof(*b) * nb) ||
      ov(next, sn, in, sizeof(*in) * ni) || ov(next, sn, p, sizeof(*p) * np) ||
      ov(next, sn, sum, sizeof(*sum)) || ov(sum, sizeof(*sum), r, sizeof(*r)) ||
      ov(sum, sizeof(*sum), m, sizeof(*m) * n) ||
      ov(sum, sizeof(*sum), b, sizeof(*b) * nb) ||
      ov(sum, sizeof(*sum), in, sizeof(*in) * ni) ||
      ov(sum, sizeof(*sum), p, sizeof(*p) * np))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 11 ||
      r->time_unit != 3 || r->proposal_only != 1 || !f(r->timestamp_s) ||
      r->timestamp_s < 0)
    return UNITS;
  wm_electrothermal_result ro[32]{};
  wm_electrothermal_state ns[32]{};
  bool all = true;
  double worst = -1;
  uint64_t wa = 0, wb = 0;
  uint32_t wc = 0;
  for (uint32_t i = 0; i < n; ++i) {
    auto &x = m[i];
    if (x.struct_size != sizeof(x) || x.abi_version != 11 ||
        x.actuator_id == 0 || x.bus_id == 0 ||
        (x.effort_unit != 4 && x.effort_unit != 5) ||
        (x.speed_unit != 1 && x.speed_unit != 2) || x.temperature_unit != 6 ||
        (x.thermal_model != 1 && x.thermal_model != 2) ||
        !f(x.electromechanical_constant) || x.electromechanical_constant <= 0 ||
        !f(x.resistance_reference_ohm) || x.resistance_reference_ohm <= 0 ||
        !f(x.resistance_temperature_coefficient_per_c) ||
        x.resistance_temperature_coefficient_per_c < 0 ||
        !f(x.winding_capacitance_j_per_c) ||
        x.winding_capacitance_j_per_c <= 0 || !f(x.case_capacitance_j_per_c) ||
        x.case_capacitance_j_per_c <= 0 ||
        !f(x.winding_case_resistance_c_per_w) ||
        x.winding_case_resistance_c_per_w <= 0 ||
        !f(x.case_ambient_resistance_c_per_w) ||
        x.case_ambient_resistance_c_per_w <= 0 || !f(x.current_limit_a) ||
        x.current_limit_a <= 0 || !f(x.voltage_limit_v) ||
        x.voltage_limit_v <= 0 || !f(x.maximum_winding_temperature_c) ||
        !f(x.maximum_case_temperature_c) ||
        x.maximum_winding_temperature_c < x.maximum_case_temperature_c ||
        !f(x.max_step_s) || x.max_step_s <= 0)
      return INVALID;
    for (uint32_t j = 0; j < i; ++j)
      if (m[j].actuator_id == x.actuator_id)
        return INVALID;
    int ii = -1, pi = -1, bi = -1;
    for (uint32_t j = 0; j < ni; ++j)
      if (in[j].actuator_id == x.actuator_id) {
        if (ii >= 0)
          return INVALID;
        ii = j;
      }
    for (uint32_t j = 0; j < np; ++j)
      if (p[j].actuator_id == x.actuator_id) {
        if (pi >= 0)
          return INVALID;
        pi = j;
      }
    for (uint32_t j = 0; j < nb; ++j)
      if (b[j].bus_id == x.bus_id) {
        if (bi >= 0)
          return INVALID;
        bi = j;
      }
    if (ii < 0 || pi < 0 || bi < 0)
      return INVALID;
    auto &u = in[ii];
    auto &q = p[pi];
    auto &bus = b[bi];
    if (u.struct_size != sizeof(u) || u.abi_version != 11 ||
        u.effort_unit != x.effort_unit || u.speed_unit != x.speed_unit ||
        u.temperature_unit != 6 || !f(u.motor_speed) || !f(u.motor_effort) ||
        !f(u.ambient_temperature_c) || q.struct_size != sizeof(q) ||
        q.abi_version != 11 || q.initialized != 1 || !f(q.timestamp_s) ||
        !f(q.winding_temperature_c) || !f(q.case_temperature_c) ||
        r->timestamp_s < q.timestamp_s ||
        r->timestamp_s - q.timestamp_s > x.max_step_s ||
        bus.struct_size != sizeof(bus) || bus.abi_version != 11 ||
        bus.voltage_unit != 7 || !f(bus.available_voltage_v) ||
        bus.available_voltage_v <= 0)
      return UNITS;
    double dt = r->timestamp_s - q.timestamp_s,
           Rw = x.resistance_reference_ohm *
                (1 + x.resistance_temperature_coefficient_per_c *
                         (q.winding_temperature_c - x.reference_temperature_c));
    if (Rw <= 0)
      return INVALID;
    double cur = u.motor_effort / x.electromechanical_constant,
           emf = x.electromechanical_constant * u.motor_speed,
           vol = emf + cur * Rw, elec = vol * cur,
           mech = u.motor_effort * u.motor_speed, copper = cur * cur * Rw;
    double Cw = x.winding_capacitance_j_per_c, Cc = x.case_capacitance_j_per_c,
           Rwc = x.winding_case_resistance_c_per_w,
           Rca = x.case_ambient_resistance_c_per_w, tw, tc, ambient, dU;
    if (x.thermal_model == 2) {
      double eq = u.ambient_temperature_c + copper * Rca,
             e = std::exp(-dt / (Cw * Rca));
      tw = eq + (q.winding_temperature_c - eq) * e;
      tc = u.ambient_temperature_c;
      double integral = (eq - u.ambient_temperature_c) * dt +
                        (q.winding_temperature_c - eq) * Cw * Rca * (1 - e);
      ambient = integral / Rca;
      dU = Cw * (tw - q.winding_temperature_c);
    } else {
      double aa = -1 / (Cw * Rwc), bb = 1 / (Cw * Rwc), cc = 1 / (Cc * Rwc),
             dd = -(1 / Rwc + 1 / Rca) / Cc, g0 = copper / Cw,
             g1 = u.ambient_temperature_c / (Cc * Rca);
      double det = aa * dd - bb * cc, ew = -(dd * g0 - bb * g1) / det,
             ec = -(-cc * g0 + aa * g1) / det, E00, E01, E10, E11;
      exp2(aa, bb, cc, dd, dt, E00, E01, E10, E11);
      double y0 = q.winding_temperature_c - ew, y1 = q.case_temperature_c - ec;
      tw = ew + E00 * y0 + E01 * y1;
      tc = ec + E10 * y0 + E11 * y1;
      double z1 = (-cc * ((E00 - 1) * y0 + E01 * y1) +
                   aa * (E10 * y0 + (E11 - 1) * y1)) /
                  det;
      ambient = ((ec - u.ambient_temperature_c) * dt + z1) / Rca;
      dU = Cw * (tw - q.winding_temperature_c) +
           Cc * (tc - q.case_temperature_c);
    }
    double cr = std::fabs(cur) / x.current_limit_a,
           vr = std::fabs(vol) /
                std::fmin(x.voltage_limit_v, bus.available_voltage_v),
           wr = (tw + 273.15) / (x.maximum_winding_temperature_c + 273.15),
           car = (tc + 273.15) / (x.maximum_case_temperature_c + 273.15);
    double ratios[4] = {cr, vr, wr, car};
    uint32_t cons[4] = {1, 2, 3, 4}, lc = 1;
    double mx = cr;
    for (int k = 1; k < 4; ++k)
      if (ratios[k] > mx) {
        mx = ratios[k];
        lc = cons[k];
      }
    bool ok = cr <= 1 && vr <= 1 && wr <= 1 && car <= 1;
    all = all && ok;
    if (mx > worst || (mx == worst && x.actuator_id < wa)) {
      worst = mx;
      wa = x.actuator_id;
      wb = x.bus_id;
      wc = lc;
    }
    auto &z = ro[i];
    z.struct_size = sizeof(z);
    z.abi_version = 11;
    z.actuator_id = x.actuator_id;
    z.bus_id = x.bus_id;
    z.feasible = ok;
    z.current_feasible = cr <= 1;
    z.voltage_feasible = vr <= 1;
    z.winding_temperature_feasible = wr <= 1;
    z.case_temperature_feasible = car <= 1;
    z.limiting_constraint = lc;
    z.current_a = cur;
    z.resistance_ohm = Rw;
    z.back_emf_v = emf;
    z.required_voltage_v = vol;
    z.electrical_power_w = elec;
    z.mechanical_power_w = mech;
    z.copper_loss_w = copper;
    z.power_balance_residual_w = elec - mech - copper;
    z.current_ratio = cr;
    z.voltage_ratio = vr;
    z.winding_temperature_ratio = wr;
    z.case_temperature_ratio = car;
    z.stored_energy_change_j = dU;
    z.generated_heat_j = copper * dt;
    z.ambient_heat_j = ambient;
    z.thermal_balance_residual_j = dU + ambient - copper * dt;
    ns[i].struct_size = sizeof(ns[i]);
    ns[i].abi_version = 11;
    ns[i].initialized = 1;
    ns[i].actuator_id = x.actuator_id;
    ns[i].timestamp_s = r->timestamp_s;
    ns[i].winding_temperature_c = tw;
    ns[i].case_temperature_c = tc;
  }
  wm_electrothermal_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 11;
  s.actuator_count = n;
  s.feasible = all;
  s.proposal_only = 1;
  s.candidate_id = r->candidate_id;
  s.model_identity = r->model_identity;
  s.trajectory_identity = r->trajectory_identity;
  s.limiting_actuator_id = wa;
  s.bus_id = wb;
  s.limiting_constraint = wc;
  s.maximum_constraint_ratio = worst;
  std::memcpy(out, ro, n * sizeof(*out));
  std::memcpy(next, ns, n * sizeof(*next));
  *sum = s;
  return 0;
}
