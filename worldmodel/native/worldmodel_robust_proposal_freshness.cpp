#include "worldmodel_robust_proposal_freshness.h"

#include <cstddef>
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_robust_proposal_freshness_certificate cert_scratch;

bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}

bool valid_proposal(const wm_unique_robust_proposal_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 102 || c.accepted != 1 ||
      (c.status != WM_UNIQUE_ROBUST_PROPOSED &&
       c.status != WM_UNIQUE_ROBUST_ABSTAINED) ||
      !c.proposal_revision || c.candidate_count == 0 ||
      c.candidate_count > WM_MAX_ROBUST_FRONTIER_CANDIDATES ||
      c.admissible_count > c.candidate_count ||
      c.frontier_count > c.admissible_count || !c.chance_quantity_kind ||
      c.chance_quantity_kind > WM_LEAF_OUTCOME_QUANTITY_COUNT || c.reserved0 ||
      c.reserved1 || !c.proposal_evidence_hash || !c.proposal_id ||
      !c.proposal_provenance_hash || !c.frontier_id || !c.frontier_identity ||
      !c.frontier_provenance_hash || !c.objective_id ||
      !c.constraint_semantics_id || !c.embodiment_id || !c.action_space_id ||
      !c.clock_domain_id || !c.alpha_denominator ||
      c.alpha_numerator >= c.alpha_denominator)
    return false;
  if (c.status == WM_UNIQUE_ROBUST_PROPOSED)
    return c.proposed == 1 && c.abstained == 0 &&
           c.frontier_status == WM_ROBUST_FRONTIER_VALID &&
           c.frontier_count == 1 && c.candidate_id && c.context_identity;
  return c.proposed == 0 && c.abstained == 1 && c.frontier_count != 1 &&
         !c.candidate_id && !c.context_identity &&
         ((c.frontier_count == 0 &&
           c.frontier_status == WM_ROBUST_FRONTIER_EMPTY) ||
          (c.frontier_count > 1 &&
           c.frontier_status == WM_ROBUST_FRONTIER_VALID));
}
} // namespace

extern "C" uint32_t wm_bind_robust_proposal_freshness(
    const wm_robust_proposal_freshness_request *request,
    wm_robust_proposal_freshness_certificate *output,
    wm_robust_proposal_freshness_summary *summary) {
  if (!request || !output || !summary || !request->proposal)
    return INVALID;
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)) ||
      overlaps(output, sizeof(*output), request->proposal,
               sizeof(*request->proposal)) ||
      overlaps(summary, sizeof(*summary), request->proposal,
               sizeof(*request->proposal)))
    return ALIAS;
  if (request->struct_size != sizeof(*request) || request->abi_version != 103 ||
      request->proposal_only != 1 || !request->freshness_revision ||
      request->time_unit != WM_ROBUST_FRESHNESS_TIME_UNIT_TICK ||
      request->reserved0 || !request->freshness_evidence_hash ||
      !request->freshness_id || !request->freshness_provenance_hash ||
      !request->episode_id || !request->state_identity ||
      !request->observation_id || !request->observation_clock_domain_id ||
      !request->expected_proposal_identity ||
      request->evaluation_time < request->observation_time ||
      request->maximum_age >
          std::numeric_limits<uint64_t>::max() - request->observation_time ||
      !valid_proposal(*request->proposal))
    return INVALID;
  const auto &p = *request->proposal;
  const uint64_t identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&p), sizeof(p));
  if (!identity || identity != request->expected_proposal_identity)
    return INVALID;
  const uint64_t age = request->evaluation_time - request->observation_time;
  const bool clock_match =
      request->observation_clock_domain_id == p.clock_domain_id;
  const bool current =
      p.proposed == 1 && clock_match && age <= request->maximum_age;

  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 103;
  c.accepted = 1;
  c.status = current ? WM_ROBUST_PROPOSAL_CURRENT
                     : WM_ROBUST_PROPOSAL_STALE_OR_ABSTAINED;
  c.current = current ? 1U : 0U;
  c.abstained = current ? 0U : 1U;
  c.freshness_revision = request->freshness_revision;
  c.time_unit = request->time_unit;
  c.clock_match = clock_match ? 1U : 0U;
  c.upstream_proposed = p.proposed;
  c.freshness_evidence_hash = request->freshness_evidence_hash;
  c.freshness_id = request->freshness_id;
  c.freshness_provenance_hash = request->freshness_provenance_hash;
  c.episode_id = request->episode_id;
  c.state_identity = request->state_identity;
  c.observation_id = request->observation_id;
  c.observation_clock_domain_id = request->observation_clock_domain_id;
  c.observation_time = request->observation_time;
  c.evaluation_time = request->evaluation_time;
  c.maximum_age = request->maximum_age;
  c.age = age;
  c.proposal_identity = identity;
  c.proposal_id = p.proposal_id;
  c.context_identity = p.context_identity;
  c.objective_id = p.objective_id;
  c.constraint_semantics_id = p.constraint_semantics_id;
  c.embodiment_id = p.embodiment_id;
  c.action_space_id = p.action_space_id;
  c.proposal_clock_domain_id = p.clock_domain_id;
  c.proposal = p;
  if (current)
    c.candidate_id = p.candidate_id;

  wm_robust_proposal_freshness_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 103;
  s.status = c.status;
  s.accepted = 1;
  s.current = c.current;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.time_unit = c.time_unit;
  s.clock_match = c.clock_match;
  s.upstream_proposed = c.upstream_proposed;
  s.freshness_id = c.freshness_id;
  s.episode_id = c.episode_id;
  s.state_identity = c.state_identity;
  s.observation_id = c.observation_id;
  s.observation_clock_domain_id = c.observation_clock_domain_id;
  s.age = c.age;
  s.candidate_id = c.candidate_id;
  *output = c;
  *summary = s;
  return 0;
}
