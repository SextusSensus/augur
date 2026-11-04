#include "worldmodel_contact_mode.h"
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
int prior(const wm_contact_mode_state *s, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (s[i].contact_id == id)
      return (int)i;
  return -1;
}
} // namespace
extern "C" uint32_t wm_evaluate_contact_modes(
    const wm_contact_mode_policy *p, const wm_contact_mode_observation *o,
    uint32_t n, const wm_contact_mode_state *ps, uint32_t np,
    wm_contact_mode_result *out, uint32_t cap, wm_contact_mode_state *next,
    uint32_t ncap, wm_contact_mode_summary *sum) {
  if (!p || !o || !out || !next || !sum || n == 0 || n > WM_MAX_CONTACT_MODES ||
      cap < n || ncap < n || np > n)
    return n > cap || n > ncap ? CAPACITY : INVALID;
  if (ov(out, sizeof(*out) * cap, o, sizeof(*o) * n) ||
      ov(next, sizeof(*next) * ncap, o, sizeof(*o) * n) ||
      ov(sum, sizeof(*sum), o, sizeof(*o) * n) ||
      ov(out, sizeof(*out) * cap, next, sizeof(*next) * ncap) ||
      ov(out, sizeof(*out) * cap, sum, sizeof(*sum)) ||
      ov(next, sizeof(*next) * ncap, sum, sizeof(*sum)))
    return ALIAS;
  if (p->struct_size != sizeof(*p) || p->abi_version != 16 ||
      p->time_unit != 3 || p->position_unit != 1 || p->velocity_unit != 10 ||
      p->proposal_only != 1 || !fin(p->enter_gap_m) || !fin(p->exit_gap_m) ||
      p->exit_gap_m <= p->enter_gap_m || !fin(p->impact_velocity_m_s) ||
      p->impact_velocity_m_s <= 0 || !fin(p->sustained_velocity_m_s) ||
      p->sustained_velocity_m_s < 0 ||
      p->sustained_velocity_m_s >= p->impact_velocity_m_s ||
      !fin(p->minimum_dwell_s) || p->minimum_dwell_s < 0 ||
      !fin(p->maximum_sample_gap_s) || p->maximum_sample_gap_s <= 0 ||
      !fin(p->classification_sigma) || p->classification_sigma <= 0)
    return INVALID;
  wm_contact_mode_result tr[16]{};
  wm_contact_mode_state tn[16]{};
  uint32_t determinate = 0, stable = 0, abstained = 0;
  double maxres = 0;
  uint64_t limiting = 0;
  for (uint32_t i = 0; i < n; ++i) {
    const auto &x = o[i];
    if (x.struct_size != sizeof(x) || x.abi_version != 16 || !x.contact_id ||
        !x.body_a_id || !x.body_b_id || x.body_a_id == x.body_b_id ||
        x.position_unit != 1 || x.velocity_unit != 10 || !fin(x.timestamp_s) ||
        !fin(x.signed_gap_m) || !fin(x.gap_std_m) || x.gap_std_m < 0 ||
        !fin(x.normal_effective_mass_kg) || x.normal_effective_mass_kg <= 0 ||
        !fin(x.tangent_effective_mass_kg) || x.tangent_effective_mass_kg <= 0 ||
        !fin(x.restitution) || x.restitution < 0 || x.restitution > 1 ||
        !fin(x.friction_coefficient) || x.friction_coefficient < 0)
      return INVALID;
    for (int k = 0; k < 3; ++k)
      if (!fin(x.relative_velocity_contact_m_s[k]) ||
          !fin(x.velocity_std_m_s[k]) || x.velocity_std_m_s[k] < 0)
        return INVALID;
    for (uint32_t j = 0; j < i; ++j)
      if (o[j].contact_id == x.contact_id)
        return INVALID;
    int q = prior(ps, np, x.contact_id);
    if (q < 0 && np)
      return INVALID;
    if (q >= 0 &&
        (ps[q].struct_size != sizeof(ps[q]) || ps[q].abi_version != 16 ||
         !ps[q].initialized || ps[q].timestamp_s > x.timestamp_s ||
         x.timestamp_s - ps[q].timestamp_s > p->maximum_sample_gap_s ||
         !fin(ps[q].dwell_s) || ps[q].dwell_s < 0 ||
         ps[q].last_mode > WM_CONTACT_MODE_UNCERTAIN))
      return INVALID;
    double sg = p->classification_sigma * x.gap_std_m,
           sv = p->classification_sigma * x.velocity_std_m_s[2],
           glo = x.signed_gap_m - sg, ghi = x.signed_gap_m + sg,
           vlo = x.relative_velocity_contact_m_s[2] - sv,
           vhi = x.relative_velocity_contact_m_s[2] + sv;
    uint32_t mode = WM_CONTACT_MODE_UNCERTAIN;
    bool det = false, impact = false, sustain = false;
    if (glo >= p->exit_gap_m) {
      if (vlo >= 0) {
        mode = WM_CONTACT_MODE_SEPARATED;
        det = true;
      } else {
        mode = WM_CONTACT_MODE_APPROACHING;
        det = true;
      }
    } else if (ghi <= p->enter_gap_m && vhi <= -p->impact_velocity_m_s) {
      impact = true;
      det = true;
    } else if (ghi <= p->enter_gap_m && vlo >= p->impact_velocity_m_s) {
      mode = WM_CONTACT_MODE_SEPARATING;
      det = true;
    } else if (ghi <= p->enter_gap_m && vlo >= -p->sustained_velocity_m_s &&
               vhi <= p->sustained_velocity_m_s) {
      sustain = true;
      det = true;
    }
    auto &r = tr[i];
    r.struct_size = sizeof(r);
    r.abi_version = 16;
    r.contact_id = x.contact_id;
    r.body_a_id = x.body_a_id;
    r.body_b_id = x.body_b_id;
    r.determinate = det;
    r.mode = mode;
    for (int k = 0; k < 3; ++k)
      r.post_relative_velocity_contact_m_s[k] =
          x.relative_velocity_contact_m_s[k];
    if (impact) {
      double jn = -(1 + x.restitution) * x.relative_velocity_contact_m_s[2] *
                  x.normal_effective_mass_kg,
             tx = -x.tangent_effective_mass_kg *
                  x.relative_velocity_contact_m_s[0],
             ty = -x.tangent_effective_mass_kg *
                  x.relative_velocity_contact_m_s[1],
             norm = std::hypot(tx, ty), lim = x.friction_coefficient * jn,
             s = norm > lim && norm > 0 ? lim / norm : 1.;
      tx *= s;
      ty *= s;
      r.impulse_contact_n_s[0] = tx;
      r.impulse_contact_n_s[1] = ty;
      r.impulse_contact_n_s[2] = jn;
      r.post_relative_velocity_contact_m_s[0] +=
          tx / x.tangent_effective_mass_kg;
      r.post_relative_velocity_contact_m_s[1] +=
          ty / x.tangent_effective_mass_kg;
      r.post_relative_velocity_contact_m_s[2] +=
          jn / x.normal_effective_mass_kg;
      r.mode = norm <= lim + 1e-14 ? WM_CONTACT_MODE_IMPACT_STICK
                                   : WM_CONTACT_MODE_IMPACT_SLIP;
      r.impulse_applied = 1;
      r.normal_complementarity_residual =
          std::fabs(jn * (r.post_relative_velocity_contact_m_s[2] +
                          x.restitution * x.relative_velocity_contact_m_s[2]));
      r.friction_cone_residual = std::fmax(0., std::hypot(tx, ty) - lim);
      r.restitution_residual =
          std::fabs(r.post_relative_velocity_contact_m_s[2] +
                    x.restitution * x.relative_velocity_contact_m_s[2]);
      r.impulse_momentum_residual = std::fmax(
          std::fabs(r.post_relative_velocity_contact_m_s[0] -
                    x.relative_velocity_contact_m_s[0] -
                    tx / x.tangent_effective_mass_kg),
          std::fmax(std::fabs(r.post_relative_velocity_contact_m_s[1] -
                              x.relative_velocity_contact_m_s[1] -
                              ty / x.tangent_effective_mass_kg),
                    std::fabs(r.post_relative_velocity_contact_m_s[2] -
                              x.relative_velocity_contact_m_s[2] -
                              jn / x.normal_effective_mass_kg)));
      r.kinetic_energy_change_j =
          .5 * x.tangent_effective_mass_kg *
              (r.post_relative_velocity_contact_m_s[0] *
                   r.post_relative_velocity_contact_m_s[0] +
               r.post_relative_velocity_contact_m_s[1] *
                   r.post_relative_velocity_contact_m_s[1] -
               x.relative_velocity_contact_m_s[0] *
                   x.relative_velocity_contact_m_s[0] -
               x.relative_velocity_contact_m_s[1] *
                   x.relative_velocity_contact_m_s[1]) +
          .5 * x.normal_effective_mass_kg *
              (r.post_relative_velocity_contact_m_s[2] *
                   r.post_relative_velocity_contact_m_s[2] -
               x.relative_velocity_contact_m_s[2] *
                   x.relative_velocity_contact_m_s[2]);
    }
    if (sustain) {
      double vt = std::hypot(x.relative_velocity_contact_m_s[0],
                             x.relative_velocity_contact_m_s[1]);
      r.mode = vt <= p->sustained_velocity_m_s ? WM_CONTACT_MODE_SUSTAINED_STICK
                                               : WM_CONTACT_MODE_SUSTAINED_SLIP;
    }
    double dt = q >= 0 ? x.timestamp_s - ps[q].timestamp_s : 0;
    bool prior_sustained =
        q >= 0 && (ps[q].last_mode == WM_CONTACT_MODE_SUSTAINED_STICK ||
                   ps[q].last_mode == WM_CONTACT_MODE_SUSTAINED_SLIP);
    double dwell = sustain ? (prior_sustained ? ps[q].dwell_s + dt : dt) : 0;
    r.dwell_s = dwell;
    r.stable_support = det && sustain && dwell >= p->minimum_dwell_s;
    tn[i].struct_size = sizeof(tn[i]);
    tn[i].abi_version = 16;
    tn[i].initialized = 1;
    tn[i].stable_support = r.stable_support;
    tn[i].contact_id = x.contact_id;
    tn[i].timestamp_s = x.timestamp_s;
    tn[i].dwell_s = dwell;
    tn[i].last_mode = r.mode;
    if (det)
      ++determinate;
    else
      ++abstained;
    if (r.stable_support)
      ++stable;
    double residual =
        std::fmax(r.normal_complementarity_residual,
                  std::fmax(r.friction_cone_residual,
                            std::fmax(r.restitution_residual,
                                      r.impulse_momentum_residual)));
    if (residual > maxres) {
      maxres = residual;
      limiting = x.contact_id;
    }
  }
  wm_contact_mode_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 16;
  s.contact_count = n;
  s.determinate_count = determinate;
  s.stable_support_count = stable;
  s.abstained_count = abstained;
  s.proposal_only = 1;
  s.limiting_contact_id = limiting;
  s.maximum_physics_residual = maxres;
  std::memcpy(out, tr, n * sizeof(*out));
  std::memcpy(next, tn, n * sizeof(*next));
  *sum = s;
  return 0;
}
extern "C" uint32_t wm_select_stable_support_contacts(
    const wm_support_contact *d, uint32_t nd, const wm_contact_mode_result *m,
    uint32_t nm, wm_support_contact *out, uint32_t cap, uint32_t *count) {
  if (!d || !m || !out || !count || nd == 0 || nd > WM_MAX_SUPPORT_CONTACTS ||
      nm == 0 || nm > WM_MAX_CONTACT_MODES)
    return INVALID;
  if (ov(out, sizeof(*out) * cap, d, sizeof(*d) * nd) ||
      ov(out, sizeof(*out) * cap, m, sizeof(*m) * nm) ||
      ov(count, sizeof(*count), d, sizeof(*d) * nd) ||
      ov(count, sizeof(*count), m, sizeof(*m) * nm))
    return ALIAS;
  wm_support_contact tmp[16]{};
  uint32_t n = 0;
  for (uint32_t i = 0; i < nd; ++i) {
    int q = -1;
    for (uint32_t j = 0; j < nm; ++j)
      if (m[j].contact_id == d[i].contact_id)
        q = (int)j;
    if (q < 0)
      return INVALID;
    if (m[q].struct_size != sizeof(m[q]) || m[q].abi_version != 16 ||
        !m[q].determinate)
      return INVALID;
    if (m[q].stable_support) {
      if (n >= cap)
        return CAPACITY;
      tmp[n++] = d[i];
      tmp[n - 1].declared_stable = 1;
    }
  }
  std::memcpy(out, tmp, n * sizeof(*out));
  *count = n;
  return 0;
}
