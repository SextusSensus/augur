#include "worldmodel_exact_recommendation.h"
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
thread_local wm_admissible_ranking_certificate ranking_scratch;
thread_local wm_exact_recommendation_certificate certificate_scratch;
} // namespace
extern "C" uint32_t
wm_recommend_exact_candidate(const wm_exact_recommendation_request *r,
                             const wm_exact_recommendation_inputs *i,
                             wm_exact_recommendation_certificate *out,
                             wm_exact_recommendation_summary *sum) {
  if (!r || !i || !out || !sum || !r->ranking_request || !i->ranking_inputs ||
      !i->ranking_certificate)
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), r->ranking_request, sizeof(*r->ranking_request)) ||
      ov(out, sizeof(*out), i->ranking_inputs, sizeof(*i->ranking_inputs)) ||
      ov(out, sizeof(*out), i->ranking_certificate,
         sizeof(*i->ranking_certificate)))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 52 ||
      r->proposal_only != 1 || !r->recommendation_evidence_hash ||
      i->struct_size != sizeof(*i) || i->abi_version != 52)
    return INVALID;
  auto &base = ranking_scratch;
  std::memset(&base, 0, sizeof(base));
  wm_admissible_ranking_summary rs{};
  uint32_t rc = wm_rank_admissible_candidates(r->ranking_request,
                                              i->ranking_inputs, &base, &rs);
  if (rc || std::memcmp(&base, i->ranking_certificate, sizeof(base)))
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 52;
  c.accepted = base.accepted;
  c.recommendation_evidence_hash = r->recommendation_evidence_hash;
  c.objective_id = base.objective_id;
  c.action_space_id = base.action_space_id;
  c.provenance_hash = base.provenance_hash;
  c.cost_unit = base.cost_unit;
  c.ranking = base;
  wm_exact_recommendation_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 52;
  s.accepted = c.accepted;
  s.proposal_only = 1;
  s.recommendation_evidence_hash = c.recommendation_evidence_hash;
  s.objective_id = c.objective_id;
  s.action_space_id = c.action_space_id;
  if (base.exact_ranked_count) {
    const auto &z = base.exact_ranking[0];
    if (!z.candidate_id || !fin(z.cost))
      return INVALID;
    c.status = WM_RECOMMENDATION_RECOMMENDED;
    c.recommended = 1;
    c.candidate_id = z.candidate_id;
    c.cost = z.cost;
    s.status = c.status;
    s.recommended = 1;
    s.candidate_id = z.candidate_id;
  } else {
    c.status = WM_RECOMMENDATION_ABSTAINED;
    c.abstained = 1;
    s.status = c.status;
    s.abstained = 1;
  }
  *out = c;
  *sum = s;
  return 0;
}
