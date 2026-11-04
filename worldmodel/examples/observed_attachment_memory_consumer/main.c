#include <worldmodel_observed_attachment_memory.h>

int main(void) {
  wm_observed_attachment_memory_state memory = {0};
  memory.struct_size = (uint32_t)sizeof(memory);
  memory.abi_version = WM_OBSERVED_ATTACHMENT_MEMORY_ABI_VERSION;
  return memory.abi_version == UINT32_C(237) ? 0 : 1;
}
