#include "worldmodel_presealed_factorial_benchmark_coverage_audit.h"
int main(void) {
  return WM_PRESEALED_FACTORIAL_BENCHMARK_COVERAGE_AUDIT_ABI_VERSION == 165u &&
                 WM_MAX_FACTORIAL_AXIS_IDENTITIES == 16u
             ? 0
             : 1;
}
