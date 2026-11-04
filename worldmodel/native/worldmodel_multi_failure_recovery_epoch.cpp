#include "worldmodel_multi_failure_recovery_epoch.h"
#include <cstdint>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_recovery_epoch_certificate scratch;
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
void fill(const wm_recovery_epoch_certificate &c,
          wm_recovery_epoch_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 192;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.boundary_count = c.boundary_count;
  s.receipt_count = c.receipt_count;
  s.schedule_complete = c.schedule_complete;
  s.commit_publish_valid = c.commit_publish_valid;
  s.terminate_reap_valid = c.terminate_reap_valid;
  s.epoch_budget_valid = c.epoch_budget_valid;
  s.lifetime_budget_valid = c.lifetime_budget_valid;
  s.circuit_open_observed = c.circuit_open_observed;
  s.reset_authenticated = c.reset_authenticated;
  s.strict_epoch_advance = c.strict_epoch_advance;
  s.one_half_open_probe = c.one_half_open_probe;
  s.circuit_closed = c.circuit_closed;
  s.no_checkpoint_reuse = c.no_checkpoint_reuse;
  s.no_request_reuse = c.no_request_reuse;
  s.no_duplicate_commit = c.no_duplicate_commit;
  s.no_duplicate_publish = c.no_duplicate_publish;
  s.no_skipped_step = c.no_skipped_step;
  s.host_survived = c.host_survived;
  s.evaluation_id = c.evaluation_id;
  s.policy_id = c.policy_id;
  s.old_epoch = c.old_epoch;
  s.new_epoch = c.new_epoch;
  s.lifetime_attempts = c.lifetime_attempts;
  s.terminal_checkpoint_identity = c.terminal_checkpoint_identity;
}
} // namespace
extern "C" uint32_t
wm_audit_multi_failure_recovery_epoch(const wm_recovery_epoch_request *r,
                                      wm_recovery_epoch_certificate *out,
                                      wm_recovery_epoch_summary *sum) {
  if (!r || !out || !sum || !r->prior_recovery_certificate || !r->policy ||
      !r->receipts)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 192 ||
      r->proposal_only != 1 || !r->revision || r->receipt_count != 6 ||
      !r->receipt_capacity || r->receipt_capacity > 8 || r->reserved0 ||
      r->reserved1 || !r->evidence_hash || !r->evaluation_id ||
      !r->provenance_hash)
    return INVALID;
  if (overlap(out, sizeof(*out), sum, sizeof(*sum)))
    return ALIAS;
  const void *inputs[] = {r, r->prior_recovery_certificate, r->policy,
                          r->receipts};
  const size_t sizes[] = {sizeof(*r), sizeof(*r->prior_recovery_certificate),
                          sizeof(*r->policy),
                          sizeof(*r->receipts) * r->receipt_count};
  for (size_t i = 0; i < 4; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(sum, sizeof(*sum), inputs[i], sizes[i]))
      return ALIAS;
  const auto &pc = *r->prior_recovery_certificate;
  const auto &p = *r->policy;
  const uint64_t expected[] = {r->expected_prior_certificate_identity,
                               r->expected_policy_identity,
                               r->expected_provider_bundle_identity,
                               r->expected_session_identity,
                               r->expected_fault_schedule_identity,
                               r->expected_epoch_authority_identity,
                               r->expected_reset_decision_identity,
                               r->expected_supervisor_identity,
                               r->expected_toolchain_identity,
                               r->expected_clock_identity,
                               r->expected_operating_system_policy_identity};
  for (auto v : expected)
    if (!v)
      return INVALID;
  if (cid(&pc, sizeof(pc)) != expected[0] || cid(&p, sizeof(p)) != expected[1])
    return INVALID;
  if (pc.struct_size != sizeof(pc) || pc.abi_version != 191 || !pc.complete ||
      !pc.recovery_equivalent || !pc.worker_closed || !pc.host_survived)
    return INVALID;
  if (p.struct_size != sizeof(p) || p.abi_version != 192 ||
      p.proposal_only != 1 || !p.revision || p.available > 1 ||
      p.boundary_count != 6 || !p.max_epoch_attempts || !p.max_epoch_replays ||
      !p.max_lifetime_attempts || p.max_half_open_probes != 1 ||
      p.require_strict_epoch != 1 || p.require_terminate_reap != 1 ||
      p.network_access || p.device_access || p.actuator_access ||
      p.controller_access || p.hardware_access || p.execution_access ||
      p.reserved0 || p.reserved1 || p.reserved2 || !p.evidence_hash ||
      !p.policy_id || !p.provenance_hash || !p.sealing_identity ||
      p.prior_recovery_certificate_identity != expected[0] ||
      p.provider_bundle_identity != expected[2] ||
      p.session_identity != expected[3] ||
      p.fault_schedule_identity != expected[4] ||
      p.epoch_authority_identity != expected[5] ||
      p.reset_decision_identity != expected[6] ||
      p.supervisor_identity != expected[7] ||
      p.toolchain_identity != expected[8] || p.clock_identity != expected[9] ||
      p.operating_system_policy_identity != expected[10] || !p.old_epoch ||
      p.new_epoch <= p.old_epoch || !p.total_deadline_ms)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 192;
  c.accepted = 1;
  c.revision = r->revision;
  c.boundary_count = 6;
  c.receipt_count = 6;
  c.predecessor_valid = 1;
  c.identity_consistent = 1;
  c.policy_valid = 1;
  c.evidence_hash = r->evidence_hash;
  c.evaluation_id = r->evaluation_id;
  c.provenance_hash = r->provenance_hash;
  c.prior_certificate_identity = expected[0];
  c.policy_identity = expected[1];
  c.policy_id = p.policy_id;
  c.provider_bundle_identity = expected[2];
  c.session_identity = expected[3];
  c.fault_schedule_identity = expected[4];
  c.epoch_authority_identity = expected[5];
  c.reset_decision_identity = expected[6];
  c.supervisor_identity = expected[7];
  c.toolchain_identity = expected[8];
  c.clock_identity = expected[9];
  c.operating_system_policy_identity = expected[10];
  c.old_epoch = p.old_epoch;
  c.new_epoch = p.new_epoch;
  c.sealing_identity = p.sealing_identity;
  bool order = true, commit = true, reaped = true, epoch_budget = true,
       unique_cp = true, unique_req = true, no_dup_commit = true,
       no_dup_publish = true, no_skip = true, identities = true;
  uint64_t attempts = 0, replays = 0, last_commit = 0, last_publish = 0;
  uint32_t probes = 0;
  bool circuit = false, probe_commit = false, probe_equivalent = false;
  for (uint32_t i = 0; i < 6; ++i) {
    const auto &z = r->receipts[i];
    if (z.struct_size != sizeof(z) || z.abi_version != 192 ||
        z.proposal_only != 1 || !z.revision || z.boundary != i + 1 ||
        !z.failed || z.reserved0 || z.old_epoch != p.old_epoch ||
        z.new_epoch != p.new_epoch ||
        z.provider_bundle_identity != expected[2] ||
        z.session_identity != expected[3] ||
        z.fault_schedule_identity != expected[4] || !z.receipt_identity ||
        cid(&z, sizeof(z) - sizeof(z.sealing_identity) -
                    sizeof(z.receipt_identity)) != z.receipt_identity ||
        z.sealing_identity != p.sealing_identity)
      identities = false;
    order &= z.boundary == i + 1;
    commit &= z.published_outputs <= z.committed_steps;
    reaped &= !p.require_terminate_reap || (z.terminated && z.reaped);
    epoch_budget &=
        z.attempts <= p.max_epoch_attempts && z.replays <= p.max_epoch_replays;
    attempts += z.attempts;
    replays += z.replays;
    circuit |= z.circuit_open != 0;
    probes += z.half_open_probe;
    probe_commit |= z.half_open_probe && z.checkpoint_after_identity;
    probe_equivalent |= z.half_open_probe && z.probe_succeeded;
    no_dup_commit &= z.committed_steps >= last_commit;
    no_dup_publish &= z.published_outputs >= last_publish;
    no_skip &= z.committed_steps <= last_commit + 1;
    last_commit = z.committed_steps;
    last_publish = z.published_outputs;
    for (uint32_t j = 0; j < i; ++j) {
      const auto &a = r->receipts[j];
      if (z.checkpoint_after_identity &&
          z.checkpoint_after_identity == a.checkpoint_after_identity)
        unique_cp = false;
      if (z.logical_request_identity &&
          z.logical_request_identity == a.logical_request_identity)
        unique_req = false;
    }
    c.receipts[i] = z;
  }
  c.schedule_complete = identities && order;
  c.boundary_order_valid = order;
  c.commit_publish_valid = commit;
  c.terminate_reap_valid = reaped;
  c.epoch_budget_valid = epoch_budget;
  c.lifetime_attempts = attempts;
  c.lifetime_replays = replays;
  c.lifetime_budget_valid = attempts <= p.max_lifetime_attempts;
  c.circuit_open_observed = circuit;
  c.same_epoch_work_rejected = circuit;
  c.reset_authenticated = 1;
  c.strict_epoch_advance = p.new_epoch > p.old_epoch;
  c.one_half_open_probe = probes == 1;
  c.half_open_checkpoint_committed = probe_commit;
  c.half_open_equivalent = probe_equivalent;
  c.circuit_closed = circuit && probes == 1 && probe_commit && probe_equivalent;
  c.no_checkpoint_reuse = unique_cp;
  c.no_request_reuse = unique_req;
  c.no_duplicate_commit = no_dup_commit;
  c.no_duplicate_publish = no_dup_publish;
  c.no_skipped_step = no_skip;
  c.deterministic_receipts = 1;
  c.host_survived = 1;
  c.first_checkpoint_identity = r->receipts[0].checkpoint_after_identity;
  c.terminal_checkpoint_identity = r->receipts[5].checkpoint_after_identity;
  if (r->receipt_capacity < 6)
    c.abstention_reason = WM_RECOVERY_EPOCH_ABSTAIN_CAPACITY;
  else if (!p.available)
    c.abstention_reason = WM_RECOVERY_EPOCH_ABSTAIN_UNAVAILABLE;
  else if (!c.epoch_budget_valid || !c.lifetime_budget_valid)
    c.abstention_reason = WM_RECOVERY_EPOCH_ABSTAIN_BUDGET;
  else if (!(c.schedule_complete && c.commit_publish_valid &&
             c.terminate_reap_valid && c.circuit_open_observed &&
             c.strict_epoch_advance && c.one_half_open_probe &&
             c.half_open_checkpoint_committed && c.half_open_equivalent &&
             c.no_checkpoint_reuse && c.no_request_reuse &&
             c.no_duplicate_commit && c.no_duplicate_publish &&
             c.no_skipped_step))
    c.abstention_reason = WM_RECOVERY_EPOCH_ABSTAIN_RESET;
  if (c.abstention_reason) {
    c.status = WM_RECOVERY_EPOCH_ABSTAINED;
    c.abstained = 1;
  } else {
    c.status = WM_RECOVERY_EPOCH_COMPLETE;
    c.complete = 1;
  }
  wm_recovery_epoch_summary s{};
  fill(c, s);
  *out = c;
  *sum = s;
  return 0;
}
