#include "worldmodel_adaptive_partition_refinement.h"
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
uint64_t hid(uint64_t evidence, uint64_t parent, unsigned char side) {
  uint64_t h = UINT64_C(1469598103934665603);
  const unsigned char tag[] = "WMREFINE37";
  auto add = [&](unsigned char x) {
    h ^= x;
    h *= UINT64_C(1099511628211);
  };
  for (unsigned char x : tag)
    add(x);
  for (int k = 0; k < 8; ++k)
    add((unsigned char)(evidence >> (8 * k)));
  for (int k = 0; k < 8; ++k)
    add((unsigned char)(parent >> (8 * k)));
  add(side);
  return h;
}
} // namespace
extern "C" uint32_t wm_propose_adaptive_partition_refinement(
    const wm_adaptive_partition_refinement_request *r,
    const wm_adaptive_partition_refinement_inputs *i,
    wm_adaptive_partition_refinement_certificate *out,
    wm_compliant_contact_input *fused, uint32_t cap,
    wm_adaptive_partition_refinement_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->growth_request ||
      !i->growth_inputs || !i->growth_certificate || !i->cell_depths)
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
      alias(r->growth_request, sizeof(*r->growth_request)) ||
      alias(i->growth_inputs, sizeof(*i->growth_inputs)) ||
      alias(i->growth_certificate, sizeof(*i->growth_certificate)) ||
      alias(i->cell_depths, sizeof(*i->cell_depths) * i->cell_depth_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 37 ||
      r->proposal_only != 1 || !r->refinement_evidence_hash ||
      !r->maximum_depth || !fin(r->minimum_cell_duration_s) ||
      r->minimum_cell_duration_s <= 0 || i->struct_size != sizeof(*i) ||
      i->abi_version != 37)
    return INVALID;
  const auto &gi = *i->growth_inputs;
  if (!gi.containment_inputs || !gi.containment_inputs->reduction_inputs ||
      !gi.containment_inputs->reduction_inputs->consistency_inputs ||
      !gi.containment_inputs->reduction_inputs->consistency_inputs
           ->partition_inputs)
    return INVALID;
  const auto &pi = *gi.containment_inputs->reduction_inputs->consistency_inputs
                        ->partition_inputs;
  if (!pi.kinematic_inputs || !pi.cells || i->cell_depth_count != pi.cell_count)
    return INVALID;
  const auto &fi =
      *pi.kinematic_inputs->frame_inputs->asynchronous_inputs->fusion_inputs;
  if (cap < fi.contact_count)
    return CAPACITY;
  if (alias(pi.cells, sizeof(*pi.cells) * pi.cell_count))
    return ALIAS;
  wm_multistep_uncertainty_growth_certificate replay{};
  wm_multistep_uncertainty_growth_summary gs{};
  wm_compliant_contact_input temp[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t rc = wm_measure_multistep_uncertainty_growth(
      r->growth_request, &gi, &replay, temp, cap, &gs);
  if (rc || std::memcmp(&replay, i->growth_certificate, sizeof(replay)))
    return INVALID;
  int trigger = -1;
  for (uint32_t k = 0; k < replay.prefix_count; ++k) {
    const auto &x = replay.prefixes[k];
    if (x.usable)
      continue;
    bool better = trigger < 0;
    if (!better) {
      const auto &y = replay.prefixes[trigger];
      if (x.normalized_inflation != y.normalized_inflation)
        better = x.normalized_inflation > y.normalized_inflation;
      else if (x.partition_id != y.partition_id)
        better = x.partition_id < y.partition_id;
      else if (x.sensor_id != y.sensor_id)
        better = x.sensor_id < y.sensor_id;
      else if (x.contact_id != y.contact_id)
        better = x.contact_id < y.contact_id;
      else
        better = x.prefix_order < y.prefix_order;
    }
    if (better)
      trigger = (int)k;
  }
  wm_adaptive_partition_refinement_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 37;
  c.refinement_evidence_hash = r->refinement_evidence_hash;
  c.growth = replay;
  wm_adaptive_partition_refinement_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 37;
  s.proposal_only = 1;
  s.refinement_evidence_hash = r->refinement_evidence_hash;
  s.accepted = replay.accepted;
  c.accepted = replay.accepted;
  if (trigger >= 0) {
    const auto &t = replay.prefixes[trigger];
    int best = -1;
    double bc = 0;
    for (uint32_t k = 0; k < pi.cell_count; ++k) {
      const auto &x = pi.cells[k];
      if (x.partition_id != t.partition_id || x.sensor_id != t.sensor_id ||
          x.contact_id != t.contact_id || x.cell_order >= t.prefix_order)
        continue;
      double ej = 0;
      for (uint32_t z = 0; z < replay.prefix_count; ++z)
        if (replay.prefixes[z].partition_id == x.partition_id &&
            replay.prefixes[z].sensor_id == x.sensor_id &&
            replay.prefixes[z].contact_id == x.contact_id &&
            replay.prefixes[z].prefix_order == x.cell_order)
          ej = replay.prefixes[z].representation_j_radius_m_s2;
      double contribution = (x.age_end_s - x.age_start_s) * ej;
      if (contribution > bc ||
          (contribution == bc && contribution > 0 &&
           (best < 0 || x.cell_order < pi.cells[best].cell_order))) {
        bc = contribution;
        best = (int)k;
      }
    }
    auto &p = c.proposal;
    p.struct_size = sizeof(p);
    p.abi_version = 37;
    p.trigger_inflation = t.normalized_inflation;
    if (best < 0) {
      p.budget_exhausted = 1;
      s.budget_exhausted = 1;
      s.limiting_cell_id = t.cell_id;
    } else {
      const auto &x = pi.cells[best];
      double w = x.age_end_s - x.age_start_s, mid = x.age_start_s + .5 * w;
      uint64_t l = hid(r->refinement_evidence_hash, x.cell_id, 0),
               rr = hid(r->refinement_evidence_hash, x.cell_id, 1);
      bool collision = !l || !rr || l == rr;
      for (uint32_t k = 0; k < pi.cell_count; ++k)
        collision =
            collision || pi.cells[k].cell_id == l || pi.cells[k].cell_id == rr;
      if (collision)
        return INVALID;
      if (i->cell_depths[best] >= r->maximum_depth ||
          .5 * w < r->minimum_cell_duration_s) {
        p.budget_exhausted = 1;
        s.budget_exhausted = 1;
        s.limiting_cell_id = x.cell_id;
      } else {
        p.proposed = 1;
        p.partition_id = x.partition_id;
        p.parent_cell_id = x.cell_id;
        p.left_cell_id = l;
        p.right_cell_id = rr;
        p.sensor_id = x.sensor_id;
        p.contact_id = x.contact_id;
        p.parent_order = x.cell_order;
        p.parent_depth = i->cell_depths[best];
        p.age_start_s = x.age_start_s;
        p.split_s = mid;
        p.age_end_s = x.age_end_s;
        p.parent_contribution = bc;
        p.left_contribution = .5 * bc;
        p.right_contribution = .5 * bc;
        s.proposed = 1;
        s.limiting_cell_id = x.cell_id;
      }
    }
  }
  *out = c;
  *sum = s;
  return 0;
}
