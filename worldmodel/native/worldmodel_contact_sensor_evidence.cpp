#include "worldmodel_contact_sensor_evidence.h"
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
int calibration(const wm_contact_calibration_entry *x, uint32_t n, uint64_t cid,
                uint64_t sid) {
  for (uint32_t k = 0; k < n; ++k)
    if (x[k].calibration_id == cid && x[k].sensor_id == sid)
      return (int)k;
  return -1;
}
int mode_template(const wm_contact_mode_observation *x, uint32_t n,
                  uint64_t id) {
  for (uint32_t k = 0; k < n; ++k)
    if (x[k].contact_id == id)
      return (int)k;
  return -1;
}
uint32_t mode(const wm_contact_mode_policy *p,
              const wm_contact_mode_observation &t, double g, double vx,
              double vy, double vz) {
  if (g >= p->exit_gap_m)
    return vz >= 0 ? WM_CONTACT_MODE_SEPARATED : WM_CONTACT_MODE_APPROACHING;
  if (g <= p->enter_gap_m && vz <= -p->impact_velocity_m_s) {
    double jn = -(1. + t.restitution) * vz * t.normal_effective_mass_kg,
           tx = -t.tangent_effective_mass_kg * vx,
           ty = -t.tangent_effective_mass_kg * vy;
    return std::hypot(tx, ty) <= t.friction_coefficient * jn + 1e-14
               ? WM_CONTACT_MODE_IMPACT_STICK
               : WM_CONTACT_MODE_IMPACT_SLIP;
  }
  if (g <= p->enter_gap_m && vz >= p->impact_velocity_m_s)
    return WM_CONTACT_MODE_SEPARATING;
  if (g <= p->enter_gap_m && vz >= -p->sustained_velocity_m_s &&
      vz <= p->sustained_velocity_m_s)
    return std::hypot(vx, vy) <= p->sustained_velocity_m_s
               ? WM_CONTACT_MODE_SUSTAINED_STICK
               : WM_CONTACT_MODE_SUSTAINED_SLIP;
  return WM_CONTACT_MODE_UNCERTAIN;
}
} // namespace
extern "C" uint32_t
wm_fuse_contact_sensor_evidence(const wm_contact_sensor_evidence_request *r,
                                const wm_contact_sensor_evidence_inputs *i,
                                wm_contact_sensor_evidence_certificate *out,
                                wm_compliant_contact_input *fused, uint32_t cap,
                                wm_contact_sensor_evidence_summary *sum) {
  if (!r || !i || !out || !fused || !sum)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 24 ||
      r->time_unit != 3 || r->proposal_only != 1 || !r->observation_id ||
      !r->input_evidence_hash || !fin(r->horizon_timestamp_s) ||
      !fin(r->timestamp_tolerance_s) || r->timestamp_tolerance_s < 0 ||
      !r->required_sensors_per_contact || r->required_sensors_per_contact > 4 ||
      i->struct_size != sizeof(*i) || i->abi_version != 24 || !i->mode_policy ||
      !i->mode_templates || !i->calibrations || !i->records ||
      i->template_count != i->contact_count || !i->calibration_count ||
      i->calibration_count > 32 || !i->record_count || i->record_count > 32 ||
      !i->contact_count || i->contact_count > 8)
    return INVALID;
  if (cap < i->contact_count)
    return CAPACITY;
  const auto *p = i->mode_policy;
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
  if (ov(out, sizeof(*out), fused, sizeof(*fused) * cap) ||
      ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(fused, sizeof(*fused) * cap, sum, sizeof(*sum)))
    return ALIAS;
  auto alias = [&](const void *x, size_t z) {
    return x && (ov(out, sizeof(*out), x, z) ||
                 ov(fused, sizeof(*fused) * cap, x, z) ||
                 ov(sum, sizeof(*sum), x, z));
  };
  if (alias(r, sizeof(*r)) || alias(i, sizeof(*i)) || alias(p, sizeof(*p)) ||
      alias(i->mode_templates,
            sizeof(*i->mode_templates) * i->template_count) ||
      alias(i->calibrations, sizeof(*i->calibrations) * i->calibration_count) ||
      alias(i->records, sizeof(*i->records) * i->record_count))
    return ALIAS;
  for (uint32_t a = 0; a < i->template_count; ++a) {
    const auto &t = i->mode_templates[a];
    if (t.struct_size != sizeof(t) || t.abi_version != 16 || !t.contact_id ||
        !t.body_a_id || !t.body_b_id || t.body_a_id == t.body_b_id ||
        !t.contact_frame || t.position_unit != 1 || t.velocity_unit != 10 ||
        !fin(t.normal_effective_mass_kg) || t.normal_effective_mass_kg <= 0 ||
        !fin(t.tangent_effective_mass_kg) || t.tangent_effective_mass_kg <= 0 ||
        !fin(t.restitution) || t.restitution < 0 || t.restitution > 1 ||
        !fin(t.friction_coefficient) || t.friction_coefficient < 0)
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->mode_templates[b].contact_id == t.contact_id)
        return INVALID;
  }
  for (uint32_t a = 0; a < i->calibration_count; ++a) {
    const auto &c = i->calibrations[a];
    if (c.struct_size != sizeof(c) || c.abi_version != 24 ||
        !c.calibration_id || !c.sensor_id || !c.contact_frame ||
        c.position_unit != 1 || c.velocity_unit != 10 || !fin(c.valid_from_s) ||
        !fin(c.valid_until_s) || c.valid_until_s < c.valid_from_s ||
        !fin(c.maximum_gap_half_width_m) || c.maximum_gap_half_width_m < 0 ||
        !fin(c.maximum_velocity_half_width_m_s) ||
        c.maximum_velocity_half_width_m_s < 0)
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->calibrations[b].calibration_id == c.calibration_id &&
          i->calibrations[b].sensor_id == c.sensor_id)
        return INVALID;
  }
  for (uint32_t a = 0; a < i->record_count; ++a) {
    const auto &x = i->records[a];
    if (x.struct_size != sizeof(x) || x.abi_version != 24 ||
        !x.observation_id || !x.sensor_id || !x.calibration_id ||
        !x.contact_id || !x.contact_frame || x.position_unit != 1 ||
        x.velocity_unit != 10 || !fin(x.timestamp_s) || !fin(x.gap_lower_m) ||
        !fin(x.gap_upper_m) || x.gap_lower_m > x.gap_upper_m)
      return INVALID;
    for (int k = 0; k < 3; ++k)
      if (!fin(x.velocity_lower_m_s[k]) || !fin(x.velocity_upper_m_s[k]) ||
          x.velocity_lower_m_s[k] > x.velocity_upper_m_s[k])
        return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->records[b].contact_id == x.contact_id &&
          i->records[b].sensor_id == x.sensor_id)
        return INVALID;
  }
  wm_contact_sensor_evidence_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 24;
  c.observation_id = r->observation_id;
  c.input_evidence_hash = r->input_evidence_hash;
  c.contact_count = i->contact_count;
  wm_compliant_contact_input fi[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t accepted = 0;
  uint64_t limiting = 0;
  uint64_t ids[8]{};
  uint32_t ni = 0;
  for (uint32_t a = 0; a < i->record_count; ++a) {
    bool seen = false;
    for (uint32_t b = 0; b < ni; ++b)
      seen = seen || ids[b] == i->records[a].contact_id;
    if (!seen) {
      if (ni >= i->contact_count)
        return INVALID;
      ids[ni++] = i->records[a].contact_id;
    }
  }
  if (ni != i->contact_count)
    return INVALID;
  for (uint32_t q = 0; q < ni; ++q) {
    auto &z = c.contacts[q];
    z.struct_size = sizeof(z);
    z.abi_version = 24;
    z.contact_id = ids[q];
    z.gap_lower_m = -INFINITY;
    z.gap_upper_m = INFINITY;
    for (int k = 0; k < 3; ++k) {
      z.velocity_lower_m_s[k] = -INFINITY;
      z.velocity_upper_m_s[k] = INFINITY;
    }
    uint32_t count = 0;
    bool supported = true, visible = true;
    for (uint32_t a = 0; a < i->record_count; ++a)
      if (i->records[a].contact_id == ids[q]) {
        const auto &x = i->records[a];
        ++count;
        if (x.observation_id != r->observation_id ||
            std::fabs(x.timestamp_s - r->horizon_timestamp_s) >
                r->timestamp_tolerance_s ||
            !x.visible || !x.valid) {
          visible = false;
          continue;
        }
        int ci = calibration(i->calibrations, i->calibration_count,
                             x.calibration_id, x.sensor_id);
        if (ci < 0) {
          supported = false;
          continue;
        }
        const auto &cal = i->calibrations[ci];
        if (x.contact_frame != cal.contact_frame ||
            x.timestamp_s < cal.valid_from_s ||
            x.timestamp_s > cal.valid_until_s ||
            .5 * (x.gap_upper_m - x.gap_lower_m) >
                cal.maximum_gap_half_width_m) {
          supported = false;
          continue;
        }
        if (z.contact_frame && z.contact_frame != x.contact_frame)
          supported = false;
        else
          z.contact_frame = x.contact_frame;
        for (int k = 0; k < 3; ++k)
          if (.5 * (x.velocity_upper_m_s[k] - x.velocity_lower_m_s[k]) >
              cal.maximum_velocity_half_width_m_s)
            supported = false;
        z.gap_lower_m = std::fmax(z.gap_lower_m, x.gap_lower_m);
        z.gap_upper_m = std::fmin(z.gap_upper_m, x.gap_upper_m);
        for (int k = 0; k < 3; ++k) {
          z.velocity_lower_m_s[k] =
              std::fmax(z.velocity_lower_m_s[k], x.velocity_lower_m_s[k]);
          z.velocity_upper_m_s[k] =
              std::fmin(z.velocity_upper_m_s[k], x.velocity_upper_m_s[k]);
        }
      }
    int mt = mode_template(i->mode_templates, i->template_count, z.contact_id);
    if (mt < 0 || i->mode_templates[mt].contact_frame != z.contact_frame)
      supported = false;
    z.sensor_count = count;
    if (count != r->required_sensors_per_contact || !visible)
      z.disposition = WM_CONTACT_EVIDENCE_OCCLUDED;
    else if (!supported)
      z.disposition = WM_CONTACT_EVIDENCE_UNSUPPORTED;
    else {
      bool empty = z.gap_lower_m > z.gap_upper_m;
      for (int k = 0; k < 3; ++k)
        empty = empty || z.velocity_lower_m_s[k] > z.velocity_upper_m_s[k];
      if (empty)
        z.disposition = WM_CONTACT_EVIDENCE_CONFLICT;
      else {
        uint32_t first = UINT32_MAX;
        bool same = true;
        for (int mask = 0; mask < 16; ++mask) {
          double g = mask & 1 ? z.gap_upper_m : z.gap_lower_m,
                 vx = mask & 2 ? z.velocity_upper_m_s[0]
                               : z.velocity_lower_m_s[0],
                 vy = mask & 4 ? z.velocity_upper_m_s[1]
                               : z.velocity_lower_m_s[1],
                 vz = mask & 8 ? z.velocity_upper_m_s[2]
                               : z.velocity_lower_m_s[2];
          uint32_t md = mode(p, i->mode_templates[mt], g, vx, vy, vz);
          if (first == UINT32_MAX)
            first = md;
          else
            same = same && md == first;
        }
        z.mode = first;
        z.disposition = same && first != WM_CONTACT_MODE_UNCERTAIN
                            ? WM_CONTACT_EVIDENCE_ACCEPTED
                            : WM_CONTACT_EVIDENCE_MODE_AMBIGUOUS;
        if (z.disposition == WM_CONTACT_EVIDENCE_ACCEPTED) {
          auto &f = fi[q];
          f.struct_size = sizeof(f);
          f.abi_version = 18;
          f.contact_id = z.contact_id;
          f.initial_signed_gap_m = .5 * (z.gap_lower_m + z.gap_upper_m);
          for (int k = 0; k < 3; ++k)
            f.free_relative_velocity_contact_m_s[k] =
                .5 * (z.velocity_lower_m_s[k] + z.velocity_upper_m_s[k]);
          f.contact_frame = z.contact_frame;
          f.position_unit = 1;
          f.velocity_unit = 10;
          ++accepted;
        }
      }
    }
    if (z.disposition != WM_CONTACT_EVIDENCE_ACCEPTED && !limiting)
      limiting = z.contact_id;
  }
  c.accepted = accepted == i->contact_count;
  wm_contact_sensor_evidence_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 24;
  s.accepted = c.accepted;
  s.contact_count = i->contact_count;
  s.accepted_count = accepted;
  s.proposal_only = 1;
  s.observation_id = r->observation_id;
  s.input_evidence_hash = r->input_evidence_hash;
  s.limiting_contact_id = limiting;
  *out = c;
  if (c.accepted)
    std::memcpy(fused, fi, i->contact_count * sizeof(*fused));
  *sum = s;
  return 0;
}
