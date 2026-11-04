#include "worldmodel_exact_clock_scale_receipt.h"
int main(void) {
  wm_exact_clock_scale_receipt_certificate c = {0};
  return WM_EXACT_CLOCK_SCALE_RECEIPT_ABI_VERSION == 111U &&
         WM_EXACT_CLOCK_SCALE_ABSTAINED == 2U && sizeof(c) > 0U ? 0 : 1;
}
