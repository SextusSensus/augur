cmake_minimum_required(VERSION 3.21)
project(WorldModelFloatingBaseArticulatedContactDynamicsConsumer LANGUAGES C)

find_package(WorldModelActionFilter CONFIG REQUIRED)

add_executable(floating_base_articulated_contact_dynamics_consumer main.c)
target_compile_features(floating_base_articulated_contact_dynamics_consumer PRIVATE c_std_17)
target_link_libraries(floating_base_articulated_contact_dynamics_consumer
  PRIVATE WorldModel::worldmodel_action_filter)
add_custom_command(TARGET floating_base_articulated_contact_dynamics_consumer POST_BUILD
  COMMAND ${CMAKE_COMMAND} -E copy_if_different
    $<TARGET_FILE:WorldModel::worldmodel_action_filter>
    $<TARGET_FILE_DIR:floating_base_articulated_contact_dynamics_consumer>)

if(MSVC)
  target_compile_options(floating_base_articulated_contact_dynamics_consumer PRIVATE /W4 /WX)
else()
  target_compile_options(floating_base_articulated_contact_dynamics_consumer
    PRIVATE -Wall -Wextra -Wpedantic -Werror)
endif()
