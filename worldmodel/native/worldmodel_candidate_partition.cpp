#include "worldmodel_candidate_partition.h"
#include <algorithm>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
} // namespace
extern "C" uint32_t
wm_partition_candidates(const wm_candidate_partition_request *r,
                        const wm_candidate_partition_inputs *i,
                        wm_candidate_partition_certificate *out,
                        wm_candidate_partition_summary *sum) {
  if (!r || !i || !out || !sum || !i->records)
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), i->records,
         sizeof(*i->records) * i->record_count) ||
      ov(sum, sizeof(*sum), r, sizeof(*r)) ||
      ov(sum, sizeof(*sum), i, sizeof(*i)) ||
      ov(sum, sizeof(*sum), i->records, sizeof(*i->records) * i->record_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 50 ||
      r->proposal_only != 1 || !r->partition_evidence_hash ||
      i->struct_size != sizeof(*i) || i->abi_version != 50 ||
      !i->record_count || i->record_count > WM_MAX_PARTITION_CANDIDATES)
    return INVALID;
  wm_candidate_partition_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 50;
  c.accepted = 1;
  c.candidate_count = i->record_count;
  c.partition_evidence_hash = r->partition_evidence_hash;
  for (uint32_t a = 0; a < i->record_count; ++a) {
    const auto &z = i->records[a];
    if (z.struct_size != sizeof(z) || z.abi_version != 50 || !z.candidate_id ||
        !z.action_space_id || !z.provenance_hash || !z.conjunction)
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->records[b].candidate_id == z.candidate_id)
        return INVALID;
    if (a == 0) {
      c.action_space_id = z.action_space_id;
      c.provenance_hash = z.provenance_hash;
    } else if (c.action_space_id != z.action_space_id ||
               c.provenance_hash != z.provenance_hash)
      return INVALID;
    const auto &q = *z.conjunction;
    if (q.struct_size != sizeof(q) || q.abi_version != 49 || !q.accepted ||
        !q.conjunction_evidence_hash || q.outcome < 1 || q.outcome > 4)
      return INVALID;
    if (q.outcome == WM_CONJUNCTION_SATISFIED) {
      if (q.source_status == WM_TRANSITION_STATUS_EXACT && !q.semantic_loss)
        c.exact_admissible_ids[c.exact_admissible_count++] = z.candidate_id;
      else if (q.source_status == WM_TRANSITION_STATUS_GEOMETRIC_ONLY &&
               q.semantic_loss)
        c.geometric_admissible_ids[c.geometric_admissible_count++] =
            z.candidate_id;
      else
        return INVALID;
    } else if (q.outcome == WM_CONJUNCTION_VIOLATED)
      c.rejected_ids[c.rejected_count++] = z.candidate_id;
    else
      c.unresolved_ids[c.unresolved_count++] = z.candidate_id;
  }
  std::sort(c.exact_admissible_ids,
            c.exact_admissible_ids + c.exact_admissible_count);
  std::sort(c.geometric_admissible_ids,
            c.geometric_admissible_ids + c.geometric_admissible_count);
  std::sort(c.rejected_ids, c.rejected_ids + c.rejected_count);
  std::sort(c.unresolved_ids, c.unresolved_ids + c.unresolved_count);
  wm_candidate_partition_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 50;
  s.accepted = 1;
  s.candidate_count = c.candidate_count;
  s.exact_admissible_count = c.exact_admissible_count;
  s.geometric_admissible_count = c.geometric_admissible_count;
  s.rejected_count = c.rejected_count;
  s.unresolved_count = c.unresolved_count;
  s.proposal_only = 1;
  s.partition_evidence_hash = c.partition_evidence_hash;
  s.action_space_id = c.action_space_id;
  *out = c;
  *sum = s;
  return 0;
}
