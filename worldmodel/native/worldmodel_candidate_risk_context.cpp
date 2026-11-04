#include "worldmodel_candidate_risk_context.h"
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_candidate_risk_context_certificate cert_scratch;
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
} // namespace
extern "C" uint32_t
wm_validate_candidate_risk_context(const wm_candidate_risk_context_request *r,
                                   wm_candidate_risk_context_certificate *out,
                                   wm_candidate_risk_context_summary *sum) {
  if (!r || !out || !sum || !r->risk || !r->tree)
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), r->risk, sizeof(*r->risk)) ||
      ov(out, sizeof(*out), r->tree, sizeof(*r->tree)))
    return ALIAS;
  const auto &k = *r->risk;
  const auto &t = *r->tree;
  if (r->struct_size != sizeof(*r) || r->abi_version != 92 ||
      r->proposal_only != 1 || !r->context_revision ||
      !r->context_evidence_hash || !r->context_id ||
      !r->context_provenance_hash || !r->objective_id ||
      !r->constraint_semantics_id ||
      r->objective_id == r->constraint_semantics_id ||
      !r->expected_risk_identity || !r->expected_tree_identity ||
      k.struct_size != sizeof(k) || k.abi_version != 91 || k.accepted != 1 ||
      !k.valid || k.status != 1 ||
      k.quantity_kind != WM_OUTCOME_TERMINAL_LOSS ||
      t.struct_size != sizeof(t) || t.abi_version != 67 || t.accepted != 1 ||
      !t.valid || t.abstained || !t.tree_id || !t.tree_provenance_hash ||
      !t.candidate_id || !t.embodiment_id || !t.action_space_id ||
      !t.clock_domain_id || k.tree_id != t.tree_id)
    return INVALID;
  uint64_t ri = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&k), sizeof(k)),
           ti = 0;
  if (!ri || ri != r->expected_risk_identity ||
      wm_digest_canonical_hybrid_scenario_tree(&t, &ti) || !ti ||
      ti != r->expected_tree_identity)
    return INVALID;
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 92;
  c.accepted = 1;
  c.status = 1;
  c.valid = 1;
  c.context_revision = r->context_revision;
  c.quantity_kind = k.quantity_kind;
  c.context_evidence_hash = r->context_evidence_hash;
  c.context_id = r->context_id;
  c.context_provenance_hash = r->context_provenance_hash;
  c.objective_id = r->objective_id;
  c.constraint_semantics_id = r->constraint_semantics_id;
  c.risk_id = k.risk_id;
  c.risk_identity = ri;
  c.tree_id = t.tree_id;
  c.tree_identity = ti;
  c.tree_provenance_hash = t.tree_provenance_hash;
  c.candidate_id = t.candidate_id;
  c.embodiment_id = t.embodiment_id;
  c.action_space_id = t.action_space_id;
  c.clock_domain_id = t.clock_domain_id;
  c.alpha_numerator = k.alpha_numerator;
  c.alpha_denominator = k.alpha_denominator;
  c.expected_loss_lower = k.expected_loss_lower;
  c.expected_loss_upper = k.expected_loss_upper;
  c.cvar_lower = k.cvar_lower;
  c.cvar_upper = k.cvar_upper;
  wm_candidate_risk_context_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 92;
  s.status = 1;
  s.accepted = 1;
  s.valid = 1;
  s.proposal_only = 1;
  s.context_id = c.context_id;
  s.objective_id = c.objective_id;
  s.constraint_semantics_id = c.constraint_semantics_id;
  s.candidate_id = c.candidate_id;
  s.embodiment_id = c.embodiment_id;
  s.action_space_id = c.action_space_id;
  *out = c;
  *sum = s;
  return 0;
}
