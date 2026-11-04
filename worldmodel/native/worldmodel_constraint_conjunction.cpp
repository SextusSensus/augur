#include "worldmodel_constraint_conjunction.h"
#include <algorithm>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
thread_local wm_interval_margin_query_certificate query_scratch;
thread_local wm_constraint_conjunction_certificate certificate_scratch;
} // namespace
extern "C" uint32_t wm_conjoin_margin_results(
    const wm_interval_margin_result *results, uint32_t result_count,
    const wm_constraint_conjunction_item *items, uint32_t item_count,
    uint64_t evidence, wm_constraint_conjunction_certificate *out) {
  if (!results || !items || !out || !evidence || !result_count ||
      result_count > WM_MAX_TAYLOR_TIME_CELLS || !item_count ||
      item_count > WM_MAX_CONJUNCTIVE_CONSTRAINTS ||
      ov(results, sizeof(*results) * result_count, out, sizeof(*out)) ||
      ov(items, sizeof(*items) * item_count, out, sizeof(*out)))
    return results && items && out &&
                   (ov(results, sizeof(*results) * result_count, out,
                       sizeof(*out)) ||
                    ov(items, sizeof(*items) * item_count, out, sizeof(*out)))
               ? ALIAS
               : INVALID;
  wm_constraint_conjunction_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 49;
  c.accepted = 1;
  c.item_count = item_count;
  c.conjunction_evidence_hash = evidence;
  bool violated = false, missing = false, indeterminate = false,
       geometric = false;
  for (uint32_t a = 0; a < item_count; ++a) {
    const auto &item = items[a];
    if (item.struct_size != sizeof(item) || item.abi_version != 49 ||
        !item.constraint_id || item.result_index >= result_count)
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (items[b].constraint_id == item.constraint_id ||
          items[b].result_index == item.result_index)
        return INVALID;
    const auto &z = results[item.result_index];
    if (z.struct_size != sizeof(z) || z.abi_version != 48 || !z.state_id ||
        z.outcome < 1 || z.outcome > 4)
      return INVALID;
    if (a == 0) {
      c.state_id = z.state_id;
      c.partition_id = z.partition_id;
      c.sensor_id = z.sensor_id;
      c.contact_id = z.contact_id;
      c.provenance_hash = z.provenance_hash;
    } else if (c.state_id != z.state_id || c.partition_id != z.partition_id ||
               c.sensor_id != z.sensor_id || c.contact_id != z.contact_id ||
               c.provenance_hash != z.provenance_hash)
      return INVALID;
    c.constraint_ids[a] = item.constraint_id;
    if (z.source_status == WM_TRANSITION_STATUS_GEOMETRIC_ONLY ||
        z.semantic_loss)
      geometric = true;
    else if (z.source_status != WM_TRANSITION_STATUS_EXACT &&
             z.source_status != WM_TRANSITION_STATUS_NO_TRANSITION)
      return INVALID;
    if (z.outcome == WM_MARGIN_DEFINITELY_VIOLATED)
      violated = true;
    else if (z.outcome == WM_MARGIN_NO_QUERY) {
      missing = true;
      c.missing_constraint_ids[c.missing_count++] = item.constraint_id;
    } else if (z.outcome == WM_MARGIN_INDETERMINATE)
      indeterminate = true;
  }
  std::sort(c.constraint_ids, c.constraint_ids + c.item_count);
  std::sort(c.missing_constraint_ids,
            c.missing_constraint_ids + c.missing_count);
  c.source_status = geometric ? WM_TRANSITION_STATUS_GEOMETRIC_ONLY
                              : WM_TRANSITION_STATUS_EXACT;
  c.semantic_loss = geometric;
  c.outcome = violated
                  ? WM_CONJUNCTION_VIOLATED
                  : (missing ? WM_CONJUNCTION_NO_DECISION
                             : (indeterminate ? WM_CONJUNCTION_INDETERMINATE
                                              : WM_CONJUNCTION_SATISFIED));
  *out = c;
  return 0;
}
extern "C" uint32_t
wm_conjoin_interval_constraints(const wm_constraint_conjunction_request *r,
                                const wm_constraint_conjunction_inputs *i,
                                wm_constraint_conjunction_certificate *out,
                                wm_compliant_contact_input *fused, uint32_t cap,
                                wm_constraint_conjunction_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->query_request ||
      !i->query_inputs || !i->query_certificate || !i->items)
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
      alias(r->query_request, sizeof(*r->query_request)) ||
      alias(i->query_inputs, sizeof(*i->query_inputs)) ||
      alias(i->query_certificate, sizeof(*i->query_certificate)) ||
      alias(i->items, sizeof(*i->items) * i->item_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 49 ||
      r->proposal_only != 1 || !r->conjunction_evidence_hash ||
      i->struct_size != sizeof(*i) || i->abi_version != 49 || !i->item_count ||
      i->item_count > WM_MAX_CONJUNCTIVE_CONSTRAINTS)
    return INVALID;
  auto &base = query_scratch;
  std::memset(&base, 0, sizeof(base));
  wm_interval_margin_query_summary bs{};
  wm_compliant_contact_input temp[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t rc = wm_query_interval_margins(r->query_request, i->query_inputs,
                                          &base, temp, cap, &bs);
  if (rc || std::memcmp(&base, i->query_certificate, sizeof(base)))
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 49;
  c.accepted = base.accepted;
  c.item_count = i->item_count;
  c.conjunction_evidence_hash = r->conjunction_evidence_hash;
  c.queries = base;
  bool violated = false, missing = false, indeterminate = false,
       geometric = false;
  for (uint32_t a = 0; a < i->item_count; ++a) {
    const auto &item = i->items[a];
    if (item.struct_size != sizeof(item) || item.abi_version != 49 ||
        !item.constraint_id || item.result_index >= base.result_count)
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->items[b].constraint_id == item.constraint_id ||
          i->items[b].result_index == item.result_index)
        return INVALID;
    const auto &z = base.results[item.result_index];
    if (!z.state_id || z.outcome < 1 || z.outcome > 4)
      return INVALID;
    if (a == 0) {
      c.state_id = z.state_id;
      c.partition_id = z.partition_id;
      c.sensor_id = z.sensor_id;
      c.contact_id = z.contact_id;
      c.provenance_hash = z.provenance_hash;
    } else if (c.state_id != z.state_id || c.partition_id != z.partition_id ||
               c.sensor_id != z.sensor_id || c.contact_id != z.contact_id ||
               c.provenance_hash != z.provenance_hash)
      return INVALID;
    c.constraint_ids[a] = item.constraint_id;
    if (z.source_status == WM_TRANSITION_STATUS_GEOMETRIC_ONLY ||
        z.semantic_loss)
      geometric = true;
    else if (z.source_status != WM_TRANSITION_STATUS_EXACT &&
             z.source_status != WM_TRANSITION_STATUS_NO_TRANSITION)
      return INVALID;
    if (z.outcome == WM_MARGIN_DEFINITELY_VIOLATED)
      violated = true;
    else if (z.outcome == WM_MARGIN_NO_QUERY) {
      missing = true;
      c.missing_constraint_ids[c.missing_count++] = item.constraint_id;
    } else if (z.outcome == WM_MARGIN_INDETERMINATE)
      indeterminate = true;
  }
  std::sort(c.constraint_ids, c.constraint_ids + c.item_count);
  std::sort(c.missing_constraint_ids,
            c.missing_constraint_ids + c.missing_count);
  c.source_status = geometric ? WM_TRANSITION_STATUS_GEOMETRIC_ONLY
                              : WM_TRANSITION_STATUS_EXACT;
  c.semantic_loss = geometric;
  if (violated)
    c.outcome = WM_CONJUNCTION_VIOLATED;
  else if (missing)
    c.outcome = WM_CONJUNCTION_NO_DECISION;
  else if (indeterminate)
    c.outcome = WM_CONJUNCTION_INDETERMINATE;
  else
    c.outcome = WM_CONJUNCTION_SATISFIED;
  wm_constraint_conjunction_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 49;
  s.status = c.outcome;
  s.accepted = c.accepted;
  s.outcome = c.outcome;
  s.source_status = c.source_status;
  s.semantic_loss = c.semantic_loss;
  s.item_count = c.item_count;
  s.missing_count = c.missing_count;
  s.proposal_only = 1;
  s.conjunction_evidence_hash = c.conjunction_evidence_hash;
  s.state_id = c.state_id;
  *out = c;
  *sum = s;
  return 0;
}
