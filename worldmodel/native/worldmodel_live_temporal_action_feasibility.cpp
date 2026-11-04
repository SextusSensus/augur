#include "worldmodel_live_temporal_action_feasibility.h"

#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t invalid = 1, alias = 7;
thread_local wm_live_temporal_action_feasibility_certificate scratch;

uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  if (!an || !bn) return false;
  return x < y ? y - x < an : x - y < bn;
}
bool zero(const void *p, size_t n) {
  const auto *b = static_cast<const unsigned char *>(p);
  for (size_t i = 0; i < n; ++i) if (b[i]) return false;
  return true;
}
bool valid_materialization(const wm_live_embodiment_action_certificate &m) {
  if (m.struct_size != sizeof(m) || m.abi_version != 199 || m.accepted != 1 ||
      m.status != WM_LIVE_EMBODIMENT_ACTION_MATERIALIZED || m.materialized != 1 ||
      m.abstained || m.abstention_reason || !m.revision ||
      (m.target_class != WM_ADAPTER_TARGET_ROBOT &&
       m.target_class != WM_ADAPTER_TARGET_VIRTUAL) ||
      !m.action_dimension || m.action_dimension > WM_ADAPTER_MAX_CHANNELS ||
      m.adapter_conformant != 1 || m.mapping_bijective != 1 ||
      m.finite_values != 1 || m.bounds_respected != 1 || m.proposal_only != 1 ||
      m.runtime_active || m.controller_authorized || m.policy_authorized ||
      m.hardware_approved || m.safety_authorized || m.deployment_authorized ||
      m.execution_authorized || m.reserved0 || !m.evidence_hash ||
      !m.materialization_id || !m.provenance_hash || !m.inference_identity ||
      !m.inference_id || !m.provider_result_identity || !m.action_schema_identity ||
      !m.adapter_manifest_identity || !m.registered_action_schema_identity ||
      !m.adapter_conformance_identity || !m.interface_identity || !m.interface_id ||
      !m.embodiment_id || !m.action_space_id || !m.target_action_schema_identity)
    return false;
  for (uint32_t i = 0; i < WM_ADAPTER_MAX_CHANNELS; ++i) {
    if (i >= m.action_dimension) {
      if (m.source_coordinate_ids[i] || m.channel_ids[i] || m.action_kinds[i] ||
          m.target_units[i] || m.values[i] || m.lower_bounds[i] || m.upper_bounds[i])
        return false;
    } else if (!m.source_coordinate_ids[i] || !m.channel_ids[i] ||
               !m.action_kinds[i] || !m.target_units[i] ||
               !std::isfinite(m.values[i]) || !std::isfinite(m.lower_bounds[i]) ||
               !std::isfinite(m.upper_bounds[i]) ||
               m.lower_bounds[i] > m.values[i] || m.values[i] > m.upper_bounds[i])
      return false;
    for (uint32_t j = 0; j < i && i < m.action_dimension; ++j)
      if (m.channel_ids[j] == m.channel_ids[i]) return false;
  }
  return true;
}
bool valid_revalidation(const wm_live_proposal_state_revalidation_certificate &r) {
  return r.struct_size == sizeof(r) && r.abi_version == 200 && r.accepted == 1 &&
         r.status == WM_LIVE_PROPOSAL_STATE_CURRENT && r.revalidated == 1 &&
         r.current == 1 && !r.abstained && !r.abstention_reason && r.revision &&
         r.lineage_valid == 1 && r.clock_valid == 1 && r.age_valid == 1 &&
         r.state_drift_valid == 1 && r.direct_observation_valid == 1 &&
         r.proposal_only == 1 && !r.runtime_active && !r.controller_authorized &&
         !r.policy_authorized && !r.hardware_approved && !r.safety_authorized &&
         !r.deployment_authorized && !r.execution_authorized && !r.reserved0 &&
         r.evidence_hash && r.revalidation_id && r.provenance_hash &&
         r.materialization_identity && r.materialization_id && r.inference_identity &&
         r.inference_id && r.tensor_identity && r.source_ingress_identity &&
         r.current_ingress_identity && r.policy_identity && r.policy_id &&
         r.embodiment_id && r.action_space_id && r.clock_domain_id;
}
bool valid_reference(const wm_live_prior_action_reference &r) {
  if (r.struct_size != sizeof(r) || r.abi_version != 201 || r.proposal_only != 1 ||
      !r.revision || r.available != 1 ||
      (r.target_class != WM_ADAPTER_TARGET_ROBOT &&
       r.target_class != WM_ADAPTER_TARGET_VIRTUAL) ||
      !r.action_dimension || r.action_dimension > WM_ADAPTER_MAX_CHANNELS ||
      r.reserved0 || !r.evidence_hash || !r.reference_id || !r.provenance_hash ||
      !r.sealing_identity || !r.embodiment_id || !r.action_space_id ||
      !r.target_action_schema_identity || !r.clock_domain_id)
    return false;
  for (uint32_t i = 0; i < WM_ADAPTER_MAX_CHANNELS; ++i) {
    if (i >= r.action_dimension) {
      if (r.channel_ids[i] || r.action_kinds[i] || r.target_units[i] || r.values[i])
        return false;
    } else if (!r.channel_ids[i] || !r.action_kinds[i] || !r.target_units[i] ||
               !std::isfinite(r.values[i])) return false;
    for (uint32_t j = 0; j < i && i < r.action_dimension; ++j)
      if (r.channel_ids[j] == r.channel_ids[i]) return false;
  }
  return true;
}
bool valid_policy(const wm_live_action_slew_policy &p) {
  if (p.struct_size != sizeof(p) || p.abi_version != 201 || p.proposal_only != 1 ||
      !p.revision || !p.channel_count || p.channel_count > WM_ADAPTER_MAX_CHANNELS ||
      p.reserved0 || p.reserved1 || p.reserved2 || !p.evidence_hash || !p.policy_id ||
      !p.provenance_hash || !p.sealing_identity ||
      !std::isfinite(p.seconds_per_tick) || p.seconds_per_tick <= 0) return false;
  for (uint32_t i = 0; i < WM_ADAPTER_MAX_CHANNELS; ++i) {
    const auto &c = p.channels[i];
    if (i >= p.channel_count) {
      if (!zero(&c, sizeof(c))) return false;
      continue;
    }
    if (c.struct_size != sizeof(c) || c.abi_version != 201 || !c.action_kind ||
        !c.target_unit || c.reserved0 || c.reserved1 || c.reserved2 || c.reserved3 ||
        !c.channel_id || !std::isfinite(c.maximum_slew_per_second) ||
        c.maximum_slew_per_second < 0) return false;
    for (uint32_t j = 0; j < i; ++j)
      if (p.channels[j].channel_id == c.channel_id) return false;
  }
  return true;
}
int find_reference(const wm_live_prior_action_reference &r, uint64_t id) {
  for (uint32_t i = 0; i < r.action_dimension; ++i) if (r.channel_ids[i] == id) return (int)i;
  return -1;
}
int find_policy(const wm_live_action_slew_policy &p, uint64_t id) {
  for (uint32_t i = 0; i < p.channel_count; ++i) if (p.channels[i].channel_id == id) return (int)i;
  return -1;
}
void summarize(const wm_live_temporal_action_feasibility_certificate &c,
               wm_live_temporal_action_feasibility_summary &s) {
  std::memset(&s, 0, sizeof(s)); s.struct_size = sizeof(s); s.abi_version = 201;
  s.status=c.status; s.accepted=c.accepted; s.evaluated=c.evaluated;
  s.feasible=c.feasible; s.abstained=c.abstained; s.abstention_reason=c.abstention_reason;
  s.proposal_only=1; s.target_class=c.target_class; s.channel_count=c.channel_count;
  s.lineage_valid=c.lineage_valid; s.clock_valid=c.clock_valid; s.age_valid=c.age_valid;
  s.channel_set_valid=c.channel_set_valid; s.slew_valid=c.slew_valid;
  s.feasibility_id=c.feasibility_id; s.materialization_id=c.materialization_id;
  s.revalidation_id=c.revalidation_id; s.reference_id=c.reference_id;
  s.policy_id=c.policy_id; s.embodiment_id=c.embodiment_id;
  s.action_space_id=c.action_space_id; s.elapsed_ticks=c.elapsed_ticks;
  s.limiting_channel_id=c.limiting_channel_id; s.elapsed_seconds=c.elapsed_seconds;
  s.maximum_slew_ratio=c.maximum_slew_ratio;
}
}

extern "C" uint32_t wm_evaluate_live_temporal_action_feasibility(
    const wm_live_temporal_action_feasibility_request *q,
    wm_live_temporal_action_feasibility_certificate *out,
    wm_live_temporal_action_feasibility_summary *summary) {
  if (!q || !out || !summary || !q->materialization || !q->revalidation ||
      !q->reference || !q->policy) return invalid;
  const void *inputs[]={q,q->materialization,q->revalidation,q->reference,q->policy};
  const size_t sizes[]={sizeof(*q),sizeof(*q->materialization),sizeof(*q->revalidation),
                        sizeof(*q->reference),sizeof(*q->policy)};
  if (overlap(out,sizeof(*out),summary,sizeof(*summary))) return alias;
  for (size_t i=0;i<5;++i) if (overlap(out,sizeof(*out),inputs[i],sizes[i]) ||
      overlap(summary,sizeof(*summary),inputs[i],sizes[i])) return alias;
  if (q->struct_size!=sizeof(*q) || q->abi_version!=201 || q->proposal_only!=1 ||
      !q->revision || q->reserved0 || q->reserved1 || q->reserved2 || q->reserved3 ||
      !q->evidence_hash || !q->feasibility_id || !q->provenance_hash ||
      !q->expected_materialization_identity || !q->expected_revalidation_identity ||
      !q->expected_reference_identity || !q->expected_policy_identity ||
      q->expected_materialization_identity!=cid(q->materialization,sizeof(*q->materialization)) ||
      q->expected_revalidation_identity!=cid(q->revalidation,sizeof(*q->revalidation)) ||
      q->expected_reference_identity!=cid(q->reference,sizeof(*q->reference)) ||
      q->expected_policy_identity!=cid(q->policy,sizeof(*q->policy)) ||
      !valid_materialization(*q->materialization) || !valid_revalidation(*q->revalidation) ||
      !valid_reference(*q->reference) || !valid_policy(*q->policy)) return invalid;

  std::memset(&scratch,0,sizeof(scratch)); auto &c=scratch;
  c.struct_size=sizeof(c); c.abi_version=201; c.accepted=1; c.evaluated=1;
  c.revision=q->revision; c.target_class=q->materialization->target_class;
  c.channel_count=q->materialization->action_dimension; c.proposal_only=1;
  c.evidence_hash=q->evidence_hash; c.feasibility_id=q->feasibility_id;
  c.provenance_hash=q->provenance_hash;
  c.materialization_identity=q->expected_materialization_identity;
  c.materialization_id=q->materialization->materialization_id;
  c.revalidation_identity=q->expected_revalidation_identity;
  c.revalidation_id=q->revalidation->revalidation_id;
  c.reference_identity=q->expected_reference_identity; c.reference_id=q->reference->reference_id;
  c.policy_identity=q->expected_policy_identity; c.policy_id=q->policy->policy_id;
  c.embodiment_id=q->materialization->embodiment_id;
  c.action_space_id=q->materialization->action_space_id;
  c.target_action_schema_identity=q->materialization->target_action_schema_identity;
  c.clock_domain_id=q->revalidation->clock_domain_id;
  c.reference_tick=q->reference->reference_tick; c.current_tick=q->revalidation->current_tick;
  auto abstain=[&](uint32_t why){c.status=WM_LIVE_TEMPORAL_ACTION_ABSTAINED;
    c.abstained=1;c.abstention_reason=why;summarize(c,*summary);std::memcpy(out,&c,sizeof(c));return uint32_t(0);};
  const auto &m=*q->materialization; const auto &r=*q->revalidation; const auto &ref=*q->reference;
  if (r.materialization_identity!=q->expected_materialization_identity ||
      r.materialization_id!=m.materialization_id || ref.target_class!=m.target_class ||
      ref.embodiment_id!=m.embodiment_id || ref.action_space_id!=m.action_space_id ||
      ref.target_action_schema_identity!=m.target_action_schema_identity)
    return abstain(WM_LIVE_TEMPORAL_ACTION_ABSTAIN_LINEAGE);
  c.lineage_valid=1;
  if (ref.clock_domain_id!=r.clock_domain_id || ref.reference_tick>r.current_tick)
    return abstain(WM_LIVE_TEMPORAL_ACTION_ABSTAIN_LINEAGE);
  c.clock_valid=1; c.elapsed_ticks=r.current_tick-ref.reference_tick;
  if (c.elapsed_ticks>q->policy->maximum_reference_age_ticks)
    return abstain(WM_LIVE_TEMPORAL_ACTION_ABSTAIN_STALE);
  c.age_valid=1;
  if (ref.action_dimension!=m.action_dimension || q->policy->channel_count!=m.action_dimension)
    return abstain(WM_LIVE_TEMPORAL_ACTION_ABSTAIN_REFERENCE);
  c.elapsed_seconds=static_cast<double>(c.elapsed_ticks)*q->policy->seconds_per_tick;
  if (!std::isfinite(c.elapsed_seconds)) return invalid;
  double worst=-1;
  for (uint32_t i=0;i<m.action_dimension;++i) {
    const int ri=find_reference(ref,m.channel_ids[i]), pi=find_policy(*q->policy,m.channel_ids[i]);
    if (ri<0 || pi<0) return abstain(WM_LIVE_TEMPORAL_ACTION_ABSTAIN_REFERENCE);
    const auto &pc=q->policy->channels[pi];
    if (ref.action_kinds[ri]!=m.action_kinds[i] || ref.target_units[ri]!=m.target_units[i] ||
        pc.action_kind!=m.action_kinds[i] || pc.target_unit!=m.target_units[i]) return invalid;
    const double change=std::fabs(m.values[i]-ref.values[ri]);
    const double allowed=pc.maximum_slew_per_second*c.elapsed_seconds;
    if (!std::isfinite(change) || !std::isfinite(allowed)) return invalid;
    c.prior_values[i]=ref.values[ri]; c.proposed_values[i]=m.values[i];
    c.allowed_changes[i]=allowed; c.observed_changes[i]=change;
    const double ratio=allowed==0 ? (change==0 ? 0 : std::numeric_limits<double>::max()) : change/allowed;
    if (ratio>worst) {worst=ratio;c.maximum_slew_ratio=ratio;c.limiting_channel_id=m.channel_ids[i];
      c.limiting_action_kind=m.action_kinds[i];c.limiting_target_unit=m.target_units[i];}
  }
  c.channel_set_valid=1;
  if (c.maximum_slew_ratio>1)
    return abstain(WM_LIVE_TEMPORAL_ACTION_ABSTAIN_SLEW);
  c.slew_valid=1;c.feasible=1;c.status=WM_LIVE_TEMPORAL_ACTION_FEASIBLE;
  summarize(c,*summary);std::memcpy(out,&c,sizeof(c));return 0;
}
