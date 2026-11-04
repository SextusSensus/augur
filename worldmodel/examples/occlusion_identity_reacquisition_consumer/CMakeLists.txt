cmake_minimum_required(VERSION 3.20)
project(OcclusionIdentityReacquisitionConsumer C)

find_package(WorldModelActionFilter CONFIG REQUIRED)

add_executable(occlusion_identity_reacquisition_consumer main.c)
target_link_libraries(occlusion_identity_reacquisition_consumer
  PRIVATE WorldModel::worldmodel_action_filter)

if(MSVC)
  target_compile_options(occlusion_identity_reacquisition_consumer PRIVATE /W4 /WX)
else()
  target_compile_options(occlusion_identity_reacquisition_consumer
    PRIVATE -Wall -Wextra -Wpedantic -Werror)
endif()
