#include "worldmodel_exact_cvar_terminal_loss.h"
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_exact_cvar_terminal_loss_certificate cert_scratch;
struct Atom {
  double loss;
  uint64_t id, num, den;
};
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
double down(double x) {
  return std::nextafter(x, -std::numeric_limits<double>::infinity());
}
double up(double x) {
  return std::nextafter(x, std::numeric_limits<double>::infinity());
}
int leaf_index(const wm_exact_scenario_measure_certificate &m, uint64_t id) {
  for (uint32_t k = 0; k < m.leaf_count; ++k)
    if (m.leaf_transition_ids[k] == id)
      return (int)k;
  return -1;
}
bool quantile(Atom *a, uint32_t n, uint64_t common, uint64_t an, uint64_t ad,
              double &v) {
  std::sort(a, a + n, [](const Atom &x, const Atom &y) {
    return x.loss < y.loss || (x.loss == y.loss && x.id < y.id);
  });
  uint64_t cumulative = 0;
  for (uint32_t k = 0; k < n; ++k) {
    if (common % a[k].den)
      return false;
    uint64_t scale = common / a[k].den;
    if (a[k].num && scale > std::numeric_limits<uint64_t>::max() / a[k].num)
      return false;
    uint64_t term = a[k].num * scale;
    if (cumulative > common - term)
      return false;
    cumulative += term;
    if (cumulative > std::numeric_limits<uint64_t>::max() / ad ||
        an > std::numeric_limits<uint64_t>::max() / common)
      return false;
    if (cumulative * ad >= an * common) {
      v = a[k].loss;
      return true;
    }
  }
  return false;
}
bool cvar(const Atom *a, uint32_t n, uint64_t an, uint64_t ad, bool upper,
          double &best) {
  bool init = false;
  double tail = (double)(ad - an) / (double)ad;
  if (!(tail > 0))
    return false;
  for (uint32_t e = 0; e < n; ++e) {
    double eta = a[e].loss, val = eta;
    for (uint32_t k = 0; k < n; ++k) {
      double excess = std::max(0.0, a[k].loss - eta),
             p = (double)a[k].num / (double)a[k].den, term = excess * p / tail;
      if (!std::isfinite(term))
        return false;
      val = upper ? up(val + up(term)) : down(val + down(term));
    }
    if (!std::isfinite(val))
      return false;
    if (!init || val < best) {
      best = val;
      init = true;
    }
  }
  return init;
}
} // namespace
extern "C" uint32_t wm_validate_exact_cvar_terminal_loss(
    const wm_exact_cvar_terminal_loss_request *r,
    wm_exact_cvar_terminal_loss_certificate *out,
    wm_exact_cvar_terminal_loss_summary *sum) {
  if (!r || !out || !sum || !r->measure || !r->outcomes || !r->aggregation)
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), r->measure, sizeof(*r->measure)) ||
      ov(out, sizeof(*out), r->outcomes, sizeof(*r->outcomes)) ||
      ov(out, sizeof(*out), r->aggregation, sizeof(*r->aggregation)))
    return ALIAS;
  const auto &m = *r->measure;
  const auto &o = *r->outcomes;
  const auto &g = *r->aggregation;
  if (r->struct_size != sizeof(*r) || r->abi_version != 91 ||
      r->proposal_only != 1 || !r->risk_revision || !r->risk_evidence_hash ||
      !r->risk_id || !r->risk_provenance_hash || !r->alpha_numerator ||
      !r->alpha_denominator || r->alpha_numerator >= r->alpha_denominator ||
      !r->expected_measure_identity || !r->expected_outcome_identity ||
      !r->expected_aggregation_identity || m.struct_size != sizeof(m) ||
      m.abi_version != 88 || !m.valid || m.abstained ||
      o.struct_size != sizeof(o) || o.abi_version != 89 || !o.valid ||
      o.abstained || g.struct_size != sizeof(g) || g.abi_version != 90 ||
      !g.valid || m.leaf_count < 2 || m.leaf_count > 32 ||
      o.row_count != m.leaf_count * 6)
    return INVALID;
  uint64_t mi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&m), sizeof(m)),
           oi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&o), sizeof(o)),
           gi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&g), sizeof(g));
  if (!mi || !oi || !gi || mi != r->expected_measure_identity ||
      oi != r->expected_outcome_identity ||
      gi != r->expected_aggregation_identity || o.measure_identity != mi ||
      g.measure_identity != mi || g.outcome_identity != oi ||
      g.measure_id != m.measure_id || g.outcome_id != o.outcome_id)
    return INVALID;
  uint32_t maxpath = 0;
  for (uint32_t k = 0; k < m.leaf_count; ++k)
    maxpath = std::max(maxpath, m.leaf_path_lengths[k]);
  uint64_t common = 1;
  for (uint32_t k = 0; k < maxpath; ++k) {
    if (common > std::numeric_limits<uint64_t>::max() / m.denominator)
      return INVALID;
    common *= m.denominator;
  }
  Atom lo[32]{}, hi[32]{};
  uint32_t n = 0;
  for (uint32_t k = 0; k < o.row_count; ++k)
    if (o.quantity_kinds[k] == WM_OUTCOME_TERMINAL_LOSS) {
      if (n >= m.leaf_count || o.cost_directions[k] != WM_COST_INCREASING ||
          std::memcmp(o.si_exponents[k], "\0\0\0\0\0\0\0", 7) ||
          !std::isfinite(o.outcome_lowers[k]) ||
          !std::isfinite(o.outcome_uppers[k]) ||
          o.outcome_lowers[k] > o.outcome_uppers[k])
        return INVALID;
      int l = leaf_index(m, o.leaf_transition_ids[k]);
      if (l < 0)
        return INVALID;
      lo[n] = {o.outcome_lowers[k], o.leaf_transition_ids[k],
               m.leaf_mass_numerators[l], m.leaf_mass_denominators[l]};
      hi[n] = {o.outcome_uppers[k], o.leaf_transition_ids[k],
               m.leaf_mass_numerators[l], m.leaf_mass_denominators[l]};
      ++n;
    }
  if (n != m.leaf_count)
    return INVALID;
  double vl = 0, vu = 0, cl = 0, cu = 0;
  if (!quantile(lo, n, common, r->alpha_numerator, r->alpha_denominator, vl) ||
      !quantile(hi, n, common, r->alpha_numerator, r->alpha_denominator, vu) ||
      !cvar(lo, n, r->alpha_numerator, r->alpha_denominator, false, cl) ||
      !cvar(hi, n, r->alpha_numerator, r->alpha_denominator, true, cu) ||
      vl > vu || cl > cu)
    return INVALID;
  uint32_t tq = 5;
  if (g.quantity_kinds[tq] != WM_OUTCOME_TERMINAL_LOSS ||
      g.cost_directions[tq] != WM_COST_INCREASING ||
      g.expected_cost_lowers[tq] > g.expected_cost_uppers[tq] ||
      cl < g.expected_cost_lowers[tq] || cu < g.expected_cost_uppers[tq])
    return INVALID;
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 91;
  c.accepted = 1;
  c.status = WM_EXACT_CVAR_VALID;
  c.valid = 1;
  c.risk_revision = r->risk_revision;
  c.leaf_count = n;
  c.quantity_kind = WM_OUTCOME_TERMINAL_LOSS;
  c.risk_evidence_hash = r->risk_evidence_hash;
  c.risk_id = r->risk_id;
  c.risk_provenance_hash = r->risk_provenance_hash;
  c.alpha_numerator = r->alpha_numerator;
  c.alpha_denominator = r->alpha_denominator;
  c.measure_id = m.measure_id;
  c.outcome_id = o.outcome_id;
  c.aggregation_id = g.aggregation_id;
  c.tree_id = m.tree_id;
  c.measure_identity = mi;
  c.outcome_identity = oi;
  c.aggregation_identity = gi;
  c.var_lower = vl;
  c.var_upper = vu;
  c.cvar_lower = cl;
  c.cvar_upper = cu;
  c.expected_loss_lower = g.expected_cost_lowers[tq];
  c.expected_loss_upper = g.expected_cost_uppers[tq];
  wm_exact_cvar_terminal_loss_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 91;
  s.status = 1;
  s.accepted = 1;
  s.valid = 1;
  s.proposal_only = 1;
  s.leaf_count = n;
  s.risk_id = c.risk_id;
  s.alpha_numerator = c.alpha_numerator;
  s.alpha_denominator = c.alpha_denominator;
  s.tree_id = c.tree_id;
  *out = c;
  *sum = s;
  return 0;
}
