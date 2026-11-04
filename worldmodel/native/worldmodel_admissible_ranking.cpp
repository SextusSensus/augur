#include "worldmodel_admissible_ranking.h"
#include <algorithm>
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
bool has(const uint64_t *x, uint32_t n, uint64_t id) {
  for (uint32_t k = 0; k < n; ++k)
    if (x[k] == id)
      return true;
  return false;
}
} // namespace
extern "C" uint32_t
wm_rank_admissible_candidates(const wm_admissible_ranking_request *r,
                              const wm_admissible_ranking_inputs *i,
                              wm_admissible_ranking_certificate *out,
                              wm_admissible_ranking_summary *sum) {
  if (!r || !i || !out || !sum || !r->partition_request ||
      !i->partition_inputs || !i->partition_certificate ||
      (!i->scores && i->score_count))
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), r->partition_request,
         sizeof(*r->partition_request)) ||
      ov(out, sizeof(*out), i->partition_inputs,
         sizeof(*i->partition_inputs)) ||
      ov(out, sizeof(*out), i->partition_certificate,
         sizeof(*i->partition_certificate)) ||
      ov(out, sizeof(*out), i->scores, sizeof(*i->scores) * i->score_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 51 ||
      r->proposal_only != 1 || !r->cost_unit || !r->ranking_evidence_hash ||
      !r->objective_id || i->struct_size != sizeof(*i) ||
      i->abi_version != 51 || i->score_count > WM_MAX_PARTITION_CANDIDATES)
    return INVALID;
  wm_candidate_partition_certificate base{};
  wm_candidate_partition_summary ps{};
  uint32_t rc = wm_partition_candidates(r->partition_request,
                                        i->partition_inputs, &base, &ps);
  if (rc || std::memcmp(&base, i->partition_certificate, sizeof(base)))
    return INVALID;
  uint32_t needed =
      base.exact_admissible_count + base.geometric_admissible_count;
  if (i->score_count != needed)
    return INVALID;
  wm_admissible_ranking_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 51;
  c.accepted = base.accepted;
  c.exact_ranked_count = base.exact_admissible_count;
  c.geometric_ranked_count = base.geometric_admissible_count;
  c.cost_unit = r->cost_unit;
  c.ranking_evidence_hash = r->ranking_evidence_hash;
  c.objective_id = r->objective_id;
  c.action_space_id = base.action_space_id;
  c.provenance_hash = base.provenance_hash;
  c.partition = base;
  for (uint32_t a = 0; a < i->score_count; ++a) {
    const auto &z = i->scores[a];
    if (z.struct_size != sizeof(z) || z.abi_version != 51 ||
        z.cost_unit != r->cost_unit || !z.candidate_id ||
        z.objective_id != r->objective_id ||
        z.action_space_id != base.action_space_id ||
        z.provenance_hash != base.provenance_hash || !fin(z.cost))
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->scores[b].candidate_id == z.candidate_id)
        return INVALID;
    bool exact = has(base.exact_admissible_ids, base.exact_admissible_count,
                     z.candidate_id),
         geometric = has(base.geometric_admissible_ids,
                         base.geometric_admissible_count, z.candidate_id);
    if (exact == geometric)
      return INVALID;
    if (exact)
      c.exact_ranking[--c.exact_ranked_count] = {z.candidate_id, z.cost};
    else
      c.geometric_ranking[--c.geometric_ranked_count] = {z.candidate_id,
                                                         z.cost};
  }
  c.exact_ranked_count = base.exact_admissible_count;
  c.geometric_ranked_count = base.geometric_admissible_count;
  auto less = [](const wm_ranked_candidate &a, const wm_ranked_candidate &b) {
    return a.cost < b.cost ||
           (a.cost == b.cost && a.candidate_id < b.candidate_id);
  };
  std::sort(c.exact_ranking, c.exact_ranking + c.exact_ranked_count, less);
  std::sort(c.geometric_ranking, c.geometric_ranking + c.geometric_ranked_count,
            less);
  wm_admissible_ranking_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 51;
  s.accepted = c.accepted;
  s.exact_ranked_count = c.exact_ranked_count;
  s.geometric_ranked_count = c.geometric_ranked_count;
  s.proposal_only = 1;
  s.ranking_evidence_hash = c.ranking_evidence_hash;
  s.objective_id = c.objective_id;
  s.action_space_id = c.action_space_id;
  *out = c;
  *sum = s;
  return 0;
}
