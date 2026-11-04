#include "worldmodel_exact_binomial_acceptance_boundary_planning.h"
int main(void) {
  return WM_EXACT_BINOMIAL_ACCEPTANCE_BOUNDARY_PLANNING_ABI_VERSION == 162u &&
                 WM_MAX_ACCEPTANCE_BOUNDARY_TRIAL_COUNTS == 16u
             ? 0
             : 1;
}
