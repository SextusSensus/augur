#include "worldmodel_multistep_sequence_minimax_bridge.h"

int main(void) {
  wm_multistep_sequence_minimax_request request = {0};
  wm_multistep_sequence_minimax_certificate certificate = {0};
  wm_multistep_sequence_minimax_summary summary = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_MULTISTEP_SEQUENCE_MINIMAX_ABI_VERSION;
  return wm_bridge_multistep_sequence_minimax(
             &request, &certificate, &summary) == UINT32_C(1)
             ? 0
             : 1;
}
