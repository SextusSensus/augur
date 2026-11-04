#include "worldmodel_semantic_uncertainty.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2, ALIAS = 7;
bool fin(double x) { return std::isfinite(x) != 0; }
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
uint64_t replacement(uint64_t evidence, uint64_t state, uint32_t coordinate,
                     const wm_semantic_joint_residual_set *sets, uint32_t n) {
  uint64_t h = UINT64_C(1469598103934665603);
  auto add = [&](unsigned char x) {
    h ^= x;
    h *= UINT64_C(1099511628211);
  };
  const unsigned char tag[] = "WMAFFINEBOX44";
  for (auto x : tag)
    add(x);
  for (int k = 0; k < 8; ++k)
    add((unsigned char)(evidence >> (8 * k)));
  for (int k = 0; k < 8; ++k)
    add((unsigned char)(state >> (8 * k)));
  add((unsigned char)coordinate);
  for (;; ++h) {
    bool used = !h;
    for (uint32_t a = 0; a < n && !used; ++a)
      for (uint32_t k = 0; k < sets[a].generator_count; ++k)
        if (sets[a].generator_ids[k] == h) {
          used = true;
          break;
        }
    if (!used)
      return h;
  }
}
thread_local wm_nine_axis_projection_certificate projection_scratch;
thread_local wm_semantic_uncertainty_certificate certificate_scratch;
} // namespace
extern "C" uint32_t wm_negotiate_semantic_uncertainty(
    const wm_semantic_uncertainty_request *r,
    const wm_semantic_uncertainty_inputs *i,
    wm_semantic_uncertainty_certificate *out, wm_compliant_contact_input *fused,
    uint32_t cap, wm_semantic_uncertainty_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->projection_request ||
      !i->projection_inputs || !i->projection_certificate)
    return INVALID;
  if (ov(out, sizeof(*out), fused, sizeof(*fused) * cap) ||
      ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(fused, sizeof(*fused) * cap, sum, sizeof(*sum)))
    return ALIAS;
  auto alias = [&](const void *x, size_t n) {
    return ov(out, sizeof(*out), x, n) ||
           ov(fused, sizeof(*fused) * cap, x, n) || ov(sum, sizeof(*sum), x, n);
  };
  if (alias(r, sizeof(*r)) || alias(i, sizeof(*i)) ||
      alias(r->projection_request, sizeof(*r->projection_request)) ||
      alias(i->projection_inputs, sizeof(*i->projection_inputs)) ||
      alias(i->projection_certificate, sizeof(*i->projection_certificate)))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 44 ||
      r->proposal_only != 1 || (r->policy != 1 && r->policy != 2) ||
      !r->consumer_axis_capacity ||
      r->consumer_axis_capacity > WM_MAX_AFFINE_AXES ||
      !r->interface_evidence_hash || i->struct_size != sizeof(*i) ||
      i->abi_version != 44)
    return INVALID;
  auto &base = projection_scratch;
  std::memset(&base, 0, sizeof(base));
  wm_nine_axis_projection_summary bs{};
  wm_compliant_contact_input temp[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t rc = wm_project_nine_axis_semantics(
      r->projection_request, i->projection_inputs, &base, temp, cap, &bs);
  if (rc || std::memcmp(&base, i->projection_certificate, sizeof(base)))
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 44;
  c.accepted = base.accepted;
  c.state_count = base.set_count;
  c.interface_evidence_hash = r->interface_evidence_hash;
  c.projection = base;
  wm_semantic_uncertainty_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 44;
  s.accepted = c.accepted;
  s.state_count = c.state_count;
  s.proposal_only = 1;
  s.interface_evidence_hash = r->interface_evidence_hash;
  for (uint32_t a = 0; a < base.set_count; ++a) {
    const auto &x = base.sets[a];
    auto &z = c.states[a];
    auto &q = c.receipts[a];
    z.struct_size = sizeof(z);
    z.abi_version = 44;
    z.dimension = 2;
    z.state_id = x.set_id;
    z.partition_id = x.partition_id;
    z.sensor_id = x.sensor_id;
    z.contact_id = x.contact_id;
    z.provenance_hash = x.provenance_hash;
    z.contact_frame = x.contact_frame;
    z.center[0] = x.center_q_m_s;
    z.center[1] = x.center_j_m_s2;
    z.coordinate_units[0] = x.velocity_unit;
    z.coordinate_units[1] = x.acceleration_unit;
    q.struct_size = sizeof(q);
    q.abi_version = 44;
    q.state_id = x.set_id;
    q.input_axis_count = x.generator_count;
    for (uint32_t k = 0; k < x.generator_count; ++k) {
      if (!x.generator_ids[k] || !fin(x.generator_q_m_s[k]) ||
          !fin(x.generator_j_m_s2[k]))
        return INVALID;
      q.input_radii[0] += std::fabs(x.generator_q_m_s[k]);
      q.input_radii[1] += std::fabs(x.generator_j_m_s2[k]);
    }
    if (x.generator_count <= r->consumer_axis_capacity) {
      z.status = WM_SEMANTIC_STATUS_EXACT;
      z.axis_count = x.generator_count;
      q.status = z.status;
      q.output_axis_count = z.axis_count;
      q.preserved_count = z.axis_count;
      for (uint32_t k = 0; k < x.generator_count; ++k) {
        z.axis_ids[k] = x.generator_ids[k];
        z.axis_values[k][0] = x.generator_q_m_s[k];
        z.axis_values[k][1] = x.generator_j_m_s2[k];
        q.preserved_ids[k] = x.generator_ids[k];
      }
      q.output_radii[0] = q.input_radii[0];
      q.output_radii[1] = q.input_radii[1];
      ++c.exact_count;
      continue;
    }
    if (r->policy == WM_SEMANTIC_POLICY_EXACT_OR_ABSTAIN) {
      z.status = WM_SEMANTIC_STATUS_ABSTAINED;
      q.status = z.status;
      q.discarded_count = x.generator_count;
      for (uint32_t k = 0; k < x.generator_count; ++k)
        q.discarded_ids[k] = x.generator_ids[k];
      ++c.abstained_count;
      if (!c.limiting_state_id)
        c.limiting_state_id = x.set_id;
      continue;
    }
    if (r->consumer_axis_capacity < 2)
      return INVALID;
    uint32_t preserve = r->consumer_axis_capacity - 2;
    bool chosen[WM_MAX_SEMANTIC_GENERATORS]{};
    for (uint32_t p = 0; p < preserve; ++p) {
      int best = -1;
      double score = 0;
      for (uint32_t k = 0; k < x.generator_count; ++k)
        if (!chosen[k]) {
          double v = x.generator_q_m_s[k] * x.generator_q_m_s[k] +
                     x.generator_j_m_s2[k] * x.generator_j_m_s2[k];
          if (best < 0 || v > score ||
              (v == score && x.generator_ids[k] < x.generator_ids[best])) {
            best = (int)k;
            score = v;
          }
        }
      if (best < 0)
        return INVALID;
      chosen[best] = true;
      uint32_t d = z.axis_count++;
      z.axis_ids[d] = x.generator_ids[best];
      z.axis_values[d][0] = x.generator_q_m_s[best];
      z.axis_values[d][1] = x.generator_j_m_s2[best];
      q.preserved_ids[q.preserved_count++] = x.generator_ids[best];
    }
    double rq = 0, rj = 0, pq = 0, pj = 0;
    for (uint32_t k = 0; k < x.generator_count; ++k)
      if (!chosen[k]) {
        q.discarded_ids[q.discarded_count++] = x.generator_ids[k];
        rq += std::fabs(x.generator_q_m_s[k]);
        rj += std::fabs(x.generator_j_m_s2[k]);
      } else {
        pq += std::fabs(x.generator_q_m_s[k]);
        pj += std::fabs(x.generator_j_m_s2[k]);
      }
    rq = std::nextafter(rq, INFINITY);
    rj = std::nextafter(rj, INFINITY);
    while (pq + rq < q.input_radii[0])
      rq = std::nextafter(rq, INFINITY);
    while (pj + rj < q.input_radii[1])
      rj = std::nextafter(rj, INFINITY);
    uint64_t qid = replacement(r->interface_evidence_hash, x.set_id, 0,
                               base.sets, base.set_count),
             jid = replacement(r->interface_evidence_hash, x.set_id, 1,
                               base.sets, base.set_count);
    if (qid == jid)
      return INVALID;
    z.axis_ids[z.axis_count] = qid;
    z.axis_values[z.axis_count++][0] = rq;
    z.axis_ids[z.axis_count] = jid;
    z.axis_values[z.axis_count++][1] = rj;
    z.status = WM_SEMANTIC_STATUS_COARSENED;
    z.semantic_loss = 1;
    q.status = z.status;
    q.semantic_loss = 1;
    q.output_axis_count = z.axis_count;
    q.replacement_ids[0] = qid;
    q.replacement_ids[1] = jid;
    q.replacement_radii[0] = rq;
    q.replacement_radii[1] = rj;
    for (uint32_t k = 0; k < z.axis_count; ++k) {
      q.output_radii[0] += std::fabs(z.axis_values[k][0]);
      q.output_radii[1] += std::fabs(z.axis_values[k][1]);
    }
    ++c.coarsened_count;
  }
  s.exact_count = c.exact_count;
  s.coarsened_count = c.coarsened_count;
  s.abstained_count = c.abstained_count;
  s.limiting_state_id = c.limiting_state_id;
  s.status = c.abstained_count
                 ? WM_SEMANTIC_STATUS_ABSTAINED
                 : (c.coarsened_count ? WM_SEMANTIC_STATUS_COARSENED
                                      : WM_SEMANTIC_STATUS_EXACT);
  *out = c;
  *sum = s;
  return 0;
}
