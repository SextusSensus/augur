cmake_minimum_required(VERSION 3.21)
project(WorldModelRotationalActionTransitionConsumer LANGUAGES C)

find_package(WorldModelActionFilter CONFIG REQUIRED)
add_executable(rotational_action_transition_consumer main.c)
target_compile_features(rotational_action_transition_consumer PRIVATE c_std_17)
target_link_libraries(rotational_action_transition_consumer
  PRIVATE WorldModel::worldmodel_action_filter)
add_custom_command(TARGET rotational_action_transition_consumer POST_BUILD
  COMMAND ${CMAKE_COMMAND} -E copy_if_different
    $<TARGET_FILE:WorldModel::worldmodel_action_filter>
    $<TARGET_FILE_DIR:rotational_action_transition_consumer>)
if(MSVC)
  target_compile_options(rotational_action_transition_consumer PRIVATE /W4 /WX)
else()
  target_compile_options(rotational_action_transition_consumer
    PRIVATE -Wall -Wextra -Wpedantic -Werror)
endif()
