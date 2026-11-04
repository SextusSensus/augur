#ifndef WORLDMODEL_RISK_COMPARISON_INTERNAL_H
#define WORLDMODEL_RISK_COMPARISON_INTERNAL_H

#include "worldmodel_risk_dominance_comparison.h"

namespace wm_internal {
bool exact_probability_leq(uint64_t numerator, uint64_t denominator,
                           uint64_t limit_numerator, uint64_t limit_denominator,
                           bool& result);
bool validate_risk_bundle(const wm_risk_candidate_bundle& bundle,
                          uint64_t& context_identity);
}

#endif
