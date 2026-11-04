#include "worldmodel_robust_candidate_risk_context.h"
int main(void) {
  wm_robust_candidate_risk_context_certificate certificate = {0};
  return WM_ROBUST_CANDIDATE_RISK_CONTEXT_ABI_VERSION == 99U &&
                 WM_ROBUST_CANDIDATE_RISK_CONTEXT_VALID == 1U && sizeof(certificate) > 0U
             ? 0
             : 1;
}
