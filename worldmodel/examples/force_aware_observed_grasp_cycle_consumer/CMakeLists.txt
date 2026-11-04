cmake_minimum_required(VERSION 3.21)
project(WorldModelForceAwareObservedGraspCycleConsumer LANGUAGES C)
find_package(WorldModelActionFilter 1.98 REQUIRED CONFIG)
add_executable(force_aware_observed_grasp_cycle_consumer main.c)
target_compile_features(force_aware_observed_grasp_cycle_consumer PRIVATE c_std_17)
target_link_libraries(force_aware_observed_grasp_cycle_consumer PRIVATE WorldModel::worldmodel_action_filter)
add_custom_command(TARGET force_aware_observed_grasp_cycle_consumer POST_BUILD
  COMMAND ${CMAKE_COMMAND} -E copy_if_different
    $<TARGET_FILE:WorldModel::worldmodel_action_filter>
    $<TARGET_FILE_DIR:force_aware_observed_grasp_cycle_consumer>)
if(MSVC)
  target_compile_options(force_aware_observed_grasp_cycle_consumer PRIVATE /W4 /WX)
else()
  target_compile_options(force_aware_observed_grasp_cycle_consumer PRIVATE -Wall -Wextra -Wpedantic -Werror)
endif()
