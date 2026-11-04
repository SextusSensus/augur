#include "worldmodel_nine_axis_projection.h"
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
int set(const wm_semantic_joint_residual_set *x, uint32_t n, uint64_t id) {
  for (uint32_t k = 0; k < n; ++k)
    if (x[k].cell_id == id)
      return (int)k;
  return -1;
}
int gen(const wm_semantic_joint_residual_set &x, uint64_t id) {
  for (uint32_t k = 0; k < x.generator_count; ++k)
    if (x.generator_ids[k] == id)
      return (int)k;
  return -1;
}
} // namespace
extern "C" uint32_t
wm_project_nine_axis_semantics(const wm_nine_axis_projection_request *r,
                               const wm_nine_axis_projection_inputs *i,
                               wm_nine_axis_projection_certificate *out,
                               wm_compliant_contact_input *fused, uint32_t cap,
                               wm_nine_axis_projection_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->reconstruction_request ||
      !i->reconstruction_inputs || !i->reconstruction_certificate)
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
      alias(r->reconstruction_request, sizeof(*r->reconstruction_request)) ||
      alias(i->reconstruction_inputs, sizeof(*i->reconstruction_inputs)) ||
      alias(i->reconstruction_certificate,
            sizeof(*i->reconstruction_certificate)))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 43 ||
      r->proposal_only != 1 || !r->projection_evidence_hash ||
      i->struct_size != sizeof(*i) || i->abi_version != 43)
    return INVALID;
  wm_full_lineage_reconstruction_certificate base{};
  wm_full_lineage_reconstruction_summary bs{};
  wm_compliant_contact_input temp[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t rc = wm_reconstruct_full_lineage_mesh(r->reconstruction_request,
                                                 i->reconstruction_inputs,
                                                 &base, temp, cap, &bs);
  if (rc || std::memcmp(&base, i->reconstruction_certificate, sizeof(base)))
    return INVALID;
  wm_nine_axis_projection_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 43;
  c.accepted = base.accepted;
  c.projection_evidence_hash = r->projection_evidence_hash;
  c.reconstruction = base;
  wm_nine_axis_projection_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 43;
  s.accepted = c.accepted;
  s.proposal_only = 1;
  s.projection_evidence_hash = r->projection_evidence_hash;
  if (!base.reconstructed) {
    *out = c;
    *sum = s;
    return 0;
  }
  c.set_count = base.set_count;
  s.set_count = base.set_count;
  for (uint32_t a = 0; a < base.set_count; ++a) {
    const auto &x = base.sets[a];
    auto &z = c.sets[a];
    z.struct_size = sizeof(z);
    z.abi_version = 43;
    z.set_id = x.set_id;
    z.cell_id = x.cell_id;
    z.partition_id = x.partition_id;
    z.sensor_id = x.sensor_id;
    z.contact_id = x.contact_id;
    z.provenance_hash = x.provenance_hash;
    z.center_q_m_s = x.center_q_m_s;
    z.center_j_m_s2 = x.center_j_m_s2;
    z.curvature_center_m_s3 = x.curvature_center_m_s3;
    z.curvature_radius_m_s3 = x.curvature_radius_m_s3;
    z.curvature_generator_id = x.curvature_generator_id;
    z.contact_frame = x.contact_frame;
    z.time_unit = x.time_unit;
    z.velocity_unit = x.velocity_unit;
    z.acceleration_unit = x.acceleration_unit;
    z.jerk_unit = x.jerk_unit;
    if (x.generator_count > 8)
      return INVALID;
    z.generator_count = x.generator_count;
    for (uint32_t k = 0; k < x.generator_count; ++k) {
      if (!x.generator_ids[k] || !fin(x.generator_q_m_s[k]) ||
          !fin(x.generator_j_m_s2[k]))
        return INVALID;
      z.generator_ids[k] = x.generator_ids[k];
      z.generator_q_m_s[k] = x.generator_q_m_s[k];
      z.generator_j_m_s2[k] = x.generator_j_m_s2[k];
    }
    for (uint32_t m = 0; m < base.merge_count; ++m) {
      const auto &q = base.merges[m];
      if (q.cell_id != x.cell_id)
        continue;
      if (q.struct_size != sizeof(q) || q.abi_version != 42 || q.merged != 1 ||
          q.axis < 1 || q.axis > 2 || !q.generator_id || !q.previous_role_id ||
          q.generator_id == q.previous_role_id || !fin(q.original_radius) ||
          !fin(q.added_radius) || !fin(q.output_radius) ||
          q.original_radius < 0 || q.added_radius <= 0 ||
          q.output_radius != q.original_radius + q.added_radius)
        return INVALID;
      int g = gen(z, q.generator_id);
      if (g < 0 || z.generator_count >= WM_MAX_SEMANTIC_GENERATORS ||
          gen(z, q.previous_role_id) >= 0)
        return INVALID;
      if (q.axis == 1) {
        if (z.generator_j_m_s2[g] != 0 ||
            z.generator_q_m_s[g] != q.output_radius)
          return INVALID;
        z.generator_q_m_s[g] = q.original_radius;
      } else {
        if (z.generator_q_m_s[g] != 0 ||
            z.generator_j_m_s2[g] != q.output_radius)
          return INVALID;
        z.generator_j_m_s2[g] = q.original_radius;
      }
      uint32_t d = z.generator_count++;
      z.generator_ids[d] = q.previous_role_id;
      z.generator_q_m_s[d] = q.axis == 1 ? q.added_radius : 0;
      z.generator_j_m_s2[d] = q.axis == 2 ? q.added_radius : 0;
      ++z.expanded_merge_count;
    }
    if (z.generator_count > s.maximum_generator_count)
      s.maximum_generator_count = z.generator_count;
  }
  for (uint32_t a = 0; a < base.cell_count; ++a) {
    const auto &to_cell = base.cells[a];
    if (to_cell.cell_order == 0)
      continue;
    int prev = -1;
    for (uint32_t k = 0; k < base.cell_count; ++k)
      if (base.cells[k].partition_id == to_cell.partition_id &&
          base.cells[k].sensor_id == to_cell.sensor_id &&
          base.cells[k].contact_id == to_cell.contact_id &&
          base.cells[k].cell_order + 1 == to_cell.cell_order) {
        if (prev >= 0)
          return INVALID;
        prev = (int)k;
      }
    if (prev < 0)
      return INVALID;
    int fi = set(c.sets, c.set_count, base.cells[prev].cell_id),
        ti = set(c.sets, c.set_count, to_cell.cell_id);
    if (fi < 0 || ti < 0)
      return INVALID;
    const auto &x = c.sets[fi];
    const auto &n = c.sets[ti];
    double w = base.cells[prev].age_end_s - base.cells[prev].age_start_s;
    uint32_t matched = 0;
    bool good = true;
    for (uint32_t k = 0; k < x.generator_count; ++k) {
      double q = x.generator_q_m_s[k] + w * x.generator_j_m_s2[k],
             j = x.generator_j_m_s2[k];
      if (q == 0 && j == 0)
        continue;
      int g = gen(n, x.generator_ids[k]);
      if (g < 0 || n.generator_q_m_s[g] != q || n.generator_j_m_s2[g] != j)
        good = false;
      else
        ++matched;
    }
    if (x.curvature_radius_m_s3 > 0) {
      int g = gen(n, x.curvature_generator_id);
      if (g < 0 ||
          n.generator_q_m_s[g] != .5 * w * w * x.curvature_radius_m_s3 ||
          n.generator_j_m_s2[g] != w * x.curvature_radius_m_s3)
        good = false;
      else
        ++matched;
    }
    auto &z = c.transitions[c.transition_count++];
    z.struct_size = sizeof(z);
    z.abi_version = 43;
    z.certified = good;
    z.matched_generator_count = matched;
    z.partition_id = x.partition_id;
    z.from_set_id = x.set_id;
    z.to_set_id = n.set_id;
    z.sensor_id = x.sensor_id;
    z.contact_id = x.contact_id;
    if (good)
      ++c.certified_count;
    else if (!c.limiting_set_id)
      c.limiting_set_id = n.set_id;
  }
  c.zero_loss_prefix_count = c.set_count;
  c.projected = 1;
  s.projected = 1;
  s.transition_count = c.transition_count;
  s.certified_count = c.certified_count;
  s.zero_loss_prefix_count = c.zero_loss_prefix_count;
  s.limiting_set_id = c.limiting_set_id;
  *out = c;
  *sum = s;
  return 0;
}
