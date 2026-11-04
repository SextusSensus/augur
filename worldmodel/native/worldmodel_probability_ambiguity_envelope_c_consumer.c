#include "worldmodel_probability_ambiguity_envelope.h"
int main(void) {
  wm_probability_ambiguity_envelope_certificate certificate = {0};
  return WM_PROBABILITY_AMBIGUITY_ENVELOPE_ABI_VERSION == 95U &&
                 WM_PROBABILITY_AMBIGUITY_VALID == 1U && sizeof(certificate) > 0U
             ? 0
             : 1;
}
