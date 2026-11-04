cmake_minimum_required(VERSION 3.21)
project(WorldModelActionConditionedMinimaxConsumer LANGUAGES C)

find_package(WorldModelActionFilter CONFIG REQUIRED)
add_executable(action_conditioned_minimax_consumer main.c)
target_compile_features(action_conditioned_minimax_consumer PRIVATE c_std_17)
target_link_libraries(action_conditioned_minimax_consumer
  PRIVATE WorldModel::worldmodel_action_filter)
add_custom_command(TARGET action_conditioned_minimax_consumer POST_BUILD
  COMMAND ${CMAKE_COMMAND} -E copy_if_different
    $<TARGET_FILE:WorldModel::worldmodel_action_filter>
    $<TARGET_FILE_DIR:action_conditioned_minimax_consumer>)
if(MSVC)
  target_compile_options(action_conditioned_minimax_consumer PRIVATE /W4 /WX)
else()
  target_compile_options(action_conditioned_minimax_consumer
    PRIVATE -Wall -Wextra -Wpedantic -Werror)
endif()
