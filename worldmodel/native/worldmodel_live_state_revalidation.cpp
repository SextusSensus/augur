#include "worldmodel_live_state_revalidation.h"
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
thread_local wm_fresh_recommendation_certificate fresh_scratch;
thread_local wm_live_state_revalidation_certificate certificate_scratch;
} // namespace
extern "C" uint32_t
wm_revalidate_live_state(const wm_live_state_revalidation_request *r,
                         const wm_live_state_revalidation_inputs *i,
                         wm_live_state_revalidation_certificate *out,
                         wm_live_state_revalidation_summary *sum) {
  if (!r || !i || !out || !sum || !r->fresh_request || !i->fresh_inputs ||
      !i->fresh_certificate)
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), r->fresh_request, sizeof(*r->fresh_request)) ||
      ov(out, sizeof(*out), i->fresh_inputs, sizeof(*i->fresh_inputs)) ||
      ov(out, sizeof(*out), i->fresh_certificate,
         sizeof(*i->fresh_certificate)))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 54 ||
      r->proposal_only != 1 || !r->revalidation_evidence_hash ||
      !r->sample_id || !r->episode_id || !r->state_hash || !r->observation_id ||
      !r->clock_domain_id || i->struct_size != sizeof(*i) ||
      i->abi_version != 54)
    return INVALID;
  auto &base = fresh_scratch;
  std::memset(&base, 0, sizeof(base));
  wm_fresh_recommendation_summary fs{};
  uint32_t rc = wm_bind_fresh_recommendation(r->fresh_request, i->fresh_inputs,
                                             &base, &fs);
  if (rc || std::memcmp(&base, i->fresh_certificate, sizeof(base)))
    return INVALID;
  if (r->clock_domain_id != base.clock_domain_id)
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 54;
  c.accepted = base.accepted;
  c.revalidation_evidence_hash = r->revalidation_evidence_hash;
  c.sample_id = r->sample_id;
  c.episode_id = r->episode_id;
  c.state_hash = r->state_hash;
  c.observation_id = r->observation_id;
  c.clock_domain_id = r->clock_domain_id;
  c.sample_time = r->sample_time;
  c.episode_match = r->episode_id == base.episode_id;
  c.state_match = r->state_hash == base.state_hash;
  c.observation_nondecreasing = r->observation_id >= base.observation_id;
  c.time_match = r->sample_time == base.evaluation_time;
  c.objective_id = base.objective_id;
  c.action_space_id = base.action_space_id;
  c.provenance_hash = base.provenance_hash;
  c.fresh = base;
  wm_live_state_revalidation_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 54;
  s.accepted = c.accepted;
  s.proposal_only = 1;
  s.episode_match = c.episode_match;
  s.state_match = c.state_match;
  s.observation_nondecreasing = c.observation_nondecreasing;
  s.time_match = c.time_match;
  s.revalidation_evidence_hash = c.revalidation_evidence_hash;
  s.sample_id = c.sample_id;
  s.episode_id = c.episode_id;
  s.state_hash = c.state_hash;
  s.observation_id = c.observation_id;
  s.clock_domain_id = c.clock_domain_id;
  s.sample_time = c.sample_time;
  s.objective_id = c.objective_id;
  s.action_space_id = c.action_space_id;
  if (base.current && c.episode_match && c.state_match &&
      c.observation_nondecreasing && c.time_match) {
    c.status = WM_LIVE_STATE_REVALIDATED;
    c.revalidated = 1;
    c.candidate_id = base.candidate_id;
    s.status = c.status;
    s.revalidated = 1;
    s.candidate_id = c.candidate_id;
  } else {
    c.status = WM_LIVE_STATE_ABSTAINED;
    c.abstained = 1;
    s.status = c.status;
    s.abstained = 1;
  }
  *out = c;
  *sum = s;
  return 0;
}
