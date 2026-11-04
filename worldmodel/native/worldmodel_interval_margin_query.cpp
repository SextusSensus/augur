#include "worldmodel_interval_margin_query.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
bool fin(double x) { return std::isfinite(x) != 0; }
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
thread_local wm_interval_materialization_certificate interval_scratch;
thread_local wm_interval_margin_query_certificate certificate_scratch;
} // namespace
extern "C" uint32_t
wm_query_interval_margins(const wm_interval_margin_query_request *r,
                          const wm_interval_margin_query_inputs *i,
                          wm_interval_margin_query_certificate *out,
                          wm_compliant_contact_input *fused, uint32_t cap,
                          wm_interval_margin_query_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->interval_request ||
      !i->interval_inputs || !i->interval_certificate || !i->queries)
    return INVALID;
  if (ov(out, sizeof(*out), fused, sizeof(*fused) * cap) ||
      ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(fused, sizeof(*fused) * cap, sum, sizeof(*sum)))
    return ALIAS;
  auto alias = [&](const void *x, size_t n) {
    return ov(out, sizeof(*out), x, n) ||
           ov(fused, sizeof(*fused) * cap, x, n) || ov(sum, sizeof(*sum), x, n);
  };
  if (alias(r, sizeof(*r)) || alias(i, sizeof(*i)) ||
      alias(r->interval_request, sizeof(*r->interval_request)) ||
      alias(i->interval_inputs, sizeof(*i->interval_inputs)) ||
      alias(i->interval_certificate, sizeof(*i->interval_certificate)) ||
      alias(i->queries, sizeof(*i->queries) * i->query_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 48 ||
      r->proposal_only != 1 || !r->query_evidence_hash ||
      i->struct_size != sizeof(*i) || i->abi_version != 48 || !i->query_count ||
      i->query_count > WM_MAX_TAYLOR_TIME_CELLS)
    return INVALID;
  auto &base = interval_scratch;
  std::memset(&base, 0, sizeof(base));
  wm_interval_materialization_summary bs{};
  wm_compliant_contact_input temp[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t rc = wm_materialize_semantic_intervals(
      r->interval_request, i->interval_inputs, &base, temp, cap, &bs);
  if (rc || std::memcmp(&base, i->interval_certificate, sizeof(base)))
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 48;
  c.accepted = base.accepted;
  c.result_count = i->query_count;
  c.query_evidence_hash = r->query_evidence_hash;
  c.intervals = base;
  wm_interval_margin_query_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 48;
  s.accepted = c.accepted;
  s.result_count = c.result_count;
  s.proposal_only = 1;
  s.query_evidence_hash = r->query_evidence_hash;
  for (uint32_t a = 0; a < i->query_count; ++a) {
    const auto &q = i->queries[a];
    if (q.struct_size != sizeof(q) || q.abi_version != 48 || !q.state_id ||
        !fin(q.required_lower_bound))
      return INVALID;
    int hit = -1;
    for (uint32_t k = 0; k < base.receipt_count; ++k)
      if (base.receipts[k].state_id == q.state_id) {
        if (hit >= 0)
          return INVALID;
        hit = (int)k;
      }
    if (hit < 0)
      return INVALID;
    const auto &x = base.receipts[hit];
    auto &z = c.results[a];
    z.struct_size = sizeof(z);
    z.abi_version = 48;
    z.source_status = x.status;
    z.semantic_loss = x.semantic_loss;
    z.coordinate_index = q.coordinate_index;
    z.state_id = x.state_id;
    z.partition_id = x.partition_id;
    z.sensor_id = x.sensor_id;
    z.contact_id = x.contact_id;
    z.provenance_hash = x.provenance_hash;
    z.required_lower_bound = q.required_lower_bound;
    if (x.status == WM_TRANSITION_STATUS_NO_TRANSITION) {
      z.outcome = WM_MARGIN_NO_QUERY;
      ++c.no_query_count;
      if (!c.limiting_state_id)
        c.limiting_state_id = x.state_id;
      continue;
    }
    if (q.coordinate_index >= x.dimension ||
        x.coordinate_units[q.coordinate_index] != q.expected_unit)
      return INVALID;
    const auto &m = x.coordinates[q.coordinate_index];
    if (!fin(m.lower) || !fin(m.upper) || m.lower > m.upper)
      return INVALID;
    z.coordinate_unit = q.expected_unit;
    z.lower = m.lower;
    z.upper = m.upper;
    if (m.lower >= q.required_lower_bound) {
      z.outcome = WM_MARGIN_DEFINITELY_SATISFIED;
      ++c.satisfied_count;
    } else if (m.upper < q.required_lower_bound) {
      z.outcome = WM_MARGIN_DEFINITELY_VIOLATED;
      ++c.violated_count;
      if (!c.limiting_state_id)
        c.limiting_state_id = x.state_id;
    } else {
      z.outcome = WM_MARGIN_INDETERMINATE;
      ++c.indeterminate_count;
      if (!c.limiting_state_id)
        c.limiting_state_id = x.state_id;
    }
  }
  s.satisfied_count = c.satisfied_count;
  s.violated_count = c.violated_count;
  s.indeterminate_count = c.indeterminate_count;
  s.no_query_count = c.no_query_count;
  s.limiting_state_id = c.limiting_state_id;
  s.status = c.no_query_count
                 ? 4
                 : (c.indeterminate_count ? 3 : (c.violated_count ? 2 : 1));
  *out = c;
  *sum = s;
  return 0;
}
