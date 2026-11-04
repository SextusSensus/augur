#include "worldmodel_multistep_sequence_minimax_bridge.h"

#include <stddef.h>

int main(void) {
  wm_multistep_sequence_minimax_request request = {0};
  wm_multistep_sequence_minimax_certificate certificate = {0};
  wm_multistep_sequence_minimax_summary summary = {0};
  return (sizeof(request) > 0 && sizeof(certificate) > 0 && sizeof(summary) > 0 &&
          offsetof(wm_multistep_sequence_minimax_certificate, certificate_id) > 0)
             ? 0
             : 1;
}
