#ifndef WORLDMODEL_LINUX_PROVIDER_PROCESS_INTERNAL_H
#define WORLDMODEL_LINUX_PROVIDER_PROCESS_INTERNAL_H

#include "worldmodel_out_of_process_provider_containment.h"

#if defined(__linux__)
bool worldmodel_run_linux_authenticated_provider(
 const wm_provider_process_request& request,
 wm_provider_process_certificate& certificate);
bool worldmodel_run_linux_provider_from_descriptor(
 const wm_provider_process_request& request,
 wm_provider_process_certificate& certificate,
 int executable_descriptor);
#endif

#endif
