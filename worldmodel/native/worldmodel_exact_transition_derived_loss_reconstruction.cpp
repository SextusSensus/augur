#include "worldmodel_exact_transition_derived_loss_reconstruction.h"
#include <cmath>
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
constexpr uint64_t EXACT_INT_LIMIT = UINT64_C(9007199254740992);
thread_local wm_exact_transition_derived_loss_reconstruction_certificate
    scratch;
bool zero(const void *p, size_t n) {
  const auto *b = static_cast<const unsigned char *>(p);
  for (size_t i = 0; i < n; ++i)
    if (b[i])
      return false;
  return true;
}
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool mul(uint64_t a, uint64_t b, uint64_t &z) {
  if (a && b > std::numeric_limits<uint64_t>::max() / a)
    return false;
  z = a * b;
  return true;
}
bool add(uint64_t a, uint64_t b, uint64_t &z) {
  if (b > std::numeric_limits<uint64_t>::max() - a)
    return false;
  z = a + b;
  return true;
}
bool canonical(uint64_t n, uint64_t d) { return d && std::gcd(n, d) == 1; }
bool exact_int(int64_t x) {
  return x >= -static_cast<int64_t>(EXACT_INT_LIMIT) &&
         x <= static_cast<int64_t>(EXACT_INT_LIMIT);
}
bool exact_endpoint(int64_t fixed, uint32_t bits, double endpoint) {
  if (bits > 52 || !exact_int(fixed) || !std::isfinite(endpoint))
    return false;
  double x = std::ldexp(static_cast<double>(fixed), -static_cast<int>(bits));
  return std::memcmp(&x, &endpoint, sizeof(x)) == 0;
}
uint64_t positive_difference(int64_t high, int64_t low) {
  return high > low ? static_cast<uint64_t>(high - low) : 0;
}
bool add_fraction(uint64_t &an, uint64_t &ad, uint64_t bn, uint64_t bd) {
  uint64_t g = std::gcd(ad, bd), x = 0, y = 0, n = 0, d = 0;
  if (!mul(an, bd / g, x) || !mul(bn, ad / g, y) || !add(x, y, n) ||
      !mul(ad / g, bd, d))
    return false;
  uint64_t r = std::gcd(n, d);
  an = n / r;
  ad = d / r;
  return true;
}
bool valid_matrix(const wm_exact_finite_scenario_loss_matrix &m) {
  if (m.struct_size != sizeof(m) || m.abi_version != 149 ||
      m.proposal_only != 1 || !m.matrix_revision || m.candidate_count < 2 ||
      m.candidate_count > WM_MAX_MINIMAX_CANDIDATES || m.scenario_count < 2 ||
      m.scenario_count > WM_MAX_MINIMAX_SCENARIOS || m.reserved0 ||
      m.reserved1 || !m.matrix_evidence_hash || !m.matrix_id ||
      !m.matrix_provenance_hash || !m.cost_semantics_id)
    return false;
  for (uint32_t i = 0; i < WM_MAX_MINIMAX_CANDIDATES; ++i)
    if (i < m.candidate_count) {
      if (!m.candidate_ids[i] ||
          (i && m.candidate_ids[i - 1] >= m.candidate_ids[i]))
        return false;
    } else if (m.candidate_ids[i])
      return false;
  for (uint32_t j = 0; j < WM_MAX_MINIMAX_SCENARIOS; ++j)
    if (j < m.scenario_count) {
      if (!m.scenario_ids[j] ||
          (j && m.scenario_ids[j - 1] >= m.scenario_ids[j]))
        return false;
    } else if (m.scenario_ids[j])
      return false;
  for (uint32_t i = 0; i < WM_MAX_MINIMAX_CANDIDATES; ++i)
    for (uint32_t j = 0; j < WM_MAX_MINIMAX_SCENARIOS; ++j) {
      uint32_t k = i * WM_MAX_MINIMAX_SCENARIOS + j;
      if (i < m.candidate_count && j < m.scenario_count) {
        if (m.loss_numerators[k] < 0 ||
            !canonical(static_cast<uint64_t>(m.loss_numerators[k]),
                       m.loss_denominators[k]))
          return false;
      } else if (m.loss_numerators[k] || m.loss_denominators[k])
        return false;
    }
  return true;
}
bool valid_binding(
    const wm_candidate_scenario_transition_hypothesis_binding_certificate &c,
    const wm_candidate_scenario_transition_hypothesis_binding_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 151 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.bound + c.abstained == 1 && c.candidate_count >= 2 &&
         c.scenario_count >= 2 &&
         c.required_cell_count == c.candidate_count * c.scenario_count &&
         c.validated_cell_count == c.supplied_cell_count &&
         c.validated_cell_count <= c.required_cell_count &&
         !c.dynamics_model_truth_proven && !c.loss_correctness_proven &&
         !c.causal_identification_proven && !c.safety_proven && !c.reserved0 &&
         s.struct_size == sizeof(s) && s.abi_version == 151 &&
         s.status == c.status && s.accepted == 1 && s.bound == c.bound &&
         s.abstained == c.abstained && s.proposal_only == 1 &&
         s.binding_id == c.binding_id &&
         s.validated_cell_count == c.validated_cell_count &&
         !s.controller_authorized && !s.runtime_active &&
         !s.hardware_approved && !s.execution_authorized &&
         !s.policy_authorized && !s.safety_authorized;
}
bool valid_model(
    const wm_held_out_transition_model_evidence_join_certificate &c,
    const wm_held_out_transition_model_evidence_join_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 152 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.qualified + c.abstained == 1 && !c.exchangeability_proven &&
         !c.dynamics_model_truth_proven && !c.loss_correctness_proven &&
         !c.causal_identification_proven && !c.safety_proven && !c.reserved0 &&
         s.struct_size == sizeof(s) && s.abi_version == 152 &&
         s.status == c.status && s.accepted == 1 &&
         s.qualified == c.qualified && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.join_id == c.join_id &&
         !s.controller_authorized && !s.runtime_active &&
         !s.hardware_approved && !s.execution_authorized &&
         !s.policy_authorized && !s.safety_authorized;
}
bool valid_functional(const wm_exact_transition_loss_functional &f,
                      const wm_exact_finite_scenario_loss_matrix &m) {
  if (f.struct_size != sizeof(f) || f.abi_version != 153 ||
      f.proposal_only != 1 || !f.functional_revision || !f.channel_count ||
      f.channel_count > WM_MAX_LOSS_FUNCTIONAL_CHANNELS ||
      f.candidate_count != m.candidate_count || f.reserved0 || f.reserved1 ||
      !f.functional_evidence_hash || !f.functional_id ||
      !f.functional_provenance_hash ||
      f.cost_semantics_id != m.cost_semantics_id)
    return false;
  for (uint32_t k = 0; k < WM_MAX_LOSS_FUNCTIONAL_CHANNELS; ++k)
    if (k < f.channel_count) {
      const auto &r = f.channels[k];
      if (!r.entity_id || !r.entity_kind || !r.quantity_kind || !r.unit ||
          r.fraction_bits > 52 || r.reserved0 ||
          !exact_int(r.target_lower_fixed) ||
          !exact_int(r.target_upper_fixed) ||
          r.target_lower_fixed > r.target_upper_fixed ||
          !r.normalization_fixed || r.normalization_fixed > EXACT_INT_LIMIT ||
          !r.weight_numerator ||
          !canonical(r.weight_numerator, r.weight_denominator))
        return false;
      for (uint32_t p = 0; p < k; ++p) {
        const auto &q = f.channels[p];
        if (r.entity_id == q.entity_id && r.entity_kind == q.entity_kind &&
            r.quantity_kind == q.quantity_kind &&
            r.component_index == q.component_index && r.unit == q.unit)
          return false;
      }
    } else if (!zero(&f.channels[k], sizeof(f.channels[k])))
      return false;
  for (uint32_t i = 0; i < WM_MAX_MINIMAX_CANDIDATES; ++i)
    if (i < f.candidate_count) {
      if (f.candidate_ids[i] != m.candidate_ids[i] ||
          !canonical(f.candidate_regularizer_numerators[i],
                     f.candidate_regularizer_denominators[i]))
        return false;
    } else if (f.candidate_ids[i] || f.candidate_regularizer_numerators[i] ||
               f.candidate_regularizer_denominators[i])
      return false;
  return true;
}
bool valid_encoding(const wm_transition_loss_cell_encoding &e,
                    uint32_t channels) {
  if (e.struct_size != sizeof(e) || e.abi_version != 153 ||
      e.proposal_only != 1 || !e.encoding_revision ||
      e.channel_count != channels || e.reserved0 || e.reserved1 ||
      e.reserved2 || !e.encoding_evidence_hash || !e.encoding_id ||
      !e.encoding_provenance_hash || !e.candidate_id || !e.scenario_id ||
      !e.transition_hypothesis_identity)
    return false;
  for (uint32_t k = 0; k < WM_MAX_LOSS_FUNCTIONAL_CHANNELS; ++k)
    if (k < channels) {
      if (!exact_int(e.predicted_lower_fixed[k]) ||
          !exact_int(e.predicted_upper_fixed[k]) ||
          e.predicted_lower_fixed[k] > e.predicted_upper_fixed[k])
        return false;
    } else if (e.predicted_lower_fixed[k] || e.predicted_upper_fixed[k])
      return false;
  return true;
}
int find_channel(const wm_candidate_scenario_transition_hypothesis &h,
                 const wm_exact_loss_channel_rule &r) {
  int found = -1;
  for (uint32_t k = 0; k < h.predicted_channel_count; ++k) {
    const auto &p = h.predicted_channels[k];
    if (p.entity_id == r.entity_id && p.entity_kind == r.entity_kind &&
        p.quantity_kind == r.quantity_kind &&
        p.component_index == r.component_index && p.unit == r.unit) {
      if (found >= 0)
        return -2;
      found = static_cast<int>(k);
    }
  }
  return found;
}
} // namespace

extern "C" uint32_t wm_reconstruct_exact_transition_derived_losses(
    const wm_exact_transition_derived_loss_reconstruction_request *q,
    wm_exact_transition_derived_loss_reconstruction_certificate *out,
    wm_exact_transition_derived_loss_reconstruction_summary *summary) {
  if (!q || !out || !summary || !q->model_evidence ||
      !q->model_evidence_summary || !q->transition_binding ||
      !q->transition_binding_summary || !q->matrix || !q->functional ||
      (!q->hypotheses && q->hypothesis_count) ||
      (!q->encodings && q->encoding_count))
    return INVALID;
  if (q->struct_size != sizeof(*q) || q->abi_version != 153 ||
      q->proposal_only != 1 || !q->reconstruction_revision ||
      q->hypothesis_count >
          WM_MAX_MINIMAX_CANDIDATES * WM_MAX_MINIMAX_SCENARIOS ||
      q->encoding_count >
          WM_MAX_MINIMAX_CANDIDATES * WM_MAX_MINIMAX_SCENARIOS ||
      q->reserved0 || q->reserved1 || !q->reconstruction_evidence_hash ||
      !q->reconstruction_id || !q->reconstruction_provenance_hash ||
      !q->expected_model_evidence_identity ||
      !q->expected_transition_binding_identity ||
      !q->expected_matrix_identity || !q->expected_functional_identity)
    return INVALID;
  const void *in[] = {q,
                      q->model_evidence,
                      q->model_evidence_summary,
                      q->transition_binding,
                      q->transition_binding_summary,
                      q->matrix,
                      q->functional};
  const size_t sz[] = {sizeof(*q),
                       sizeof(*q->model_evidence),
                       sizeof(*q->model_evidence_summary),
                       sizeof(*q->transition_binding),
                       sizeof(*q->transition_binding_summary),
                       sizeof(*q->matrix),
                       sizeof(*q->functional)};
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (size_t i = 0; i < 7; ++i)
    if (overlaps(out, sizeof(*out), in[i], sz[i]) ||
        overlaps(summary, sizeof(*summary), in[i], sz[i]))
      return ALIAS;
  if (q->hypothesis_count &&
      (overlaps(out, sizeof(*out), q->hypotheses,
                q->hypothesis_count * sizeof(*q->hypotheses)) ||
       overlaps(summary, sizeof(*summary), q->hypotheses,
                q->hypothesis_count * sizeof(*q->hypotheses))))
    return ALIAS;
  if (q->encoding_count &&
      (overlaps(out, sizeof(*out), q->encodings,
                q->encoding_count * sizeof(*q->encodings)) ||
       overlaps(summary, sizeof(*summary), q->encodings,
                q->encoding_count * sizeof(*q->encodings))))
    return ALIAS;
  const auto &me = *q->model_evidence;
  const auto &b = *q->transition_binding;
  const auto &m = *q->matrix;
  const auto &f = *q->functional;
  if (!valid_model(me, *q->model_evidence_summary) ||
      !valid_binding(b, *q->transition_binding_summary) || !valid_matrix(m) ||
      !valid_functional(f, m) || b.candidate_count != m.candidate_count ||
      b.scenario_count != m.scenario_count || b.matrix_id != m.matrix_id ||
      me.transition_binding_id != b.binding_id ||
      q->hypothesis_count != b.validated_cell_count)
    return INVALID;
  uint64_t mei = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&me), sizeof(me)),
           bi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&b), sizeof(b)),
           mi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&m), sizeof(m)),
           fi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&f), sizeof(f));
  if (!mei || !bi || !mi || !fi || mei != q->expected_model_evidence_identity ||
      bi != q->expected_transition_binding_identity ||
      mi != q->expected_matrix_identity ||
      fi != q->expected_functional_identity ||
      me.transition_binding_identity != bi || b.matrix_identity != mi)
    return INVALID;
  auto &o = scratch;
  std::memset(&o, 0, sizeof(o));
  o.struct_size = sizeof(o);
  o.abi_version = 153;
  o.accepted = 1;
  o.reconstruction_revision = q->reconstruction_revision;
  o.candidate_count = m.candidate_count;
  o.scenario_count = m.scenario_count;
  o.required_cell_count = m.candidate_count * m.scenario_count;
  o.supplied_cell_count = q->encoding_count;
  o.channel_count = f.channel_count;
  o.exact_endpoint_roundtrip = 1;
  o.checked_integer_arithmetic = 1;
  o.reconstruction_evidence_hash = q->reconstruction_evidence_hash;
  o.reconstruction_id = q->reconstruction_id;
  o.reconstruction_provenance_hash = q->reconstruction_provenance_hash;
  o.model_evidence_identity = mei;
  o.model_evidence_id = me.join_id;
  o.transition_binding_identity = bi;
  o.transition_binding_id = b.binding_id;
  o.matrix_identity = mi;
  o.matrix_id = m.matrix_id;
  o.functional_identity = fi;
  o.functional_id = f.functional_id;
  o.cost_semantics_id = f.cost_semantics_id;
  for (uint32_t n = 0; n < q->hypothesis_count; ++n) {
    const auto &h = q->hypotheses[n];
    uint64_t hi = wm_certificate_content_id(
        reinterpret_cast<const unsigned char *>(&h), sizeof(h));
    if (!hi || h.struct_size != sizeof(h) || h.abi_version != 151 ||
        h.proposal_only != 1 || !h.predicted_channel_count ||
        h.predicted_channel_count > WM_MAX_PHYSICAL_STATE_CHANNELS)
      return INVALID;
    bool found = false;
    for (uint32_t i = 0; i < m.candidate_count; ++i)
      for (uint32_t j = 0; j < m.scenario_count; ++j) {
        uint32_t cell = i * WM_MAX_MINIMAX_SCENARIOS + j;
        if (h.candidate_id == m.candidate_ids[i] &&
            h.scenario_id == m.scenario_ids[j]) {
          if (found || b.transition_hypothesis_identities[cell] != hi)
            return INVALID;
          o.transition_hypothesis_identities[cell] = hi;
          found = true;
        }
      }
    if (!found)
      return INVALID;
  }
  for (uint32_t n = 0; n < q->encoding_count; ++n) {
    const auto &e = q->encodings[n];
    if (!valid_encoding(e, f.channel_count))
      return INVALID;
    uint32_t i = n / m.scenario_count, j = n % m.scenario_count,
             cell = i * WM_MAX_MINIMAX_SCENARIOS + j;
    if (e.candidate_id != m.candidate_ids[i] ||
        e.scenario_id != m.scenario_ids[j] ||
        e.transition_hypothesis_identity !=
            o.transition_hypothesis_identities[cell])
      return INVALID;
    const wm_candidate_scenario_transition_hypothesis *h = nullptr;
    for (uint32_t z = 0; z < q->hypothesis_count; ++z)
      if (q->hypotheses[z].candidate_id == e.candidate_id &&
          q->hypotheses[z].scenario_id == e.scenario_id)
        h = &q->hypotheses[z];
    if (!h)
      return INVALID;
    uint64_t total_n = f.candidate_regularizer_numerators[i],
             total_d = f.candidate_regularizer_denominators[i];
    for (uint32_t k = 0; k < f.channel_count; ++k) {
      const auto &r = f.channels[k];
      int p = find_channel(*h, r);
      if (p < 0 ||
          !exact_endpoint(e.predicted_lower_fixed[k], r.fraction_bits,
                          h->predicted_channels[p].lower_bound) ||
          !exact_endpoint(e.predicted_upper_fixed[k], r.fraction_bits,
                          h->predicted_channels[p].upper_bound))
        return INVALID;
      uint64_t left = positive_difference(r.target_lower_fixed,
                                          e.predicted_lower_fixed[k]),
               right = positive_difference(e.predicted_upper_fixed[k],
                                           r.target_upper_fixed),
               d = left > right ? left : right, tn = 0, td = 0;
      if (!mul(r.weight_numerator, d, tn) ||
          !mul(r.weight_denominator, r.normalization_fixed, td))
        return INVALID;
      uint64_t g = std::gcd(tn, td);
      tn /= g;
      td /= g;
      if (!add_fraction(total_n, total_d, tn, td))
        return INVALID;
    }
    if (total_n > static_cast<uint64_t>(std::numeric_limits<int64_t>::max()))
      return INVALID;
    o.reconstructed_loss_numerators[cell] = static_cast<int64_t>(total_n);
    o.reconstructed_loss_denominators[cell] = total_d;
    o.encoding_identities[cell] = wm_certificate_content_id(
        reinterpret_cast<const unsigned char *>(&e), sizeof(e));
    if (!o.encoding_identities[cell])
      return INVALID;
    o.exact_equality[cell] =
        o.reconstructed_loss_numerators[cell] == m.loss_numerators[cell] &&
        total_d == m.loss_denominators[cell];
    o.equal_cell_count += o.exact_equality[cell];
    ++o.reconstructed_cell_count;
  }
  if (!me.qualified || !me.finite_transition_model_evidence_proven)
    o.abstention_reason = 1;
  else if (q->encoding_count != o.required_cell_count)
    o.abstention_reason = 2;
  else if (o.equal_cell_count != o.required_cell_count)
    o.abstention_reason = 3;
  if (o.abstention_reason) {
    o.status = 2;
    o.abstained = 1;
  } else {
    o.status = 1;
    o.reconstructed = 1;
    o.every_cell_equal = 1;
    o.finite_transition_derived_loss_proven = 1;
  }
  wm_exact_transition_derived_loss_reconstruction_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 153;
  s.status = o.status;
  s.accepted = 1;
  s.reconstructed = o.reconstructed;
  s.abstained = o.abstained;
  s.proposal_only = 1;
  s.abstention_reason = o.abstention_reason;
  s.candidate_count = o.candidate_count;
  s.scenario_count = o.scenario_count;
  s.required_cell_count = o.required_cell_count;
  s.supplied_cell_count = o.supplied_cell_count;
  s.reconstructed_cell_count = o.reconstructed_cell_count;
  s.equal_cell_count = o.equal_cell_count;
  s.channel_count = o.channel_count;
  s.exact_endpoint_roundtrip = o.exact_endpoint_roundtrip;
  s.checked_integer_arithmetic = o.checked_integer_arithmetic;
  s.every_cell_equal = o.every_cell_equal;
  s.finite_transition_derived_loss_proven =
      o.finite_transition_derived_loss_proven;
  s.reconstruction_id = o.reconstruction_id;
  s.model_evidence_id = o.model_evidence_id;
  s.transition_binding_id = o.transition_binding_id;
  s.matrix_id = o.matrix_id;
  s.functional_id = o.functional_id;
  *out = o;
  *summary = s;
  return 0;
}
