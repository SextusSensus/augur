#include "worldmodel_robust_live_state_revalidation.h"

#include <cstddef>
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_robust_live_state_revalidation_certificate cert_scratch;

bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}

bool valid_proposal(const wm_unique_robust_proposal_certificate &p) {
  if (p.struct_size != sizeof(p) || p.abi_version != 102 || p.accepted != 1 ||
      !p.proposal_revision || !p.candidate_count ||
      p.candidate_count > WM_MAX_ROBUST_FRONTIER_CANDIDATES ||
      p.admissible_count > p.candidate_count ||
      p.frontier_count > p.admissible_count || !p.chance_quantity_kind ||
      p.chance_quantity_kind > WM_LEAF_OUTCOME_QUANTITY_COUNT || p.reserved0 ||
      p.reserved1 || !p.proposal_evidence_hash || !p.proposal_id ||
      !p.proposal_provenance_hash || !p.frontier_id || !p.frontier_identity ||
      !p.frontier_provenance_hash || !p.objective_id ||
      !p.constraint_semantics_id || !p.embodiment_id || !p.action_space_id ||
      !p.clock_domain_id || !p.alpha_denominator ||
      p.alpha_numerator >= p.alpha_denominator)
    return false;
  if (p.status == WM_UNIQUE_ROBUST_PROPOSED)
    return p.proposed == 1 && !p.abstained &&
           p.frontier_status == WM_ROBUST_FRONTIER_VALID &&
           p.frontier_count == 1 && p.candidate_id && p.context_identity;
  if (p.status == WM_UNIQUE_ROBUST_ABSTAINED)
    return !p.proposed && p.abstained == 1 && p.frontier_count != 1 &&
           !p.candidate_id && !p.context_identity &&
           ((p.frontier_count == 0 &&
             p.frontier_status == WM_ROBUST_FRONTIER_EMPTY) ||
            (p.frontier_count > 1 &&
             p.frontier_status == WM_ROBUST_FRONTIER_VALID));
  return false;
}

bool valid_freshness(const wm_robust_proposal_freshness_certificate &f) {
  if (f.struct_size != sizeof(f) || f.abi_version != 103 || f.accepted != 1 ||
      (f.status != WM_ROBUST_PROPOSAL_CURRENT &&
       f.status != WM_ROBUST_PROPOSAL_STALE_OR_ABSTAINED) ||
      !f.freshness_revision ||
      f.time_unit != WM_ROBUST_FRESHNESS_TIME_UNIT_TICK || f.clock_match > 1 ||
      f.upstream_proposed > 1 || f.reserved0 || f.reserved1 ||
      !f.freshness_evidence_hash || !f.freshness_id ||
      !f.freshness_provenance_hash || !f.episode_id || !f.state_identity ||
      !f.observation_id || !f.observation_clock_domain_id ||
      f.evaluation_time < f.observation_time ||
      f.maximum_age >
          std::numeric_limits<uint64_t>::max() - f.observation_time ||
      f.age != f.evaluation_time - f.observation_time || !f.proposal_identity ||
      !f.proposal_id || !f.objective_id || !f.constraint_semantics_id ||
      !f.embodiment_id || !f.action_space_id || !f.proposal_clock_domain_id ||
      !valid_proposal(f.proposal))
    return false;
  const uint64_t proposal_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&f.proposal), sizeof(f.proposal));
  if (!proposal_identity || proposal_identity != f.proposal_identity ||
      f.proposal_id != f.proposal.proposal_id ||
      f.context_identity != f.proposal.context_identity ||
      f.objective_id != f.proposal.objective_id ||
      f.constraint_semantics_id != f.proposal.constraint_semantics_id ||
      f.embodiment_id != f.proposal.embodiment_id ||
      f.action_space_id != f.proposal.action_space_id ||
      f.proposal_clock_domain_id != f.proposal.clock_domain_id ||
      f.upstream_proposed != f.proposal.proposed ||
      f.clock_match !=
          (f.observation_clock_domain_id == f.proposal_clock_domain_id ? 1U
                                                                       : 0U))
    return false;
  const bool should_be_current =
      f.upstream_proposed && f.clock_match && f.age <= f.maximum_age;
  return should_be_current
             ? f.status == WM_ROBUST_PROPOSAL_CURRENT && f.current == 1 &&
                   !f.abstained && f.candidate_id == f.proposal.candidate_id
             : f.status == WM_ROBUST_PROPOSAL_STALE_OR_ABSTAINED &&
                   !f.current && f.abstained == 1 && !f.candidate_id;
}
} // namespace

extern "C" uint32_t wm_revalidate_robust_live_state(
    const wm_robust_live_state_revalidation_request *request,
    wm_robust_live_state_revalidation_certificate *output,
    wm_robust_live_state_revalidation_summary *summary) {
  if (!request || !output || !summary || !request->freshness)
    return INVALID;
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)) ||
      overlaps(output, sizeof(*output), request->freshness,
               sizeof(*request->freshness)) ||
      overlaps(summary, sizeof(*summary), request->freshness,
               sizeof(*request->freshness)))
    return ALIAS;
  if (request->struct_size != sizeof(*request) || request->abi_version != 104 ||
      request->proposal_only != 1 || !request->revalidation_revision ||
      request->reserved0 || request->reserved1 ||
      !request->revalidation_evidence_hash || !request->revalidation_id ||
      !request->revalidation_provenance_hash || !request->live_episode_id ||
      !request->live_state_identity || !request->live_observation_id ||
      request->live_observation_id == std::numeric_limits<uint64_t>::max() ||
      !request->live_clock_domain_id || !request->expected_freshness_identity ||
      !valid_freshness(*request->freshness))
    return INVALID;
  const auto &f = *request->freshness;
  const uint64_t identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&f), sizeof(f));
  if (!identity || identity != request->expected_freshness_identity)
    return INVALID;
  const bool episode = request->live_episode_id == f.episode_id;
  const bool state = request->live_state_identity == f.state_identity;
  const bool order = request->live_observation_id >= f.observation_id;
  const bool clock =
      request->live_clock_domain_id == f.observation_clock_domain_id;
  const bool time = request->live_sample_time == f.evaluation_time;
  const bool revalidated =
      f.current && episode && state && order && clock && time;

  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 104;
  c.accepted = 1;
  c.status = revalidated ? WM_ROBUST_LIVE_STATE_REVALIDATED
                         : WM_ROBUST_LIVE_STATE_ABSTAINED;
  c.revalidated = revalidated ? 1U : 0U;
  c.abstained = revalidated ? 0U : 1U;
  c.revalidation_revision = request->revalidation_revision;
  c.episode_match = episode ? 1U : 0U;
  c.state_match = state ? 1U : 0U;
  c.observation_nondecreasing = order ? 1U : 0U;
  c.clock_match = clock ? 1U : 0U;
  c.time_match = time ? 1U : 0U;
  c.upstream_current = f.current;
  c.revalidation_evidence_hash = request->revalidation_evidence_hash;
  c.revalidation_id = request->revalidation_id;
  c.revalidation_provenance_hash = request->revalidation_provenance_hash;
  c.live_episode_id = request->live_episode_id;
  c.live_state_identity = request->live_state_identity;
  c.live_observation_id = request->live_observation_id;
  c.live_clock_domain_id = request->live_clock_domain_id;
  c.live_sample_time = request->live_sample_time;
  c.freshness_identity = identity;
  c.freshness_id = f.freshness_id;
  c.context_identity = f.context_identity;
  c.objective_id = f.objective_id;
  c.constraint_semantics_id = f.constraint_semantics_id;
  c.embodiment_id = f.embodiment_id;
  c.action_space_id = f.action_space_id;
  c.freshness = f;
  if (revalidated)
    c.candidate_id = f.candidate_id;

  wm_robust_live_state_revalidation_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 104;
  s.status = c.status;
  s.accepted = 1;
  s.revalidated = c.revalidated;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.episode_match = c.episode_match;
  s.state_match = c.state_match;
  s.observation_nondecreasing = c.observation_nondecreasing;
  s.clock_match = c.clock_match;
  s.time_match = c.time_match;
  s.upstream_current = c.upstream_current;
  s.revalidation_id = c.revalidation_id;
  s.live_episode_id = c.live_episode_id;
  s.live_state_identity = c.live_state_identity;
  s.live_observation_id = c.live_observation_id;
  s.live_clock_domain_id = c.live_clock_domain_id;
  s.live_sample_time = c.live_sample_time;
  s.candidate_id = c.candidate_id;
  *output = c;
  *summary = s;
  return 0;
}
