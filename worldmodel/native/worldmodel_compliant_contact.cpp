#include "worldmodel_compliant_contact.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1U, CAPACITY = 2U, ALIAS = 7U;
bool fin(double x) { return std::isfinite(x) != 0; }
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
int state(const wm_compliant_contact_state *s, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (s[i].contact_id == id)
      return (int)i;
  return -1;
}
void project_disk(double *x, double radius) {
  double n = std::hypot(x[0], x[1]);
  if (n > radius && n > 0) {
    x[0] *= radius / n;
    x[1] *= radius / n;
  }
}
} // namespace
extern "C" uint32_t wm_step_compliant_contacts(
    const wm_compliant_contact_request *r, const wm_compliant_contact_model *m,
    uint32_t n, const wm_compliant_contact_input *in, uint32_t ni,
    const wm_compliant_contact_state *ps, uint32_t np,
    const wm_coupled_impact_summary *mc, wm_compliant_contact_result *out,
    uint32_t cap, wm_compliant_contact_state *next, uint32_t ncap,
    wm_compliant_contact_summary *sum) {
  if (!r || !m || !in || !ps || !mc || !out || !next || !sum || n == 0 ||
      n > WM_MAX_COUPLED_CONTACTS || ni != n || np != n || cap < n || ncap < n)
    return cap < n || ncap < n ? CAPACITY : INVALID;
  if (ov(out, sizeof(*out) * cap, m, sizeof(*m) * n) ||
      ov(out, sizeof(*out) * cap, in, sizeof(*in) * n) ||
      ov(out, sizeof(*out) * cap, ps, sizeof(*ps) * np) ||
      ov(next, sizeof(*next) * ncap, m, sizeof(*m) * n) ||
      ov(next, sizeof(*next) * ncap, in, sizeof(*in) * n) ||
      ov(next, sizeof(*next) * ncap, ps, sizeof(*ps) * np) ||
      ov(sum, sizeof(*sum), m, sizeof(*m) * n) ||
      ov(sum, sizeof(*sum), in, sizeof(*in) * n) ||
      ov(sum, sizeof(*sum), ps, sizeof(*ps) * np) ||
      ov(out, sizeof(*out) * cap, next, sizeof(*next) * ncap) ||
      ov(out, sizeof(*out) * cap, sum, sizeof(*sum)) ||
      ov(next, sizeof(*next) * ncap, sum, sizeof(*sum)))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 18 ||
      r->time_unit != 3 || r->proposal_only != 1 || !r->input_evidence_hash ||
      !fin(r->timestamp_s) || !fin(r->solver_tolerance) ||
      r->solver_tolerance <= 0 || !fin(r->physics_tolerance) ||
      r->physics_tolerance <= 0 || r->maximum_iterations == 0)
    return INVALID;
  if (mc->struct_size != sizeof(*mc) || mc->abi_version != 17 ||
      mc->solver_status != WM_COUPLED_SOLVER_CONVERGED ||
      mc->contact_count != n)
    return INVALID;
  double dt = -1;
  double e0[16]{}, normal0[8]{}, u0[8]{}, d0[8]{}, gap[8]{}, vfree[24]{},
      lambda[24]{};
  for (uint32_t i = 0; i < n; ++i)
    if (in[i].struct_size != sizeof(in[i]) || in[i].abi_version != 18 ||
        !in[i].contact_id || !in[i].contact_frame || in[i].position_unit != 1 ||
        in[i].velocity_unit != 10)
      return INVALID;
  for (uint32_t i = 0; i < n; ++i) {
    const auto &x = m[i];
    if (x.struct_size != sizeof(x) || x.abi_version != 18 || !x.contact_id ||
        !fin(x.normal_stiffness_n_m) || x.normal_stiffness_n_m <= 0 ||
        !fin(x.normal_damping_n_s_m) || x.normal_damping_n_s_m < 0 ||
        !fin(x.tangent_stiffness_n_m) || x.tangent_stiffness_n_m <= 0 ||
        !fin(x.tangent_damping_n_s_m) || x.tangent_damping_n_s_m < 0 ||
        !fin(x.friction_coefficient) || x.friction_coefficient < 0 ||
        !fin(x.maximum_normal_deformation_m) ||
        x.maximum_normal_deformation_m <= 0 || x.position_unit != 1 ||
        x.velocity_unit != 10 || x.force_unit != 4)
      return INVALID;
    for (uint32_t j = 0; j < i; ++j)
      if (m[j].contact_id == x.contact_id)
        return INVALID;
    int ii = -1;
    for (uint32_t j = 0; j < n; ++j)
      if (in[j].contact_id == x.contact_id)
        ii = (int)j;
    int si = state(ps, np, x.contact_id);
    if (ii < 0 || si < 0 || in[ii].struct_size != sizeof(in[ii]) ||
        in[ii].abi_version != 18 || ps[si].struct_size != sizeof(ps[si]) ||
        ps[si].abi_version != 18 || !ps[si].initialized ||
        ps[si].timestamp_s > r->timestamp_s)
      return INVALID;
    double step = r->timestamp_s - ps[si].timestamp_s;
    if (dt < 0)
      dt = step;
    else if (std::fabs(dt - step) > 1e-12)
      return INVALID;
    if (step < 0)
      return INVALID;
    for (int k = 0; k < 3; ++k)
      if (!fin(in[ii].free_relative_velocity_contact_m_s[k]))
        return INVALID;
    if (!fin(in[ii].initial_signed_gap_m))
      return INVALID;
    gap[i] = in[ii].initial_signed_gap_m;
    for (int k = 0; k < 3; ++k)
      vfree[3 * i + k] = in[ii].free_relative_velocity_contact_m_s[k];
    normal0[i] = ps[si].normal_deformation_m;
    e0[2 * i] = ps[si].tangent_elastic_displacement_m[0];
    e0[2 * i + 1] = ps[si].tangent_elastic_displacement_m[1];
    u0[i] = ps[si].stored_energy_j;
    d0[i] = ps[si].cumulative_dissipation_j;
    if (!fin(normal0[i]) || normal0[i] < 0 ||
        normal0[i] > x.maximum_normal_deformation_m || !fin(e0[2 * i]) ||
        !fin(e0[2 * i + 1]) || !fin(u0[i]) || u0[i] < 0 || !fin(d0[i]) ||
        d0[i] < 0 ||
        std::fabs(normal0[i] - std::fmax(0., -gap[i])) > r->physics_tolerance)
      return INVALID;
  }
  if (dt == 0) {
    wm_compliant_contact_result z[8]{};
    wm_compliant_contact_state st[8];
    std::memcpy(st, ps, n * sizeof(*st));
    for (uint32_t i = 0; i < n; ++i) {
      z[i].struct_size = sizeof(z[i]);
      z[i].abi_version = 18;
      z[i].contact_id = m[i].contact_id;
      for (int k = 0; k < 3; ++k)
        z[i].post_relative_velocity_contact_m_s[k] = vfree[3 * i + k];
      z[i].next_signed_gap_m = gap[i];
    }
    wm_compliant_contact_summary s{};
    s.struct_size = sizeof(s);
    s.abi_version = 18;
    s.contact_count = n;
    s.feasible = 1;
    s.proposal_only = 1;
    s.candidate_id = r->candidate_id;
    s.model_identity = r->model_identity;
    s.trajectory_identity = r->trajectory_identity;
    s.input_evidence_hash = r->input_evidence_hash;
    std::memcpy(out, z, n * sizeof(*out));
    std::memcpy(next, st, n * sizeof(*next));
    *sum = s;
    return 0;
  }
  double mobility_scale = 0., constitutive_scale = 0.;
  for (uint32_t i = 0; i < 3 * n; ++i)
    for (uint32_t j = 0; j < 3 * n; ++j)
      mobility_scale =
          std::fmax(mobility_scale, std::fabs(mc->mobility[i * 24 + j]));
  for (uint32_t i = 0; i < n; ++i) {
    constitutive_scale =
        std::fmax(constitutive_scale, m[i].normal_stiffness_n_m * dt * dt +
                                          m[i].normal_damping_n_s_m * dt);
    constitutive_scale =
        std::fmax(constitutive_scale, m[i].tangent_stiffness_n_m * dt * dt +
                                          m[i].tangent_damping_n_s_m * dt);
  }
  const double relaxation = std::fmax(
                   .001, std::fmin(.5, 1. / (1. + 3. * n * mobility_scale *
                                                      constitutive_scale))),
               fixed_point_tolerance =
                   std::fmin(r->solver_tolerance,
                             r->physics_tolerance /
                                 (1. + 100. * constitutive_scale / dt));
  double v[24], newl[24], enext[16]{};
  uint32_t it = 0;
  double residual = 0;
  for (; it < r->maximum_iterations; ++it) {
    for (uint32_t i = 0; i < 3 * n; ++i) {
      v[i] = vfree[i];
      for (uint32_t j = 0; j < 3 * n; ++j)
        v[i] += mc->mobility[i * 24 + j] * lambda[j];
    }
    residual = 0;
    for (uint32_t i = 0; i < n; ++i) {
      double delta = std::fmax(0., -(gap[i] + dt * v[3 * i + 2]));
      double fn = m[i].normal_stiffness_n_m * delta +
                  m[i].normal_damping_n_s_m * std::fmax(0., -v[3 * i + 2]);
      newl[3 * i + 2] = dt * fn;
      double trial[2] = {e0[2 * i] + dt * v[3 * i],
                         e0[2 * i + 1] + dt * v[3 * i + 1]};
      double ft[2] = {-m[i].tangent_stiffness_n_m * trial[0] -
                          m[i].tangent_damping_n_s_m * v[3 * i],
                      -m[i].tangent_stiffness_n_m * trial[1] -
                          m[i].tangent_damping_n_s_m * v[3 * i + 1]};
      project_disk(ft, m[i].friction_coefficient * fn);
      newl[3 * i] = dt * ft[0];
      newl[3 * i + 1] = dt * ft[1];
      enext[2 * i] =
          (-ft[0] + m[i].tangent_damping_n_s_m * e0[2 * i] / dt) /
          (m[i].tangent_stiffness_n_m + m[i].tangent_damping_n_s_m / dt);
      enext[2 * i + 1] =
          (-ft[1] + m[i].tangent_damping_n_s_m * e0[2 * i + 1] / dt) /
          (m[i].tangent_stiffness_n_m + m[i].tangent_damping_n_s_m / dt);
      for (int k = 0; k < 3; ++k)
        residual =
            std::fmax(residual, std::fabs(newl[3 * i + k] - lambda[3 * i + k]));
    }
    for (uint32_t i = 0; i < 3 * n; ++i)
      lambda[i] = (1. - relaxation) * lambda[i] + relaxation * newl[i];
    if (residual <= fixed_point_tolerance) {
      for (uint32_t i = 0; i < 3 * n; ++i)
        lambda[i] = newl[i];
      ++it;
      break;
    }
  }
  for (uint32_t i = 0; i < 3 * n; ++i) {
    v[i] = vfree[i];
    for (uint32_t j = 0; j < 3 * n; ++j)
      v[i] += mc->mobility[i * 24 + j] * lambda[j];
  }
  wm_compliant_contact_result rt[8]{};
  wm_compliant_contact_state st[8]{};
  double maxphys = 0, totaldu = 0, totaldiss = 0, totalnumeric = 0,
         contactwork = 0, mobilitynumeric = 0;
  for (uint32_t i = 0; i < 3 * n; ++i) {
    contactwork += lambda[i] * v[i];
    for (uint32_t j = 0; j < 3 * n; ++j)
      mobilitynumeric += .5 * lambda[i] * mc->mobility[i * 24 + j] * lambda[j];
  }
  for (uint32_t i = 0; i < n; ++i) {
    double delta = std::fmax(0., -(gap[i] + dt * v[3 * i + 2])),
           fn = lambda[3 * i + 2] / dt,
           ftn = std::hypot(lambda[3 * i], lambda[3 * i + 1]) / dt,
           du = .5 * m[i].normal_stiffness_n_m * delta * delta +
                .5 * m[i].tangent_stiffness_n_m *
                    (enext[2 * i] * enext[2 * i] +
                     enext[2 * i + 1] * enext[2 * i + 1]) -
                u0[i],
           damp =
               dt *
               (m[i].normal_damping_n_s_m * std::fmax(0., -v[3 * i + 2]) *
                    std::fmax(0., -v[3 * i + 2]) +
                m[i].tangent_damping_n_s_m / (dt * dt) *
                    ((enext[2 * i] - e0[2 * i]) * (enext[2 * i] - e0[2 * i]) +
                     (enext[2 * i + 1] - e0[2 * i + 1]) *
                         (enext[2 * i + 1] - e0[2 * i + 1]))),
           trial[2] = {e0[2 * i] + dt * v[3 * i],
                       e0[2 * i + 1] + dt * v[3 * i + 1]},
           p0 = trial[0] - enext[2 * i], p1 = trial[1] - enext[2 * i + 1],
           plastic = std::hypot(p0, p1),
           pd = -(lambda[3 * i] * p0 + lambda[3 * i + 1] * p1) / dt,
           numeric =
               .5 * m[i].normal_stiffness_n_m * (delta - normal0[i]) *
                   (delta - normal0[i]) +
               m[i].normal_stiffness_n_m * delta * std::fmax(0., gap[i]) +
               .5 * m[i].tangent_stiffness_n_m *
                   ((enext[2 * i] - e0[2 * i]) * (enext[2 * i] - e0[2 * i]) +
                    (enext[2 * i + 1] - e0[2 * i + 1]) *
                        (enext[2 * i + 1] - e0[2 * i + 1])),
           localenergy =
               lambda[3 * i] * v[3 * i] + lambda[3 * i + 1] * v[3 * i + 1] +
               lambda[3 * i + 2] * v[3 * i + 2] + du + damp + pd + numeric;
    auto &o = rt[i];
    o.struct_size = sizeof(o);
    o.abi_version = 18;
    o.contact_id = m[i].contact_id;
    for (int k = 0; k < 3; ++k) {
      o.impulse_contact_n_s[k] = lambda[3 * i + k];
      o.force_contact_n[k] = lambda[3 * i + k] / dt;
      o.post_relative_velocity_contact_m_s[k] = v[3 * i + k];
    }
    o.next_signed_gap_m = gap[i] + dt * v[3 * i + 2];
    o.stored_energy_change_j = du;
    o.damping_dissipation_j = damp;
    o.plastic_dissipation_j = pd;
    o.numerical_dissipation_j = numeric;
    o.momentum_residual = residual;
    o.cone_violation = std::fmax(0., ftn - m[i].friction_coefficient * fn);
    o.energy_identity_residual_j = localenergy;
    o.regime = fn <= r->physics_tolerance
                   ? WM_CONTACT_MODE_SEPARATED
                   : (plastic <= r->physics_tolerance
                          ? WM_CONTACT_MODE_SUSTAINED_STICK
                          : WM_CONTACT_MODE_SUSTAINED_SLIP);
    st[i].struct_size = sizeof(st[i]);
    st[i].abi_version = 18;
    st[i].initialized = 1;
    st[i].contact_id = m[i].contact_id;
    st[i].timestamp_s = r->timestamp_s;
    st[i].normal_deformation_m = delta;
    st[i].tangent_elastic_displacement_m[0] = enext[2 * i];
    st[i].tangent_elastic_displacement_m[1] = enext[2 * i + 1];
    int si = state(ps, np, m[i].contact_id);
    st[i].cumulative_plastic_slip_m =
        ps[si].cumulative_plastic_slip_m + plastic;
    st[i].stored_energy_j = u0[i] + du;
    st[i].cumulative_dissipation_j = d0[i] + damp + pd;
    totaldu += du;
    totaldiss += damp + pd;
    totalnumeric += numeric;
    maxphys = std::fmax(
        maxphys,
        std::fmax(
            std::fabs(localenergy),
            std::fmax(
                o.cone_violation,
                std::fmax(0., delta - m[i].maximum_normal_deformation_m))));
  }
  maxphys =
      std::fmax(maxphys, std::fabs((contactwork - mobilitynumeric) + totaldu +
                                   totaldiss + totalnumeric + mobilitynumeric));
  wm_compliant_contact_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 18;
  s.solver_status = residual <= r->solver_tolerance
                        ? WM_COMPLIANT_SOLVER_CONVERGED
                        : WM_COMPLIANT_SOLVER_ITERATION_LIMIT;
  s.contact_count = n;
  s.iterations = it;
  s.feasible = s.solver_status == 0 && maxphys <= r->physics_tolerance;
  s.proposal_only = 1;
  s.candidate_id = r->candidate_id;
  s.model_identity = r->model_identity;
  s.trajectory_identity = r->trajectory_identity;
  s.input_evidence_hash = r->input_evidence_hash;
  s.projected_residual = residual;
  s.maximum_physics_residual = maxphys;
  s.total_stored_energy_change_j = totaldu;
  s.total_dissipation_j = totaldiss;
  std::memcpy(out, rt, n * sizeof(*out));
  if (s.feasible)
    std::memcpy(next, st, n * sizeof(*next));
  *sum = s;
  return 0;
}

extern "C" uint32_t wm_initialize_compliant_states_from_coupled_impact(
    const wm_coupled_contact_result *in, uint32_t n,
    const wm_coupled_impact_summary *sum, double timestamp,
    wm_compliant_contact_state *out, uint32_t cap) {
  if (!in || !sum || !out || n == 0 || n > WM_MAX_COUPLED_CONTACTS || cap < n ||
      !fin(timestamp))
    return cap < n ? CAPACITY : INVALID;
  if (ov(out, sizeof(*out) * cap, in, sizeof(*in) * n) ||
      ov(out, sizeof(*out) * cap, sum, sizeof(*sum)))
    return ALIAS;
  if (sum->struct_size != sizeof(*sum) || sum->abi_version != 17 ||
      sum->solver_status != WM_COUPLED_SOLVER_CONVERGED ||
      sum->contact_count != n)
    return INVALID;
  wm_compliant_contact_state tmp[8]{};
  for (uint32_t i = 0; i < n; ++i) {
    if (in[i].struct_size != sizeof(in[i]) || in[i].abi_version != 17 ||
        !in[i].contact_id || !fin(in[i].post_velocity_contact_m_s[0]) ||
        !fin(in[i].post_velocity_contact_m_s[1]) ||
        !fin(in[i].post_velocity_contact_m_s[2]))
      return INVALID;
    for (uint32_t j = 0; j < i; ++j)
      if (in[j].contact_id == in[i].contact_id)
        return INVALID;
    tmp[i].struct_size = sizeof(tmp[i]);
    tmp[i].abi_version = 18;
    tmp[i].initialized = 1;
    tmp[i].contact_id = in[i].contact_id;
    tmp[i].timestamp_s = timestamp;
  }
  std::memcpy(out, tmp, n * sizeof(*out));
  return 0;
}

extern "C" uint32_t wm_derive_contact_mode_observations_from_compliant_results(
    const wm_compliant_contact_result *in, uint32_t n,
    const wm_compliant_contact_summary *sum,
    const wm_contact_mode_observation *base, uint32_t nb, double timestamp,
    wm_contact_mode_observation *out, uint32_t cap) {
  if (!in || !sum || !base || !out || n == 0 || n > WM_MAX_COUPLED_CONTACTS ||
      nb != n || cap < n || !fin(timestamp))
    return cap < n ? CAPACITY : INVALID;
  if (ov(out, sizeof(*out) * cap, in, sizeof(*in) * n) ||
      ov(out, sizeof(*out) * cap, base, sizeof(*base) * nb) ||
      ov(out, sizeof(*out) * cap, sum, sizeof(*sum)))
    return ALIAS;
  if (sum->struct_size != sizeof(*sum) || sum->abi_version != 18 ||
      sum->solver_status != WM_COMPLIANT_SOLVER_CONVERGED || !sum->feasible ||
      sum->contact_count != n)
    return INVALID;
  wm_contact_mode_observation tmp[8]{};
  for (uint32_t i = 0; i < n; ++i) {
    int q = -1;
    for (uint32_t j = 0; j < nb; ++j)
      if (base[j].contact_id == in[i].contact_id)
        q = (int)j;
    if (q < 0 || in[i].struct_size != sizeof(in[i]) ||
        in[i].abi_version != 18 || base[q].struct_size != sizeof(base[q]) ||
        base[q].abi_version != 16)
      return INVALID;
    tmp[i] = base[q];
    tmp[i].timestamp_s = timestamp;
    tmp[i].signed_gap_m = in[i].next_signed_gap_m;
    std::memcpy(tmp[i].relative_velocity_contact_m_s,
                in[i].post_relative_velocity_contact_m_s, 3 * sizeof(double));
  }
  std::memcpy(out, tmp, n * sizeof(*out));
  return 0;
}

extern "C" uint32_t wm_derive_contact_wrenches_from_compliant_results(
    const wm_compliant_contact_result *in, uint32_t n,
    const wm_compliant_contact_summary *sum, const wm_support_contact *c,
    uint32_t nc, wm_contact_wrench_result *out, uint32_t cap) {
  if (!in || !sum || !c || !out || n == 0 || n > WM_MAX_COUPLED_CONTACTS ||
      nc != n || cap < n)
    return cap < n ? CAPACITY : INVALID;
  if (ov(out, sizeof(*out) * cap, in, sizeof(*in) * n) ||
      ov(out, sizeof(*out) * cap, c, sizeof(*c) * nc) ||
      ov(out, sizeof(*out) * cap, sum, sizeof(*sum)))
    return ALIAS;
  if (sum->struct_size != sizeof(*sum) || sum->abi_version != 18 ||
      sum->solver_status != WM_COMPLIANT_SOLVER_CONVERGED || !sum->feasible ||
      sum->contact_count != n)
    return INVALID;
  wm_contact_wrench_result tmp[8]{};
  for (uint32_t i = 0; i < n; ++i) {
    int q = -1;
    for (uint32_t j = 0; j < nc; ++j)
      if (c[j].contact_id == in[i].contact_id)
        q = (int)j;
    if (q < 0 || in[i].struct_size != sizeof(in[i]) ||
        in[i].abi_version != 18 || c[q].struct_size != sizeof(c[q]) ||
        c[q].abi_version != 14 || !c[q].declared_stable)
      return INVALID;
    double f[3]{};
    for (int a = 0; a < 3; ++a)
      for (int b = 0; b < 3; ++b)
        f[a] += c[q].contact_to_world[3 * a + b] * in[i].force_contact_n[b];
    double moment[3] = {c[q].point_from_base_origin_world_m[1] * f[2] -
                            c[q].point_from_base_origin_world_m[2] * f[1],
                        c[q].point_from_base_origin_world_m[2] * f[0] -
                            c[q].point_from_base_origin_world_m[0] * f[2],
                        c[q].point_from_base_origin_world_m[0] * f[1] -
                            c[q].point_from_base_origin_world_m[1] * f[0]};
    tmp[i].struct_size = sizeof(tmp[i]);
    tmp[i].abi_version = 14;
    tmp[i].contact_id = in[i].contact_id;
    tmp[i].body_id = c[q].body_id;
    std::memcpy(tmp[i].wrench_contact, in[i].force_contact_n,
                3 * sizeof(double));
    std::memcpy(tmp[i].wrench_base_origin_world, f, 3 * sizeof(double));
    std::memcpy(tmp[i].wrench_base_origin_world + 3, moment,
                3 * sizeof(double));
    tmp[i].cone_feasible =
        in[i].cone_violation <= sum->maximum_physics_residual;
  }
  std::memcpy(out, tmp, n * sizeof(*out));
  return 0;
}
