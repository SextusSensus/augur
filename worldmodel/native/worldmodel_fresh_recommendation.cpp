#include "worldmodel_fresh_recommendation.h"
#include <cstddef>
#include <cstring>
#include <limits>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
thread_local wm_exact_recommendation_certificate recommendation_scratch;
thread_local wm_fresh_recommendation_certificate certificate_scratch;
} // namespace
extern "C" uint32_t
wm_bind_fresh_recommendation(const wm_fresh_recommendation_request *r,
                             const wm_fresh_recommendation_inputs *i,
                             wm_fresh_recommendation_certificate *out,
                             wm_fresh_recommendation_summary *sum) {
  if (!r || !i || !out || !sum || !r->recommendation_request ||
      !i->recommendation_inputs || !i->recommendation_certificate)
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), r->recommendation_request,
         sizeof(*r->recommendation_request)) ||
      ov(out, sizeof(*out), i->recommendation_inputs,
         sizeof(*i->recommendation_inputs)) ||
      ov(out, sizeof(*out), i->recommendation_certificate,
         sizeof(*i->recommendation_certificate)))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 53 ||
      r->proposal_only != 1 || r->time_unit != WM_FRESHNESS_TIME_UNIT_TICK ||
      !r->freshness_evidence_hash || !r->episode_id || !r->state_hash ||
      !r->observation_id || !r->clock_domain_id ||
      i->struct_size != sizeof(*i) || i->abi_version != 53)
    return INVALID;
  if (r->validity_horizon >
      std::numeric_limits<uint64_t>::max() - r->observation_time)
    return INVALID;
  auto &base = recommendation_scratch;
  std::memset(&base, 0, sizeof(base));
  wm_exact_recommendation_summary rs{};
  uint32_t rc = wm_recommend_exact_candidate(
      r->recommendation_request, i->recommendation_inputs, &base, &rs);
  if (rc || std::memcmp(&base, i->recommendation_certificate, sizeof(base)))
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 53;
  c.accepted = base.accepted;
  c.time_unit = r->time_unit;
  c.freshness_evidence_hash = r->freshness_evidence_hash;
  c.episode_id = r->episode_id;
  c.state_hash = r->state_hash;
  c.observation_id = r->observation_id;
  c.clock_domain_id = r->clock_domain_id;
  c.observation_time = r->observation_time;
  c.evaluation_time = r->evaluation_time;
  c.validity_horizon = r->validity_horizon;
  c.candidate_id = base.candidate_id;
  c.objective_id = base.objective_id;
  c.action_space_id = base.action_space_id;
  c.provenance_hash = base.provenance_hash;
  c.recommendation = base;
  bool in_window =
      r->evaluation_time >= r->observation_time &&
      (r->evaluation_time - r->observation_time) <= r->validity_horizon;
  if (r->evaluation_time >= r->observation_time)
    c.age = r->evaluation_time - r->observation_time;
  wm_fresh_recommendation_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 53;
  s.accepted = c.accepted;
  s.proposal_only = 1;
  s.time_unit = c.time_unit;
  s.freshness_evidence_hash = c.freshness_evidence_hash;
  s.episode_id = c.episode_id;
  s.state_hash = c.state_hash;
  s.observation_id = c.observation_id;
  s.clock_domain_id = c.clock_domain_id;
  s.observation_time = c.observation_time;
  s.evaluation_time = c.evaluation_time;
  s.validity_horizon = c.validity_horizon;
  s.age = c.age;
  s.objective_id = c.objective_id;
  s.action_space_id = c.action_space_id;
  if (base.recommended && in_window) {
    c.status = WM_FRESH_RECOMMENDATION_CURRENT;
    c.current = 1;
    s.status = c.status;
    s.current = 1;
    s.candidate_id = c.candidate_id;
  } else {
    c.status = WM_FRESH_RECOMMENDATION_ABSTAINED;
    c.abstained = 1;
    c.candidate_id = 0;
    s.status = c.status;
    s.abstained = 1;
  }
  *out = c;
  *sum = s;
  return 0;
}
