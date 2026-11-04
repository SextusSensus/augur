#include <worldmodel_compliant_stick_slip_contact.h>
int main(void) {
  wm_compliant_stick_slip_contact_request q = {0};
  q.struct_size = (uint32_t)sizeof(q);
  q.abi_version = WM_COMPLIANT_STICK_SLIP_CONTACT_ABI_VERSION;
  return q.abi_version == UINT32_C(241) ? 0 : 1;
}
