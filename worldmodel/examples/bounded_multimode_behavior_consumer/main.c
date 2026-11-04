#include <worldmodel_bounded_multimode_behavior_prediction.h>

int main(void) {
  wm_multimode_behavior_prediction_summary summary = {0};
  const uint32_t status =
      wm_predict_bounded_multimode_behaviors(NULL, NULL, &summary);
  return status == UINT32_C(1) ? 0 : 1;
}
