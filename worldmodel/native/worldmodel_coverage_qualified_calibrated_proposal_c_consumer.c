#include "worldmodel_coverage_qualified_calibrated_proposal.h"
int main(void) {
  wm_coverage_qualified_calibrated_proposal_summary s = {0};
  return WM_COVERAGE_QUALIFIED_CALIBRATED_PROPOSAL_ABI_VERSION == 123U &&
         WM_COVERAGE_QUALIFIED_PROPOSAL_ABSTAINED == 2U && sizeof(s) > 0U ? 0 : 1;
}
