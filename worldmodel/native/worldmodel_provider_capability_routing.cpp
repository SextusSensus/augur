#include "worldmodel_provider_capability_routing.h"
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_provider_routing_certificate scratch;
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
void fill(const wm_provider_routing_certificate &c,
          wm_provider_routing_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 193;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.provider_count = c.provider_count;
  s.compatible_count = c.compatible_count;
  s.selected_count = c.selected_count;
  s.hard_filter_before_score = c.hard_filter_before_score;
  s.all_rejections_explained = c.all_rejections_explained;
  s.stable_tie_break = c.stable_tie_break;
  s.permutation_invariant = c.permutation_invariant;
  s.selected_binding_valid = c.selected_binding_valid;
  s.evaluation_id = c.evaluation_id;
  s.policy_id = c.policy_id;
  s.selected_provider_identity = c.selected_provider_identity;
  s.selected_bundle_identity = c.selected_bundle_identity;
  s.selected_score = c.selected_score;
}
} // namespace
extern "C" uint32_t
wm_route_provider_capabilities(const wm_provider_routing_request *r,
                               wm_provider_routing_certificate *out,
                               wm_provider_routing_summary *sum) {
  if (!r || !out || !sum || !r->recovery_epoch_certificate || !r->providers ||
      !r->task || !r->policy)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 193 ||
      r->proposal_only != 1 || !r->revision || !r->provider_count ||
      r->provider_count > 8 || !r->decision_capacity ||
      r->decision_capacity > 8 || r->reserved0 || r->reserved1 ||
      !r->evidence_hash || !r->evaluation_id || !r->provenance_hash)
    return INVALID;
  if (overlap(out, sizeof(*out), sum, sizeof(*sum)))
    return ALIAS;
  const void *inputs[] = {r, r->recovery_epoch_certificate, r->providers,
                          r->task, r->policy};
  const size_t sizes[] = {sizeof(*r), sizeof(*r->recovery_epoch_certificate),
                          sizeof(*r->providers) * r->provider_count,
                          sizeof(*r->task), sizeof(*r->policy)};
  for (size_t i = 0; i < 5; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(sum, sizeof(*sum), inputs[i], sizes[i]))
      return ALIAS;
  const auto &ec = *r->recovery_epoch_certificate;
  const auto &t = *r->task;
  const auto &p = *r->policy;
  const uint64_t expected[] = {r->expected_recovery_epoch_certificate_identity,
                               r->expected_catalog_identity,
                               r->expected_task_identity,
                               r->expected_policy_identity,
                               r->expected_router_identity,
                               r->expected_toolchain_identity,
                               r->expected_clock_identity,
                               r->expected_platform_identity};
  for (auto v : expected)
    if (!v)
      return INVALID;
  if (cid(&ec, sizeof(ec)) != expected[0] ||
      cid(r->providers, sizeof(*r->providers) * r->provider_count) !=
          expected[1] ||
      cid(&t, sizeof(t)) != expected[2] || cid(&p, sizeof(p)) != expected[3])
    return INVALID;
  if (ec.struct_size != sizeof(ec) || ec.abi_version != 192 || !ec.complete ||
      !ec.circuit_closed || !ec.host_survived)
    return INVALID;
  if (t.struct_size != sizeof(t) || t.abi_version != 193 ||
      t.proposal_only != 1 || !t.revision ||
      (t.target_class != 1 && t.target_class != 2) || !t.state_dimension ||
      !t.action_dimension || !t.memory_dimension || !t.numerical_mode ||
      !t.required_action_mode_mask || !t.min_recovery_level || t.reserved0 ||
      !t.task_id || !t.task_schema_identity || !t.max_latency_us ||
      !t.min_recovery_epoch || !t.sealing_identity)
    return INVALID;
  if (p.struct_size != sizeof(p) || p.abi_version != 193 ||
      p.proposal_only != 1 || !p.revision || p.available > 1 ||
      p.prefer_recovery != 1 || p.prefer_low_latency != 1 ||
      p.stable_identity_tie_break != 1 || p.explain_all_rejections != 1 ||
      p.network_access || p.device_access || p.actuator_access ||
      p.controller_access || p.hardware_access || p.execution_access ||
      p.reserved0 || p.reserved1 || p.reserved2 || !p.evidence_hash ||
      !p.policy_id || !p.provenance_hash || !p.sealing_identity ||
      !p.recovery_weight || !p.latency_weight ||
      p.recovery_weight > UINT64_C(1000000000) ||
      p.latency_weight > UINT64_C(1000000000) ||
      p.router_identity != expected[4] || p.toolchain_identity != expected[5] ||
      p.clock_identity != expected[6] || p.platform_identity != expected[7])
    return INVALID;
  std::array<uint32_t, 8> order{};
  for (uint32_t i = 0; i < r->provider_count; ++i)
    order[i] = i;
  for (uint32_t i = 0; i < r->provider_count; ++i) {
    const auto &d = r->providers[i];
    if (d.struct_size != sizeof(d) || d.abi_version != 193 ||
        d.proposal_only != 1 || !d.revision || d.available > 1 ||
        d.quarantined > 1 || d.circuit_open > 1 || d.stale > 1 ||
        !d.target_mask || (d.target_mask & ~UINT32_C(3)) ||
        !d.state_dimension || !d.action_dimension || !d.memory_dimension ||
        !d.numerical_mode || !d.action_mode_mask || !d.recovery_level ||
        d.reserved0 || !d.provider_identity || !d.bundle_identity ||
        !d.descriptor_identity || !d.adapter_identity || !d.recovery_identity ||
        !d.capability_identity || !d.latency_bound_us || !d.recovery_epoch ||
        !d.sealing_identity || d.latency_bound_us > UINT64_C(1000000000) ||
        d.recovery_level > 1000)
      return INVALID;
    for (uint32_t j = 0; j < i; ++j)
      if (d.provider_identity == r->providers[j].provider_identity ||
          d.bundle_identity == r->providers[j].bundle_identity)
        return INVALID;
  }
  for (uint32_t i = 1; i < r->provider_count; ++i) {
    const uint32_t value = order[i];
    uint32_t j = i;
    while (j && r->providers[value].provider_identity <
                    r->providers[order[j - 1]].provider_identity) {
      order[j] = order[j - 1];
      --j;
    }
    order[j] = value;
  }
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 193;
  c.accepted = 1;
  c.revision = r->revision;
  c.provider_count = r->provider_count;
  c.decision_count = r->provider_count;
  c.predecessor_valid = 1;
  c.identity_consistent = 1;
  c.catalog_valid = 1;
  c.task_valid = 1;
  c.policy_valid = 1;
  c.hard_filter_before_score = 1;
  c.all_rejections_explained = 1;
  c.stable_tie_break = 1;
  c.permutation_invariant = 1;
  c.no_silent_weakening = 1;
  c.evidence_hash = r->evidence_hash;
  c.evaluation_id = r->evaluation_id;
  c.provenance_hash = r->provenance_hash;
  c.recovery_epoch_certificate_identity = expected[0];
  c.catalog_identity = expected[1];
  c.task_identity = expected[2];
  c.policy_identity = expected[3];
  c.policy_id = p.policy_id;
  c.router_identity = expected[4];
  c.toolchain_identity = expected[5];
  c.clock_identity = expected[6];
  c.platform_identity = expected[7];
  c.sealing_identity = p.sealing_identity;
  uint64_t best_score = 0, best_id = 0;
  uint32_t best_rank = 0;
  for (uint32_t rank = 0; rank < r->provider_count; ++rank) {
    const auto &d = r->providers[order[rank]];
    auto &z = c.decisions[rank];
    z.rank = rank;
    z.provider_identity = d.provider_identity;
    z.bundle_identity = d.bundle_identity;
    z.descriptor_identity = d.descriptor_identity;
    z.adapter_identity = d.adapter_identity;
    z.recovery_identity = d.recovery_identity;
    uint32_t mask = 0;
    if (!d.available)
      mask |= 1;
    if (d.quarantined)
      mask |= 2;
    if (d.circuit_open)
      mask |= 4;
    if (d.stale)
      mask |= 8;
    if (!(d.target_mask & t.target_class))
      mask |= 16;
    if (d.state_dimension != t.state_dimension ||
        d.action_dimension != t.action_dimension ||
        d.memory_dimension != t.memory_dimension)
      mask |= 32;
    if (d.numerical_mode != t.numerical_mode)
      mask |= 64;
    if ((d.action_mode_mask & t.required_action_mode_mask) !=
        t.required_action_mode_mask)
      mask |= 128;
    if (d.latency_bound_us > t.max_latency_us)
      mask |= 256;
    if (d.recovery_level < t.min_recovery_level ||
        d.recovery_epoch < t.min_recovery_epoch)
      mask |= 512;
    z.rejection_mask = mask;
    z.eligible = mask == 0;
    if (z.eligible) {
      ++c.compatible_count;
      z.preference_score =
          p.recovery_weight * d.recovery_level +
          p.latency_weight * (t.max_latency_us - d.latency_bound_us);
      if (!best_id || z.preference_score > best_score ||
          (z.preference_score == best_score && z.provider_identity < best_id)) {
        best_score = z.preference_score;
        best_id = z.provider_identity;
        best_rank = rank;
      }
    }
    z.decision_identity = cid(&z, sizeof(z) - sizeof(z.decision_identity));
  }
  if (r->decision_capacity < r->provider_count)
    c.abstention_reason = WM_PROVIDER_ROUTING_ABSTAIN_CAPACITY;
  else if (!p.available)
    c.abstention_reason = WM_PROVIDER_ROUTING_ABSTAIN_CATALOG;
  else if (!c.compatible_count)
    c.abstention_reason = WM_PROVIDER_ROUTING_ABSTAIN_NO_COMPATIBLE;
  else {
    auto &z = c.decisions[best_rank];
    z.selected = 1;
    z.decision_identity = cid(&z, sizeof(z) - sizeof(z.decision_identity));
    c.selected_count = 1;
    c.selected_provider_identity = z.provider_identity;
    c.selected_bundle_identity = z.bundle_identity;
    c.selected_descriptor_identity = z.descriptor_identity;
    c.selected_adapter_identity = z.adapter_identity;
    c.selected_recovery_identity = z.recovery_identity;
    c.selected_score = z.preference_score;
    c.selected_binding_valid = 1;
  }
  if (c.abstention_reason) {
    c.status = WM_PROVIDER_ROUTING_ABSTAINED;
    c.abstained = 1;
  } else {
    c.status = WM_PROVIDER_ROUTING_COMPLETE;
    c.complete = 1;
  }
  wm_provider_routing_summary s{};
  fill(c, s);
  *out = c;
  *sum = s;
  return 0;
}
