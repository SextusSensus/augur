#include "worldmodel_hybrid_sequence.h"
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
thread_local wm_hybrid_mode_reset_certificate transition_scratch;
thread_local wm_hybrid_sequence_certificate certificate_scratch;
} // namespace
extern "C" uint32_t wm_validate_hybrid_sequence(
    const wm_hybrid_sequence_request *r, const wm_hybrid_sequence_inputs *i,
    wm_hybrid_sequence_certificate *out, wm_hybrid_sequence_summary *sum) {
  if (!r || !i || !out || !sum || !i->components)
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), i->components,
         sizeof(*i->components) * i->component_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 65 ||
      r->proposal_only != 1 || !r->sequence_revision ||
      (r->cycle_policy != WM_HYBRID_POLICY_ACYCLIC &&
       r->cycle_policy != WM_HYBRID_POLICY_CYCLES_ALLOWED) ||
      !r->transition_count || r->transition_count > WM_MAX_HYBRID_TRANSITIONS ||
      !r->sequence_evidence_hash || !r->sequence_id ||
      !r->sequence_provenance_hash || !r->clock_domain_id ||
      !r->embodiment_id || !r->state_sample_id || !r->maximum_horizon ||
      i->struct_size != sizeof(*i) || i->abi_version != 65 ||
      i->component_count != r->transition_count)
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 65;
  c.accepted = 1;
  c.sequence_revision = r->sequence_revision;
  c.cycle_policy = r->cycle_policy;
  c.transition_count = r->transition_count;
  c.sequence_evidence_hash = r->sequence_evidence_hash;
  c.sequence_id = r->sequence_id;
  c.sequence_provenance_hash = r->sequence_provenance_hash;
  c.clock_domain_id = r->clock_domain_id;
  c.embodiment_id = r->embodiment_id;
  c.state_sample_id = r->state_sample_id;
  bool valid = true;
  for (uint32_t k = 0; k < r->transition_count; ++k) {
    const auto &x = i->components[k];
    if (!x.request || !x.inputs || !x.certificate)
      return INVALID;
    auto &t = transition_scratch;
    std::memset(&t, 0, sizeof(t));
    wm_hybrid_mode_reset_summary hs{};
    uint32_t rc = wm_validate_hybrid_mode_reset(x.request, x.inputs, &t, &hs);
    if (rc || std::memcmp(&t, x.certificate, sizeof(t)))
      return INVALID;
    if (t.clock_domain_id != r->clock_domain_id ||
        t.embodiment_id != r->embodiment_id ||
        t.state_sample_id != r->state_sample_id)
      return INVALID;
    const uint64_t candidate = t.source.candidate_id,
                   action_space = t.source.action_space_id;
    if (!candidate || !action_space || t.target.candidate_id != candidate ||
        t.target.action_space_id != action_space)
      return INVALID;
    if (k == 0) {
      c.candidate_id = candidate;
      c.action_space_id = action_space;
      c.first_event_time = t.event_time;
    } else {
      const auto &prev = c.transitions[k - 1];
      if (t.event_time <= prev.event_time || candidate != c.candidate_id ||
          action_space != c.action_space_id ||
          t.source_mode_id != prev.target_mode_id ||
          std::memcmp(&prev.target, &t.source, sizeof(prev.target)))
        return INVALID;
    }
    for (uint32_t q = 0; q < k; ++q)
      if (c.transition_ids[q] == t.transition_id ||
          i->components[q].request->event_sample_id == t.event_sample_id)
        return INVALID;
    if (r->cycle_policy == WM_HYBRID_POLICY_ACYCLIC) {
      for (uint32_t q = 0; q <= k; ++q) {
        uint64_t seen = q == 0 ? c.source_modes[0] : c.target_modes[q - 1];
        if (seen && t.target_mode_id == seen)
          return INVALID;
      }
    }
    c.accepted &= t.accepted;
    c.transition_ids[k] = t.transition_id;
    c.source_modes[k] = t.source_mode_id;
    c.target_modes[k] = t.target_mode_id;
    c.event_times[k] = t.event_time;
    c.transitions[k] = t;
    if (!t.valid)
      valid = false;
  }
  c.last_event_time = c.event_times[r->transition_count - 1];
  c.total_horizon = c.last_event_time - c.first_event_time;
  if (c.total_horizon > r->maximum_horizon)
    return INVALID;
  wm_hybrid_sequence_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 65;
  s.accepted = c.accepted;
  s.proposal_only = 1;
  s.sequence_revision = c.sequence_revision;
  s.cycle_policy = c.cycle_policy;
  s.transition_count = c.transition_count;
  s.sequence_evidence_hash = c.sequence_evidence_hash;
  s.sequence_id = c.sequence_id;
  s.clock_domain_id = c.clock_domain_id;
  s.embodiment_id = c.embodiment_id;
  s.state_sample_id = c.state_sample_id;
  s.candidate_id = c.candidate_id;
  s.action_space_id = c.action_space_id;
  s.first_event_time = c.first_event_time;
  s.last_event_time = c.last_event_time;
  s.total_horizon = c.total_horizon;
  if (valid) {
    c.status = WM_HYBRID_SEQUENCE_VALID;
    c.valid = 1;
    s.status = c.status;
    s.valid = 1;
  } else {
    c.status = WM_HYBRID_SEQUENCE_ABSTAINED;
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
