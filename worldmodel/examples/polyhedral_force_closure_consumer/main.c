#include <worldmodel_polyhedral_force_closure.h>

int main(void) {
  wm_polyhedral_force_closure_request request = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_POLYHEDRAL_FORCE_CLOSURE_ABI_VERSION;
  return request.abi_version == UINT32_C(238) ? 0 : 1;
}
