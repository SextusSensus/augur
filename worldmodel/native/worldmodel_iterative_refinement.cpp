#include "worldmodel_iterative_refinement.h"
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
double maximum_metric(const wm_multistep_uncertainty_growth_certificate &g) {
  double m = 0;
  for (uint32_t k = 0; k < g.prefix_count; ++k) {
    if (!fin(g.prefixes[k].normalized_inflation))
      return NAN;
    if (g.prefixes[k].normalized_inflation > m)
      m = g.prefixes[k].normalized_inflation;
  }
  return m;
}
uint64_t limiting_id(const wm_multistep_uncertainty_growth_certificate &g) {
  double m = -1;
  uint64_t id = 0;
  for (uint32_t k = 0; k < g.prefix_count; ++k)
    if (g.prefixes[k].normalized_inflation > m) {
      m = g.prefixes[k].normalized_inflation;
      id = g.prefixes[k].cell_id;
    }
  return id;
}
bool all_usable(const wm_multistep_uncertainty_growth_certificate &g) {
  for (uint32_t k = 0; k < g.prefix_count; ++k)
    if (!g.prefixes[k].usable)
      return false;
  return true;
}
} // namespace
extern "C" uint32_t
wm_iterate_refined_mesh(const wm_iterative_refinement_request *r,
                        const wm_iterative_refinement_inputs *i,
                        wm_iterative_refinement_certificate *out,
                        wm_compliant_contact_input *fused, uint32_t cap,
                        wm_iterative_refinement_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->replay_request ||
      !i->replay_inputs || !i->replay_inputs->refinement_inputs ||
      !i->replay_inputs->refinement_certificate)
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
      alias(r->replay_request, sizeof(*r->replay_request)) ||
      alias(i->replay_inputs, sizeof(*i->replay_inputs)) ||
      alias(i->replay_inputs->refinement_inputs,
            sizeof(*i->replay_inputs->refinement_inputs)) ||
      alias(i->replay_inputs->refinement_certificate,
            sizeof(*i->replay_inputs->refinement_certificate)))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 39 ||
      r->proposal_only != 1 || !r->iteration_evidence_hash ||
      !r->maximum_steps || r->maximum_steps >= WM_MAX_TAYLOR_TIME_CELLS ||
      i->struct_size != sizeof(*i) || i->abi_version != 39)
    return INVALID;
  const auto &base_ai = *i->replay_inputs->refinement_inputs;
  const auto *base_gi = base_ai.growth_inputs;
  if (!base_gi || !base_gi->containment_inputs ||
      !base_gi->containment_inputs->reduction_inputs)
    return INVALID;
  const auto *base_ri = base_gi->containment_inputs->reduction_inputs;
  if (!base_ri->consistency_inputs ||
      !base_ri->consistency_inputs->partition_inputs)
    return INVALID;
  const auto *base_pi = base_ri->consistency_inputs->partition_inputs;
  if (!base_pi->kinematic_inputs || !base_pi->cells || !base_ri->sets ||
      !base_ai.cell_depths || base_ai.cell_depth_count != base_pi->cell_count)
    return INVALID;
  const auto &fi = *base_pi->kinematic_inputs->frame_inputs->asynchronous_inputs
                        ->fusion_inputs;
  if (cap < fi.contact_count)
    return CAPACITY;
  if (alias(base_pi->cells, sizeof(*base_pi->cells) * base_pi->cell_count) ||
      alias(base_ri->sets, sizeof(*base_ri->sets) * base_ri->set_count) ||
      alias(base_ai.cell_depths,
            sizeof(*base_ai.cell_depths) * base_ai.cell_depth_count))
    return ALIAS;
  wm_iterative_refinement_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 39;
  c.iteration_evidence_hash = r->iteration_evidence_hash;
  wm_iterative_refinement_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 39;
  s.proposal_only = 1;
  s.iteration_evidence_hash = r->iteration_evidence_hash;
  auto current_inputs = *i->replay_inputs;
  uint32_t depths[WM_MAX_TAYLOR_TIME_CELLS]{};
  uint64_t depth_ids[WM_MAX_TAYLOR_TIME_CELLS]{};
  for (uint32_t k = 0; k < base_ai.cell_depth_count; ++k) {
    depths[k] = base_ai.cell_depths[k];
    depth_ids[k] = base_pi->cells[k].cell_id;
  }
  double before =
      maximum_metric(i->replay_inputs->refinement_certificate->growth);
  if (!fin(before))
    return INVALID;
  s.initial_maximum_inflation = before;
  c.accepted = i->replay_inputs->refinement_certificate->accepted;
  s.accepted = c.accepted;
  if (all_usable(i->replay_inputs->refinement_certificate->growth)) {
    c.termination_reason = WM_ITERATIVE_REFINEMENT_THRESHOLD;
    c.useful = 1;
    s.useful = 1;
  }
  wm_refined_mesh_replay_certificate current{};
  bool have_current = false;
  wm_taylor_time_partition_inputs pi{};
  wm_partition_consistency_inputs ci{};
  wm_generator_order_reduction_inputs ri{};
  wm_reduced_transition_containment_inputs ti{};
  wm_multistep_uncertainty_growth_inputs gi{};
  wm_adaptive_partition_refinement_inputs ai{};
  wm_adaptive_partition_refinement_certificate ac{};
  wm_refined_mesh_replay_inputs replay_inputs{};
  for (uint32_t step = 0; step < r->maximum_steps && c.termination_reason == 0;
       ++step) {
    wm_refined_mesh_replay_certificate candidate{};
    wm_refined_mesh_replay_summary rs{};
    wm_compliant_contact_input unused[WM_MAX_COUPLED_CONTACTS]{};
    uint32_t rc = wm_replay_refined_mesh(r->replay_request, &current_inputs,
                                         &candidate, unused, cap, &rs);
    if (rc == CAPACITY) {
      c.termination_reason = WM_ITERATIVE_REFINEMENT_CAPACITY_EXHAUSTED;
      break;
    }
    if (rc)
      return rc;
    c.accepted = candidate.accepted;
    s.accepted = candidate.accepted;
    if (!candidate.accepted) {
      c.termination_reason = WM_ITERATIVE_REFINEMENT_NO_PROPOSAL;
      break;
    }
    ++c.attempted_steps;
    ++s.attempted_steps;
    if (!candidate.refinement.proposal.proposed) {
      c.termination_reason = candidate.refinement.proposal.budget_exhausted
                                 ? WM_ITERATIVE_REFINEMENT_DEPTH_EXHAUSTED
                                 : WM_ITERATIVE_REFINEMENT_NO_PROPOSAL;
      break;
    }
    if (!candidate.constructed) {
      c.termination_reason = WM_ITERATIVE_REFINEMENT_CAPACITY_EXHAUSTED;
      break;
    }
    double after = maximum_metric(candidate.growth);
    if (!fin(after))
      return INVALID;
    auto &z = c.steps[c.committed_steps];
    z.struct_size = sizeof(z);
    z.abi_version = 39;
    z.step_index = step;
    z.parent_cell_id = candidate.parent_cell_id;
    z.left_cell_id = candidate.left_cell_id;
    z.right_cell_id = candidate.right_cell_id;
    z.nested_replay_hash = candidate.replay_evidence_hash;
    z.before_cell_count =
        have_current ? current.candidate_cell_count : base_pi->cell_count;
    z.after_cell_count = candidate.candidate_cell_count;
    z.before_maximum_inflation = before;
    z.after_maximum_inflation = after;
    if (!(after < before)) {
      c.termination_reason = WM_ITERATIVE_REFINEMENT_NO_PROGRESS;
      break;
    }
    z.committed = 1;
    ++c.committed_steps;
    ++s.committed_steps;
    current = candidate;
    have_current = true;
    before = after;
    uint32_t next_depths[WM_MAX_TAYLOR_TIME_CELLS]{};
    uint64_t next_ids[WM_MAX_TAYLOR_TIME_CELLS]{};
    int parent_depth = -1;
    for (uint32_t k = 0; k < base_ai.cell_depth_count + c.committed_steps - 1;
         ++k)
      if (depth_ids[k] == candidate.parent_cell_id)
        parent_depth = (int)depths[k];
    if (parent_depth < 0)
      return INVALID;
    for (uint32_t k = 0; k < candidate.candidate_cell_count; ++k) {
      uint64_t id = candidate.candidate_cells[k].cell_id;
      next_ids[k] = id;
      if (id == candidate.left_cell_id || id == candidate.right_cell_id)
        next_depths[k] = (uint32_t)parent_depth + 1;
      else {
        bool found = false;
        for (uint32_t q = 0;
             q < base_ai.cell_depth_count + c.committed_steps - 1; ++q)
          if (depth_ids[q] == id) {
            next_depths[k] = depths[q];
            found = true;
            break;
          }
        if (!found)
          return INVALID;
      }
    }
    std::memcpy(depths, next_depths, sizeof(depths));
    std::memcpy(depth_ids, next_ids, sizeof(depth_ids));
    if (candidate.useful) {
      c.termination_reason = WM_ITERATIVE_REFINEMENT_THRESHOLD;
      c.useful = 1;
      s.useful = 1;
      break;
    }
    pi = *base_pi;
    pi.cells = current.candidate_cells;
    pi.cell_count = current.candidate_cell_count;
    ci = *base_ri->consistency_inputs;
    ci.partition_inputs = &pi;
    ci.partition_certificate =
        &current.growth.containment.reduction.consistency.partition;
    ri = *base_ri;
    ri.consistency_inputs = &ci;
    ri.consistency_certificate =
        &current.growth.containment.reduction.consistency;
    ri.sets = current.candidate_sets;
    ri.set_count = current.candidate_set_count;
    ti = *base_gi->containment_inputs;
    ti.reduction_inputs = &ri;
    ti.reduction_certificate = &current.growth.containment.reduction;
    gi = *base_gi;
    gi.containment_inputs = &ti;
    gi.containment_certificate = &current.growth.containment;
    ai = base_ai;
    ai.growth_inputs = &gi;
    ai.growth_certificate = &current.growth;
    ai.cell_depths = depths;
    ai.cell_depth_count = current.candidate_cell_count;
    wm_adaptive_partition_refinement_summary as{};
    rc = wm_propose_adaptive_partition_refinement(
        r->replay_request->refinement_request, &ai, &ac, unused, cap, &as);
    if (rc)
      return rc;
    replay_inputs = *i->replay_inputs;
    replay_inputs.refinement_inputs = &ai;
    replay_inputs.refinement_certificate = &ac;
    current_inputs = replay_inputs;
    if (step + 1 == r->maximum_steps)
      c.termination_reason = WM_ITERATIVE_REFINEMENT_STEP_LIMIT;
  }
  if (have_current) {
    c.final_cell_count = current.candidate_cell_count;
    c.final_set_count = current.candidate_set_count;
    std::memcpy(c.final_cells, current.candidate_cells, sizeof(c.final_cells));
    std::memcpy(c.final_sets, current.candidate_sets, sizeof(c.final_sets));
    c.final_growth = current.growth;
  } else {
    c.final_cell_count = base_pi->cell_count;
    c.final_set_count = base_ri->set_count;
    std::memcpy(c.final_cells, base_pi->cells,
                sizeof(*base_pi->cells) * base_pi->cell_count);
    std::memcpy(c.final_sets, base_ri->sets,
                sizeof(*base_ri->sets) * base_ri->set_count);
    c.final_growth = i->replay_inputs->refinement_certificate->growth;
  }
  c.limiting_cell_id = limiting_id(c.final_growth);
  s.termination_reason = c.termination_reason;
  s.final_cell_count = c.final_cell_count;
  s.limiting_cell_id = c.limiting_cell_id;
  s.final_maximum_inflation = maximum_metric(c.final_growth);
  *out = c;
  *sum = s;
  return 0;
}
