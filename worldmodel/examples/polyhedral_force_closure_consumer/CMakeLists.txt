cmake_minimum_required(VERSION 3.21)
project(WorldModelPolyhedralForceClosureConsumer LANGUAGES C)
find_package(WorldModelActionFilter 1.97 REQUIRED CONFIG)
add_executable(polyhedral_force_closure_consumer main.c)
target_compile_features(polyhedral_force_closure_consumer PRIVATE c_std_17)
target_link_libraries(polyhedral_force_closure_consumer PRIVATE WorldModel::worldmodel_action_filter)
add_custom_command(TARGET polyhedral_force_closure_consumer POST_BUILD
  COMMAND ${CMAKE_COMMAND} -E copy_if_different
    $<TARGET_FILE:WorldModel::worldmodel_action_filter>
    $<TARGET_FILE_DIR:polyhedral_force_closure_consumer>)
if(MSVC)
  target_compile_options(polyhedral_force_closure_consumer PRIVATE /W4 /WX)
else()
  target_compile_options(polyhedral_force_closure_consumer PRIVATE -Wall -Wextra -Wpedantic -Werror)
endif()
