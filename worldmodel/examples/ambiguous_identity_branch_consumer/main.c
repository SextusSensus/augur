#include <worldmodel_ambiguous_identity_causal_branch_decision.h>
#include <stddef.h>

int main(void) {
  const uint32_t status =
      wm_decide_across_ambiguous_identity_branches(NULL, NULL, NULL);
  return WM_AMBIGUOUS_IDENTITY_BRANCH_ABI_VERSION == UINT32_C(255) &&
                 status == UINT32_C(1)
             ? 0
             : 1;
}
