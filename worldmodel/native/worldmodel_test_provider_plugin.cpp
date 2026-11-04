#include "worldmodel_portable_model_provider_plugin_conformance.h"
#include <cstring>
#if defined(_WIN32)
#define WM_TEST_EXPORT extern "C" __declspec(dllexport)
#else
#define WM_TEST_EXPORT extern "C" __attribute__((visibility("default")))
#endif
namespace {
uint32_t inspect_provider(
    const wm_presealed_portable_model_provider_plugin_descriptor *d,
    wm_provider_plugin_inspection *o) {
  if (!d || !o)
    return 3;
  std::memset(o, 0, sizeof(*o));
  o->struct_size = sizeof(*o);
  o->api_major = d->api_major;
  o->api_minor = d->api_minor;
  o->function_table_size = d->function_table_size;
  o->required_state_bytes = d->required_state_bytes;
  o->state_dimension = d->state_dimension;
  o->action_dimension = d->action_dimension;
  o->memory_dimension = d->memory_dimension;
  o->numerical_mode = d->numerical_mode;
  o->tensor_layout = d->tensor_layout;
  o->offline_only = 1;
  o->deterministic = 1;
  o->descriptor_id = d->descriptor_id;
  o->function_table_identity = d->function_table_identity;
  o->plugin_binary_identity = d->plugin_binary_identity;
  return 0;
}
uint32_t
create_provider(const wm_presealed_portable_model_provider_plugin_descriptor *,
                unsigned char *s, uint32_t cap, uint32_t *used) {
  if (!s || !used || cap < 64)
    return 2;
  std::memset(s, 0, 64);
  s[0] = 1;
  *used = 64;
  return 0;
}
uint32_t reset_provider(unsigned char *s, uint32_t n) {
  if (!s || n != 64 || s[0] != 1)
    return 1;
  std::memset(s + 1, 0, 63);
  return 0;
}
uint32_t infer_provider(unsigned char *s, uint32_t n,
                        const wm_offline_inference_provider_input *i,
                        wm_offline_inference_provider_output *o) {
  if (!s || n != 64 || s[0] != 1 || !i || !o)
    return 1;
  std::memset(o, 0, sizeof(*o));
  o->struct_size = sizeof(*o);
  o->action_dimension = 4;
  o->memory_dimension = 2;
  for (uint32_t k = 0; k < 4; ++k)
    o->canonical_action[k] =
        0.1 * i->canonical_state[k] + 0.01 * i->memory_in[0] + k;
  for (uint32_t k = 0; k < 2; ++k)
    o->memory_out[k] = i->memory_in[k] + 0.05 * i->canonical_state[k];
  ++s[1];
  return 0;
}
uint32_t destroy_provider(unsigned char *s, uint32_t n) {
  if (!s || n != 64 || s[0] != 1)
    return 1;
  s[0] = 2;
  return 0;
}
const wm_portable_model_provider_plugin_function_table table = {
    sizeof(table),
    1,
    0,
    0,
    UINT64_C(52423),
    inspect_provider,
    create_provider,
    reset_provider,
    infer_provider,
    destroy_provider};
} // namespace
WM_TEST_EXPORT uint32_t wm_provider_plugin_get_table_v1(
    const wm_portable_model_provider_plugin_function_table **out) {
  if (!out)
    return 3;
  *out = &table;
  return 0;
}
