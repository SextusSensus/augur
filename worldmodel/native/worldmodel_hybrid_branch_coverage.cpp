#include "worldmodel_hybrid_branch_coverage.h"
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
thread_local wm_hybrid_mode_reset_certificate transition_scratch;
thread_local wm_hybrid_branch_coverage_certificate certificate_scratch;
} // namespace
extern "C" uint32_t
wm_validate_hybrid_branch_coverage(const wm_hybrid_branch_coverage_request *r,
                                   const wm_hybrid_branch_coverage_inputs *i,
                                   wm_hybrid_branch_coverage_certificate *out,
                                   wm_hybrid_branch_coverage_summary *sum) {
  if (!r || !i || !out || !sum || !i->components)
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), i->components,
         sizeof(*i->components) * i->component_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 66 ||
      r->proposal_only != 1 || !r->coverage_revision || !r->branch_count ||
      r->branch_count > WM_MAX_HYBRID_BRANCHES || !r->coverage_evidence_hash ||
      !r->branch_family_id || !r->coverage_provenance_hash ||
      !r->guard_coordinate_id || !r->clock_domain_id || !r->event_sample_id ||
      !r->event_time || !r->embodiment_id || !r->state_sample_id ||
      !r->source_mode_id || !std::isfinite(r->domain_lower) ||
      !std::isfinite(r->domain_upper) || r->domain_lower > r->domain_upper ||
      i->struct_size != sizeof(*i) || i->abi_version != 66 ||
      i->component_count != r->branch_count)
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 66;
  c.accepted = 1;
  c.coverage_revision = r->coverage_revision;
  c.branch_count = r->branch_count;
  c.coverage_evidence_hash = r->coverage_evidence_hash;
  c.branch_family_id = r->branch_family_id;
  c.coverage_provenance_hash = r->coverage_provenance_hash;
  c.guard_coordinate_id = r->guard_coordinate_id;
  c.clock_domain_id = r->clock_domain_id;
  c.event_sample_id = r->event_sample_id;
  c.event_time = r->event_time;
  c.embodiment_id = r->embodiment_id;
  c.state_sample_id = r->state_sample_id;
  c.source_mode_id = r->source_mode_id;
  c.domain_lower = r->domain_lower;
  c.domain_upper = r->domain_upper;
  c.covered_lower = r->domain_lower;
  c.covered_upper = r->domain_lower;
  bool components_valid = true, overlap = false;
  for (uint32_t k = 0; k < r->branch_count; ++k) {
    const auto &x = i->components[k];
    if (!x.request || !x.inputs || !x.certificate || !x.guard_id ||
        !std::isfinite(x.guard_lower) || !std::isfinite(x.guard_upper) ||
        x.guard_lower > x.guard_upper)
      return INVALID;
    auto &t = transition_scratch;
    std::memset(&t, 0, sizeof(t));
    wm_hybrid_mode_reset_summary s{};
    uint32_t rc = wm_validate_hybrid_mode_reset(x.request, x.inputs, &t, &s);
    if (rc || std::memcmp(&t, x.certificate, sizeof(t)))
      return INVALID;
    if (t.clock_domain_id != r->clock_domain_id ||
        t.event_sample_id != r->event_sample_id ||
        t.event_time != r->event_time || t.embodiment_id != r->embodiment_id ||
        t.state_sample_id != r->state_sample_id ||
        t.source_mode_id != r->source_mode_id)
      return INVALID;
    const uint64_t candidate = t.source.candidate_id,
                   space = t.source.action_space_id;
    if (!candidate || !space || t.target.candidate_id != candidate ||
        t.target.action_space_id != space)
      return INVALID;
    if (k == 0) {
      c.candidate_id = candidate;
      c.action_space_id = space;
    } else if (candidate != c.candidate_id || space != c.action_space_id ||
               std::memcmp(&c.transitions[0].source, &t.source,
                           sizeof(t.source)))
      return INVALID;
    for (uint32_t q = 0; q < k; ++q) {
      if (c.guard_ids[q] == x.guard_id ||
          c.transition_ids[q] == t.transition_id ||
          c.target_modes[q] == t.target_mode_id)
        return INVALID;
      const double lo = std::max(std::max(c.guard_lowers[q], x.guard_lower),
                                 r->domain_lower),
                   hi = std::min(std::min(c.guard_uppers[q], x.guard_upper),
                                 r->domain_upper);
      if (lo < hi) {
        overlap = true;
        ++c.overlap_pair_count;
      }
    }
    c.accepted &= t.accepted;
    if (!t.valid)
      components_valid = false;
    c.guard_ids[k] = x.guard_id;
    c.transition_ids[k] = t.transition_id;
    c.target_modes[k] = t.target_mode_id;
    c.guard_lowers[k] = x.guard_lower;
    c.guard_uppers[k] = x.guard_upper;
    c.transitions[k] = t;
  }
  bool covered = false;
  double frontier = r->domain_lower;
  if (r->domain_lower == r->domain_upper) {
    for (uint32_t k = 0; k < r->branch_count; ++k)
      if (c.guard_lowers[k] <= frontier && c.guard_uppers[k] >= frontier) {
        covered = true;
        break;
      }
  } else {
    for (uint32_t step = 0;
         step < r->branch_count && frontier < r->domain_upper; ++step) {
      bool found = false;
      double next = frontier;
      for (uint32_t k = 0; k < r->branch_count; ++k)
        if (c.guard_lowers[k] <= frontier && c.guard_uppers[k] >= frontier &&
            c.guard_uppers[k] > next) {
          next = c.guard_uppers[k];
          found = true;
        }
      if (!found)
        break;
      frontier = next;
    }
    covered = frontier >= r->domain_upper;
  }
  c.covered_upper = std::min(frontier, r->domain_upper);
  if (!covered)
    c.coverage_class = WM_HYBRID_GUARDS_UNCOVERED;
  else
    c.coverage_class =
        overlap ? WM_HYBRID_GUARDS_OVERLAPPING : WM_HYBRID_GUARDS_DISJOINT;
  wm_hybrid_branch_coverage_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 66;
  s.accepted = c.accepted;
  s.proposal_only = 1;
  s.coverage_revision = c.coverage_revision;
  s.branch_count = c.branch_count;
  s.coverage_class = c.coverage_class;
  s.overlap_pair_count = c.overlap_pair_count;
  s.coverage_evidence_hash = c.coverage_evidence_hash;
  s.branch_family_id = c.branch_family_id;
  s.guard_coordinate_id = c.guard_coordinate_id;
  s.source_mode_id = c.source_mode_id;
  s.candidate_id = c.candidate_id;
  s.action_space_id = c.action_space_id;
  s.domain_lower = c.domain_lower;
  s.domain_upper = c.domain_upper;
  s.covered_lower = c.covered_lower;
  s.covered_upper = c.covered_upper;
  if (covered && components_valid) {
    c.status = WM_HYBRID_BRANCH_VALID;
    c.valid = 1;
    s.status = c.status;
    s.valid = 1;
  } else {
    c.status = WM_HYBRID_BRANCH_ABSTAINED;
    c.abstained = 1;
    c.candidate_id = 0;
    s.status = c.status;
    s.abstained = 1;
    s.candidate_id = 0;
  }
  *out = c;
  *sum = s;
  return 0;
}
